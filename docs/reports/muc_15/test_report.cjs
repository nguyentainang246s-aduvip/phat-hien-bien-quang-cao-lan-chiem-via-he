// Chạy bằng Node và Playwright trên Edge. Xuất riêng biểu đồ để dùng khi bảo vệ.
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path");
const {pathToFileURL}=require("node:url"),{chromium}=require("playwright");
const dir=path.resolve(process.argv[2]);
(async()=>{
 const browser=await chromium.launch({channel:"msedge",headless:true,args:["--disable-background-networking"]});
 try{
  const p=await browser.newPage({viewport:{width:1300,height:1100},deviceScaleFactor:2,offline:true});
  const errors=[];
  p.on("pageerror",e=>errors.push(e.message));
  p.setDefaultTimeout(7000);
  await p.goto(pathToFileURL(path.join(dir,"Thu_ben_15.html")).href);
  await p.waitForSelector('body[data-ready="ok"]');
  assert.equal(await p.locator('#plot polyline').count(),6);
  assert.equal(await p.locator('#compare polyline').count(),2);
  assert.equal(await p.locator('#compare polyline').first().evaluate(el=>el.points.numberOfItems),1200);
  assert.equal(await p.locator('#targets tr').count(),8);
  assert.equal(await p.locator('#mem tr').count(),2);
  const refs=[2,11].map(skip=>fs.readFileSync(path.join(dir,'skip'+skip,'samples.csv'),'utf8').trim().split(/\r?\n/).slice(1).map(l=>l.split(',')));
  const fmt=(n,places=2)=>Number(n).toFixed(places).replace('.',',');
  for(let i=0;i<60;i++){
   await p.locator('#index').fill(String(i+1));
   const actual=await p.locator('#values tr').evaluateAll(rows=>rows.map(tr=>[...tr.cells].map(cell=>cell.innerText)));
   for(let m=0;m<2;m++){
    const r=refs[m][i];
    assert.deepEqual(actual[m].slice(1),[fmt(r[5]),fmt(r[11],1)+'%',fmt(r[12]),fmt(r[13]),fmt(r[8]),r[20],fmt(r[3],1)+' s']);
   }
  }
  for(const [id,j] of [['slow',5],['ram',12]]){
   const data=refs.flat().map(r=>+r[j]);
   const expected=data.indexOf((j===5?Math.min:Math.max)(...data))%60+1;
   await p.click('#'+id);
   assert.equal(await p.locator('#index').inputValue(),String(expected));
  }
  await p.locator('#plot').click({position:{x:480,y:88}});
  assert.equal(await p.locator('#cursor circle').count(),6);
  await p.click('#slow');
  await p.addStyleTag({content:'#cursor{visibility:hidden}'});
  await p.locator('#poster').screenshot({path:path.join(dir,'Bieu_do_15.png')});
  await p.locator('#why').screenshot({path:path.join(dir,'Bien_do_01_7.png')});
  await p.screenshot({path:path.join(dir,'preview.png'),fullPage:true,scale:'css'});
  await p.setViewportSize({width:390,height:840});
  assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  await p.screenshot({path:path.join(dir,'mobile.png'),fullPage:true,scale:'css'});
  assert.deepEqual(errors,[]);
  console.log('Edge '+browser.version()+': 120 rows matched CSV, 6 lines, 8 sign rows, extrema and scrubber OK, desktop + mobile 390px, 0 JS errors.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
