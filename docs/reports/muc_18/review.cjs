// Chỉ cho phép máy chủ HTTP loopback của bản sao kiểm thử.
const fs=require("node:fs"), {chromium}=require("playwright"), assert=require("node:assert/strict"), path=require("node:path");
const pass=fs.readFileSync(0,"utf8").trim();
const origin="http://127.0.0.1:"+Number(process.argv[2]), out=process.argv[3];
(async()=>{
 const browser=await chromium.launch({channel:"msedge",headless:true,args:["--disable-background-networking"]});
 try{
  const p=await browser.newPage({viewport:{width:1400,height:980}});
  const errors=[];
  p.on("pageerror",e=>errors.push(e.message));
  p.setDefaultTimeout(10000);
  await p.route("**/*",r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  await p.goto(origin+"/");
  if(!await p.locator("#loginOverlay").isVisible()) await p.locator(".btn-auth-login").click();
  await p.fill("#login-username","review18");
  await p.fill("#login-password",pass);
  await p.click("#loginOverlay [type=submit]");
  await p.waitForSelector("[data-action=confirmed]");
  await p.click("[data-status=pending]");
  const count=n=>p.waitForFunction(k=>document.querySelector("#case-count").textContent.includes(k+"/"+k),n);
  await count(4);
  const card=id=>p.locator('article.violation-card[data-id="'+id+'"]');
  await card(1).locator("[data-action=verify]").click();
  await p.getByText(/Khớp SHA-256/).first().waitFor();
  await p.waitForFunction(()=>[...document.querySelectorAll(".violation-card img")].every(i=>i.naturalWidth>0));
  await p.screenshot({path:path.join(out,"Dashboard_18.png")});
  await card(1).locator("[data-action=compare]").click();
  await p.waitForSelector("#compareModalBox");
  await p.waitForFunction(()=>[...document.querySelectorAll("#compareModalBox img")].filter(i=>i.naturalWidth===1280&&i.naturalHeight===720).length===2);
  await p.locator("#compareModalBox").screenshot({path:path.join(out,"So_anh_18.png")});
  await p.click("#compareModalBox button");
  async function decide(id,action){
   await card(id).locator("[data-action="+action+"]").click();
   await p.waitForSelector("#reviewDialog[open]");
   if(action==="dismissed")await p.selectOption("#dismiss-reason-select",{index:2});
   await p.click("#decision-submit");
   await p.waitForSelector("#reviewDialog[open]",{state:"hidden"});
  }
  await decide(1,"confirmed");await count(3);
  await decide(2,"dismissed");await count(2);
  await p.click("[data-status=confirmed]");await count(1);
  await decide(1,"resolved");
  await p.click("[data-status=resolved]");await card(1).waitFor();
  await p.click("[data-status=dismissed]");await card(2).waitFor();
  assert.deepEqual(errors,[]);
  console.log(JSON.stringify({browser:browser.version(),pending:4,verify:true,comparison:true,
     actions:["confirmed","dismissed","resolved"],errors:errors.length}));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
