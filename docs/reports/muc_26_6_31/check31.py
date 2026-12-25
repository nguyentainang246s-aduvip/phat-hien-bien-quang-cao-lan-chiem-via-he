"""Run after compare31.py. Offline consistency and rejection tests."""
import csv
from html.parser import HTMLParser
from pathlib import Path
import unittest
from unittest.mock import patch

import compare31 as report

HERE = Path(__file__).resolve().parent


class Inspector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tag_ids=set()
        self.links=[]
        self.tables=[]
        self.duplicates=[]
        self.labels=[]

    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if "id" in a:
            if a["id"] in self.tag_ids:
                self.duplicates.append(a["id"])
            self.tag_ids.add(a["id"])
        if tag=="label":
            self.labels.append(a["for"])
        if tag=="a":
            self.links.append(a["href"])
        if tag=="table":
            self.tables.append(0)
        if tag=="tr":
            self.tables[-1]+=1


class Test31(unittest.TestCase):
    def test_rendered_report(self):
        p=Inspector()
        text=(HERE/"index.html").read_text("utf8")
        self.assertNotIn("{{",text)
        p.feed(text)
        self.assertFalse(p.duplicates)
        self.assertEqual(p.tables,[6]*7)
        self.assertEqual(set(p.labels),{"r640","r960"})
        self.assertTrue({"size640","size960","r640","r960"}<=p.tag_ids)
        for link in p.links:
            if link!="verification.txt":
                self.assertTrue((HERE/link).is_file(),link)
        self.assertEqual(len(set(p.links)),15)

    def test_csv_and_rounds(self):
        scores=report.table(HERE/"comparison.csv")
        video=report.table(HERE/"video.csv")
        self.assertEqual(len(scores),10)
        self.assertEqual(len(video),5)
        self.assertEqual(len({v["sha256"] for v in video}),5)
        self.assertEqual(len(report.table(HERE/"rounds.csv")),30)
        for v in video:
            pair=[s for s in scores if s["sha256"]==v["sha256"]]
            self.assertEqual({s["px"] for s in pair},{"640","960"})
            for s in pair:
                self.assertEqual(s["label"],v["label"])
                path=HERE/s["source"]/(s["model"]+"_"+s["px"]+".csv")
                with path.open(encoding="utf8",newline="") as f:
                    ns=[int(r["total_ns"]) for r in csv.DictReader(f)]
                self.assertEqual(len(ns),594)
                self.assertAlmostEqual(594*1e9/sum(ns),float(s["total_fps"]),places=10)
                self.assertEqual(sum(n>125000000 for n in ns),int(s["over_125_ms"]))
                self.assertEqual(sum(n>500000000 for n in ns),int(s["over_500_ms"]))

    def test_reject_changed_validation_image(self):
        src=report.read(HERE/"group_b/inputs.json")
        other=report.read(HERE/"baseline/inputs.json")
        other["images"][next(iter(other["images"]))]="0"*64
        with self.assertRaisesRegex(ValueError,"Hai gói"):
            report.check_common(src,other)

    def test_reject_swapped_yolo26(self):
        original=report.read_video
        def swapped(path,labels):
            vm,scores=original(path,labels)
            if path==report.VIDEO:
                vm["models"]["B_26n"]["sha"]=report.read(HERE/"baseline/inputs.json")["models"]["B_26n"]["sha256"]
            return vm,scores
        with patch.object(report,"read_video",swapped),self.assertRaisesRegex(ValueError,"YOLO26n mới"):
            report.aggregate()


if __name__=="__main__":
    unittest.main(verbosity=2)
