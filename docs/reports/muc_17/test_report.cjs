const {chromium}=require('playwright'), path=require('node:path'), assert=require('node:assert/strict');
const dir=path.resolve(process.argv[2]), {pathToFileURL}=require('node:url');
(async()=>{
 const b=await chromium.launch({channel:'msedge',headless:true,args:['--disable-background-networking']});
 try{
  const p=await b.newPage({viewport:{width:1180,height:1120},deviceScaleFactor:2,offline:true});
  const errors=[];
  p.on('pageerror',e=>errors.push(e.message));
  await p.goto(pathToFileURL(path.join(dir,'report.html')).href);
  assert.equal(await p.locator('button').count(),42);
  assert.equal(await p.locator('#metrics tr').count(),3);
  await p.locator('#story').screenshot({path:path.join(dir,'Doi_chieu_17.png')});
  await p.screenshot({path:path.join(dir,'preview.png'),fullPage:true,scale:'css'});
  const data=require(path.join(dir,'night.json'));
  for(let j=0;j<20;j++){
   await p.locator('#step').fill(String(j));
   const rows=await p.locator('#points tr').evaluateAll(a=>a.map(r=>[...r.cells].map(c=>c.textContent)));
   for(const [i,key] of ['before','time_only','recovery'].entries()){
    const pt=data[key].points[j];
    assert.equal(rows[i][3],pt.observed.toFixed(1).replace('.',',')+' s');
    assert.equal(rows[i][4],pt.coast?'Hộp tạm':pt.state==='CONFIRMED'?'Xác nhận thật':'Nghi vấn');
   }
  }
  await p.locator('button[data-j="8"]').last().click();
  assert.equal(await p.locator('#step').inputValue(),'8');
  assert.equal(await p.locator('#points tr').last().locator('td').nth(1).textContent(),'960 px');
  await p.setViewportSize({width:390,height:850});
  assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  assert.deepEqual(errors,[]);
  console.log('Edge '+b.version()+' offline, 60 states + durations checked, 42 timeline buttons, 390px mobile, 0 JS errors.');
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
