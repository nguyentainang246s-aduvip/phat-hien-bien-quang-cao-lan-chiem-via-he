"""Local visual evidence only. The output uses the pixels of the audited data."""
from regions41 import *
from PIL import Image, ImageDraw, ImageOps


def panel(name,records,cell=(270,153),cols=2):
    w,h=cell
    result=Image.new('RGB',(cols*(w*2+10),((len(records)+cols-1)//cols)*(h+26)),'white')
    pen=ImageDraw.Draw(result)
    for i,(title,a,b) in enumerate(records):
        left=(i%cols)*(w*2+10)
        top=(i//cols)*(h+26)
        pen.text((left+3,top+3),title,fill='black')
        for offset,item in enumerate((a,b)):
            im=ImageOps.contain(Image.fromarray(cv.cvtColor(item,cv.COLOR_BGR2RGB)),(w-2,h))
            result.paste(im,(left+w*offset+(w-im.width)//2,top+19+(h-im.height)//2))
    result.save(CACHE/(name+'.jpg'),quality=91)


def review():
    paths={r['alias']:Path(r['path']) for r in rows(CACHE/'paths.csv')}
    files=rows(HERE/'stills.csv')
    panel('sources',[(f"{r['scene']} / {r['alias']} / {r['inliers']} inliers",
                      get(CACHE/(r['scene']+'_1.png')),decode(paths[r['alias']])) for r in files])
    near=rows(HERE/'regions.csv')
    best={}
    for r in sorted(near,key=lambda t:-float(t['cosine'])):
        best.setdefault(r['object'] if r['object']!='scene' else r['scene'],r)
    panels=[('signs',[r for r in best.values() if r['object']!='scene'],(131,102),5),
            ('scenes',[r for r in best.values() if r['object']=='scene'],(256,144),2),
            ('structural',sorted(near,key=lambda r:-float(r['ssim']))[:20],(131,102),5)]
    for name,items,size,count in panels:
        panel(name,[(f"{r['scene']} {r['object']} {r['id']} {float(r['cosine']):.3f}",*pair(r))
                    for r in items],size,count)
    if not (HERE/'geometry.csv').exists():
        return
    candidates=[r for r in rows(HERE/'geometry.csv') if r['subset']!='candidate']
    selected={}
    for key in ['inliers','ssim']:
        for r in sorted(candidates,key=lambda r:-float(r[key]))[:12]:
            selected[r['scene'],r['id']]=r
    items=[]
    for (s,i),r in selected.items():
        a=get(CACHE/f"{s}_{r['keyframe']}.png")
        items.append((f"{s} {i} / {r['inliers']} inliers / SSIM {r['ssim']}",
                      cv.flip(a,1) if int(r['mirror']) else a,get(image(manifest[i]))))
    panel('geometry',items,(226,126),2)


if __name__=='__main__':
    review()
