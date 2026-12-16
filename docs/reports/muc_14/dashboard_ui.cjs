const {chromium}=require('playwright'),path=require('path'),assert=require('assert');
const pass=require('fs').readFileSync(0,'utf8').trim();
const origin='http://127.0.0.1:'+Number(process.argv[2]), out=process.argv[3];
(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true,args:['--disable-background-networking']});
 try {
  const p=await browser.newPage({viewport:{width:1340,height:940}});
  const errors=[];
  p.on('pageerror',e=>errors.push(e.message));
  p.setDefaultTimeout(9000);
  await p.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  await p.goto(origin+'/');
  if(!await p.locator('#loginOverlay').isVisible())await p.locator('.btn-auth-login').click();
  await p.fill('#login-username','ui14');
  await p.fill('#login-password',pass);
  await p.click('#loginOverlay [type=submit]');
  await p.waitForSelector('[data-action=confirmed]');
  await p.click('[data-status=pending]');
  await p.waitForFunction(()=>document.querySelector('#case-count').textContent.includes('12/16'));
  const cards=p.locator('.violation-card');
  await cards.first().locator('[data-action=verify]').click();
  await p.getByText(/Khớp SHA-256/).first().waitFor();
  await p.waitForFunction(()=>[...document.querySelectorAll('.violation-card img')].slice(0,6).every(i=>i.naturalWidth>0));
  await p.screenshot({path:path.join(out,'Dashboard_14.png')});
  for(const [action,n] of [['confirmed',15],['dismissed',14]]){
   await cards.first().locator('[data-action='+action+']').click();
   if(action==='dismissed')await p.selectOption('#dismiss-reason-select',{index:2});
   await p.click('#decision-submit');
   await p.waitForFunction(k=>document.querySelector('#case-count').textContent.includes('12/'+k),n);
  }
  for(const status of ['confirmed','dismissed']){
   await p.click('[data-status='+status+']');
   await p.waitForSelector('article.state-'+status);
   assert.equal(await cards.count(),1);
  }
  assert.deepEqual(errors,[]);
  console.log('Edge '+browser.version()+' | login, pending, images, SHA-256, confirm, dismiss, filters OK');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
