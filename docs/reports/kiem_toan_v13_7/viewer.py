from base import *
from notes import NOTES
def output(rs,ids,changes,after,watch,reasons,g,u):
 rows=[dict(flag=NOTES.get(i,('',''))[0],note=NOTES.get(i,('',''))[1],id=i,s=r['s'],n=r['n'],old=r['b'],new=after.get(i),group=g.get(i),rep=u.get(i),status=reasons[i],
 edits=changes.get(i,[]),suggest=watch.get(i,[])) for i,r in enumerate(rs)]
 html="""<!DOCTYPE html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Kiểm toán biển đứng · v13.7</title>
<style>body{font:16px system-ui;margin:2%;color:#132d38;background:#f6f8f9}button,select,input{background:white;padding:9px;border:1px solid #a9bec4;border-radius:6px;font:inherit}button{cursor:pointer}header{display:flex;flex-wrap:wrap;gap:10px;align-items:center}main{display:grid;grid-template-columns:1fr 1fr;gap:10px}section{min-width:0}canvas{width:100%;cursor:zoom-in}main.big{grid-template-columns:1fr}small{overflow-wrap:anywhere}h2{margin:12px 0}p{line-height:1.5}#desc{font-weight:500}label{display:inline-flex;gap:5px}input[type=text]{width:180px}</style>
<h2>Đối chiếu nhãn biển đứng</h2>
<header><select id="mode"><option value="ed">Nhãn đã sửa</option><option value="scope">Ưu tiên đối chiếu</option><option value="qa">Mọi gợi ý còn lệch</option><option value="keep">Toàn bộ ứng viên</option><option value="hold">Tạm cách ly</option><option value="empty">Nhãn trống còn lại</option><option value="all">Tất cả ảnh gốc</option></select>
<select id="split"><option value="">Cả ba tập</option><option>train</option><option>valid</option><option>test</option></select><input id="find" type="text" placeholder="ID, tên hoặc #nhóm">
<button id="prev">← Trước</button><b id="pos"></b><button id="next">Tiếp →</button><label><input type="checkbox" id="mark" checked>Gợi ý</label></header>
<p id="desc"></p><small id="name"></small>
<main id="pair"><section><h3 id="left"></h3><canvas id="before"></canvas></section><section><h3 id="right"></h3><canvas id="after"></canvas></section></main>
<p>Khung xanh là nhãn. Nét đứt màu cam là dự đoán còn lệch nhãn ở 640 hoặc 960, cần xem xét bằng mắt. Nhấp ảnh để phóng to. Dùng ← → chuyển ảnh. Gõ # kèm mã nhóm để xem các ảnh cùng nguồn ở chế độ tất cả. Các thao tác merge, add, remove, extend và round lần lượt là gộp, thêm, bỏ, mở rộng và sửa sai số biên. Chỉ số khung tính từ 0. Trang chỉ đọc, không sửa dữ liệu.</p>
<script>
const data=ROWS,el=x=>document.getElementById(x);
let index=0,list=[],serial=0;
const labels={keep:"Giữ",twin:"Bản cùng hướng",twin_flip:"Bản lật",scene_repeat:"Cảnh lặp",source_overlap:"Trùng nhóm nguồn",montage:"Ảnh ghép",mixed_height:"Lẫn biển treo cao"};
function filter(){let s=el('split').value,m=el('mode').value,t=el('find').value.trim().toLowerCase();
 list=data.filter(r=>(!s||r.s==s)&&(!t||(t.startsWith('#')?t=='#'+r.group:/^[0-9]+$/.test(t)?t==String(r.id):r.n.toLowerCase().includes(t)))&&({scope:r.flag=='scope',ed:r.edits.length,qa:r.suggest.length,keep:r.new,empty:r.new&&r.new.length==0,hold:!r.new,all:true})[m]);index=0;show()}
function show(){let r=list[index],token=++serial;
 el('pos').textContent=(r?index+1:0)+' / '+list.length;el('pair').hidden=!r;el('pair').style.display=r?'grid':'none';el('name').textContent='';el('desc').textContent='';if(!r)return;
 el('name').textContent=r.n;
 el('desc').textContent='ID '+r.id+' · '+r.s+' · Nhóm #'+r.group+' · '+labels[r.status]+' · Đại diện '+r.rep+' '+r.edits.join(' / ')+(r.suggest.length?' · Dự đoán cao nhất '+Math.max(...r.suggest.map(p=>p[1])).toFixed(2):'')+' '+r.note;
 el('left').textContent='Gốc · '+r.old.length+' khung';el('right').textContent=r.new?'Ứng viên · '+r.new.length+' khung':'Không đưa vào bản mới';
 let im=new Image();
 function draw(id,bs){let a=el(id);a.width=im.width;a.height=im.height;let c=a.getContext('2d');if(!bs)return;c.drawImage(im,0,0);
 function box(b,color,dash){let [x,y,w,h]=b;c.strokeStyle=color;c.lineWidth=Math.max(2,im.width/520);c.setLineDash(dash);c.strokeRect((x-w/2)*im.width,(y-h/2)*im.height,w*im.width,h*im.height)}
 bs.forEach(b=>box(b,'#00ff88',[]));if(id=='after'&&el('mark').checked)r.suggest.forEach(p=>box(p[2],'#ff8800',[7,4]))}
 im.onload=()=>{if(serial==token){draw('before',r.old);draw('after',r.new)}};
 im.onerror=()=>{if(token==serial){el('pair').style.display='none';el('desc').textContent='Không tìm thấy ảnh gốc. Mở trang từ thư mục báo cáo trong dự án.'}};
 im.src='../../../data/datasets/v13_7/'+r.s+'/images/'+encodeURIComponent(r.n)}
function move(k){if(list.length){index=(index+k+list.length)%list.length;show()}}
el('prev').onclick=()=>move(-1);el('next').onclick=()=>move(1);el('mode').onchange=el('split').onchange=el('find').oninput=filter;el('mark').onchange=show;
el('pair').onclick=()=>el('pair').classList.toggle('big');
document.onkeydown=e=>{if(['INPUT','SELECT'].includes(e.target.tagName))return;if(e.key=='ArrowRight')move(1);if(e.key=='ArrowLeft')move(-1)};filter()
</script></html>"""
 (D/'review.html').write_text(html.replace('ROWS',json.dumps(rows,ensure_ascii=False).replace('</','<\\/')),encoding='utf8')

