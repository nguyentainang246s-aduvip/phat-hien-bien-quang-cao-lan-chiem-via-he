"""Read-only data audit. Run with Python 3.10+, numpy, opencv-python, Pillow."""
import csv
import hashlib
import io
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent
DATA = OUT.parents[2] / "data/datasets"
PREV = OUT.parent / "muc_26_6_13"
MAN = OUT.parent / "kiem_toan_v13_7/manifest.csv"
PROTO = OUT.parent / "muc_26_6_15/protocol_D.yaml"
OLD, MID, FINAL = "v13_clean", "v13_7", "v14_final"
cv2.setNumThreads(1)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def require(ok, what):
    if not ok:
        raise ValueError(what)


def read(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(name, items):
    with (OUT / name).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(items[0]))
        w.writeheader()
        w.writerows(items)


def labels(raw):
    boxes = []
    for line in raw.decode("utf-8-sig").splitlines():
        if line.strip():
            c, x, y, w, h = map(float, line.split())
            require(c == 0 and w > 0 and h > 0, line)
            boxes.append((x-w/2, y-h/2, x+w/2, y+h/2))
    return boxes


def geometry(a, b, flip):
    # Minimum IoU over one-to-one matches, large overlaps first.
    if len(a) != len(b):
        return -1
    rest = list(b)
    low = 1.
    for x, y, u, v in a:
        if flip:
            x, u = 1-u, 1-x
        def overlap(box):
            l, t, r, s = box
            area = max(0, min(u, r)-max(x, l))*max(0, min(v, s)-max(y, t))
            return area / ((u-x)*(v-y)+(r-l)*(s-t)-area)
        match = max(rest, key=overlap)
        low = min(low, overlap(match))
        rest.remove(match)
    return low


def checked_data(inv):
    lab, hist, pixels = {}, {}, []
    for ver in (OLD, MID, FINAL):
        for split in ("train", "valid"):
            here = DATA / ver / split
            index = {r["name"]: r for r in inv if r["version"] == ver and r["split"] == split}
            require(set(index) == {p.name for p in (here/"images").glob("*") if p.is_file()}, here)
            require({Path(n).stem for n in index} == {p.stem for p in (here/"labels").glob("*.txt")}, here)
            for n, rec in index.items():
                raw = (here/"images"/n).read_bytes()
                text = (here/"labels"/(Path(n).stem+".txt")).read_bytes()
                require(sha(raw) == rec["sha"] and sha(text) == rec["label"], n)
                boxes = labels(text)
                require(len(boxes) == int(rec["boxes"]), n)
                lab[ver, split, n] = boxes
                if ver == OLD:
                    img = decode(raw)
                    with Image.open(io.BytesIO(raw)) as photo:
                        exif = photo.getexif()
                        ori = exif.get(274, "")
                        q = sha(str(getattr(photo, "quantization", None)).encode())
                        require(ori in ("", 1), n)
                        pixels.append(dict(split=split, name=n, byte_hash=rec["sha"],
                                           pixel_hash=sha(img.tobytes()), mirror_hash=sha(cv2.flip(img,1).tobytes()),
                                           exif_entries=len(exif), orientation=ori, qtable=q, action=rec["action"]))
            hist[ver+"_"+split] = len(index)
            print(ver, split, len(index), flush=True)
    return lab, hist, pixels


def decode(raw):
    return cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)


def detail(im):
    # Same native crop for both members. Normalize by local luminance std.
    sd = cv2.meanStdDev(im)[1].item()
    if sd < 8 or min(im.shape) < 10:
        return None
    lap = cv2.Laplacian(im, cv2.CV_32F)[1:-1,1:-1]
    dx = cv2.Sobel(im, cv2.CV_32F, 1, 0)[1:-1,1:-1]
    dy = cv2.Sobel(im, cv2.CV_32F, 0, 1)[1:-1,1:-1]
    l = cv2.norm(lap) / math.sqrt(lap.size) / sd
    g = math.hypot(cv2.norm(dx), cv2.norm(dy)) / math.sqrt(dx.size) / sd
    return (l, g) if min(l, g) > 1e-6 else None


def ratios(a, b):
    x, y = detail(a), detail(b)
    return (y[0]/x[0], y[1]/x[1]) if x and y else (None, None)


def flag(l, g, tol=.2):
    if l is None:
        return "unscored"
    if l >= 1+tol and g >= 1+tol/2:
        return "B"
    if l <= 1/(1+tol) and g <= 1/(1+tol/2):
        return "A"
    return "unclear"


def rounded(x):
    return round(float(x), 6) if x is not None else None


def extreme(t):
    return float((cv2.countNonZero(cv2.inRange(t, 0, 5))+cv2.countNonZero(cv2.inRange(t, 250, 255)))/t.size)


def examine(a, b, lab, links, cross):
    split = a["split"]
    n, m = a["filename"], b["filename"]
    require(split == b["split"] and split in ("train", "valid"), (n,m))
    require(a["source_id"] == b["source_id"] and n.split(".rf.")[0] == m.split(".rf.")[0], n)
    flip = int(b["action"] == "twin_flip")
    kept = int(a["action"] == "keep")
    ref = FINAL if kept else MID
    here = DATA/OLD/split/"images"
    x, y = (decode((here/name).read_bytes()) for name in (n,m))
    h,w = x.shape[:2]
    require(x.shape == y.shape and (w,h) == (int(a["width"]),int(a["height"])), n)
    equal = int(np.array_equal(x,y))
    if flip:
        y = cv2.flip(y,1)
    same = int(np.array_equal(x,y))
    x,y = (cv2.cvtColor(t, cv2.COLOR_BGR2GRAY) for t in (x,y))
    p,q = (cv2.resize(t,(256,160),interpolation=cv2.INTER_AREA) for t in (x,y))
    ncc = lambda z: float(np.corrcoef(p.ravel(),z.ravel())[0,1])
    corr, alt = ncc(q), ncc(q[:,::-1])
    iou = lambda ver: geometry(lab[ver,split,n],lab[ver,split,m],flip)
    require(corr >= .84999 and corr >= alt and iou(MID) > .999, (n, corr,alt,iou(MID)))
    require((FINAL,split,m) not in lab and ((FINAL,split,n) in lab) == bool(kept), m)
    l, g = ratios(x,y)
    key = a["id"]
    rois, results = [], []
    for j,(x1,y1,x2,y2) in enumerate(lab[ref,split,n],1):
        side = min((x2-x1)*w,(y2-y1)*h)
        u,v,r,s = max(0,math.floor(x1*w)),max(0,math.floor(y1*h)),min(w,math.ceil(x2*w)),min(h,math.ceil(y2*h))
        t1,t2 = x[v:s,u:r],y[v:s,u:r]
        ll,gg = ratios(t1,t2)
        if ll is not None:
            results.append((ll,gg))
        rois.append(dict(id=key,split=split,kept=kept,ref=ref,box=j,x=u,y=v,width=r-u,height=s-v,
                         side=rounded(side),at640=rounded(side*640/max(w,h)),at960=rounded(side*960/max(w,h)),
                         small640=int(side*640/max(w,h)<16),small960=int(side*960/max(w,h)<16),
                         edge_A=rounded(extreme(t1)),edge_B=rounded(extreme(t2)),
                         luma_A=rounded(t1.mean()),luma_B=rounded(t2.mean()),lap=rounded(ll),grad=rounded(gg),
                         detail=flag(ll,gg)))
    ml,mg = np.median(results, axis=0) if results else (None,None)
    ma,mb = cv2.mean(x)[0],cv2.mean(y)[0]
    diff = cv2.mean(cv2.absdiff(x,y))[0]
    # Estimate the shift on native samples; measure residual over all pixels.
    shift = int(np.median(y[::4,::4].astype(np.int16)-x[::4,::4]))
    corrected = np.clip(x.astype(np.int16)+shift,0,255).astype(np.uint8)
    residual = cv2.mean(cv2.absdiff(corrected,y))[0]
    edge = max((t["edge_A"]-t["edge_B"] for t in rois),default=0.)
    rec = dict(id=key,b_id=b["id"],split=split,source=a["source_id"],A=n,B=m,kept=kept,action=a["action"],
               flip=flip,width=w,height=h,bytes_equal=int(a["image_sha256"]==b["image_sha256"]),
               pixels_equal=equal,aligned_equal=same,ncc=rounded(corr),opposite=rounded(alt),
               clean_min_iou=rounded(iou(OLD)),mid_min_iou=rounded(iou(MID)),
               clean_a=len(lab[OLD,split,n]),clean_b=len(lab[OLD,split,m]),ref=ref,boxes=len(rois),
               small640=sum(z["small640"] for z in rois),small960=sum(z["small960"] for z in rois),
               luma_A=rounded(ma),luma_B=rounded(mb),delta=rounded(mb-ma),mae=rounded(diff),
               shift=shift,residual=rounded(residual),edge_gain=rounded(edge),
               frame_lap=rounded(l),frame_grad=rounded(g),frame_detail=flag(l,g),scored=len(results),
               lap=rounded(ml),grad=rounded(mg),detail=flag(ml,mg),
               weak=int(not flip and diff<3 and corr>=.995 and flag(ml,mg) not in ("A","B")),
               linked_valid=int("valid" in links[a["source_id"]]),linked_test=int("test" in links[a["source_id"]]),
               direct_valid=int(n in cross or m in cross))
    return rec, rois


def stats(rows):
    def pct(key):
        values = [abs(t[key]) for t in rows if t[key] is not None]
        return [rounded(x) for x in np.percentile(values,[0,10,50,90,100])] if values else []
    return dict(n=len(rows), sources=len(set(r["source"] for r in rows)),
                totals={k:sum(t[k] for t in rows) for k in
                        ("flip","bytes_equal","pixels_equal","aligned_equal","boxes","scored","small640","small960",
                         "weak","linked_valid","linked_test","direct_valid")},
                residual_le3=sum(t["residual"]<=3 for t in rows),
                shift_le38=sum(abs(t["shift"])<=38 for t in rows),
                edge_gain_15=sum(t["edge_gain"]>=.15 for t in rows),
                reasons=Counter(t["action"] for t in rows),
                empty=sum(t["boxes"]==0 for t in rows),
                clean_inconsistent=sum(t["clean_min_iou"]<=.999 for t in rows),
                brightness_ge10=sum(abs(t["delta"])>=10 for t in rows),
                brighter_B_ge10=sum(t["delta"]>=10 for t in rows),
                abs_percentiles={k:pct(k) for k in ("ncc","mae","delta","lap","grad","shift","residual")},
                frame=Counter(t["frame_detail"] for t in rows),
                detail=Counter(t["detail"] for t in rows),
                sensitivity={str(tol):Counter(flag(t["lap"],t["grad"],tol) for t in rows)
                             for tol in (.1,.2,.3)})


def main():
    require(sha(MAN.read_bytes())=="691fb812afabe1cfe465a598bbc09c13ec69085616028166ebce16608f23ce1a", MAN)
    files = [MAN, PROTO]
    for line in (PREV/"SHA256SUMS").read_text(encoding="utf-8-sig").splitlines():
        digest, name = line.split(None,1)
        if name in ("inventory.csv","cross_pairs.csv","coverage.csv","links.csv"):
            require(sha((PREV/name).read_bytes()) == digest, name)
            files.append(PREV/name)
    require(len(files)==6, files)
    inv = read(PREV/"inventory.csv")
    lab,hist,pixels = checked_data(inv)
    idx = {(r["version"],r["split"],r["name"]):r for r in inv}
    man = {r["id"]:r for r in read(MAN)}
    links = defaultdict(set)
    for r in man.values():
        s,n = r["split"],r["filename"]
        if s != "train" and r["action"]=="keep":
            links[r["source_id"]].add(s)
        if s == "test":
            continue
        rec = idx[MID,s,n]
        require(rec["sha"]==idx[OLD,s,n]["sha"]==r["image_sha256"] and rec["label"]==r["old_label_sha256"], n)
        if r["action"]=="keep":
            require(idx[FINAL,s,n]["sha"]==rec["sha"] and idx[FINAL,s,n]["label"]==r["new_label_sha256"], n)
    direct = {r["train"] for r in read(PREV/"cross_pairs.csv") if r["valid_kept"]=="1"}
    pairs,boxes = [],[]
    for b in man.values():
        if b["split"]!="test" and b["action"].startswith("twin"):
            a=man[b["twin_id"]]
            rec,roi=examine(a,b,lab,links,direct)
            pairs.append(rec)
            boxes.extend(roi)
    train=[r for r in pairs if r["split"]=="train"]
    valid=[r for r in pairs if r["split"]=="valid"]
    require(len({r[k] for r in train for k in ("id","b_id")})==2*len(train)==1716, "train twins")
    keep=[r for r in train if r["kept"]]
    orig=[r for r in pixels if r["split"]=="train"]
    def dup(k):
        return len(orig)-len({x[k] for x in orig})
    def bucket(rs):
        return dict(n=len(rs),detail=Counter(t["detail"] for t in rs))
    kb=[t for t in boxes if t["split"]=="train" and t["kept"]]
    top=sorted([r for r in keep if r["edge_gain"]>=.15 or r["detail"]=="B"],key=lambda t: -t["edge_gain"])
    link=read(PREV/"links.csv")
    result=dict(input_sha={p.name:sha(p.read_bytes()) for p in files},checked=hist,
                train_excess_bytes=dup("byte_hash"),train_excess_pixels=dup("pixel_hash"),
                train_excess_including_mirror=len(orig)-len({min(t["pixel_hash"],t["mirror_hash"]) for t in orig}),
                train_exif=sum(bool(t["exif_entries"]) for t in orig),train_qtables=len({t["qtable"] for t in orig}),
                before_mid=sum(t["action"]=="before_v13_7" for t in orig),
                train=stats(train),kept=stats(keep),lost=stats([t for t in train if not t["kept"]]),
                valid=stats(valid),test_twins_metadata_only=sum(t["split"]=="test" and t["action"].startswith("twin") for t in man.values()),
                kept_signs=bucket(kb),small640=bucket([t for t in kb if t["small640"]]),
                small960=bucket([t for t in kb if t["small960"]]),
                coverage=read(PREV/"coverage.csv"),
                old_vs_final_valid=sum(t["train"]==OLD and int(t["related"])>0 for t in link),
                old_vs_final_valid_direct=len(direct),
                old_vs_final_valid_groups=len({t["group"] for t in link if t["train"]==OLD and int(t["related"])>0}))
    write("pairs.csv",pairs)
    write("signs.csv",boxes)
    write("pixels.csv",pixels)
    require(bool(top), "No candidate in this snapshot")
    write("priority.csv",top)
    (OUT/"summary.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    mapped=defaultdict(list)
    for z in boxes:
        mapped[z["id"]].append([z[k] for k in ("x","y","width","height","at640","at960","detail","edge_A","edge_B")])
    for r in pairs:
        r["roi"]=mapped[r["id"]]
    (OUT/"review_data.js").write_text("const auditRows = "+json.dumps(pairs,ensure_ascii=True,separators=(",",":"))+";\n",encoding="utf-8")
    print("OK", len(pairs),len(boxes),len(top))


if __name__=="__main__":
    main()
