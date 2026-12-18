// Chạy bằng Playwright trên Edge với tài khoản và dữ liệu thử trong thư mục tạm.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const {createHash} = require("node:crypto");
const path = require("node:path");
const {users, name, hashes} = JSON.parse(require("node:fs").readFileSync(0,"utf8"));
const [mode, port, folder] = process.argv.slice(2);
const origin = "http://127.0.0.1:" + Number(port);
const errors = [];
const report = {logins:[], checks:{}};

async function request(page, url, body, expected=200) {
    const reply = await page.request.fetch(origin + url, {
        method: body ? "POST" : "GET", data:body, headers:{Origin:origin}, maxRedirects:0
    });
    assert.equal(reply.status(),expected,url);
    return reply;
}

async function openPage(browser, role) {
    const p = await browser.newPage({viewport:{width:1440,height:1000}});
    p.setDefaultTimeout(15000);
    p.on("pageerror", e => errors.push(e.message));
    await p.route("**/*",r=>new URL(r.request().url()).origin===origin ? r.continue():r.abort());
    await p.goto(origin + (mode==="roi" ? "/?tab=roi" : "/"));
    await p.locator("#loginOverlay").waitFor();
    if (!role) {
        await p.getByText("Chỉ xem",{exact:true}).click();
    } else {
        await p.fill("#login-username",users[role].username);
        await p.fill("#login-password",users[role].password);
        await p.click("#loginOverlay [type=submit]");
        await p.waitForSelector(".role-"+role);
        assert.equal((await (await request(p,"/api/auth/me")).json()).user.role, role);
        report.logins.push(role);
    }
    return p;
}

async function stream(guest) {
    await guest.click("#btn-tab-eval");
    await guest.selectOption("#player-skip-select","11");
    assert(await guest.isChecked("#player-roi-crop"));
    await guest.locator('.player-video-card[data-video="'+name+'"]').click();
    const response = await guest.waitForResponse(async r=>{
        if (!r.url().includes("/api/stream/telemetry?")) return false;
        const d=await r.json();
        return d.status==="streaming" && d.frames_processed>=210;
    }, {timeout:45000});
    const info=await response.json();
    await guest.waitForFunction(()=>document.querySelector("#ai-live-stream-player").naturalWidth>0);
    assert.equal(await guest.innerText("#player-status-text"),"Đang phát");
    const hud = await guest.innerText("#player-stat-fps");
    assert.match(hud,/Nguồn .* FPS · Xử lý .* FPS · AI .* Hz/);
    assert(info.roi_crop_active && !info.save_error_count && !info.saved_new_count);
    assert(info.violations_count>0 && info.inference_count>0 && info.processing_fps>0);
    await guest.screenshot({path:path.join(folder,"video_ai.png")});
    await guest.click('button[title="Dừng phát"]');
    assert.equal(await guest.innerText("#player-status-text"),"Đã Dừng");
    const url = new URL(response.url());
    let final;
    for (let n=0;n<80;n++) {
        final = await (await request(guest,url.pathname+url.search)).json();
        if (final.status==="stopped") break;
        await guest.waitForTimeout(100);
    }
    assert.equal(final.status,"stopped");
    assert(!final.video_error && final.saved_new_count===0);
    report.guest_preview = {hud, status:final.status, frames:final.frames_processed,
        ai_calls:final.inference_count, alerts:final.violations_count, saved:final.saved_new_count,
        crop:info.roi_crop_active, source_fps:info.source_fps};
    await guest.click("#mode-btn-raw");
    await guest.locator('.player-video-card[data-video="'+name+'"]').click();
    const raw = guest.locator("#raw-video-player");
    await guest.waitForFunction(()=>{
        const v = document.querySelector("#raw-video-player");
        return v.error || (v.videoWidth>0 && v.currentTime>0.4);
    });
    report.mp4 = await raw.evaluate(v=>({width:v.videoWidth,height:v.videoHeight,
        error:v.error?.code || null,seconds:v.currentTime}));
    if (!report.mp4.error) {
        await guest.click("#btn-player-pause");
        await guest.waitForFunction(()=>document.querySelector("#raw-video-player").paused);
        const paused = await raw.evaluate(v=>v.currentTime);
        await guest.click('button[onclick="resumeLiveStream()"]');
        await guest.waitForFunction(t=>document.querySelector("#raw-video-player").currentTime>t+0.25, paused);
        report.mp4.pause_resume = true;
    }
    await guest.click('button[title="Dừng phát"]');
}

async function dashboard(browser) {
    const guest = await openPage(browser);
    const endpoint = id=>"/api/violations/"+id+"/status";
    const decide = (from,to)=>({expected_status:from,status:to});
    await request(guest,endpoint(1),decide("pending","confirmed"),401);
    report.checks.guest_decide=401;
    await stream(guest);
    await guest.close();
    const admin=await openPage(browser,"admin");
    await request(admin,endpoint(1),decide("pending","confirmed"),403);
    report.checks.admin_decide=403;
    await request(admin,"/api/users");
    await admin.click("#btn-tab-roi");
    await admin.locator('.roi-video-card[data-video="'+name+'"]').click();
    await admin.locator("#roiCanvas").waitFor();
    await admin.locator("#roi-regions-summary").getByText(/4 đỉnh/).waitFor();
    report.roi_via_dashboard = await admin.locator("#save-roi").isVisible();
    assert(report.roi_via_dashboard);
    await admin.close();
    const p=await openPage(browser,"officer");
    await request(p,"/api/audit-logs",null,403);
    report.checks.officer_audit=403;
    const pending=await (await request(p,"/api/violations?status=pending")).json();
    assert.equal(pending.length,4);
    let verified=0;
    for(const row of pending) {
        const proof=await (await request(p,"/api/violations/"+row.id+"/verify")).json();
        assert(proof.valid);
        for(const key of ["raw","crop","full"]) {
            const jpg = await (await request(p,row[key+"_image_path"])).body();
            assert(proof.layers[key].valid);
            assert.equal(createHash("sha256").update(jpg).digest("hex"),hashes[row.id][key]);
            verified++;
        }
    }
    report.verified_images=verified;
    const card=id=>p.locator('article.violation-card[data-id="'+id+'"]');
    const count=n=>p.waitForFunction(k=>document.querySelector("#case-count").textContent.includes(k+"/"+k),n);
    await p.click("[data-status=pending]");
    await count(4);
    await card(1).locator("[data-action=verify]").click();
    await p.locator("#integrity-badge-1.ok").waitFor();
    await p.waitForFunction(()=>[...document.querySelectorAll(".violation-card img")].every(i=>i.naturalWidth>0));
    await p.screenshot({path:path.join(folder,"dashboard.png"),fullPage:true});
    await card(1).locator("[data-action=compare]").click();
    await p.waitForFunction(()=>[...document.querySelectorAll("#compareModalBox img")].filter(i=>i.naturalWidth===1280&&i.naturalHeight===720).length===2);
    await p.click("#compareModalBox button");
    report.compare=true;
    async function submit(id,action) {
        await card(id).locator("[data-action="+action+"]").click();
        await p.waitForSelector("#reviewDialog[open]");
        if(action==="dismissed") await p.selectOption("#dismiss-reason-select",{index:2});
        await p.click("#decision-submit");
        await p.waitForSelector("#reviewDialog[open]",{state:"hidden"});
    }
    await submit(1,"confirmed"); await count(3);
    await submit(2,"dismissed"); await count(2);
    await p.click("[data-status=confirmed]"); await count(1);
    await submit(1,"resolved");
    await p.click("[data-status=resolved]"); await card(1).waitFor();
    await request(p,endpoint(2),decide("dismissed","pending"),403);
    report.checks.officer_reopen=403;
    const lead=await openPage(browser,"supervisor");
    await request(lead,endpoint(1),decide("pending","confirmed"),409);
    report.checks.stale_status=409;
    await request(lead,endpoint(2),decide("dismissed","pending"));
    report.checks.supervisor_reopen=200;
    const logs=await (await request(lead,"/api/audit-logs")).json();
    assert.equal(logs.filter(row=>row.action==="STATUS_UPDATE").length,4);
}

async function roi(browser) {
    const admin=await openPage(browser,"admin");
    const url="/api/roi/config?video="+encodeURIComponent(name);
    const before=await (await request(admin,url)).json();
    const card=admin.locator('.roi-video-card[data-video="'+name+'"]');
    await card.click();
    const canvas=admin.locator("#roiCanvas");
    await canvas.waitFor();
    await admin.locator("#roi-regions-summary .region-delete-btn").first().click();
    await admin.getByText("Chưa chốt vùng nào",{exact:true}).waitFor();
    await canvas.scrollIntoViewIfNeeded();
    const box=await canvas.boundingBox();
    const points=[[665,66],[801,712],[1030,705],[1255,710],[719,61]];
    for(const [x,y] of points)
        await admin.mouse.click(box.x+box.width*x/1280,box.y+box.height*y/720);
    await admin.click('button[onclick="finishCurrentPolygon()"]');
    await admin.locator("#roi-regions-summary").getByText(/5 đỉnh/).waitFor();
    const response=admin.waitForResponse(r=>r.url().endsWith("/api/roi/save"));
    await admin.click("#save-roi");
    const saved=await response;
    assert.equal(saved.status(),200);
    const payload=saved.request().postDataJSON();
    assert.equal(payload.revision,before.revision);
    assert.equal(payload.polygons.length,1);
    for(const [i,pt] of payload.polygons[0].entries())
        assert(pt.every((v,j)=>Math.abs(v-points[i][j])<=3));
    const after=await (await request(admin,url)).json();
    assert.deepEqual(after.polygons,payload.polygons);
    assert.notEqual(after.revision,before.revision);
    const officer=await openPage(browser,"officer");
    await request(officer,"/api/roi/save",payload,403);
    report.checks.officer_save_roi=403;
    await request(admin,"/api/roi/save",payload,409);
    report.checks.stale_save=409;
    await request(admin,"/api/roi/save",{...payload,revision:after.revision,
        polygons:[[[10,10],[100,100],[10,100],[100,10]]]},400);
    report.checks.self_crossing=400;
    await admin.reload();
    await card.click();
    await canvas.waitFor();
    await admin.locator("#roi-regions-summary").getByText(/5 đỉnh/).waitFor();
    const reloaded=await (await request(admin,url)).json();
    assert.deepEqual(reloaded,after);
    await admin.screenshot({path:path.join(folder,"roi.png")});
    Object.assign(report,{polygons:after.polygons,revision:after.revision,resolution:after.resolution,
                          original_points:before.total_points,save_http:200,reloaded:true});
}

(async()=>{
    const browser=await chromium.launch({channel:"msedge",headless:true,args:["--disable-background-networking"]});
    try {
        report.edge=browser.version();
        if(mode==="dashboard") await dashboard(browser);
        else await roi(browser);
        assert.deepEqual(errors,[]);
        report.javascript_errors=errors.length;
        console.log(JSON.stringify(report));
    } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
