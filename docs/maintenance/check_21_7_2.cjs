// Thao tác chuột theo tọa độ ảnh gốc, đo sai số khi cửa sổ thay đổi.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const [port, out, video] = process.argv.slice(2);
const origin = "http://127.0.0.1:" + Number(port);
const password = fs.readFileSync(0,"utf8").trim();
const report = {video, errors:[], failures:[]};
const savePath = "/api/roi/save";

async function exercise(browser) {
    const context = await browser.newContext({viewport:{width:1366,height:768}});
    const p = await context.newPage();
    p.setDefaultTimeout(12000);
    p.on("pageerror", e => report.errors.push(e.message));
    let accept = false, prompts = 0, posts = 0;
    p.on("dialog", async d => {
        if (d.type() === "confirm") prompts++;
        if (accept || d.type() === "alert") await d.accept();
        else await d.dismiss();
    });
    p.on("request", r => { if (r.url().endsWith(savePath)) posts++; });
    await context.route("**/*",r => new URL(r.request().url()).origin === origin ? r.continue() : r.abort());
    const canvas = p.locator("#roiCanvas");
    const action = fn => p.locator('button[onclick="' + fn + '()"]');
    const card = name => p.locator('.roi-video-card[data-video="' + name + '"]');
    const state = () => p.evaluate(() => ({active:activePolygon, done:completedPolygons}));
    const config = async () => (await p.request.get(origin+"/api/roi/config?video="+encodeURIComponent(video))).json();
    const check = (ok, name) => {
        if (!ok) {
            console.error(name);
            report.failures.push(name);
        }
    };
    async function point(x,y,button="left",expectCanvas=true) {
        await canvas.scrollIntoViewIfNeeded();
        const box = await canvas.boundingBox();
        const pos = [box.x+box.width*x/1280,box.y+box.height*y/720];
        if (expectCanvas) {
            const hit = await p.evaluate(([x,y]) => document.elementFromPoint(x,y)?.id, pos);
            if (hit !== "roiCanvas") {
                console.log("Covered",x,y,hit);
                await p.screenshot({path:path.join(out,"covered.jpg")});
                check(false,"canvas covered by " + hit);
                await p.locator("#roi-toast").waitFor({state:"hidden"});
            }
        }
        await p.mouse.click(...pos,{button});
    }
    async function draw(points) {
        for (const [x,y] of points) await point(x,y);
    }
    async function ready() {
        await canvas.waitFor();
        await p.waitForFunction(name => document.querySelector("#roi-current-video-title").textContent === name,video);
    }
    await p.goto(origin+"/?tab=roi");
    await p.fill("#login-username","thu_roi");
    await p.fill("#login-password",password);
    await p.click("#loginOverlay [type=submit]");
    await p.locator(".role-admin").waitFor();
    await ready();
    const before = await config();
    const other = await p.context().newPage();
    other.on("pageerror", e => report.errors.push(e.message));
    other.setDefaultTimeout(12000);
    await other.goto(origin+"/?tab=roi",{waitUntil:"domcontentloaded"});
    await other.locator("#roiCanvas").waitFor();
    await other.click("#btn-tab-eval");
    await other.click("#mode-btn-raw");
    await other.click("#btn-tab-roi");
    console.log("Hai tab đã mở cùng nguồn.");
    assert.deepEqual((await state()).done,before.polygons);
    await action("clearAllPolygons").click();
    assert.deepEqual((await state()).done,before.polygons);
    await p.locator(".region-delete-btn").first().click();
    assert.equal((await state()).done.length,0);
    await draw([[200,200],[300,320]]);
    await p.keyboard.press("n");
    await p.click("#save-roi");
    assert.equal(posts,0);
    assert.equal((await state()).active.length,2);
    await point(300,320,"right");
    assert.equal((await state()).active.length,1);
    await p.keyboard.press("Control+z");
    assert.equal((await state()).active.length,0);
    await point(240,310);
    await p.keyboard.press("Control+c");
    check((await state()).active.length === 1,"Ctrl+C cleared the draft");
    await action("clearCurrentPolygon").click();
    assert.equal((await state()).active.length,0);

    const crossing = [[250,100],[540,400],[250,400],[540,100]];
    await draw(crossing);
    const draft = await state();
    const invalid = p.waitForResponse(r => r.url().endsWith(savePath));
    await p.click("#save-roi");
    report.crossing_http = (await invalid).status();
    assert.equal(report.crossing_http,400);
    await p.waitForFunction(() => !document.querySelector("#save-roi").disabled);
    check(JSON.stringify(await state()) === JSON.stringify(draft),"invalid draft changed on failed save");
    assert.equal((await config()).revision,before.revision);
    console.log("Đã kiểm tra vùng tự cắt.");
    accept = true;
    await action("clearAllPolygons").click();
    accept = false;

    const first = [[620,100],[735,112],[770,302],[640,284]];
    const second = [[860,315],[1080,334],[1120,634],[870,590]];
    await draw(first);
    await p.keyboard.press("n");
    await action("undoVertex").click();
    assert.equal((await state()).active.length,4);
    await p.keyboard.press("Backspace");
    assert.equal((await state()).active.length,3);
    await point(...first[3]);
    await action("finishCurrentPolygon").click();
    const previous = await state();
    await p.click("#btn-tab-eval");
    await p.click("#mode-btn-raw");
    await p.click("#btn-tab-roi");
    await p.locator("#roi-toast").waitFor({state:"hidden"});
    await action("testCurrentVideoFromRoi").click();
    await p.waitForFunction(() => document.querySelector("#tab-view-eval").style.display !== "none" ||
        document.querySelector("#roi-toast").style.display === "flex");
    check(await canvas.isVisible(),"preview opened with unsaved polygons");
    await p.click("#btn-tab-roi");
    const count = prompts;
    await card("video test.mp4").click();
    check(prompts > count && JSON.stringify(await state()) === JSON.stringify(previous),"switch lost draft");
    const refreshed = p.waitForResponse(r => r.url().endsWith("/api/roi/videos"));
    await action("loadRoiVideos").click();
    await refreshed;
    await p.setViewportSize({width:640,height:320});
    await draw(second);
    await p.setViewportSize({width:1366,height:768});
    const initial = await state();
    assert.equal(initial.done.length,1);
    assert.equal(initial.active.length,4);
    const expected = [...initial.done,initial.active];
    report.max_error_px = Math.max(...expected.flat(2).map((v,i) => Math.abs(v-[first,second].flat(2)[i])));
    assert(report.max_error_px <= 3);

    // Giữ yêu cầu lưu để tái hiện lúc ghi chậm.
    let release;
    const gate = new Promise(resolve => { release = resolve; });
    await p.route("**"+savePath,async r => { await gate; await r.continue(); },{times:1});
    const requested = p.waitForRequest(r => r.url().endsWith(savePath));
    const response = p.waitForResponse(r => r.url().endsWith(savePath));
    await p.keyboard.press("s");
    const sent = (await requested).postDataJSON();
    assert.deepEqual(sent.polygons,expected);
    try {
        await point(350,310,"left",false);
        await p.keyboard.press("Backspace");
        await p.keyboard.press("c");
        await p.keyboard.press("s");
        check(JSON.stringify(await state()) === JSON.stringify(initial),"edited during save");
    } finally { release(); }
    const reply = await response;
    report.save_http = reply.status();
    assert.equal(reply.status(),200);
    await p.waitForFunction(() => !document.querySelector("#save-roi").disabled);
    assert.equal(posts,2);
    const saved = await config();
    assert.deepEqual(saved.polygons,expected);
    assert.deepEqual(saved.resolution,{width:1280,height:720});
    assert.notEqual(saved.revision,before.revision);
    report.polygons = saved.polygons;
    report.revision = saved.revision;
    console.log("Đã lưu hai vùng.");
    report.resolution = saved.resolution;
    check((await card(video).innerText()).includes("2 vùng"),"badge stale after rescan");
    const stale = other.waitForResponse(r => r.url().endsWith(savePath));
    other.on("dialog", d => d.accept());
    await other.click("#save-roi");
    report.stale_http = (await stale).status();
    assert.equal(report.stale_http,409);
    console.log("Đã từ chối bản lưu cũ.");
    await other.locator('button[onclick="testCurrentVideoFromRoi()"]').click();
    await other.waitForFunction(() => document.querySelector("#tab-view-eval").style.display !== "none" ||
        document.querySelector("#roi-toast").style.display === "flex");
    check(await other.locator("#roiCanvas").isVisible(),"stale tab started a different ROI");
    await other.close();
    await card("video test.mp4").click();
    await canvas.waitFor();
    await card(video).click();
    await ready();
    assert.deepEqual((await state()).done,expected);
    await p.reload();
    await ready();
    assert.deepEqual((await state()).done,expected);
    assert.equal(await p.locator(".region-badge-pill").count(),2);
    await p.screenshot({path:path.join(out,"reloaded.jpg"),fullPage:true});
    await p.click("#btn-tab-eval");
    await p.click("#mode-btn-raw");
    await p.click("#btn-tab-roi");
    await action("testCurrentVideoFromRoi").click();
    await p.locator("#tab-view-eval").waitFor();
    check(await p.locator("#ai-live-stream-player").isVisible(),"ROI test started raw playback");
    if (report.failures.length) throw new Error(report.failures.join(" | "));
    const info = p.waitForResponse(async r => {
        if (!r.url().includes("/api/stream/telemetry?") || !r.ok()) return false;
        const data = await r.json();
        return data.video === video && data.roi_ready && data.roi_crop_active && data.current_frame > 0;
    },{timeout:60000});
    const telemetry = await (await info).json();
    report.frame = telemetry.current_frame;
    assert.equal(telemetry.save_error_count,0);
    await p.waitForFunction(() => document.querySelector("#ai-live-stream-player").naturalWidth > 0);
    await p.screenshot({path:path.join(out,"ai.jpg"),fullPage:true});
    await action("stopLiveStream").click();
    assert.deepEqual(report.errors,[]);
}

(async () => {
    const browser = await chromium.launch({channel:"msedge",headless:true});
    report.edge = browser.version();
    try { await exercise(browser); }
    finally {
        await browser.close();
        fs.writeFileSync(path.join(out,"browser.json"),JSON.stringify(report,null,2));
    }
})().catch(e => {console.error(e);process.exitCode=1;});
