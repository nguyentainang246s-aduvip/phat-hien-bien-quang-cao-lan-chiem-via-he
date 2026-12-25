"""Create an isolated v15 export. Refuse to replace an existing edition."""
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_STORED
from split import HERE, BASE, OLD, DATA, readcsv, save, check, inputs, sha, labelpath, labels

NAME='v15_grouped'
CLASS='bien-quang-cao'
LOCK='f5d41220f368667a01551c9bd50b7e3abb5483ead0b403f88c073e93e2667cef'
FIT='train: train/images\nval: valid/images\nnc: 1\nnames:\n  0: bien-quang-cao\n'
PARTS={'fit':('train','valid','data.yaml'),'test':('test','final.yaml'),
       'reserve':('reserve',)}

def mirrored(raw):
    rows=['0 '+' '.join(format(v,'f') for v in (1-x,y,w,h))+'\n' for x,y,w,h in labels(raw)]
    return ''.join(rows).encode()

def coco(root,subset,rows):
    images,boxes=[],[]
    for r in rows:
        w,h=r['width'],r['height']
        idx=int(r['a_id'])*2+1+int(r['kind']=='B')
        images.append(dict(id=idx,width=w,height=h,file_name=r['file'],
                           source_id=r['group']))
        for x,y,bw,bh in labels((root/subset/'labels'/Path(r['file']).with_suffix('.txt')).read_bytes()):
            l,t=max(0.,float((x-bw/2)*w)),max(0.,float((y-bh/2)*h))
            width=min(w-l,float(bw*w))
            height=min(h-t,float(bh*h))
            boxes.append(dict(id=len(boxes)+1,image_id=idx,category_id=1,iscrowd=0,
                              bbox=[l,t,width,height],area=width*height))
    result=dict(info=dict(description=NAME),images=images,annotations=boxes,
                categories=[dict(id=1,name=CLASS)])
    (root/subset/'instances.json').write_bytes(json.dumps(result,separators=(',',':')).encode())

def build(target=DATA):
    a,b=inputs()
    assignment=HERE/'assignment.csv'
    check(sha(assignment.read_bytes().replace(b'\r\n',b'\n'))==LOCK,'unexpected assignment')
    plans=readcsv(assignment)
    root=target/NAME
    archives={key:target/f'{NAME}_{key}.zip' for key in PARTS}
    check(not any(p.exists() for p in [root,*archives.values()]),'choose a new empty output directory')
    root.mkdir(parents=True)
    (root/'.gitignore').write_bytes(b'*\n')
    (root/'data.yaml').write_bytes(FIT.encode())
    (root/'final.yaml').write_bytes((FIT+'test: test/images\n').encode())
    rows=[]
    for item in plans:
        i=item['a_id']
        r=a[i]
        p=b.get(i)
        raw=labelpath(r).read_bytes()
        check(sha(raw)==r['new_label_sha256'],i)
        for kind in ['A','B'] if p else ['A']:
            part=item['split']
            variant=kind=='B'
            reserve=variant and part!='train'
            subset='reserve/'+part if reserve else part
            flip=variant and p['flip']=='1'
            img=OLD/p['b'] if variant else BASE/r['split']/'images'/r['filename']
            data=img.read_bytes()
            digest=p['b_sha'] if variant else r['image_sha256']
            check(sha(data)==digest,img)
            lab=mirrored(raw) if flip else raw
            stem=kind+i.zfill(5)
            for sub,name,blob in [('images',stem+'.jpg',data),('labels',stem+'.txt',lab)]:
                folder=root/subset/sub
                folder.mkdir(exist_ok=True,parents=True)
                with (folder/name).open('xb') as f:
                    f.write(blob)
            rows.append(dict(file=stem+'.jpg',a_id=i,kind=kind,old=r['split'],group=item['group'],
                             subset=subset,flip=int(flip),source_file=img.name,width=int(r['width']),
                             height=int(r['height']),boxes=int(r['new_n']),image_sha256=digest,
                             label_sha256=sha(lab)))
    save(HERE/'manifest_v15.csv',rows)
    for part in sorted(set(r['subset'] for r in rows)):
        records=[r for r in rows if r['subset']==part]
        save(root/part/'manifest.csv',records)
        if not part.startswith('reserve/'):
            coco(root,part,records)
        print(part,len(records),sum(r['boxes'] for r in records),sum(not r['boxes'] for r in records))
    sums=[]
    for key,folders in PARTS.items():
        path=archives[key]
        with ZipFile(path,'x',compression=ZIP_STORED) as z:
            for file in sorted(root.rglob('*'),key=lambda f:f.as_posix()):
                if not file.is_file() or file.relative_to(root).parts[0] not in folders:
                    continue
                info=ZipInfo(file.relative_to(target).as_posix())
                info.create_system=3
                info.external_attr=0o100644 << 16
                z.writestr(info,file.read_bytes())
        import hashlib
        with path.open('rb') as f:
            sums.append(hashlib.file_digest(f,'sha256').hexdigest()+'  '+path.name)
    (HERE/'SHA256SUMS').write_bytes(('\n'.join(sums)+'\n').encode())

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=DATA)
    build(parser.parse_args().output)
