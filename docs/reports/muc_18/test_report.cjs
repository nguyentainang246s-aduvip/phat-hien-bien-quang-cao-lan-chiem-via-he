// Thử trang tĩnh từ đĩa, chặn toàn bộ tài nguyên mạng.
const { chromium }=require("playwright");
const { pathToFileURL }=require("node:url");
const path=require("node:path"), fs=require("node:fs"), assert=require("node:assert/strict");
const root=path.resolve(process.argv[2] || __dirname), out=path.resolve(process.argv[3] || root);
(async()=>{
 const browser=await chromium.launch({channel:"msedge", headless:true, args:["--disable-background-networking"]});
 try {
  for(const width of [1366,375]){
   const p=await browser.newPage({viewport:{width,height:900}});
   const errors=[];
   p.on("pageerror",e=>errors.push(e.message));
   await p.route("**/*", r=>r.request().url().startsWith("file:")?r.continue():r.abort());
   await p.goto(pathToFileURL(path.join(root,"report.html")).href);
   assert.equal(await p.locator("details").count(),7);
   assert.equal(await p.locator("circle").count(),10);
   assert.equal(await p.locator("tbody tr").count(),29);
   assert.ok(await p.locator(".numbers").innerText().then(text=>text.includes("89,66%")&&text.includes("16/16")&&text.includes("23,10")));
   for (const file of await p.locator("a").evaluateAll(nodes=>nodes.map(n=>n.getAttribute("href")))){
    assert.ok(fs.existsSync(path.join(root,file)),file);
   }
   assert.ok(await p.locator(".photos img").evaluateAll(nodes=>nodes.length===2&&nodes.every(i=>i.naturalWidth>0)));
   await p.screenshot({path:path.join(out,"Report_"+width+".png")});
   for(const s of await p.locator("summary").all()){
    await s.click();
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),"tràn chiều rộng "+width);
   }
   assert.equal(await p.locator("details[open]").count(),7);
   assert.deepEqual(errors,[]);
   console.log("OK",width,"7 scenes · 29 signs · 10 minutes · 2 images");
   await p.close();
  }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
