"""Tạo trang đối chiếu độc lập từ night.json và số liệu bảy clip."""
from pathlib import Path
import json
import argparse

HERE = Path(__file__).resolve().parent
PAGE = """<!doctype html>
<html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mục 17 · Duy trì xác nhận khi thiếu sáng</title>
<style>
*{box-sizing:border-box}body{background:#eff3f5;color:#172f42;margin:0;font:16px/1.55 "Segoe UI",sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1140px;margin:auto;padding:20px}header,section{padding:24px 30px;background:white}header{background:#102e42;color:white;border-radius:14px 14px 0 0}
small{color:#8be3c9;font-weight:bold;letter-spacing:2px}h1,h2,p{margin:0}h1{font-size:clamp(24px,3vw,34px);margin:5px 0}header p{color:#c5deec}
section{border-radius:14px;margin-bottom:16px}#story section{border-radius:0 0 14px 14px}h2{font-size:20px;margin-bottom:8px}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-bottom:20px}article{padding:10px 16px;background:#f1f5f8;border-radius:8px}article:last-child{background:#e2f5ee;color:#006452}strong{display:block;font-size:28px}
.line{display:grid;grid-template-columns:174px repeat(14,1fr) 64px;gap:5px;min-width:820px;align-items:center;margin:6px 0}
.line span,.line b{text-align:center}.line span{font-size:14px}.line i{font-style:normal;font-weight:600}
button{border:none;padding:0;height:33px;border-radius:4px;font:bold 15px "Segoe UI";cursor:pointer}
button:focus-visible,button.on{outline:2px solid #202c49;outline-offset:1px}.C{background:#047865;color:white}.S{background:#f9dfae;color:#683e04}.X{background:#e3e9ee;color:#37516a}
.scroller{overflow-x:auto;padding:3px 1px}.muted,footer{font-size:14px;color:#4a6273}.note{padding:10px 14px;margin-top:15px;border-left:4px solid #148874;background:#eef7f6}
table{border-collapse:collapse;width:100%;white-space:nowrap}td,th{padding:8px 12px;text-align:right;border-bottom:1px solid #dfe7ec}th{background:#edf3f6;font-size:14px}
td:first-child,th:first-child{text-align:left}footer{padding:0 8px 18px}#selection{margin:0 0 8px;font-weight:600}label{display:block;margin-bottom:10px}
input{width:100%;accent-color:#007865} @media(max-width:690px){main{padding:8px}.grid{grid-template-columns:1fr;gap:6px}section,header{padding:16px}strong{display:inline-block;margin-right:10px;font-size:22px}}
</style>
<main>
<div id="story"><header><small>DATN20224083　 /　 MỤC 17</small>
<h1>Biển đêm 05.2 · Khôi phục bám sau khi mất dấu</h1>
<p>Video AI · 24 FPS · Cắt ROI · 2 lượt AI mỗi giây video · Một hồ sơ ở khung 73 trong mỗi phương án</p></header>
<section><div id="cards" class="grid"></div>
<h2>Quan sát từ giây thứ 3</h2>
<p class="muted">C = xác nhận thật　 ·　 S = nghi vấn có quan sát thật　 ·　 × = chỉ giữ hộp tạm</p>
<div id="timeline" class="scroller"></div>
<p class="muted">Mỗi ô là một lượt AI, cách nhau 0,5 giây video. Chọn ô để xem kết quả chi tiết.</p>
<p class="note" id="finding"></p></section></div>
<section>
<h2>So sánh cùng một khung</h2><label id="selection" for="step"></label><input id="step" type="range" min="0" max="19" value="9">
<div class="scroller"><table><thead><tr><th>Phương án</th><th>Ảnh suy luận</th><th>Độ tin cậy YOLO</th><th>Quan sát tích lũy</th><th>Trạng thái</th></tr></thead><tbody id="points"></tbody></table></div>
<p class="muted">Khung 109 cách khung 73 đúng 1,5 giây. Khi chỉ sửa so sánh thời gian, bộ đếm giữ 3 giây. Khi quét phục hồi, khung 97 đã có quan sát thật nên khung 109 cộng thêm 0,5 giây.</p>
</section>
<section><h2>Đối chiếu 7 video AI</h2>
<div class="scroller"><table><thead><tr><th>Cấu hình</th><th>Vị trí báo đúng</th><th>Báo ở đối chứng</th><th>Lặp</th><th>Chưa ghép</th><th>Ảnh kiểm tra</th></tr></thead><tbody id="metrics"></tbody></table></div>
<p class="muted">16 vị trí dự kiến, 8 đối chứng, 5 vị trí chưa rõ được tách riêng. Biển 03.1 mất bám lâu hơn ngưỡng 1,5 giây nên cần xác nhận lại.</p>
<p id="cost" class="note"></p></section>
<footer>[SỐ LIỆU THỰC NGHIỆM: night.json, clips/metrics.json, clips/signs.csv] <br>[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Đo trên i5-10300H, Windows 11. Chưa đo trên Raspberry Pi 4 hoặc CCTV thực địa.</footer>
</main><script>
const $=s=>document.getElementById(s),d=/*DATA*/,names=['Mục 16','Chỉ sửa thời gian','Thời gian + quét lại'],runs=[d.n.before,d.n.time_only,d.n.recovery];
const fmt=(x,n=2)=>x.toFixed(n).replace('.',','),state=t=>t.coast?'X':t.state==='CONFIRMED'?'C':'S';
const labels={X:'Hộp tạm',C:'Xác nhận thật',S:'Nghi vấn'};
function row(a){return '<tr>'+a.map(v=>'<td>'+v+'</td>').join('')+'</tr>'}
$('cards').innerHTML=runs.map((r,i)=>'<article><b>'+names[i]+'</b><strong>'+r.confirmed+' / '+r.eligible+'</strong>lượt xác nhận thật</article>').join('');
$('timeline').innerHTML='<div class="line"><i>Khung nguồn</i>'+runs[0].points.slice(6).map(t=>'<span>'+t.frame+'</span>').join('')+'<b>Tổng</b></div>'+
runs.map((r,i)=>'<div class="line"><i>'+names[i]+'</i>'+r.points.slice(6).map((t,j)=>'<button data-j="'+(j+6)+'" class="'+state(t)+'" aria-label="'+names[i]+', khung '+t.frame+', '+labels[state(t)]+'">'+(t.coast?'×':state(t))+'</button>').join('')+'<b>'+r.confirmed+'/14</b></div>').join('');
function draw(){
 const j=+$('step').value, f=runs[0].points[j].frame;
 $('selection').textContent='Khung '+f+' · '+fmt((f-1)/24,1)+' giây';
 document.querySelectorAll('button').forEach(b=>b.classList.toggle('on',+b.dataset.j===j));
 $('points').innerHTML=runs.map((r,i)=>{const t=r.points[j];return row([names[i],(i===2&&r.repeats[0].scans.includes(f)?960:640)+' px',t.raw_conf.length?fmt(Math.max(...t.raw_conf),4):'—',fmt(t.observed,1)+' s',labels[state(t)]])}).join('');
}
document.querySelectorAll('button').forEach(b=>b.onclick=()=>{$('step').value=b.dataset.j;draw()});
$('step').oninput=draw;draw();
$('finding').textContent='Hai lượt quét 960 px tại khung '+runs[2].repeats[0].scans.join(' và ')+' giúp giảm chuỗi dài nhất thiếu xác nhận thật từ '+runs[0].longest_without_confirmation+' xuống '+runs[2].longest_without_confirmation+' lượt. Số lần gián đoạn tăng từ '+runs[0].drops+' lên '+runs[2].drops+'.';
$('metrics').innerHTML=['default','full11','edge'].map((k,i)=>{const m=d.m[k];return row([['Toàn khung · skip 2','Toàn khung · skip 11','Cắt ROI · skip 11'][i],m.tp+'/16',m.fp,m.repeats,m.unmatched,m.images])}).join('');
$('cost').textContent='Trung vị thời gian bám 20 lượt trên video 05 tăng từ '+fmt(runs[1].median_wall_ms/1000,3)+' lên '+fmt(runs[2].median_wall_ms/1000,3)+' giây. Mỗi phương án đo 6 lần, không tính đọc video và ghi hồ sơ.';
</script></html>"""


def build(folder):
    def load(name):
        return json.loads((folder / name).read_text(encoding="utf8"))
    data = json.dumps(dict(n=load("night.json"), m=load("clips/metrics.json")), allow_nan=False)
    (folder / "report.html").write_text(PAGE.replace("/*DATA*/", data.replace("<", "\\u003c")), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE)
    build(parser.parse_args().out)
