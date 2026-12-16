const {chromium}=require('playwright'),path=require('path'),assert=require('assert');
const out=path.resolve(process.argv[2]);
(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true,args:['--disable-background-networking']})
 try{
 const p=await browser.newPage({viewport:{width:1280,height:900},offline:true})
 const errors=[];p.on('pageerror',err=>errors.push(err.message))
 p.setDefaultTimeout(6000);
 await p.goto(require('url').pathToFileURL(path.join(out,'Doi_chieu_14.html')).href)
 const ready=async key=>p.waitForFunction(k=>document.body.dataset.ready===k,key,{timeout:6000})
 await ready('01.4/B/scene/0')
 const click=async(id,k)=>p.locator('#'+id+' button[data-key="'+k+'"]').click()
 await p.screenshot({path:path.join(out,'review_preview.png'),fullPage:true})
 await click('clips',2);await ready('03.1/B/scene/0')
 await click('times',3);await ready('03.1/B/scene/3')
 await p.click('#picture');await p.waitForSelector('dialog[open]');await p.keyboard.press('Escape')
 await p.screenshot({path:path.join(out,'review_03.png'),fullPage:true})
 const list=await p.evaluate(()=>data.scenes.map(c=>c.items.map(t=>({ref:t.ref,alert:{A:t.A.event?.images,B:t.B.event?.images}}))))
 let count=0,imgs=0;
 for(const mode of ['B','A']){
  await click('mode',mode)
  for (const [ci,items] of list.entries()){
   await click('clips',ci); await ready(items[0].ref+'/'+mode+'/scene/0')
   for (const [ti,t] of items.entries()){
    await click('items',ti);await ready(t.ref+'/'+mode+'/scene/0');count++;
    const event=t.alert[mode]
    if(event)for(const layer of ['raw','crops','records']){
     await click('layers',layer);await ready(t.ref+'/'+mode+'/'+layer+'/0')
     assert((await p.textContent('#hash')).endsWith(event[layer]));imgs++;
    }
    else assert.equal(await p.locator('#layers button').count(),1)
   }
  }
 }
 await p.setViewportSize({width:380,height:820});await click('clips',3);await ready('04.1/A/scene/0')
 await p.screenshot({path:path.join(out,'review_mobile.png'),fullPage:true})
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 assert.equal(count,58);assert.equal(imgs,96);assert.deepEqual(errors,[])
 console.log('OK '+count+' sign/mode views, '+imgs+' photos, frame selection, modal, mobile 380px, errors '+errors.length)
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
