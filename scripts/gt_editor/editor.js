'use strict';
const $ = id => document.getElementById(id);
const paths = {
 scan:'M3 9V5a2 2 0 012-2h4 M15 3h4a2 2 0 012 2v4 M21 15v4a2 2 0 01-2 2h-4 M9 21H5a2 2 0 01-2-2v-4 M8 8h8v8H8Z',
 plus:'M12 5v14M5 12h14', minus:'M5 12h14', check:'M4 12l5 5 11-11',
 help:'M22 12a10 10 0 11-20 0 10 10 0 0120 0 M9 9a3 3 0 116 0c0 2-3 2-3 5 M12 17h.01',
 export:'M12 3v12m-5-5 5 5 5-5 M4 15v4a2 2 0 002 2h12a2 2 0 002-2v-4',
 roi:'M5 4l15 3-3 13L3 16Z M3 2h4v4H3Z M18 5h4v4h-4Z M15 18h4v4h-4Z M1 14h4v4H1Z',
 show:'M2 12Q12-3 22 12 12 27 2 12Z M15 12a3 3 0 11-6 0 3 3 0 016 0',
 undo:'M4 4v7h7M4 11Q9 4 16 7t4 12',play:'M6 4v16l14-8Z',pause:'M8 5v14M16 5v14',
 prev:'M5 5v14M19 5 9 12l10 7Z',next:'M19 5v14M5 5l10 7-10 7Z',
 trash:'M3 6h18M5 6l1 15h12l1-15M9 6V3h6v3M10 10v7m4-7v7'
};
function icon(k){return '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="'+paths[k]+'"/></svg>'}
document.querySelectorAll('[data-icon]').forEach(el=>el.insertAdjacentHTML('afterbegin',icon(el.dataset.icon)));
const movie=$('movie'), canvas=$('overlay'), ctx=canvas.getContext('2d'), stage=$('stage');
const colors={VIOLATION:'#ff6257',NORMAL:'#26dbaf',UNKNOWN:'#ffc345'};
const labels={violation:'VIOLATION',normal:'NORMAL',unknown:'UNKNOWN'};
const pad=n=>String(n).padStart(2,'0'), clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const active=c=>c.items.filter(t=>!t.removed), pending=c=>active(c).filter(t=>!t.approved);
const code=t=>pad(t.id.split('_').pop());
const seconds=x=>Math.round(x*1000)/1000;
let clips=[],token,version,index=0,selected=null,historyStack=[];
let zoom=1,ox=0,oy=0,adding=false,showROI=true,visibility=0,drag=null;
let dirty=false,saving=null,failed=false,notice,saveTimer;
const clip=()=>clips[index],current=()=>clip()?.items.find(t=>t.id===selected&&!t.removed);
const frame=()=>clamp(Math.floor(movie.currentTime*24+0.0001),0,239);
const inside=t=>seconds(movie.currentTime)>=t.start && seconds(movie.currentTime)<t.end;
function tell(message,ms=3500){
 clearTimeout(notice);$('toast').hidden=false;$('toast').textContent=message;
 if(ms)notice=setTimeout(()=>$('toast').hidden=true,ms);
}
async function request(path,body){
 const r=await fetch('/'+path,body?{method:'POST',headers:{'X-Review':token,'Content-Type':'application/json'},body:JSON.stringify(body)}:{});
 if(!r.ok)throw Error((await r.json()).message||'Không thể kết nối máy chủ.');
 return r;
}
function saveStatus(status,str){
 $('save').dataset.status=status;
 $('save').innerHTML=status==='saved'?icon('check'):'';
 $('save').append(str);$('save').title=str;
}
function queue(){
 dirty=true;saveStatus('saving','Đang lưu…');
 clearTimeout(saveTimer);saveTimer=setTimeout(flush,160);
}
async function flush(){
 clearTimeout(saveTimer);
 if(saving)return saving;
 if(!dirty)return !failed;
 saving=(async()=>{
  while(dirty){
   dirty=false;
   try{
    const payload=clips.map(({key,sha256,items})=>({key,sha256,items}));
    version=(await (await request('save',{clips:payload,version})).json()).version;
    failed=false;
   }catch(e){
    dirty=failed=true;saveStatus('error','Chưa lưu · Thử lại');
    tell('Chưa lưu. '+e.message+' Có thể tải bản nháp để giữ các sửa đổi.',0);return false;
   }
  }
  saveStatus('saved','Đã tự lưu');return true;
 })();
 try{return await saving}finally{saving=null}
}
$('save').onclick=()=>{if(failed){$('toast').hidden=true;flush()}};
window.addEventListener('beforeunload',e=>{if(dirty||saving){e.preventDefault();e.returnValue=''}});
function remember(){
 historyStack.push({index,selected,items:structuredClone(clip().items)});
 if(historyStack.length>80)historyStack.shift();
}
function mutate(fn){
 remember();fn();queue();render();
}
function modify(changes){
 const t=current();
 if(!t||Object.keys(changes).every(k=>t[k]===changes[k]))return;
 mutate(()=>Object.assign(t,changes,{approved:false}));
}
$('undo').onclick=()=>{
 const state=historyStack.pop();if(!state)return;
 clips[state.index].items=state.items;
 jump(state.index,state.selected);queue();tell('Đã hoàn tác.');
};
function jump(i,id){
 movie.pause();adding=false;visibility=0;drag=null;$('filter').value='active';
 const changed=index!==i||!movie.getAttribute('src');
 index=i;selected=id||pending(clip())[0]?.id||active(clip())[0]?.id;
 if(changed){
  movie.src='/video/'+(i+1);movie.playbackRate=Number($('rate').value);
  $('clip'+(i+1)).scrollIntoView({block:'nearest',inline:'nearest'});
 }
 setZoom(1);render();
 if(current()&&!inside(current())&&movie.readyState>=1)seek(current().start);
}
function choose(t){
 movie.pause();adding=false;selected=t.id;
 if(visibility===2)visibility=0;
 if(!inside(t))seek(t.start);
 if(zoom>1)setZoom(zoom);
 render();
}
function nextItem(t,afterReview=false){
 const a=clip().items, k=a.indexOf(t);
 const next=a.slice(k+1).concat(a.slice(0,k)).find(x=>!x.removed&&!x.approved);
 if(next)choose(next);
 else if(!pending(clip()).length){
  if(active(clip()).length)tell('Video '+pad(index+1)+' đã duyệt xong.');
  render();
 }else if(!t.removed&&t.approved)choose(pending(clip())[0]);
 else if(!afterReview)tell('Đây là biển cuối đang chờ duyệt.');
}
$('approve').onclick=()=>{
 const t=current();if(!t)return;
 if(t.approved){mutate(()=>t.approved=false);return}
 if(t.label==='UNKNOWN')return tell('Chọn Cần báo hoặc Không báo trước khi duyệt.');
 remember();t.approved=true;queue();nextItem(t,true);
};
$('skip').onclick=()=>{if(current())nextItem(current())};
$('remove').onclick=()=>{
 const t=current();if(!t)return;
 remember();t.removed=true;t.approved=false;
 selected=(pending(clip())[0]||active(clip())[0])?.id;queue();
 if(current())choose(current());else render();
 tell('Đã bỏ biển '+code(t)+'. Khôi phục bằng Ctrl+Z hoặc mục Đã bỏ.');
};
function loadClips(){
 clips.forEach((c,i)=>{
  const btn=document.createElement('button');btn.id='clip'+(i+1);btn.title=c.file;
  btn.innerHTML='<img alt="" src="/poster/'+(i+1)+'"><span>Video '+pad(i+1)+'<small></small></span>';
  btn.onclick=()=>jump(i);$('clips').append(btn);
 });
}
function drawList(){
 let a=active(clip());const n=a.length;
 $('count').textContent='Danh sách biển · '+n;
 const filter=$('filter').value;
 if(filter==='pending')a=pending(clip());
 if(filter==='unclear')a=a.filter(t=>t.label==='UNKNOWN');
 if(filter==='done')a=a.filter(t=>t.approved);
 if(filter==='removed')a=clip().items.filter(t=>t.removed);
 $('list').replaceChildren();
 if(!a.length)$('list').textContent='Không có biển trong nhóm này.';
 for(const t of a){
  const b=document.createElement('button');b.className=t.label;
  b.setAttribute('aria-pressed',selected===t.id);
  b.title=t.removed?'Khôi phục '+t.name:t.name+' · '+(t.approved?'Đã duyệt':'Chờ duyệt');
  b.innerHTML='<b>'+code(t)+'</b><span></span>'+(t.removed?icon('undo'):t.approved?icon('check'):'');
  b.querySelector('span').textContent=t.name;
  b.onclick=()=>{
   if(t.removed){remember();t.removed=false;queue();$('filter').value='active'}
   choose(t);
  };
  $('list').append(b);
 }
}
$('filter').onchange=drawList;
function render(){
 let all=0,done=0;
 clips.forEach((c,i)=>{
  const n=active(c).length,d=n-pending(c).length;all+=n;done+=d;
  const b=$('clip'+(i+1));b.setAttribute('aria-current',index===i);
  b.querySelector('small').textContent=d+'/'+n+' đã duyệt';
 });
 $('summary').textContent=done+' / '+all+' biển đã duyệt';
 $('total').max=all||1;$('total').value=done;
 $('undo').disabled=!historyStack.length;
 const t=current();
 $('edit').hidden=!t;$('blank').hidden=!!t;
 $('itemTitle').textContent=t?'Biển '+code(t):'Chưa chọn biển';
 $('badge').textContent=t?(t.approved?'Đã duyệt':'Chờ duyệt'):'';
 $('badge').hidden=!t;$('badge').classList.toggle('done',!!t?.approved);
 if(t){
  for(const k of ['name','note','start','end'])if($(k).value!==String(t[k]))$(k).value=t[k];
  for(const [k,v] of Object.entries(labels))$(k).setAttribute('aria-pressed',t.label===v);
  $('approve').innerHTML=icon(t.approved?'undo':'check')+(t.approved?'Hủy duyệt':'Duyệt và tiếp');
  $('skip').textContent=t.approved?'Tới biển chờ duyệt →':'Để sau và xem biển tiếp theo →';
 }
 $('roi').setAttribute('aria-pressed',showROI);
 $('boxes').innerHTML=icon('show')+['Tất cả','Đang chọn','Đã ẩn'][visibility];
 $('add').setAttribute('aria-pressed',adding);
 $('mode').hidden=!adding;
 $('mode').textContent='Kéo để vẽ khung mới · Esc để hủy';
 $('overlay').style.cursor=adding?'crosshair':'default';
 drawList();draw();
}
for(const [key,label] of Object.entries(labels))$(key).onclick=()=>modify({label});
for(const field of ['name','note']){
 $(field).oninput=()=>{
  const t=current();if(!t)return;
  if(!$(field).dataset.editing){remember();$(field).dataset.editing='1'}
  t[field]=$(field).value.trim()|| (field==='name'?'Biển '+code(t):'');
  t.approved=false;queue();drawList();$('undo').disabled=false;
 };
 $(field).onblur=()=>{if($(field).dataset.editing){delete $(field).dataset.editing;render()}};
}
function times(start,end){
 start=seconds(start);end=seconds(end);
 if(!(start>=0&&start<end&&end<=10)){tell('Thời điểm đầu phải nhỏ hơn mốc cuối, trong 0–10 giây.');render();return}
 modify({start,end});
}
for(const k of ['start','end'])$(k).onchange=()=>times($('start').valueAsNumber,$('end').valueAsNumber);
$('setStart').onclick=()=>{movie.pause();times(frame()/24,current().end)};
$('setEnd').onclick=()=>{movie.pause();times(current().start,(frame()+1)/24)};
$('whole').onclick=()=>times(0,10);
function seek(t){
 movie.pause();
 const boundary=Math.round(t*24)/24;
 movie.currentTime=clamp(seconds(boundary)===seconds(t)?boundary:t,0,239/24);
}
$('scrub').oninput=()=>seek(Number($('scrub').value)/24);
$('prev').onclick=()=>seek((frame()-1)/24);
$('next').onclick=()=>seek((frame()+1)/24);
$('rate').onchange=()=>movie.playbackRate=Number($('rate').value);
$('play').onclick=()=>{if(movie.paused)movie.play().catch(()=>tell('Không phát được video. Hãy mở bằng Edge hoặc Chrome.'));else movie.pause()};
movie.onplay=()=>{$('play').innerHTML=icon('pause');tick()};
movie.onpause=()=>{$('play').innerHTML=icon('play');draw()};
movie.onerror=()=>tell('Không đọc được MP4. Hãy mở công cụ trong Edge hoặc Chrome.',0);
movie.onloadedmetadata=()=>{if(current()?.start>0)seek(current().start)};
movie.onloadeddata=movie.onseeked=movie.onended=draw;
function tick(){draw();if(!movie.paused)requestAnimationFrame(tick)}
const scale=()=>stage.clientWidth/1280*zoom;
const screen=([x,y])=>[ox+x*scale(),oy+y*scale()];
const world=([x,y])=>[clamp(Math.round((x-ox)/scale()),0,1280),clamp(Math.round((y-oy)/scale()),0,720)];
const pos=e=>{const b=canvas.getBoundingClientRect();return [e.clientX-b.x,e.clientY-b.y]};
const corners=([l,t,r,b])=>[[l,t],[r,t],[r,b],[l,b]];
const norm=([x,y],[u,v])=>[Math.min(x,u),Math.min(y,v),Math.max(x,u),Math.max(y,v)];
function bound(){
 ox=clamp(ox,stage.clientWidth*(1-zoom),0);
 oy=clamp(oy,stage.clientHeight*(1-zoom),0);
 $('layer').style.transform='translate('+ox+'px,'+oy+'px) scale('+zoom+')';
 $('resetZoom').textContent=Math.round(zoom*100)+'%';draw();
}
function setZoom(z,point){
 const box=current()?.box||[0,0,1280,720];
 const [x,y]=point?world(point):[(box[0]+box[2])/2,(box[1]+box[3])/2];
 zoom=clamp(z,1,6);
 ox=(point?.[0]??stage.clientWidth/2)-x*scale();
 oy=(point?.[1]??stage.clientHeight/2)-y*scale();bound();
}
$('zoomIn').onclick=()=>setZoom(zoom+.5);
$('zoomOut').onclick=()=>setZoom(zoom-.5);
$('resetZoom').onclick=()=>setZoom(1);
$('focusBtn').onclick=()=>setZoom(zoom>1?1:3);
canvas.onwheel=e=>{e.preventDefault();if(!drag)setZoom(zoom+(e.deltaY<0?.5:-.5),pos(e))};
$('roi').onclick=()=>{showROI=!showROI;render()};
$('boxes').onclick=()=>{visibility=(visibility+1)%3;render()};
$('add').onclick=()=>{movie.pause();adding=!adding;visibility=0;render()};
function visible(){
 return active(clip()).filter(t=>inside(t)&&visibility!==2&&(!visibility||t.id===selected));
}
function boxDraw(box,color,id,chosen){
 const [[x,y],,[u,v]]=corners(box).map(screen);
 ctx.fillStyle=color+(chosen?'20':'08');ctx.fillRect(x,y,u-x,v-y);
 ctx.strokeStyle='#00152699';ctx.lineWidth=chosen?5:3.5;ctx.strokeRect(x,y,u-x,v-y);
 ctx.strokeStyle=chosen?'white':color;ctx.lineWidth=chosen?3:2;ctx.strokeRect(x,y,u-x,v-y);
 if(chosen){
  for(const [a,b] of corners(box).map(screen)){
   ctx.fillStyle='#4240ce';ctx.fillRect(a-4,b-4,8,8);
   ctx.strokeStyle='white';ctx.lineWidth=1.6;ctx.strokeRect(a-4,b-4,8,8);
  }
 }
 if(!id)return;
 const by=y>=22?y-21:y+3;
 ctx.fillStyle=chosen?'white':color;
 ctx.beginPath();ctx.roundRect(x,by,26,18,4);ctx.fill();
 ctx.fillStyle='#151b30';ctx.font='bold 12px Segoe UI, Arial';ctx.textAlign='center';
 ctx.fillText(id,x+13,by+13);
}
function draw(){
 if(!clips.length)return;
 const W=stage.clientWidth,H=stage.clientHeight,dpr=window.devicePixelRatio||1;
 if(!W)return;
 if(canvas.width!==Math.round(W*dpr)||canvas.height!==Math.round(H*dpr)){
  canvas.width=Math.round(W*dpr);canvas.height=Math.round(H*dpr)
 }
 ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,W,H);
 if(showROI){
  for(const poly of clip().roi){
   ctx.beginPath();
   poly.map(screen).forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));
   ctx.closePath();ctx.fillStyle='#27bcfa12';ctx.fill();
   ctx.strokeStyle='#5fe1ff';ctx.setLineDash([8,5]);ctx.lineWidth=1.8;ctx.stroke();ctx.setLineDash([]);
  }
 }
 const t=current();
 for(const a of visible())if(a!==t)boxDraw(a.box,colors[a.label],code(a),false);
 if(t){
  const box=drag?.preview&&!adding?drag.preview:t.box;
  if(inside(t)&&visibility!==2)boxDraw(box,colors[t.label],code(t),true);
  const [x,y,u,v]=box;
  $('coords').textContent=(inside(t)?(u-x)+' × '+(v-y)+' px · ':'Ngoài khoảng · ')+clip().file;
  const crop=$('crop'),c=crop.getContext('2d');
  c.clearRect(0,0,crop.width,crop.height);
  const ratio=Math.min(crop.width/(u-x),crop.height/(v-y))*.95;
  if(movie.readyState>=2&&u>x&&v>y)c.drawImage(movie,x,y,u-x,v-y,
   (crop.width-(u-x)*ratio)/2,(crop.height-(v-y)*ratio)/2,(u-x)*ratio,(v-y)*ratio);
 }
 if(adding&&drag?.preview)boxDraw(drag.preview,colors.UNKNOWN,null,true);
 $('clock').textContent=movie.currentTime.toFixed(2).replace('.',',')+' / 10 s';
 $('frame').textContent='Khung '+(frame()+1)+'/240';
 $('scrub').value=frame();
}
new ResizeObserver(()=>{if(clips.length)setZoom(zoom)}).observe(stage);
function hit(point){
 const [x,y]=point,t=current();
 if(adding)return {type:'new'};
 if(t&&inside(t)&&visibility!==2){
  const corner=corners(t.box).map(screen).findIndex(([a,b])=>Math.abs(x-a)<8&&Math.abs(y-b)<8);
  if(corner>=0)return {type:'size',corner,t};
 }
 const matches=visible().reverse();
 for(const a of matches){
  const [l,k]=screen(a.box),by=k>=22?k-21:k+3;
  if(x>=l&&x<=l+26&&y>=by&&y<=by+18)return {type:'move',t:a};
 }
 for(const a of matches){
  const [[l,k],,[r,b]]=corners(a.box).map(screen);
  if(x>=l&&x<=r&&y>=k&&y<=b)return {type:'move',t:a};
 }
 return {type:'pan'};
}
canvas.onpointerdown=e=>{
 if(e.button!==0||drag)return;
 movie.pause();const at=pos(e),h=hit(at);
 if(h.t&&h.t.id!==selected){selected=h.t.id;render()}
 drag={...h,pointer:e.pointerId,at,orig:world(at),ox,oy};canvas.setPointerCapture(e.pointerId);
};
canvas.onpointermove=e=>{
 const pt=pos(e);
 if(!drag){
  const h=hit(pt);canvas.style.cursor=({new:'crosshair',pan:zoom>1?'grab':'default',
   move:'move',size:h.corner%2?'nesw-resize':'nwse-resize'})[h.type];return;
 }
 if(drag.pointer!==e.pointerId)return;
 const [x,y]=world(pt),[a,b]=drag.orig;
 if(drag.type==='pan'){
  ox=drag.ox+pt[0]-drag.at[0];oy=drag.oy+pt[1]-drag.at[1];bound();return;
 }
 if(drag.type==='new')drag.preview=norm(drag.orig,[x,y]);
 if(drag.type==='size')drag.preview=norm(corners(drag.t.box)[(drag.corner+2)%4],[x,y]);
 if(drag.type==='move'){
  const [l,k,r,j]=drag.t.box,dx=clamp(x-a,-l,1280-r),dy=clamp(y-b,-k,720-j);
  drag.preview=[l+dx,k+dy,r+dx,j+dy];
 }
 draw();
};
canvas.onpointerup=e=>{
 if(!drag||drag.pointer!==e.pointerId)return;
 const {type,preview:box,t}=drag;drag=null;
 if(!box||box[2]-box[0]<3||box[3]-box[1]<3){draw();return}
 if(type==='new'){
  const n=Math.max(0,...clip().items.map(x=>Number(code(x))))+1;
  remember();selected='V'+(index+1)+'_OBJ_'+n;
  clip().items.push({id:selected,box,name:'Biển '+pad(n),label:'UNKNOWN',start:0,end:10,approved:false,note:'',removed:false});
  adding=false;$('filter').value='active';queue();render();$('name').select();
 }else if(t&&box.some((n,k)=>n!==t.box[k]))modify({box});
};
canvas.onpointercancel=()=>{drag=null;draw()};
$('help').onclick=()=>{movie.pause();$('guide').showModal()};
function download(blob,name){
 const url=URL.createObjectURL(blob),a=document.createElement('a');
 a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);
}
$('output').querySelector('a').onclick=e=>{
 e.preventDefault();download(new Blob([JSON.stringify({version,clips},null,2)],{type:'application/json'}),'nhan_nhap.json');
};
$('export').onclick=async()=>{
 movie.pause();const ok=await flush();$('choices').replaceChildren();
 for(const [id,name,cs,scope] of [
  ['exportClip','Video '+pad(index+1),[clip()],String(index+1)],
  ['exportFirst','Ba video gốc',clips.slice(0,3),'first3'],
  ['exportAll','Cả sáu video',clips,'all']]){
  const remaining=cs.reduce((v,c)=>v+pending(c).length,0);
  const empty=cs.some(c=>!active(c).length);
  const b=document.createElement('button');b.id=id;
  b.disabled=!ok||!!remaining||empty;
  b.textContent=name+' · '+(!ok?'Chưa lưu':empty?'Có video trống':remaining?'Còn '+remaining+' biển':'Xuất JSON');
  b.onclick=async()=>{
   b.disabled=true;
   try{
    const result=await request('export',{scope,version});
    const file=result.headers.get('Content-Disposition').split('"')[1];
    download(await result.blob(),file);$('output').close();tell('Đã xuất '+file+' và lưu bản sao trong artifacts/runs/ground_truth.',5500);
   }catch(err){$('output').close();tell(err.message)}
  };
  $('choices').append(b);
 }
 $('output').showModal();
};
document.addEventListener('keydown',e=>{
 if(document.querySelector('dialog[open]'))return;
 if(e.key==='Escape'){drag=null;adding=false;document.activeElement.blur();render();return}
 if(e.key==='Enter'&&!e.isComposing&&e.target.matches('#name,#start,#end')){
  e.preventDefault();e.target.blur();return;
 }
 if(drag||e.target.matches('input:not([type=range]),textarea,select'))return;
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='z'){e.preventDefault();$('undo').click();return}
 if(e.ctrlKey||e.metaKey||e.altKey)return;
 const key=e.key.toLowerCase();
 const map={' ':'play',arrowleft:'prev',arrowright:'next',n:'add',b:'boxes',r:'roi','?':'help'};
 if(current())Object.assign(map,{1:'violation',2:'normal',3:'unknown',enter:'approve',delete:'remove',i:'setStart',o:'setEnd'});
 if(map[key]){e.preventDefault();if(!e.repeat||key.startsWith('arrow'))$(map[key]).click()}
});
(async()=>{
 const state=await (await request('state')).json();
 ({clips,token,version}=state);loadClips();saveStatus('saved','Đã tự lưu');
 jump(Math.max(0,clips.findIndex(c=>pending(c).length)));
})().catch(e=>tell('Không mở được bản nháp. '+e.message,0));

