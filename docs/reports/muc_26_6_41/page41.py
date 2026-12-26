"""Generate a self-contained, local-only visual review handout from 3 flagged pairs."""
import base64
import io
from PIL import Image,ImageOps
from verify41 import audit
from audit41 import *


def preview(path):
    with Image.open(path) as pic:
        a=ImageOps.exif_transpose(pic).convert('RGB')
        a.thumbnail((1050,650))
        stream=io.BytesIO()
        a.save(stream,format='JPEG',quality=92)
        return 'data:image/jpeg;base64,'+base64.b64encode(stream.getvalue()).decode('ascii')


def main():
    audit()
    m={r['file']:r for r in rows(REPORT/'manifest.csv')}
    detail=rows(HERE/'detail.csv')
    cases=read(META)['cases']
    items=[
        ('videotesst2','A00407.jpg','Biển Cơm cháo – Phở – Lươn cạnh biển Hoa tươi, bảng đen phía sau và tán cây bên phải. Các xe và phần đường khác nhau.'),
        ('video_test3','A01936.jpg','Cụm Chăn – Ga – Gối – Đệm, Sofa giá rẻ, bảng Tổng đại lý đệm, mặt tiền và hộp màu xanh. Góc nhìn và khoảng cách khác nhau.'),
        ('video_test','A02446.jpg','Biển Tóc cạnh đường, bảng Cơm và mái hiên xanh. Ảnh test là cảnh ban ngày, video mô phỏng buổi tối. Đối chiếu thêm A02445 trong cùng nhóm.')
    ]
    html="""<!doctype html><html lang="vi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Đối chiếu nguồn cảnh | 26.6.41</title>
<style>
body{margin:auto;max-width:1120px;color:#142c38;background:#f5f7f8;font:16px/1.5 Arial;padding:20px}
header,section,footer{background:white;padding:20px 26px;margin:16px 0;border:1px solid #d7e0e3;border-radius:10px}
h1,h2,p{margin:6px 0}h1{font-size:27px}h2{font-size:20px}small,b{color:#00685e}
.row{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:16px 0}
figure{margin:0}img{width:100%;display:block;object-fit:contain;background:#142c38;aspect-ratio:16/9}
figcaption{font-size:14px;margin-top:6px}section{break-inside:avoid}
@media(max-width:720px){.row{grid-template-columns:1fr}body{padding:4px}}
@media print{body{padding:0;font-size:12px}section,header,footer{padding:10px;margin:6px 0}}</style>
<header><small>DATN20224083 &nbsp; / &nbsp; 26.6.41 &nbsp; / &nbsp; v15_1_final</small>
<h1>Ba video có dấu hiệu chung nguồn cảnh</h1>
<p>Hai video liên quan đến ảnh huấn luyện. Một video liên quan đến ảnh test. Cả sáu video có nhãn đều đã được dùng khi phát triển thuật toán.</p></header>"""
    for scene,key,note in items:
        r=next(t for t in detail if t['scene']==scene and t['id']==key)
        check(r['mirror']=='0','orientation')
        video=Path(cases[scene]['video']).name
        html+=f"""<section><b>{r['subset'].upper()} · Nhóm {r['group']}</b><h2>{video}</h2>
<div class="row"><figure><img alt="Khung hình đầu tiên" src="{preview(CACHE/(scene+'_1.png'))}">
<figcaption>Khung 1 · {video}</figcaption></figure>
<figure><img alt="Ảnh đối chiếu" src="{preview(image(m[key]))}">
<figcaption>{key} · {r['inliers']} điểm khớp qua RANSAC</figcaption></figure></div><p>{note}</p></section>"""
    html+="""<footer><b>Cách đọc</b>
<p>Hai ảnh mỗi hàng giữ hướng gốc. Số điểm khớp được đo với chiều rộng 1.024 px, bỏ dải chữ trên và dưới. Điểm khớp không phải xác suất. Các cặp cho thấy nội dung liên quan, chưa xác định được tệp gốc hay chiều tạo ảnh.</p>
<p>Giữ nguyên kết quả phát triển. Không dùng bộ video này để ước lượng hiệu quả trên cảnh độc lập.</p></footer></html>"""
    (CACHE/'doi_chieu_26_6_41.html').write_text(html,encoding='utf8')


if __name__=='__main__':
    main()
