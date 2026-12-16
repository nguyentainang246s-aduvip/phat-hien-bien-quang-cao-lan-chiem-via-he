// Xuất hình dùng khi bảo vệ và kiểm tra trang ngoại tuyến trên Edge.
const assert = require("node:assert/strict"), fs = require("node:fs"), path = require("node:path");
const {pathToFileURL} = require("node:url"), {chromium} = require("playwright");
const dir = path.resolve(process.argv[2]), base = path.resolve(process.argv[3]);
const read = f => fs.readFileSync(f,"utf8").trim().split(/\r?\n/).slice(1).map(x=>x.split(","));
const data = [base+"/skip2",base+"/skip11",dir+"/skip11"].map(p=>read(p+"/samples.csv"));
const fmt = (x,n=2)=>Number(x).toFixed(n).replace(".",",");
(async()=>{
 const browser=await chromium.launch({channel:"msedge",headless:true,args:["--disable-background-networking"]});
 try{
  const p=await browser.newPage({viewport:{width:1240,height:960},deviceScaleFactor:2,offline:true});
  const errors=[];
  p.on("pageerror",e=>errors.push(e.message));
  p.setDefaultTimeout(7000);
  await p.goto(pathToFileURL(path.join(dir,"report.html")).href);
  await p.waitForSelector('body[data-ready="ok"]');
  assert.equal(await p.locator(".strip i").count(),180);
  assert.equal(await p.locator("#byClip tr").count(),8);
  assert.equal(await p.locator("#cards article").count(),3);
  for(let i=0;i<60;i++){
    await p.locator("#cycle").fill(String(i+1));
    const actual=await p.locator("#sample tr").evaluateAll(rows=>rows.map(tr=>[...tr.cells].map(cell=>cell.innerText)));
    for(let j=0;j<3;j++){
      const r=data[j][i];
      assert.deepEqual(actual[j].slice(1),[fmt(r[5]),fmt(r[11],1)+"%",fmt(r[12],1),r[30]+" / "+r[6],r[20]]);
    }
  }
  for(const [group,n] of Object.entries({all:29,inside:16,outside:7,review:5,moving:1,small:3})){
    await p.selectOption("#filter",group);
    for(const metric of ["live","first_s","drops","confirmed"]){
      await p.selectOption("#metric",metric);
      assert.equal(await p.locator("#bySign tr").count(),n);
    }
  }
  await p.locator("#poster").screenshot({path:path.join(dir,"So_sanh_16.png")});
  await p.screenshot({path:path.join(dir,"preview.png"),scale:"css",fullPage:true});
  await p.setViewportSize({width:390,height:850});
  assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  assert.deepEqual(errors,[]);
  console.log("Edge "+browser.version()+": 180 CSV rows matched, 6 groups x 4 metrics, 7 clips, 390 px mobile, offline, 0 JS errors.");
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
