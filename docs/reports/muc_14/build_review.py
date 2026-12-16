"""Tạo báo cáo HTML ngoại tuyến. Chỉ nhúng mỗi JPEG duy nhất một lần."""
import argparse
import base64
import hashlib
import json
from pathlib import Path

from monitor import HERE, cv2, inputs, read_json
from evaluate import measure, rows

TITLES = ["Ban ngày", "Biển di chuyển", "Xe tải che biển", "Ngoài ROI",
          "Ban đêm", "Nắng và bóng cây", "Đường ướt, đông xe"]


def build(out):
    assets, scenes = {}, []
    results = read_json(out/"summary.json")
    dashboard = read_json(out/"dashboard.json")
    alerts = rows(out/"alerts.csv")
    files = rows(out/"evidence.csv")
    signs = rows(out/"signs.csv")

    def jpeg(blob):
        key = hashlib.sha256(blob).hexdigest()
        if key not in assets:
            assets[key] = base64.b64encode(blob).decode("ascii")
        return key

    for case, title in zip(inputs(),TITLES,strict=True):
        scene = f"{case['scene']:02}"
        samples, targets, captures = [], list(measure.targets(scene)), {1}
        if scene == "03":
            captures.update((73,94,112,130,160))
        if scene == "02":
            captures.update((25,49,73,97,121))
        cap = cv2.VideoCapture(case["video"])
        try:
            for f in range(1,max(captures)+1):
                ok, frame = cap.read()
                assert ok
                if f in captures:
                    ok, encoded = cv2.imencode(".jpg",frame)
                    assert ok
                    ref_boxes = {t["key"]: measure.position(t,f) for t in targets}
                    samples.append(dict(frame=f,image=jpeg(encoded.tobytes()),boxes=ref_boxes))
        finally:
            cap.release()
        items = []
        for t in targets:
            ref = t["key"]
            note = t["note"]
            if ref=="07.1":
                note = "Bảng vàng có chân. Sau thay đổi ghép ID ở 13.6, cả hai lượt đều giữ một ID tại vị trí này."
            data = dict(ref=ref,name=t["name"],group=t["group"],note=note)
            for mode in "AB":
                row, = [r for r in signs if r["ref"]==ref and r["mode"]==mode]
                events = [r for r in alerts if r["ref"]==ref and r["mode"]==mode]
                for event in events:
                    event["images"] = {}
                    for r in files:
                        if r["mode"]==mode and r["db_id"]==event["db_id"]:
                            path = (out/r["path"]).resolve()
                            assert path.is_relative_to(out/mode/"evidence")
                            key = jpeg(path.read_bytes())
                            assert key == r["sha256"]
                            event["images"][r["layer"]] = key
                    assert len(event["images"]) == 3
                assert len(events) <= 1, "Hãy xem riêng các cảnh báo lặp trong alerts.csv"
                row["event"] = events[0] if events else None
                data[mode] = row
            items.append(data)
        scenes.append(dict(id=scene,title=title,items=items,samples=samples,fps=case["fps"],
                           camera=case["camera"],polygons=case["polygons"]))
    assert all("images" in e for e in alerts) and len(alerts)*3==len(files)
    content = dict(scenes=scenes,modes=results["modes"],web=dashboard,assets=assets)
    text = json.dumps(content,ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c")
    html = (HERE/"review.html").read_text(encoding="utf8").replace("__RESULTS__",text)
    dest = out/"Doi_chieu_14.html"
    dest.write_text(html,encoding="utf8")
    print(dest.name, len(assets), dest.stat().st_size)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    build(parser.parse_args().out.resolve())
