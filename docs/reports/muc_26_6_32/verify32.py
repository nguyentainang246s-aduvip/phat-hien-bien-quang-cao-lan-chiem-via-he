"""Independent count and provenance checks. No inference, test data or COCO install needed."""
from collections import Counter
import math
from infer32 import HERE,REPORTS,HISTORY,LABELS,MODEL,read,check,table,sha
from score32 import load_all,select,SPLITS,paired,M
from render32 import render


def verify():
    gt,lin,preds=load_all()
    metadata=read(HERE/"scoring.json")
    for f,h in metadata["files"].items():
        check(sha(HERE/f)==h,f)
    check(metadata["inputs"]==sha(HERE/"predictions/capture.json") and
          metadata["scorer"]==sha(REPORTS/"muc_26_6_24/reference24.py"),"scoring")
    old={r["sha"] for r in table(HISTORY/"inventory.csv") if r["version"]=="v13_clean" and r["split"]=="train"}
    check(all((r["sha256"] in old)==(r["stratum"]=="exact") for r in lin.values()),"trùng byte")
    check(Counter(r["stratum"] for r in lin.values())==dict(exact=149,related=20,unlinked=29),"tầng")
    safe={r["group"] for r in lin.values() if r["stratum"]=="unlinked"}
    check(len(safe)==14 and not safe.intersection(r["group"] for r in lin.values() if r["stratum"]!="unlinked"),"nhóm")
    print("OK · 198 ảnh · 149 trùng byte + 20 liên hệ + 29 chưa thấy liên hệ · 14 nhóm còn lại")
    ims={im["id"]:im["file_name"] for im in gt["images"]}
    raw=table(HERE/"per_image.csv")
    count=0
    for (k,px),ds in preds.items():
        s,kb=("baseline","B_26n") if k==MODEL else ("group_b",k)
        p=REPORTS/"muc_26_6_31"/s
        file=f"{kb}_{px}.csv"
        check(sha(p/file)==read(p/"complete.json")["files"][file],file)
        ns=Counter(ims[d["image_id"]] for d in ds if d["score"]>=M["operating_score"])
        rr=table(p/file)
        check(len(rr)==594 and all(ns[r["image"]]==int(r["detections"]) for r in rr),file)
        count+=len(rr)
        b=[r for r in raw if r["model"]==k and int(r["px"])==px]
        check(len(b)==198 and {r["file"] for r in b}==set(lin) and all(
              int(r["tp"])+int(r["fp"])==ns[r["file"]] and
              int(r["tp"])+int(r["fn"])==int(lin[r["file"]]["boxes"]) for r in b),file)
    print("OK ·",count,"số đếm dự đoán khớp 26.6.31 tại ngưỡng 0,25")
    scores=table(HERE/"scores.csv")
    check(len(scores)==60 and {(r["model"],int(r["px"]),r["subset"]) for r in scores}==
          {(k,h,s) for k,h in preds for s in SPLITS},"ma trận")
    for r in scores:
        chosen=[d for d in raw if d["model"]==r["model"] and d["px"]==r["px"] and select(lin[d["file"]],r["subset"])]
        check(len(chosen)==int(r["images"]) and len(set(d["group"] for d in chosen))==int(r["groups"]),r)
        for key in ("tp","fp","fn","small_tp","small_gt","negative_images","negative_fp_images"):
            check(sum(int(d[key]) for d in chosen)==int(r[key]),key)
        tp,fp,fn=map(int,(r["tp"],r["fp"],r["fn"]))
        check(tp+fn==int(r["boxes"]) and all(math.isclose(float(r[key]),value,abs_tol=1e-12) for key,value in
              (("precision",tp/(tp+fp)),("recall",tp/(tp+fn)),("f1",2*tp/(2*tp+fp+fn)),
               ("small_recall",int(r["small_tp"])/int(r["small_gt"])))) and
              0<=float(r["ap"])<=float(r["ap50"])<=1,"metrics")
    print("OK · 1.980 dòng theo ảnh · 60 dòng tổng hợp · 5 mô hình × 2 kích thước × 6 phạm vi")
    for r in raw:
        for key in ("tp","fp","fn","px"):
            r[key]=int(r[key])
    check([{k:str(v) for k,v in x.items()} for x in paired(raw)]==table(HERE/"bootstrap.csv"),"bootstrap")
    print("OK · bootstrap ghép cặp · 8 so sánh × 10.000 lượt · seed 42")
    files=[HERE/"results.md",HERE/"index.html"]
    before=[sha(p) for p in files]
    render()
    check(before==[sha(p) for p in files],"trình bày")
    page=files[1].read_text("utf8")
    check(page.count("<article ")==12 and page.count("<tr>")==81 and "{{" not in page,"HTML")
    print("OK · 12 bảng chấm và 1 bảng khoảng chênh lệch · HTML và Markdown tái tạo khớp")


if __name__=="__main__":
    verify()
