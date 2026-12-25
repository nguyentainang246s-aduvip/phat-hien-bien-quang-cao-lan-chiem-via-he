"""Static, local before/after view. No embedded dataset or network calls."""
from plan import HERE, PRIOR, DATA, NAME, readcsv, labels, check
from html import escape
import re
old={r['file']:r for r in readcsv(PRIOR/'manifest_v15.csv')}
new={r['file']:r for r in readcsv(HERE/'manifest.csv')}
changes=readcsv(HERE/'changes.csv')
out=['''<!doctype html><html lang="vi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Đối chiếu v15.1</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#eff3f3;font:16px/1.5 system-ui;color:#162f35}
header{background:#12313b;color:white;padding:24px 5%}h1,h2,p{margin:5px 0}
small{color:#8ee8d0;font-weight:bold;letter-spacing:2px}
nav{position:sticky;top:0;z-index:1;padding:10px 5%;background:white;border-bottom:1px solid #a5baba}
main{width:94%;max-width:1440px;margin:auto}section{background:white;padding:16px;border-radius:10px;margin:16px 0;scroll-margin-top:96px}
h2{font-size:18px}article{display:grid;grid-template-columns:1fr 1fr;gap:10px}
figure{margin:0}figcaption{padding:7px 10px;background:#1c3a41;color:white}a{color:#126458}
figure a{position:relative;display:block}img{width:100%;display:block}
svg{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}
body:has(#hide:checked) svg{display:none}body:has(#only:checked) .variant{display:none}
@media(max-width:780px){article{grid-template-columns:1fr}}
</style>
<header><small>DATN20224083 · 26.6.22.2</small><h1>Đối chiếu nhãn v15.1</h1>
<p>23 ảnh đại diện và 13 biến thể. Khung cam nét đứt đã bỏ, xanh lá được bổ sung, xanh ngọc giữ nguyên.</p></header>
<nav><label><input type="checkbox" id="hide"> Ẩn khung</label> &nbsp;
<label><input type="checkbox" id="only"> Chỉ ảnh A</label> &nbsp;
<a href="#A01569">Hớt tóc nam</a> · <a href="#A01076">Quang Nhung</a> · <a href="#A02457">Máy tính</a> · <a href="#">Đầu trang</a></nav>
<main><p>Chọn ảnh để mở JPEG. Tên tập hiển thị theo từng phiên bản. Có thể dùng Ctrl+F để tìm mã ảnh.</p>''']
def frame(k,versions,title,folder,remove,add):
    r=versions[k]
    src=DATA/folder/r['subset']/'images'/k
    path='../../../'+src.relative_to(DATA.parents[1]).as_posix()
    check((HERE/path).resolve()==src.resolve() and src.exists(),k)
    lab=src.parent.parent/'labels'/src.with_suffix('.txt').name
    b=list(labels(lab.read_bytes()))
    rect=[]
    for j,(x,y,w,h) in enumerate(b,1):
        color='#ff7012' if j in remove else '#51ff59' if add and j==len(b) else '#00e0e4'
        dash='stroke-dasharray="6 3"' if j in remove else ''
        rect.append(f'<rect x="{(x-w/2)*1000}" y="{(y-h/2)*1000}" width="{w*1000}" height="{h*1000}" fill="none" stroke="{color}" vector-effect="non-scaling-stroke" stroke-width="2" {dash}/>')
    return f'<figure><figcaption>{title} · {r["subset"]} · {len(b)} khung</figcaption><a href="{path}" target="_blank" rel="noopener"><img width="{r["width"]}" style="aspect-ratio:{r["width"]}/{r["height"]}" loading="lazy" src="{path}" alt="{k}"><svg viewBox="0 0 1000 1000" preserveAspectRatio="none">{"".join(rect)}</svg></a></figure>'
for row in changes:
    for k in [row['file'],row['variant']]:
        if not k:continue
        drop=list(map(int,row['remove'].split()))
        add=bool(row['add_xyxy'])
        msg='Thêm biển đứng Hớt tóc nam' if add else 'Bỏ khung phía trên · dòng '+escape(row['remove'])
        out.append(f'<section id="{k[:-4]}" class="{"variant" if k.startswith("B") else "base"}"><h2>{k} · {msg}</h2><article>')
        out.append(frame(k,old,'Trước','v15_grouped',drop,False))
        out.append(frame(k,new,'Sau',NAME,[],add))
        out.append('</article></section>')
out.append('</main></html>')
html='\n'.join(out)
check(html.count('<section ')==36 and html.count('<img ')==72 and html.count('<svg ')==72,'review')
(HERE/'review.html').write_text(html,encoding='utf8')
print('36 label comparisons, 72 image paths checked')
