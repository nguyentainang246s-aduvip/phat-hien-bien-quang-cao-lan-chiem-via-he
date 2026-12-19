// Mỗi lần phát dùng luồng MJPEG mới và giữ nguyên SQLite của bản sao.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const {createHash} = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const [port, out, video] = process.argv.slice(2);
const password = fs.readFileSync(0,"utf8").trim();
const origin = "http://127.0.0.1:" + Number(port);
const report = {video, errors:[], streams:[], images:{}, reason:"Kiểm thử · Không đủ căn cứ xác nhận"};
const shot = (p, file) => p.screenshot({path:path.join(out,file+".jpg"),fullPage:true,quality:86});

async function login(browser, user) {
    const p = await browser.newPage({viewport:{width:1440,height:1000}});
    p.setDefaultTimeout(15000);
    p.on("pageerror",e => report.errors.push(e.message));
    await p.route("**/*",r => new URL(r.request().url()).origin === origin ? r.continue() : r.abort());
    await p.goto(origin);
    await p.fill("#login-username",user);
    await p.fill("#login-password",password);
    await p.click("#loginOverlay [type=submit]");
    await p.getByText("Đăng xuất",{exact:true}).waitFor();
    return p;
}

async function get(p,url) {
    const response = await p.request.get(origin+url);
    assert.equal(response.status(),200,url);
    return response;
}

async function stream(p,replay) {
    await p.click("#btn-tab-eval");
    assert(await p.isChecked("#player-roi-crop"));
    assert(!await p.isChecked("#player-force-save"));
    assert.equal(await p.inputValue("#player-skip-select"),"11");
    const request = p.waitForRequest(r => r.url().includes("/api/stream/video?"));
    await p.locator('.player-video-card[data-video="'+video+'"]').click();
    const params = new URL((await request).url()).searchParams;
    const token = Number(params.get("token"));
    assert.equal(params.get("force_save"),"0");
    const telemetry = await p.waitForResponse(async r => {
        if (!r.url().includes("/api/stream/telemetry?") || !r.ok()) return false;
        const data = await r.json();
        return data.token === token && (data.frames_processed >= 240 || data.status === "stopped");
    },{timeout:80000});
    const info = await telemetry.json();
    assert.equal(info.total_frames,240);
    assert(info.frames_processed >= 240 && info.roi_ready && info.roi_crop_active);
    assert.equal(info.video,video);
    assert.equal(info.violations_count,4);
    assert.equal(info.saved_new_count,replay ? 0 : 4);
    assert.equal(info.dup_skipped_count,replay ? 4 : 0);
    assert.equal(info.save_error_count,0);
    await p.locator("#player-violation-alert").getByText(new RegExp("Lưu mới "+info.saved_new_count+
        " hồ sơ · Bỏ qua "+info.dup_skipped_count+" lượt trùng")).waitFor();
    await shot(p,replay ? "replay" : "detection");
    await p.click('button[title="Dừng phát"]');
    let last;
    for (let n=0;n<100;n++) {
        last = await (await p.request.get(telemetry.url())).json();
        if (last.token === token && last.status === "stopped") break;
        await p.waitForTimeout(100);
    }
    assert.equal(last.status,"stopped");
    assert.equal(last.token,token);
    assert(!last.video_error);
    for (const key of ["violations_count","saved_new_count","dup_skipped_count","save_error_count"])
        assert.equal(last[key],info[key]);
    report.streams.push({frames:last.frames_processed,source_frames:info.total_frames,
        calls:last.inference_count,alerts:last.violations_count,saved:last.saved_new_count,
        duplicates:last.dup_skipped_count,failed:last.save_error_count});
    console.log(report.streams.at(-1));
    await p.click("#btn-tab-violations");
}

async function verify(p,rows) {
    for (const row of rows) {
        const id = row.id;
        const response = p.waitForResponse(r => r.url().endsWith("/api/violations/"+id+"/verify"));
        await p.locator('article[data-id="'+id+'"] [data-action=verify]').click();
        const proof = await (await response).json();
        assert(proof.valid);
        await p.locator("#integrity-badge-"+id+".ok").waitFor();
        const hashes = {};
        for (const layer of ["full","crop","raw"]) {
            const jpeg = await (await get(p,row[layer+"_image_path"])).body();
            assert.equal(jpeg.readUInt16BE(0),0xffd8);
            hashes[layer] = createHash("sha256").update(jpeg).digest("hex");
            assert.equal(hashes[layer],proof.layers[layer].actual_sha256);
        }
        report.images[id] = hashes;
    }
}

async function run(browser) {
    const p = await login(browser,"thu_duyet");
    const card = id => p.locator('article[data-id="'+id+'"]');
    const ids = () => p.locator(".violation-card").evaluateAll(nodes =>
        nodes.map(n => Number(n.dataset.id)).sort((a,b) => a-b));
    async function list(status,expected) {
        await p.click("[data-status="+status+"]");
        await p.locator('#violations-grid[aria-busy=false]').waitFor();
        assert.deepEqual(await ids(),expected);
        assert.equal(await p.innerText("[data-status="+status+"] strong"),String(expected.length));
    }
    async function decide(id,status) {
        await card(id).locator("[data-action="+status+"]").click();
        await p.locator("#reviewDialog[open]").waitFor();
        if (status==="dismissed") {
            await p.selectOption("#dismiss-reason-select","other");
            await p.fill("#dismiss-reason-custom","   ");
            await p.click("#decision-submit");
            await p.locator("#decision-error:not(:empty)").waitFor();
            await p.fill("#dismiss-reason-custom",report.reason);
        }
        const response = p.waitForResponse(r => r.url().endsWith("/api/violations/"+id+"/status"));
        await p.click("#decision-submit");
        assert.equal((await response).status(),200);
        await p.locator("#reviewDialog").waitFor({state:"hidden"});
        await p.locator('#violations-grid[aria-busy=false]').waitFor();
    }
    const records = async () => (await get(p,"/api/violations")).json();
    assert.deepEqual(await records(),[]);
    await stream(p,false);
    await list("pending",[1,2,3,4]);
    const initial = await records();
    await verify(p,initial);
    await shot(p,"verified");
    await card(1).locator("[data-action=compare]").click();
    await p.waitForFunction(() => [...document.querySelectorAll("#compareModalBox img")]
        .filter(i => i.naturalWidth===1280 && i.naturalHeight===720).length===2);
    await shot(p,"compare");
    await p.click("#compareModalBox button");
    await p.fill("#case-search","#1");
    assert.deepEqual(await ids(),[1]);
    await p.fill("#case-search",initial[0].camera_id);
    assert.deepEqual(await ids(),[1,2,3,4]);
    await p.fill("#case-search","không có mã này");
    assert.deepEqual(await ids(),[]);
    await p.click("#clear-search");
    await p.selectOption("#case-date",initial[0].timestamp.slice(0,10));
    await list("pending",[1,2,3,4]);
    await decide(1,"confirmed");
    await decide(2,"dismissed");
    await list("pending",[3,4]);
    await list("confirmed",[1]);
    await list("dismissed",[2]);
    assert((await card(2).innerText()).includes(report.reason));
    const beforeReplay = await records();
    await stream(p,true);
    assert.deepEqual(await records(),beforeReplay);
    await list("confirmed",[1]);
    await decide(1,"resolved");
    await list("resolved",[1]);
    await list("all",[1,2,3,4]);
    await shot(p,"decisions");
    await p.close();

    const lead = await login(browser,"thu_nhat_ky");
    await lead.click("#btn-tab-audit");
    const audit = lead.locator("#audit-logs-tbody tr").filter({hasText:"STATUS_UPDATE"});
    await audit.first().waitFor();
    assert.equal(await audit.count(),3);
    report.audit = await audit.evaluateAll(rows => rows.map(r=>r.cells[5].textContent));
    assert(report.audit[1].includes(report.reason));
    await shot(lead,"audit");
    await lead.close();
    assert.deepEqual(report.errors,[]);
}

(async () => {
    const browser = await chromium.launch({channel:"msedge",headless:true});
    report.edge = browser.version();
    try { await run(browser); }
    finally {
        await browser.close();
        fs.writeFileSync(path.join(out,"browser.json"),JSON.stringify(report,null,2));
    }
})().catch(e => {console.error(e);process.exitCode=1;});
