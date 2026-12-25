"""Sensitivity checks on artificial variants of kept training images in memory."""
from collections import Counter, defaultdict
import json
import cv2
import numpy as np
from audit import OUT, DATA, FINAL, decode, read, ratios, flag, require, sha

pairs = {r["id"]: r for r in read(OUT/"pairs.csv") if r["split"]=="train" and r["kept"]=="1"}
boxes = defaultdict(list)
for z in read(OUT/"signs.csv"):
    if z["id"] in pairs and z["detail"]!="unscored":
        boxes[z["id"]].append(z)
inputs={r["name"]:r["byte_hash"] for r in read(OUT/"pixels.csv") if r["split"]=="train"}
tests = {"same": lambda x:x, "plus_25":lambda x:cv2.add(x,25),
         "minus_25":lambda x:cv2.subtract(x,25),
         "sigma_0.6":lambda x:cv2.GaussianBlur(x,(0,0),0.6),
         "sigma_1.2":lambda x:cv2.GaussianBlur(x,(0,0),1.2)}
result={k:Counter() for k in tests}
for key, group in boxes.items():
    name=pairs[key]["A"]
    raw=(DATA/FINAL/"train/images"/name).read_bytes()
    require(sha(raw)==inputs[name],name)
    a=cv2.cvtColor(decode(raw),cv2.COLOR_BGR2GRAY)
    for label,fn in tests.items():
        b=fn(a)
        values=[]
        for z in group:
            x,y,w,h=(int(z[k]) for k in ("x","y","width","height"))
            val=ratios(a[y:y+h,x:x+w],b[y:y+h,x:x+w])
            if val[0] is not None:
                values.append(val)
        result[label][flag(*np.median(values,axis=0)) if values else "unscored"]+=1
require(result["same"]["unclear"]==len(boxes)==688,"negative control")
(OUT/"controls.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
print(result)