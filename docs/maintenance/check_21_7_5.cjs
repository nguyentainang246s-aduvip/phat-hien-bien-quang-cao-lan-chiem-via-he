// Hai đầu của phần diễn tập. Bước giữa dùng nguyên kịch bản 21.7.3.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const [mode, url, out, video] = process.argv.slice(2);
const password = fs.readFileSync(0, "utf8").trim();
const origin = new URL(url).origin;
const report = {errors:[]};
const shot = (page, name) => page.screenshot({path:path.join(out,name+".jpg"),quality:88});

async function login(page, username) {
    await page.fill("#login-username",username);
    await page.fill("#login-password",password);
    await page.click("#loginOverlay [type=submit]");
    await page.getByText("Đăng xuất",{exact:true}).waitFor();
}

async function roi(p) {
    await login(p,"thu_roi");
    await p.locator('.roi-video-card[data-video="'+video+'"]').click();
    const canvas = p.locator("#roiCanvas");
    await canvas.waitFor();
    const config = async () => (await p.request.get(origin+"/api/roi/config?video="+video)).json();
    const initial = await config();
    assert.equal(initial.total_regions,1);
    assert.equal(initial.total_points,4);
    assert.deepEqual(initial.resolution,{width:1280,height:720});
    // Giả lập bấm nhầm một đỉnh trước khi lưu vùng sẵn có.
    const box = await canvas.boundingBox();
    await canvas.click({position:{x:box.width*.48,y:box.height*.48}});
    let posts = 0;
    p.on("request", r => {if (r.url().endsWith("/api/roi/save")) posts++;});
    await p.click("#save-roi");
    await p.locator("#roi-toast").filter({hasText:"chưa đủ ba đỉnh"}).waitFor();
    assert.equal(posts,0);
    assert.equal((await config()).revision,initial.revision);
    report.incomplete_posts = posts;
    await shot(p,"draft");
    await p.keyboard.press("Control+z");
    const reply = p.waitForResponse(r => r.url().endsWith("/api/roi/save"));
    await p.click("#save-roi");
    const response = await reply;
    assert.equal(response.status(),200);
    assert.equal(posts,1);
    const saved = await config();
    assert.deepEqual(saved.polygons,initial.polygons);
    assert(!saved.audit_pending && saved.revision && saved.revision!==initial.revision);
    report.polygons = saved.polygons;
    report.revision = saved.revision;
    report.source = saved.source_sha256;
    report.save_http = response.status();
    await p.reload();
    await canvas.waitFor();
    assert.equal(await p.innerText("#roi-current-video-title"),video);
    assert.equal(await p.locator(".region-badge-pill").count(),1);
    await shot(p,"roi");
}

async function resume(p) {
    await p.getByRole("button",{name:"Chỉ xem",exact:true}).click();
    await p.locator('article[data-id="5"]').waitFor();
    report.read_only_count = await p.locator(".violation-card").count();
    assert.equal(report.read_only_count,5);
    assert.equal(await p.locator(".case-actions [data-action]").count(),0);
    await p.click("#header-user-box button");
    await login(p,"thu_duyet");
    const card = p.locator('article[data-id="5"]');
    await card.locator('[data-action="confirmed"]').waitFor();
    const records = async () => (await p.request.get(origin+"/api/violations")).json();
    const before = await records();
    await card.locator('[data-action="verify"]').click();
    await p.locator("#integrity-badge-5.fail").waitFor();
    await card.locator('[data-action="confirmed"]').click();
    const reply = p.waitForResponse(r => r.url().endsWith("/api/violations/5/status"));
    await p.click("#decision-submit");
    const response = await reply;
    const data = await response.json();
    assert.equal(response.status(),422);
    assert.equal(data.layer,"crop");
    assert.equal(data.reason,"FILE_MISSING");
    assert.deepEqual(await records(),before);
    await p.locator("#decision-error:not(:empty)").waitFor();
    report.missing_crop = {http:response.status(),reason:data.reason,unchanged:true};
    await shot(p,"blocked");
    await p.click("#decision-cancel");
    await p.click("#header-user-box button");
    await login(p,"thu_nhat_ky");
    await p.click("#btn-tab-audit");
    const rows = p.locator("#audit-logs-tbody tr");
    await rows.first().waitFor();
    report.decisions = await rows.filter({hasText:"STATUS_UPDATE"}).count();
    report.roi_saves = await rows.filter({hasText:"ROI_SAVE"}).count();
    assert.equal(report.decisions,3);
    assert.equal(report.roi_saves,1);
    await shot(p,"history");
}

(async () => {
    const browser = await chromium.launch({channel:"msedge",headless:true});
    try {
        const p = await browser.newPage({viewport:{width:1366,height:768}});
        p.setDefaultTimeout(12000);
        p.on("pageerror",e => report.errors.push(e.message));
        await p.route("**/*",r => new URL(r.request().url()).origin===origin ? r.continue() : r.abort());
        await p.goto(url);
        await (mode==="roi" ? roi : resume)(p);
        assert.deepEqual(report.errors,[]);
        fs.writeFileSync(path.join(out,mode+".json"),JSON.stringify(report,null,2));
    } finally {await browser.close();}
})().catch(e => {console.error(e);process.exitCode=1;});
