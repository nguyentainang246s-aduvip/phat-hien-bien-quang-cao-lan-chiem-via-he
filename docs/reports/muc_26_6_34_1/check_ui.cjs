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
 assert.equal(await page.locator("#cards img").count(),9);
 await page.evaluate(()=>Promise.all(Array.from(document.images,im=>{im.loading="eager";return im.decode()})));
 assert.equal(await page.locator("#scale button[aria-pressed=true]").getAttribute("data-p"),"37");
 if(process.argv[2])await page.screenshot({path:process.argv[2]});
 const tests=await page.evaluate(()=>{
   let n=0;
   for(const hz of ['2','8']){
    $('hz').value=hz;$('hz').dispatchEvent(new Event('change'));
    for(const b of data.options){
     $('scale').querySelector('[data-p="'+b.pct+'"]').click();
     if($('metrics').querySelectorAll('tbody tr').length!==4)throw Error('Metric count');
     const expected=data.summary.filter(r=>r.pct===b.pct&&r.hz===hz);
     for(const [i,r] of expected.entries()){
       const cells=$('metrics').querySelectorAll('tbody tr')[i].cells;
       if(cells[1].textContent!==r.tp||cells[2].textContent!==r.fp||cells[8].textContent!==score(r.f1))throw Error('Bad metric');
     }
     for(const k of ['',...Object.keys(labels)]){
      $('model').value=k;$('model').dispatchEvent(new Event('change'));
      const filter=r=>+r.pct===+b.pct&&r.hz===hz&&(!k||k===r.model);
      const total=data.changes.filter(filter).length+data.falseAlerts.filter(filter).length;
      if($('changes').querySelectorAll('tbody tr').length!==total)throw Error('Case count');
      if(/undefined|NaN/.test(document.body.innerText))throw Error('Invalid output');
      n++;
     }
    }
   }
   return n;
 });
 assert.equal(tests,110);
 for(const width of [390,768,1350]){
   await page.setViewportSize({width,height:900});
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'overflow '+width);
 }
 assert.deepEqual(errors,[]);
 console.log('OK · 110 filter combinations · 9 decoded images · 390/768/1350 px');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});