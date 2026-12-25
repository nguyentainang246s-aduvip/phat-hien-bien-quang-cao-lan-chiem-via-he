"""Check against local archives, report source coverage, render read-only local photo pairs."""
from scan import D, BASE, OLD, MID, NEW, MF, R, rows, save, sha, check, table, yaml
from zipfile import ZipFile
from hashlib import sha256
from pathlib import Path
from html import escape
from urllib.parse import quote


def coverage(records):
    out=[]
    for v in [OLD,MID,NEW]:
        tr=[r for r in records if r['version']==v and r['split']=='train']
        va=[r for r in records if r['version']==v and r['split']=='valid']
        groups={r['extended_group'] for r in tr}
        source={r['source'] for r in tr if r['source']}
        small={r['extended_group'] for r in tr if int(r['lt16_at960'])}
        valid={r['extended_group'] for r in va}
        files={r['sha'] for r in tr}
        test=[r for r in rows(MF) if r['action']=='keep' and r['split']=='test']
        out.append(dict(version=v,train_groups=len(groups),small_groups_at960=len(small),
                        same_bytes=sum(r['sha'] in files for r in va),shared_groups=len(groups&valid),
                        related_valid=sum(r['extended_group'] in groups for r in va),
                        test_manifest_shared=len({r['source_id'] for r in test}&source),
                        test_manifest_links=sum(r['source_id'] in source for r in test),
                        test_manifest_exact=sum(r['image_sha256'] in files for r in test)))
    table('coverage.csv',out)
    assets={}
    for v in [OLD,NEW]:
        path=BASE/(v+'.zip')
        assets[v]=dict(sha256=sha(path),checked=0)
        with ZipFile(path) as z:
            for r in records:
                if r['version']!=v:
                    continue
                for name,key in [('images/'+r['name'],'sha'),('labels/'+Path(r['name']).stem+'.txt','label')]:
                    member=r['split']+'/'+name
                    check(sha256(z.read(member)).hexdigest()==r[key],member)
                    assets[v]['checked']+=1
    check(assets[NEW]['sha256']==yaml.safe_load((R/'muc_26_3/protocol.yaml').read_bytes())['dataset']['sha256'],'frozen archive')
    save('archives.json',assets)
    print(assets)


def render():
    pairs=rows(D/'cross_pairs.csv')
    text="""<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>26.6.13 · Đối chiếu ảnh cùng cảnh</title><style>
body{max-width:1120px;margin:auto;padding:24px;background:#f2f5f6;color:#14333f;font:17px/1.5 Arial,sans-serif}
section{background:white;padding:18px;margin:20px 0;border:1px solid #d3dfe1;border-radius:12px}
div{display:grid;gap:16px;grid-template-columns:1fr 1fr}figure{margin:0;min-width:0}
img{width:100%;display:block}figcaption{font-size:13px;overflow-wrap:anywhere}
h2{font-size:19px;margin-top:0;color:#125e59}a{color:#09545c}
@media(max-width:740px){div{grid-template-columns:1fr}}@media print{section{break-inside:avoid}}</style>
<h1>Sáu cặp ảnh cần lưu ý</h1>
<p>Train v13_clean và valid v14_final · 6 cặp, 3 ảnh valid riêng biệt. Cả 6 ảnh train dưới đây đã được loại khỏi train v14_final.
Mở ảnh để xem kích thước gốc. Các ảnh hiển thị nguyên hướng, kể cả khi so khớp bằng phép lật.</p>
<p>Hệ số tương quan ảnh xám (NCC) giúp phát hiện bố cục gần nhau. Kiểm tra theo nhóm nguồn còn đánh dấu 33 ảnh valid khác.
NCC cao tự nó chưa xác nhận hai ảnh cùng camera.</p>"""
    for i,r in enumerate(pairs,1):
        flip='so sau khi lật ngang' if int(r['flip']) else 'cùng hướng'
        text+=f"<section><h2>Cặp {i:02d} · NCC {r['ncc']} · {flip}</h2><div>"
        for v,k in [(OLD,'train'),(NEW,'valid')]:
            image=BASE/v/k/'images'/r[k]
            check(image.exists(),image)
            url='../../../data/datasets/'+quote(image.relative_to(BASE).as_posix())
            text+=f'<figure><b>{k} · {v}</b><a href="{url}"><img alt="{k} {i}" src="{url}"></a><figcaption>{escape(r[k])}</figcaption></figure>'
        text+='</div></section>'
    (D/'pairs.html').write_text(text+'<a href="README.md">Báo cáo kiểm toán</a></html>',encoding='utf8')


if __name__=='__main__':
    coverage(rows(D/'inventory.csv'))
    render()
