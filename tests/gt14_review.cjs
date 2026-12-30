// Run from the project root with Node.js + Playwright and a browser with MP4/H.264 support.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const read = file => JSON.parse(fs.readFileSync(file,'utf8').replace(/^\uFEFF/,''));
const source = read('GT_V15_14.json');
const root = path.resolve('DUYET_GT14.html');
async function main(){
  assert.ok(fs.existsSync(root),'Missing entry for reviewing all 14 scenes');
  const browser = await chromium.launch(process.env.GT_BROWSER ?
    {executablePath:process.env.GT_BROWSER, args:['--disable-background-networking','--disable-sync','--disable-extensions']} : {channel:'msedge'});
  try {
    const page=await browser.newPage({viewport:{width:1366,height:768},acceptDownloads:true});
    const errors=[];
    page.on('pageerror', e=>errors.push(e.message));
    page.on('dialog', d=>d.accept());
    page.setDefaultTimeout(5000);
    const click=s=>page.locator(s).click();
    const download=async()=>{
      const [file]=await Promise.all([page.waitForEvent('download'),click('#export')]);
      assert.notEqual(file.suggestedFilename(),'GT_V15_14.json');
      return read(await file.path());
    };
    const ready=()=>page.waitForFunction(()=>document.querySelector('video').readyState>=2);
    const open=async scene=>{ await click('[data-scene="'+scene+'"]');await ready(); };
    await page.goto(pathToFileURL(root).href);
    await ready();
    const initial=await download();
    // Primary actions must fit in a laptop viewport without scrolling the video away.
    for(const s of ['#approve','#add','#seek']){
      const r=await page.locator(s).boundingBox();
      assert.ok(r.y+r.height<=768,s+' is below the viewport');
    }
    assert.deepEqual(initial.ground_truth_items,source.ground_truth_items);
    // A new pass starts with no human decisions, including on both empty scenes.
    assert.equal(initial.video_sources.H01.reviewed_empty,false);
    assert.equal(initial.video_sources.H11.reviewed_empty,false);
    assert.equal(initial.metadata.human_reviewed,false);
    assert.equal(await page.locator('[data-scene]').count(),14);
    const clips=Object.entries(source.video_sources);
    for (const [i,[id,src]] of clips.entries()){
      const scene='H'+String(i+1).padStart(2,'0');
      await open(scene);
      const info=await page.locator('video').evaluate(v=>[v.currentSrc,v.videoWidth,v.videoHeight]);
      assert.deepEqual(info,[pathToFileURL(path.resolve(src.path)).href,1280,720]);
      await page.locator('video').evaluate(v=>{v.currentTime=5;});
      await page.waitForFunction(()=>{const v=document.querySelector('video');return v.currentTime>=4.95&&!v.seeking&&v.readyState>=2;});
      const boxes=source.ground_truth_items.filter(g=>g.video_id===id);
      const coords=await page.locator('svg rect[data-id]').evaluateAll(rr=>rr.map(r=>{
        const n=k=>Number(r.getAttribute(k));
        return [r.dataset.id,n('x'),n('y'),n('x')+n('width'),n('y')+n('height')];
      }));
      assert.deepEqual(coords,boxes.map(g=>[g.object_id,...g.approx_box_xyxy]),scene);
      assert.equal(await page.locator('#list button').count(),boxes.length);
      assert.equal(await page.locator('svg polygon').count(),read(src.roi_path).polygons.length);
      await click('#approve');
    }
    const reviewed=await download();
    assert.deepEqual(reviewed.video_sources,source.video_sources);
    assert.deepEqual(reviewed.ground_truth_items,source.ground_truth_items);
    assert.equal(reviewed.metadata.human_reviewed,true);
    assert.deepEqual(reviewed.metadata.approved,Object.keys(source.video_sources));
    assert.deepEqual(reviewed.metadata.empty,['H01','H11']);
    const notes=['H10_01','V4_OBJ_5','V4_OBJ_6','V5_OBJ_1','V5_OBJ_4','V6_OBJ_1','V6_OBJ_9','V6_OBJ_14'];
    await open('H02');
    for(const id of notes){
      await click('#nextNote');await ready();
      assert.equal(await page.locator('#id').textContent(),id);
    }
    await click('#solo');
    assert.equal(await page.locator('svg rect[data-id]').count(),1);
    await page.selectOption('#zoom','3');
    const zoomed=await page.locator('svg rect[data-id]').boundingBox();
    const view=await page.locator('#viewport').boundingBox();
    assert.ok(zoomed.x>=view.x&&zoomed.x+zoomed.width<=view.x+view.width);
    await click('#roi');
    assert.equal(await page.locator('svg polygon').count(),0);
    await click('#play');
    await page.waitForFunction(()=>document.querySelector('video').currentTime>.15);
    await click('#play');
    assert.equal(await page.locator('video').evaluate(v=>v.paused),true);
    await open('H02');
    await click('#edit');
    await page.selectOption('#label','NORMAL');
    await page.reload();await ready();
    const draft=await download();
    assert.equal(draft.metadata.human_reviewed,false);
    assert.equal(draft.metadata.approved.length,13);
    assert.equal(draft.ground_truth_items[0].ground_truth_label,'NORMAL');
    assert.deepEqual(draft.metadata.label_counts,{VIOLATION:75,NORMAL:12});
    assert.deepEqual(draft.ground_truth_items.slice(1),source.ground_truth_items.slice(1));
    await open('H01');await click('#add');
    const drag=async(a,c,d,e)=>{
      // Toolbar actions can scroll the viewport before the next drag.
      const b=await page.locator('#overlay').boundingBox();
      await page.mouse.move(b.x+b.width*a,b.y+b.height*c);await page.mouse.down();
      await page.mouse.move(b.x+b.width*d,b.y+b.height*e,{steps:5});await page.mouse.up();
    };
    await drag(.25,.25,.375,.5);
    const added=await download();
    const extra=added.ground_truth_items.find(g=>g.video_id==='H01');
    assert.ok(extra);
    assert.deepEqual(added.metadata.empty,['H11']);
    assert.equal(added.video_sources.H01.reviewed_empty,false);
    assert.ok(extra.approx_box_xyxy.every((v,i)=>Math.abs(v-[320,180,480,360][i])<=2));
    await drag(.30,.30,.40,.40);
    assert.ok((await download()).ground_truth_items.find(g=>g.video_id==='H01').approx_box_xyxy[0]>440);
    await click('#undo');
    await click('#edit');
    await click('#remove');
    assert.deepEqual((await download()).ground_truth_items,draft.ground_truth_items);
    await open('H02');await click('#edit');
    await drag(1018/1280,618/720,1038/1280,628/720);
    await page.fill('#description','Edited object');
    await page.fill('#why','Edited reason');
    await click('#edit');await page.reload();await ready();
    const changed=(await download()).ground_truth_items[0];
    assert.deepEqual(changed.approx_box_xyxy,[968,529,1038,628]);
    assert.equal(changed.description,'Edited object');
    assert.equal(changed.justification,'Edited reason');
    await click('details summary');await click('#reset');
    assert.deepEqual((await download()).ground_truth_items,source.ground_truth_items);
    await click('#boxes');assert.equal(await page.locator('svg rect[data-id]').count(),0);
    await click('#boxes');await page.keyboard.press('ArrowDown');
    assert.equal(await page.locator('#id').textContent(),'H02_02');
    assert.deepEqual(errors,[]);
    console.log('OK: 14 MP4, ROI, 87 reference boxes, 2 empty scenes, review, edit, reload, add, move, undo, remove and JSON export');
  } finally { await browser.close(); }
}
main().catch(e=>{console.error(e);process.exitCode=1;});
