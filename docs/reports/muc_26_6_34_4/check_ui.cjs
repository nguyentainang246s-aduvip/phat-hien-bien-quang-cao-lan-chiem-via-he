// Optional offline browser check. Use an installed Playwright and Chromium or Edge.
const {chromium}=require('playwright'), assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url'), path=require('node:path');
(async()=>{
 const opts={headless:true};
 if(process.env.EDGE_PATH)opts.executablePath=process.env.EDGE_PATH;
 const browser=await chromium.launch(opts);
 try{
 const page=await browser.newPage({viewport:{width:1350,height:930}});
 const errors=[];
 page.on("pageerror",e=>errors.push(String(e)));
 await page.route(/^https?:/,r=>r.abort());
 await page.goto(pathToFileURL(path.join(__dirname,"index.html")).href);
 if(process.argv[2])await page.screenshot({path:process.argv[2]});
 const count=await page.evaluate(()=>{
 let tests=0;
 for(const h of ["2","8"])for(const v of Object.keys(variants))for(const id of Object.keys(models))for(const obj of ["V2_OBJ_7","02.M","03.1"]){
 $("object").value=obj;
  $("hz").value=h;$("variant").value=v;$("ref").value=id;$("ref").dispatchEvent(new Event("change"));
  for(const [k,n] of [["models",4],["overview",15],["pair",4],["timeline",steps.filter(x=>x[0]===v&&x[1]===id&&x[2]===h&&x[3]===obj).length],["controls",3]]){
   if($(k).querySelectorAll("tbody tr").length!==n)throw Error(k)
  }
  if(/undefined|NaN/.test(document.body.innerText))throw Error('invalid');
  if(!$("title").textContent.includes(variants[v]))throw Error(v);
  tests++;
 }
 return tests;
 });
 assert.equal(count,360);
 for(const width of [390,768,1350]){
  await page.setViewportSize({width,height:900});
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'overflow '+width);
 }
 assert.deepEqual(errors,[]);
 console.log("OK · 360 UI combinations, 390/768/1350 px");
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});