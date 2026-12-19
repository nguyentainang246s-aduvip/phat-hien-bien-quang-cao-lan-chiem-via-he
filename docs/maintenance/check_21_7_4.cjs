// Mỗi trang dùng một ngữ cảnh Edge riêng. Chỉ gọi máy chủ thử trên loopback.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const [port, out, video] = process.argv.slice(2);
const origin = "http://127.0.0.1:" + Number(port);
const password = fs.readFileSync(0,"utf8").trim();
const report = {errors:[], roles:{}, sessions:{}};
const shot = (p, name) => p.screenshot({path:path.join(out,name+".jpg"),quality:86,fullPage:true});
const ready = p => p.locator('#violations-grid[aria-busy=false]').waitFor();
const card = (p,id) => p.locator('article[data-id="'+id+'"]');
const request = async (p,url,data) => (data ? await p.request.post(origin+"/api/"+url,{data})
    : await p.request.get(origin+"/api/"+url)).status();

async function click(p,locator,url) {
    const response = p.waitForResponse(r => r.url()===origin+"/api/"+url && r.request().method()==="POST");
    await locator.click();
    return (await response).status();
}

async function login(browser,role) {
    const p = await browser.newPage({viewport:{width:1440,height:960}});
    p.setDefaultTimeout(8000);
    p.on("pageerror",e => report.errors.push(e.message));
    p.on("dialog",d => d.accept());
    await p.route("**/*",r => new URL(r.request().url()).origin===origin ? r.continue() : r.abort());
    await p.goto(origin);
    await p.fill("#login-username","demo_"+role);
    await p.fill("#login-password",password);
    assert.equal(await click(p,p.locator("#loginOverlay [type=submit]"),"auth/login"),200);
    await p.locator("#header-user-box .role-"+role).waitFor();
    await ready(p);
    assert.equal(await p.locator(".violation-card").count(),4);
    return p;
}

async function permissions(p,role) {
    const admin = role==="admin", audit = role!=="officer";
    const controls = card(p,1).locator(".case-actions button");
    assert.equal(await controls.count(),admin ? 0 : 2);
    assert.equal(await p.isVisible("#btn-tab-audit"),audit);
    const results = report.roles[role] = {
        cases:await request(p,"violations"), users:await request(p,"users"), audit:await request(p,"audit-logs")
    };
    assert.deepEqual(results,{cases:200,users:admin ? 200 : 403,audit:audit ? 200 : 403});
    if (audit) {
        await p.click("#btn-tab-audit");
        assert.equal(await p.isVisible("#admin-users-panel"),admin);
    }
    await p.click("#btn-tab-roi");
    await p.locator('.roi-video-card[data-video="'+video+'"]').click();
    await p.waitForFunction(v => document.querySelector("#roi-current-video-title").textContent===v,video);
    await p.locator("#roiCanvas").waitFor();
    assert.equal(await p.isVisible("#save-roi"),admin);
    if (admin) {
        results.roi = await click(p,p.locator("#save-roi"),"roi/save");
        assert.equal(results.roi,200);
        results.review = await request(p,"violations/1/status",{status:"confirmed",expected_status:"pending"});
        assert.equal(results.review,403);
    } else {
        results.roi = await request(p,"roi/save",{video});
        results.toggle = await request(p,"users",{action:"toggle_active",username:"demo_officer",is_active:false});
        assert.equal(results.roi,403);
        assert.equal(results.toggle,403);
    }
    await p.click("#btn-tab-violations");
    await ready(p);
}

async function prepare(p,id,target) {
    await p.click("#refresh-cases");
    await ready(p);
    await card(p,id).locator("[data-action="+target+"]").click();
    await p.locator("#reviewDialog[open]").waitFor();
    if (target==="dismissed") {
        await p.selectOption("#dismiss-reason-select","other");
        await p.fill("#dismiss-reason-custom","Kiểm thử phân quyền");
    }
}
async function submit(p,id) {
    const status = await click(p,p.locator("#decision-submit"),"violations/"+id+"/status");
    if (status===200) {
        await p.locator("#reviewDialog").waitFor({state:"hidden"});
        await ready(p);
    } else await p.locator("#decision-error:not(:empty)").waitFor();
    return status;
}
async function decide(p,id,target) {
    await prepare(p,id,target);
    assert.equal(await submit(p,id),200);
}
async function toggle(admin,label) {
    const row = admin.locator("#users-tbody tr").filter({hasText:"@demo_officer"});
    assert.equal(await click(admin,row.getByRole("button",{name:label,exact:true}),"users"),200);
    await row.getByRole("button",{name:label==="Khóa"?"Mở khóa":"Khóa",exact:true}).waitFor();
}
async function logout(p) {
    assert.equal(await click(p,p.locator("#header-user-box button"),"auth/logout"),200);
    await p.locator("#loginOverlay[open]").waitFor();
    assert.equal(await request(p,"violations/4/status",{status:"confirmed"}),401);
}

async function exercise(browser) {
    const admin = await login(browser,"admin");
    await admin.click("#btn-tab-audit");
    await admin.fill("#new-user-username","demo_officer");
    await admin.fill("#new-user-fullname","Cán bộ thử");
    await admin.fill("#new-user-password",password);
    assert.equal(await click(admin,admin.locator('button[onclick="createUserAccount()"]'),"users"),200);
    await admin.locator("#users-tbody tr").filter({hasText:"@demo_officer"}).waitFor();
    const officer = await login(browser,"officer");
    const second = await login(browser,"officer");
    const lead = await login(browser,"supervisor");
    for (const [p,role] of [[admin,"admin"],[officer,"officer"],[lead,"supervisor"]])
        await permissions(p,role);

    await Promise.all([prepare(officer,1,"confirmed"),prepare(lead,1,"dismissed")]);
    report.race = await Promise.all([submit(officer,1),submit(lead,1)]);
    assert.deepEqual([...report.race].sort(),[200,409]);
    const stale = [officer,lead][report.race.indexOf(409)];
    await shot(stale,"conflict");
    await stale.click("#decision-cancel");
    await decide(officer,2,"dismissed");
    assert.equal(await card(officer,2).locator(".case-actions button").count(),0);
    report.roles.officer.reopen = await request(officer,"violations/2/status",{status:"pending",expected_status:"dismissed"});
    assert.equal(report.roles.officer.reopen,403);
    await decide(lead,2,"pending");
    await decide(lead,3,"confirmed");
    await decide(officer,3,"resolved");
    await decide(lead,3,"confirmed");
    await shot(lead,"supervisor");

    await prepare(officer,4,"confirmed");
    await admin.click("#btn-tab-audit");
    await toggle(admin,"Khóa");
    await shot(admin,"locked");
    const s = report.sessions;
    s.open_dialog = await submit(officer,4);
    assert.equal(s.open_dialog,401);
    await shot(officer,"revoked");
    s.second_session = await request(second,"violations/4/status",{status:"confirmed"});
    assert.equal(s.second_session,401);
    s.locked_login = await request(second,"auth/login",{username:"demo_officer",password});
    assert.equal(s.locked_login,401);
    await toggle(admin,"Mở khóa");
    s.after_unlock = await request(second,"violations/4/status",{status:"confirmed"});
    assert.equal(s.after_unlock,401);
    await logout(await login(browser,"officer"));
    await logout(lead);
    s.logged_out = await request(lead,"audit-logs");
    assert.equal(s.logged_out,401);

    // Báo cho Python điều chỉnh hạn phiên trong bộ nhớ của riêng bản sao thử.
    fs.writeFileSync("expire","");
    for (let i=0;i<100 && !fs.existsSync("expired");i++) await admin.waitForTimeout(50);
    assert(fs.existsSync("expired"));
    const response = admin.waitForResponse(r => r.url().endsWith("/api/audit-logs"));
    await admin.click('button[onclick="loadAuditLogs()"]');
    s.expired = (await response).status();
    assert.equal(s.expired,401);
    await admin.locator("#header-user-box .btn-auth-login").waitFor();
    assert(!await admin.isVisible("#admin-users-panel"));
    assert(!await admin.isVisible("#btn-tab-audit"));
    assert.equal(await admin.locator("#users-tbody tr").count(),0);
    assert.equal(await admin.locator("#audit-logs-tbody tr").count(),0);
    await shot(admin,"expired");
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
