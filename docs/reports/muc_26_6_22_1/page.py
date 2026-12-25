from scenes import *
by={r['file']:r for r in ALL}
pages=[]
def card(tab,head,note,files,focus=()):
    images=[]
    for key in files:
        r=by[key]
        images.append(dict(file=key,part=r['subset'],group=r['group'],boxes=labels(r),
                       focus=focus if not images else [],src='../../../'+image(r).relative_to(ROOT).as_posix()))
    pages.append(dict(tab=tab,head=head,note=note,images=images))
for r in rows(HERE/'decisions.csv'):
    cat={'group':'Nên ghép nhóm','review':'Cần truy nguồn','skip':'Chưa đủ dấu hiệu'}[r['decision']]
    card(cat,'Đối chiếu cảnh',r['reason'],[r['left'],r['right']])
for r in rows(HERE/'label_review.csv'):
    nums=[int(i) for i in r['lines'].split()]
    card('Rà nhãn','Dòng '+', '.join(map(str,nums)) if nums else 'Có thể thiếu biển',r['note'],
         [r['file']]+(['A01571.jpg'] if not nums else [r['related_B']] if r['related_B'] else []),nums)
for r in sorted(rows(HERE/'negative_review.csv'),key=lambda r:r['note'].startswith('Đã xem')):
    card('Ảnh âm',r['file'][:-4],r['note'],[r['file']])
for r in rows(HERE/'inspection.csv'):
    if r['kind']=='B':
        card('Cặp tăng cường','Lật ngang' if r['flip']=='1' else 'Cùng hướng','Nhãn B được tính từ nhãn A.',['A'+r['file'][1:],r['file']])
for r in rows(HERE/'screen_top.csv'):
    card('Sàng lọc biển cao','Kiểm tra vị trí chân biển','Hộp ở cao trong ảnh có thể là biển xa. Không loại chỉ theo tọa độ.',[r['file']])
doc="""<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Đối chiếu trước huấn luyện · v15</title>
<style>
*{box-sizing:border-box}body{font:16px/1.55 system-ui,sans-serif;color:#162f36;background:#f1f5f4;margin:0}
header{background:#102e35;color:white;padding:22px 5%}header small{color:#97e2ce;letter-spacing:2px;font-weight:bold}
h1{font-size:clamp(22px,3vw,33px);margin:5px 0}header p{margin:5px 0;color:#d6e8e9}main{max-width:1480px;width:93%;margin:auto}
section,nav{display:flex;align-items:center;gap:9px;flex-wrap:wrap}nav{padding:18px 0 10px}
button,input{font:inherit;background:white;color:inherit;border:1px solid #abc2c6;padding:8px 12px;border-radius:7px}
button{cursor:pointer}button:hover{background:#d8eeeb}button.active{background:#056354;color:white}
article{border:1px solid #d5dfdd;background:white;border-radius:10px;padding:16px;margin:14px 0}
h2{font-size:19px;margin:0}article p{margin:5px 0 14px}#pics{display:flex;gap:12px}
figure{margin:0;min-width:0;flex:1}figcaption{background:#17353f;padding:7px 10px;font-size:14px;color:white}
a{color:#b0f6de;float:right}.photo{width:100%;position:relative;display:block;background:#132b31}
img{width:100%;display:block;}svg{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}
.hide svg{display:none}#idx{font-variant-numeric:tabular-nums;min-width:75px;text-align:center}
#search{width:200px}label{cursor:pointer}footer{color:#486568;font-size:14px;margin:12px 0 28px}
@media(max-width:820px){#pics{flex-direction:column}}.single{max-width:830px;margin:auto}
</style>
<header><small>DATN20224083 &nbsp; / &nbsp; 26.6.22.1</small><h1>Đối chiếu dữ liệu trước huấn luyện</h1>
<p>v15_grouped · 32 cặp nên ghép nhóm · 17 ảnh cần rà nhãn · 98 ảnh âm train và valid</p></header>
<main><nav id="tabs"></nav><section><input id="search" placeholder="Tìm mã trong mục này">
<button id="prev">← Trước</button><b id="idx"></b><button id="next">Tiếp →</button>
<label><input type="checkbox" id="box"> Hiện khung nhãn</label></section>
<article><h2 id="heading"></h2><p id="msg"></p><div id="pics"></div></article>
<footer>Khung cam đánh dấu dòng cần rà. Khung xanh là nhãn hiện có. Dùng phím ← → để chuyển ảnh. Chế độ chỉ xem, không ghi dữ liệu. Giữ tệp này trong dự án để mở được ảnh.</footer></main>
<script>
const data=__DATA__,el=id=>document.getElementById(id);
let tab=data[0].tab,k=0,active=[];
const names=[...new Set(data.map(a=>a.tab))];
function select(t){tab=t;k=0;el('search').value='';el('box').checked=names.indexOf(tab)>=3; render()}
function render(){
el('tabs').replaceChildren(...names.map(t=>{let b=document.createElement('button');b.className=t===tab?'active':'';b.textContent=t+' · '+data.filter(a=>a.tab===t).length;b.onclick=()=>select(t);return b}));
active=data.filter(a=>a.tab===tab&&a.images.some(i=>i.file.toLowerCase().includes(el('search').value.trim().toLowerCase())));
let a=active[k];el('idx').textContent=(a?k+1:0)+' / '+active.length;
el('heading').textContent=a?a.head:'Không có kết quả';el('msg').textContent=a?a.note:'';
el('pics').className=el('box').checked?'':'hide';el('pics').replaceChildren();if(!a)return;
for(let im of a.images){
let fig=document.createElement('figure');if(a.images.length===1)fig.className='single';
let rects=im.boxes.map(([x,y,w,h],i)=>'<rect x="'+(x-w/2)*1000+'" y="'+(y-h/2)*1000+'" width="'+w*1000+'" height="'+h*1000+'" fill="none" stroke="'+(im.focus.includes(i+1)?'#ff9821':'#25ffb8')+'" stroke-width="2" vector-effect="non-scaling-stroke"/>').join('');
fig.innerHTML='<figcaption><a target="_blank" rel="noopener" href="'+im.src+'">Mở ảnh ↗</a>'+im.file.slice(0,-4)+' · '+im.part+' · Nhóm '+im.group+' · '+im.boxes.length+' khung</figcaption><div class="photo"><img alt="'+im.file+'" src="'+im.src+'"><svg viewBox="0 0 1000 1000" preserveAspectRatio="none">'+rects+'</svg></div>';el('pics').append(fig)}
}
function step(s){if(active.length){k=(k+s+active.length)%active.length;render()}}
el('next').onclick=()=>step(1);el('prev').onclick=()=>step(-1);el('search').oninput=()=>{k=0;render()};
el('box').onchange=()=>el('pics').classList.toggle('hide',!el('box').checked);
document.onkeydown=e=>{if(e.target===el('search'))return;if(e.key==='ArrowLeft')step(-1);if(e.key==='ArrowRight')step(1)};render();
</script></html>"""
(HERE/'review.html').write_text(doc.replace('__DATA__',json.dumps(pages,ensure_ascii=False).replace('</','<\\/')),encoding='utf8')
print(len(pages))
