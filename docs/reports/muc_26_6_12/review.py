"""Build an offline comparison using original frame 73 and per-step stage presence."""
from pathlib import Path
from base64 import b64encode
from html import escape
import csv
import cv2
from audit import D, P, GT, read, check, sha256

HEAD = """<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>26.6.12 · Đối chiếu từng biển</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#eef2f4;color:#142d37;font:16px/1.55 Arial,sans-serif}
main{max-width:1060px;padding:18px;margin:auto}h1,h2,p{margin:.45em 0}h1{line-height:1.2}
header,article{padding:21px;margin:14px 0;border:1px solid #cbd8df;background:white;border-radius:12px}
header{background:#112f39;color:#fff}small{letter-spacing:.06em}nav{display:flex;gap:6px;flex-wrap:wrap}
a{color:#07595e;text-decoration:none;border-radius:4px;padding:4px 8px;background:#dbeeed}
section{display:grid;grid-template-columns:34% 1fr;gap:22px;align-items:start}
svg{width:100%;display:block}figure{margin:0}figcaption,footer{font-size:14px;color:#456}h2{font-size:20px}
.row{display:grid;grid-template-columns:94px 1fr 28px;align-items:center;gap:6px;font-size:14px}
.grid{display:flex;gap:1px;background:#eef2f4;height:15px}.grid i{flex:1}.grid i:nth-child(8n){border-right:1px solid #899}
b{font-variant-numeric:tabular-nums}.bad{color:#9a350f}.good{color:#006259}details{margin:10px 0}summary{cursor:pointer}
@media(max-width:740px){section{display:block}figure{max-width:360px}article{padding:12px}.grid{gap:0}}
@media print{article{break-inside:avoid}.grid{print-color-adjust:exact}nav{display:none}}
</style><main id="top"><header><small>DATN20224083　/　26.6.12　/　6 VIDEO MÔ PHỎNG</small>
<h1>Biển bị mất ở bước nào?</h1><p>Toàn khung · Demo 40 đúng, 1 dư, 3 sót　/　B_26n 35 đúng, 0 dư, 8 sót</p>
<p>Ảnh minh họa tại 3 giây. Mỗi dòng có 80 ô theo thời gian, mỗi giây 8 ô. Ô màu ghi nhận có dữ liệu ở bước tương ứng. Rê chuột lên ô để đọc thời điểm.</p></header>"""
REASONS = dict(TIME='Thiếu thời gian', DENSITY='Thiếu mật độ', CONF='Điểm trung bình thấp',
               NO_BOX_AT_030='Không có hộp khớp',NO_ACCEPTED_SAMPLE='Không có mẫu được tính',
               OK='Đã cảnh báo đúng',EXTRA='Cảnh báo dư')


def table(name):
    return list(csv.DictReader((D/name).read_text(encoding='utf-8-sig').splitlines()))


def chart(r, frames):
    steps = [v for v in frames if (v['ref'],v['model'],v['mode'])==(r['ref'],r['model'],r['mode'])]
    check(len(steps)==80,r)
    ok = 'good' if r['result']=='TP' else 'bad'
    extra = ''
    if r['gate']=='CONF':
        extra = f" · điểm tốt nhất khi đủ điều kiện {float(r['peak_ready_mean']):.3f}"
    if r['gate']=='DENSITY':
        extra = f" · tối đa {r['best_density_after_3s']}/25 khi đủ 3 giây"
    if r['alert_s']:
        extra = f" · báo lúc {r['alert_s']} s"
    text = f"""<p><b>{r['model']} · <span class="{ok}">{REASONS[r['gate']]}</span></b><br>
    Tích lũy tối đa {r['seconds']} s{extra}</p>"""
    for key,label,color in [('raw_max','Detector','#2c678c'),('byte_max','ByteTrack','#7853a2'),
                            ('added','Mẫu hợp lệ','#108377'),('ready','Đủ 2 điều kiện','#c26818')]:
        bars = []
        count = 0
        for v in steps:
            active = v[key]!='' if key.endswith('_max') else v[key]=='1'
            count += active
            hint = 'có' if active else 'không'
            if active and key.endswith('_max'):
                hint = f"{float(v[key]):.3f}"
            bars.append(f"""<i title="{v['t']} s · {hint}" style="background:{color if active else 'transparent'}"></i>""")
        text += f'<div class="row">{label}<div class="grid">{"".join(bars)}</div><b>{count}</b></div>'
    return text


def photo(source, rect, extra):
    # Decode sequentially to the same 1-based frame as the alert, without resizing.
    check(sha256(Path(source['video']).read_bytes()).hexdigest()==source['sha'], source)
    check(sha256(Path(source['roi']).read_bytes()).hexdigest()==source['roi_sha'], source)
    cap = cv2.VideoCapture(source['video'])
    for _ in range(73):
        ok, frame = cap.read()
        check(ok, source)
    cap.release()
    x,y,u,v = rect
    w,h = 246,180
    a,b = max(0,(x+u-w)//2),max(0,(y+v-h)//2)
    ok, buf = cv2.imencode('.png',frame[b:b+h,a:a+w])
    check(ok and frame.shape[:2]==(720,1280),source)
    uri = b64encode(buf).decode()
    paths = ''
    for poly in read(Path(source['roi']))['polygons']:
        points = ' '.join(f'{i-a},{j-b}' for i,j in poly)
        paths += f'<polygon points="{points}" fill="none" stroke="#00ffef" stroke-dasharray="5 3"/>'
    caption = 'Hộp cảnh báo' if extra else 'Hộp nhãn v1.1'
    return f"""<figure><svg viewBox="0 0 {w} {h}" role="img" aria-label="{caption}">
    <image href="data:image/png;base64,{uri}" width="{w}" height="{h}"/>{paths}
    <rect x="{x-a}" y="{y-b}" width="{u-x}" height="{v-y}" stroke="#ffbf00" stroke-width="1.5" fill="none"/>
    </svg><figcaption>{caption} màu vàng · biên ROI nét đứt xanh khi nằm trong ảnh.</figcaption></figure>"""


def main():
    cases, frames = table('cases.csv'),table('frames.csv')
    sources = read(P/'results.json')['inputs']['cases']
    gt = {o['object_id']:o for o in read(GT)['ground_truth_items']}
    targets = ['V1_OBJ_6','V3_OBJ_16','V3_OBJ_17','UNMATCHED_videotest6_T11',
               'V4_OBJ_4','V4_OBJ_5','V6_OBJ_5','V6_OBJ_11','V6_OBJ_14']
    html = HEAD + '<nav>'+''.join(f'<a href="#{k}">{k if k in gt else "FP video 6"}</a>' for k in targets)+'</nav>'
    html += '<p>Hai điều kiện gồm 3 giây tích lũy và ít nhất 19/25 lượt hợp lệ. Sau đó hệ thống còn xét độ tĩnh và điểm trung bình. Ảnh chỉ minh họa vị trí, kể cả khi detector mất biển ở khung này.</p>'
    for ref in targets:
        group = [r for r in cases if r['ref']==ref]
        r = group[0]
        pic = photo(sources[r['video']],list(map(int,r['box'].split())),ref not in gt)
        title = ref+' · '+escape(gt[ref]['description']) if ref in gt else 'Video 6 · Cảnh báo dư của Demo · ID 11'
        note = escape(gt[ref]['justification']) if ref in gt else 'Khung 73 · giao ROI 74,8% · điểm trung bình 0,542. Không thấy rõ chân đế riêng trên hè. Giữ FP theo nhãn đã khóa.'
        html += f'<article id="{ref}"><h2>{title}</h2><section><div>{pic}<p>{note}</p></div><div>'
        for mode in ('full','crop'):
            subset = [a for a in group if a['mode']==mode]
            graphs = ''.join(chart(a,frames) for a in sorted(subset,key=lambda x:x['model']!='demo'))
            if mode=='full':
                html += graphs
            elif subset:
                html += '<details><summary>Đối chiếu khi cắt ROI</summary>'+graphs+'</details>'
        html += '</div></section><a href="#top">Lên đầu</a></article>'
    html += """<footer>Detector và ByteTrack được đếm theo vị trí với IoU ≥ 0,30. Hai dòng sau theo ID đã ghép.
    Cắt ROI còn phát sinh một cảnh báo dư ở video 5 cho mỗi mô hình. Xem toàn bộ 39 đối chiếu trong <a href="cases.csv">cases.csv</a>.</footer></main></html>"""
    (D/'doi_chieu.html').write_text(html,encoding='utf8')


if __name__=='__main__':
    main()
