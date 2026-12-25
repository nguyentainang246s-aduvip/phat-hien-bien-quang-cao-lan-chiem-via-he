"""Generate a self-contained summary of a video evaluation, optionally with DB write checks."""
import argparse
import shutil
import sqlite3
import zipfile
from contextlib import closing
from pathlib import Path

from video26 import read, sha, check, save, cv2, HERE, ROOT, RATES, bench
from score26 import score, csv_write


def storage(mon,out,tables):
    data=read(mon/"monitor.json")
    check(data["capture"]==sha(out/"capture.json") and data["app"]==sha(ROOT/"main.py")
          and data["monitor"]==sha(HERE/"monitor26.py"),"Sai phiên monitor")
    details=[]
    for r in tables["timing"]:
        tag=f"{r['model']}/{r['hz']}/{r['scene']}"
        run=data["runs"][tag]
        folder=mon/tag
        db=folder/"isolated.db"
        check(sha(db)==run["db_sha"],tag)
        alerts=read(out/(tag+".json"))["diag"]["alerts"]
        calls=run["calls"]
        check(all(c["ok"] and c["saved"]+c["duplicate"]==1 for c in calls)
              and [(c["id"],c["box"]) for c in calls]==[(e["track_id"],e["box"]) for e in alerts],tag)
        with closing(sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True)) as conn:
            conn.row_factory=sqlite3.Row
            check(conn.execute("PRAGMA integrity_check").fetchone()[0]=="ok",tag)
            rows=conn.execute("SELECT * FROM violations ORDER BY id").fetchall()
        check(len(rows)==len(run["records"])==sum(c["saved"] for c in calls),tag)
        saved=[c for c in calls if c["saved"]]
        for row,entry,c in zip(rows,run["records"],saved):
            check(row["id"]==entry["record"] and row["status"]=="pending" and
                  row["track_id"]==entry["track"]==c["id"] and row["evidence_sha256"]==entry["hash"]
                  and [row["bbox_"+k] for k in ("x1","y1","x2","y2")]==entry["box"]==c["box"],tag)
            for col,h in (("full_image_path","evidence_sha256"),("crop_image_path","crop_sha256"),
                          ("raw_image_path","raw_sha256")):
                p=Path(row[col])
                check(p.resolve().is_relative_to(folder.resolve()) and sha(p)==row[h]
                      and cv2.imread(str(p)) is not None,p)
        details.append(dict(**{k:r[k] for k in ("mode","model","hz","role","scene","frames")},
                            emitted=len(calls),saved=len(rows),dedup=sum(c["duplicate"] for c in calls),
                            jpeg_verified=3*len(rows),wall_sec=run["wall_sec"],db_sha=run["db_sha"]))
    check(len(details)==len(data["runs"]),"Thừa lượt monitor")
    return details


def table(rows,cols):
    def fmt(x):
        if x is None:
            return "—"
        return f"{x:.4f}" if isinstance(x,float) else str(x)
    return ["| "+" | ".join(cols)+" |","|"+"---|"*len(cols)]+[
        "| "+" | ".join(fmt(r[k]) for k in cols)+" |" for r in rows]


def report(out,mon,dest,archive=False):
    tables=score(out)
    meta=read(out/"inputs.json")
    writes=storage(mon,out,tables) if mon else []
    full=(len(meta["cases"])==13 and set(meta["models"])==set(bench.PROFILES)
          and set(meta["rates"])==set(RATES))
    title="TRIAL · Chạy thử với mô hình cũ" if meta["mode"]=="trial" else "AUDITED · Gói đã đối chiếu"
    lines=["# 26.6.26 · "+title,"",f"**{'Đủ' if full else 'Chưa đủ'} ma trận 6 × 13 × 2.** "
           f"Đã chạy {len(tables['timing'])} lượt. Tất cả video do AI tạo. "
           "Nhịp 8 và 2 Hz tính theo thời gian trong video. Máy chạy ngoại tuyến trên CPU.",""]
    if meta["mode"]=="trial":
        lines+=["Tên mô hình chỉ xác định cấu hình chạy. Các số liệu này không dùng xếp hạng v15_1_final.",""]
    lines+=["Video gồm "+", ".join(meta["cases"])+".",""]
    for key,m in meta["models"].items():
        lines+=[f"- {key} · SHA-256 "+m["sha"]]
    for name,heading,cols,note in [
        ("gt","Ground Truth v1.1","model hz clips tp fp fn tn precision recall f1 small_tp small_n",
         "Chấm track từng đạt CONFIRMED bằng bộ chấm chính thức. small_tp chỉ tính biển dương có cạnh ngắn dưới 16 px sau quy đổi về 640."),
        ("gt","Cảnh báo trên video có nhãn","model hz alerts hits event_fp event_fn duplicates spatial_repeats event_f1",
         "Ghép theo ID đã đối chiếu với nhãn. Cảnh báo thừa được tính FP. spatial_repeats là dấu hiệu lặp theo vị trí để kiểm tra, có thể khác số lần lặp cùng ID."),
        ("regression","Hồi quy kỹ thuật","model hz clips hits targets small_hits small_n duplicates outside moving review unmatched switches",
         "Tính số mốc trong ROI có cảnh báo. Mốc cần duyệt và cảnh báo chưa ghép được tách riêng. Không cộng nhóm này vào F1."),
        ("truck","S03 · Xe tải và biển 03.1","model hz raw_truck_boxes live_truck_steps held_truck_steps truck_alerts id_pre id_back between_live_s held absent",
         "Chỉ dùng vùng và khung đã đánh dấu ở S03. Khoảng cách giữa hai quan sát có thể bao gồm các bước trung gian, xem timeline.csv.")]:
        if tables.get(name):
            lines+=["","## "+heading,"",note,""]+table(tables[name],cols.split())
    if writes:
        lines+=["","## Ghi hồ sơ cách ly","",
                "Mỗi lượt monitor dùng một CSDL riêng. Số hồ sơ cộng theo lượt chạy, cùng một biển có thể được ghi ở nhiều lượt. Thời gian gồm khởi động monitor, xử lý tệp và ghi ảnh. Không gồm trình duyệt hoặc RTSP.",""]
        totals=[]
        for key in meta["models"]:
            for hz in meta["rates"]:
                for role in ("gt","regression"):
                    group=[r for r in writes if (r["model"],r["hz"],r["role"])==(key,hz,role)]
                    if group:
                        t=dict(model=key,hz=hz,role=role)
                        t.update({k:sum(g[k] for g in group) for k in ("emitted","saved","dedup","jpeg_verified","frames","wall_sec")})
                        t["fps"]=t["frames"]/t["wall_sec"]
                        totals.append(t)
        lines+=table(totals,list(totals[0]))
    else:
        lines+=["","Chưa chạy kiểm tra ghi hồ sơ cho báo cáo này."]
    dest.mkdir(parents=True,exist_ok=False)
    for p in (out/"scores").iterdir():
        if p.is_file():
            shutil.copyfile(p,dest/p.name)
    for name in ("inputs.json","index.json","capture.json"):
        shutil.copyfile(out/name,dest/name)
    if mon:
        csv_write(dest/"writes.csv",writes)
        shutil.copyfile(mon/"monitor.json",dest/"monitor.json")
    if archive:
        with zipfile.ZipFile(dest/"traces.zip","x",zipfile.ZIP_DEFLATED) as z:
            for tag in [*read(out/"index.json"),"inputs.json","index.json","capture.json"]:
                z.write(out/tag,tag)
    (dest/"report.md").write_text("\n".join(lines)+"\n","utf8")
    save(dest/"checksums.json",dict(report_script=sha(Path(__file__)),
         files={p.name:sha(p) for p in sorted(dest.iterdir()) if p.is_file()}))
    print(dest/"report.md")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("capture",type=Path)
    cli.add_argument("--monitor",type=Path)
    cli.add_argument("--out",type=Path,required=True)
    cli.add_argument("--archive",action="store_true")
    a=cli.parse_args()
    report(a.capture,a.monitor,a.out,a.archive)
