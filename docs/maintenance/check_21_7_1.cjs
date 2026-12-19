// Kiểm tra các điều khiển bị đẩy ra ngoài màn hình và thanh cuộn ngang toàn trang.
const { chromium } = require("playwright");
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const password = fs.readFileSync(0, "utf8").trim();
const origin = "http://127.0.0.1:" + Number(process.argv[2]);
const out = process.argv[3];
const sizes = [[1366,768], [1025,768], [1024,768], [768,1024], [390,844], [360,800], [320,640], [640,320]];
const results = [], errors = [];

async function check(page, screen) {
    for (const [width, height] of sizes) {
        await page.setViewportSize({width, height});
        await page.evaluate(async () => {
            window.scrollTo(0, 0);
            await document.fonts.ready;
            await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
        });
        const geometry = await page.evaluate((screen) => {
            const root = document.documentElement;
            const outside = [];
            for (const el of document.querySelectorAll("button,select,input,textarea")) {
                const rect = el.getBoundingClientRect();
                if (!rect.width || el.closest(".data-table") || el.closest("dialog:not([open])")) continue;
                if (rect.left < -1 || rect.right > root.clientWidth + 1) {
                    outside.push(el.id || el.className || el.innerText.slice(0,24));
                }
            }
            const issues = [], metrics = {};
            if (screen === "eval") {
                const titles = [...document.querySelectorAll(".pvc-title")];
                metrics.titles = titles.length;
                metrics.clipped = titles.filter(el => el.scrollWidth > el.clientWidth + 1 ||
                    el.scrollHeight > el.clientHeight + 1).length;
                if (metrics.clipped) issues.push("clipped titles: " + metrics.clipped);
                // Hai tệp có thể chỉ khác nhau ở mã cuối. Đo cả mã và đuôi tệp.
                metrics.splitIds = titles.filter(el => {
                    const id = el.textContent.match(/_([a-f0-9]{8}\.mp4)$/i)?.[1];
                    if (!id) return false;
                    const range = document.createRange();
                    const text = el.lastChild;
                    range.setStart(text, text.length - id.length);
                    range.setEnd(text, text.length);
                    return range.getClientRects().length > 1;
                }).length;
                if (metrics.splitIds) issues.push("split ids: " + metrics.splitIds);
            }
            if (screen === "roi") {
                const box = document.querySelector("#roiCanvas").getBoundingClientRect();
                const holder = document.querySelector("#roi-canvas-container").getBoundingClientRect();
                metrics.canvasHeight = Math.round(box.height);
                metrics.holderHeight = Math.round(holder.height);
                if (box.height < 1 || holder.height > 2 * box.height) issues.push("canvas " +
                    Math.round(box.height) + "/" + Math.round(holder.height));
            }
            if (screen === "decision") {
                const dialog = document.querySelector("#reviewDialog");
                if (dialog.scrollWidth > dialog.clientWidth + 1) issues.push("dialog scrolls horizontally");
            }
            return {overflow:root.scrollWidth - root.clientWidth, outside:[...new Set(outside)], issues, metrics};
        }, screen);
        results.push({screen, width, height, ...geometry});
        if (width === 1366 || width === 390 || width === 640 || geometry.overflow || geometry.outside.length) {
            await page.screenshot({path:path.join(out,screen+"-"+width+".jpg"), quality:85,
                                   fullPage:!["login","decision","compare"].includes(screen), animations:"disabled"});
        }
    }
    await page.setViewportSize({width:1366,height:768});
}

async function login(browser, role) {
    const page = await browser.newPage({viewport:{width:1366,height:768}});
    page.setDefaultTimeout(12000);
    page.on("pageerror", e => errors.push(e.message));
    await page.route("**/*", r => new URL(r.request().url()).origin === origin ? r.continue() : r.abort());
    await page.goto(origin);
    await page.locator("#loginOverlay").waitFor();
    if (role === "admin") await check(page, "login");
    await page.fill("#login-username","demo_" + role);
    await page.fill("#login-password",password);
    await page.click("#loginOverlay [type=submit]");
    await page.locator(".role-" + role).waitFor();
    await page.locator(".violation-card").first().waitFor();
    return page;
}

(async () => {
    const browser = await chromium.launch({channel:"msedge", headless:true});
    try {
        const admin = await login(browser, "admin");
        await check(admin, "cases");
        for (const [tab, ready] of [["roi",".roi-video-card"],["eval",".player-video-card"],["audit","#users-tbody tr"]]) {
            await admin.click("#btn-tab-" + tab);
            await admin.locator(ready).first().waitFor();
            if (tab === "roi") await admin.locator("#roiCanvas").waitFor();
            if (tab === "eval") await admin.waitForFunction(() =>
                [...document.querySelectorAll(".pvc-thumb-img")].every(img => img.naturalWidth > 0));
            await check(admin,tab);
        }
        await admin.close();
        const officer = await login(browser,"officer");
        await check(officer, "officer");
        await officer.locator("[data-action=compare]").first().click();
        await officer.locator("#compareModalBox").waitFor();
        await check(officer,"compare");
        await officer.keyboard.press("Escape");
        await officer.locator("[data-action=dismissed]").first().click();
        await officer.locator("#reviewDialog").waitFor();
        await check(officer,"decision");
        fs.writeFileSync(path.join(out,"layout.json"),JSON.stringify({edge:browser.version(),results,errors}, null, 2));
        const failed = results.filter(row => row.overflow || row.outside.length || row.issues.length);
        console.log(results.length,"layouts,",failed.length,"failed", JSON.stringify(failed));
        assert.deepEqual(errors,[]);
        assert.equal(failed.length,0);
    } finally {
        await browser.close();
    }
})().catch(err => { console.error(err); process.exitCode = 1; });
