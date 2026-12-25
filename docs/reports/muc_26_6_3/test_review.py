"""Offline tests. Model files are inert bytes. No real runs are claimed."""
import csv
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
KEYS = ["A_ssdlite", "A_26n", "B_v8n", "B_11n", "B_12n", "B_26n"]


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def save(f, obj):
    f.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf8", newline="\n")


def read(f):
    return json.loads(f.read_bytes())


class SixRuns(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.assertTrue((HERE/"review.py").is_file(), "Thiếu bộ kiểm tra 6 lượt")
        import review
        self.app = review

    def folder(self, key, batch=8):
        return self.root/("26_5" if key.startswith("A_") else "26_4")/f"batch{batch}"/key

    def test_empty_drive_shows_six_missing_without_writing(self):
        state, rows = self.app.inspect_runs(self.root)
        self.assertEqual([s["run"] for s in state], KEYS)
        self.assertEqual([s["status"] for s in state], ["MISSING"]*6)
        self.assertEqual(rows, [])
        self.assertEqual(list(self.root.iterdir()), [])

    def test_partial_and_missing_are_not_scored(self):
        f = self.folder("B_v8n")
        f.mkdir(parents=True)
        save(f/"epochs.json", [dict(epoch=1, steps=129, ap_native=.12)])
        (f/"resume").mkdir()
        save(f/"resume/slot1.json", dict(epoch=1))
        state, rows = self.app.inspect_runs(self.root)
        self.assertEqual((state[2]["status"], state[2]["epoch"]), ("PARTIAL", 1))
        self.assertEqual(rows, [])
        self.assertIsNone(self.app.publish(self.root, state, rows))

    def test_wrong_batch_is_not_used_even_if_other_group_finished(self):
        self.make_all()
        save(self.root/"26_4/batch8/OOM.json", {})
        state, rows = self.app.inspect_runs(self.root, full=True)
        self.assertEqual([s["batch"] for s in state], [8, 8, 4, 4, 4, 4])
        self.assertEqual(len(rows), 4)
        self.assertIsNone(self.app.publish(self.root, state, rows))
        self.assertFalse((self.root/"26_6_3").exists())
        (self.root/"26_4/batch4").mkdir()
        save(self.root/"26_4/batch4/OOM.json", {})
        self.assertEqual(self.app.inspect_runs(self.root)[0][3]["status"], "OOM_STOP")

    def test_partial_csv_when_drive_has_not_synced_epochs(self):
        f = self.folder("A_26n")
        (f/"A_26n").mkdir(parents=True)
        (f/"A_26n/results.csv").write_bytes(b" epoch,   loss\n 1,0.55\n 2,0.3\n 3,")
        states,_ = self.app.inspect_runs(self.root)
        self.assertEqual(states[1]["epoch"],2)
        self.assertEqual(states[1]["status"],"PARTIAL")
        self.assertIsNone(states[1]["slot"])

    def test_embedded_cell_matches_cli(self):
        import nbformat
        notebook=nbformat.read(HERE/"DATN_26_6_3.ipynb",as_version=4)
        nbformat.validate(notebook)
        self.assertEqual(len(notebook.cells),1)
        code=notebook.cells[0].source
        self.assertEqual(code,(HERE/"DATN_26_6_3.txt").read_text("utf8"))
        compile(code,"one-cell","exec")
        env={"__name__":"__main__"}
        exec(code.split("from google.colab import drive")[0],env)
        self.make_all()
        self.assertIsNone(env["run"](self.root))
        dest=env["run"](self.root,True)
        self.assertEqual(set(read(dest/"manifest.json")["csv"]),{"runs.csv","valid_A.csv","valid_B.csv"})

    def test_wrong_gt_even_with_new_hash_is_blocked(self):
        self.make_all()
        def replace_labels(m):
            path=self.folder("B_26n")/"eval_0123456789/valid_gt.json"
            gt=read(path)
            gt["annotations"][0]["bbox"][0] += 1
            save(path,gt)
            m["hashes"][path.name]=sha(path)
        self.revise("B_26n",replace_labels)
        states,rows=self.app.inspect_runs(self.root,True)
        self.assertEqual(states[-1]["status"],"ERROR")
        self.assertIn("Ground truth",states[-1]["detail"])
        self.assertIsNone(self.app.publish(self.root,states,rows))

    def make_all(self):
        import build
        import reference as ref
        files, gt = build.material()
        # One valid prediction per GT. AP is 1 and all counts can be checked by hand.
        pred = [dict(image_id=a["image_id"], category_id=1, bbox=a["bbox"], score=.9)
                for a in gt["annotations"]]
        perfect = dict(ap=1., ap50=1., tp=395, fp=0, fn=0, precision=1., recall=1., f1=1.,
                       small_gt=89, small_tp=89, small_recall=1., negative_images=9,
                       negative_fp_images=0)
        for spec in ref.P["runs"]:
            key = spec["id"]
            f = self.folder(key)
            w = f/key/"weights"
            w.mkdir(parents=True)
            out = f/"eval_0123456789"
            out.mkdir()
            for name, raw in files[key[0]].items():
                (f/name).write_bytes(raw)
            save(f/"run.json", dict(files={n:sha(f/n) for n in files[key[0]]}, batch=8,
                 dataset=ref.P["dataset"]["sha256"], run=key, split="valid",environment={"gpu":"fixture"}))
            args = dict(ref.P["train"], **ref.P["augment"][spec["recipe"]])
            args.update(imgsz=spec["size"],name=key,nms=spec["nms"],device="cuda:0",resume=False,
                        conf=.001,iou=.5,max_det=300)
            save(f/"request.json", dict(args=args, weights=spec["weights"], sha256="a"*64,
                 seed=42, optimizer="AdamW", batch=8, amp=True, ema=False,device="cuda:0"))
            log = [dict(epoch=i, steps=i*129, ap_native=i/100, elapsed_s=i*100.) for i in range(1,101)]
            save(f/"epochs.json", log)
            for name in ("last.pt","best.pt"):
                (w/name).write_bytes((key+name).encode())
            results = f/key/"results.csv"
            results.write_bytes(("epoch,loss\n"+"".join(f"{i},1\n" for i in range(1,101))).encode())
            save(f/"trained.json", dict(best=log[-1], epochs=100, steps=12900,
                results_sha256=sha(results),last_sha256=sha(w/"last.pt"),best_sha256=sha(w/"best.pt")))
            (out/"best.onnx").write_bytes(key.encode())
            save(out/"valid_gt.json", gt)
            valid = {}
            for size in spec["eval"]:
                for backend in ("pt","onnx"):
                    save(out/f"valid_{size}_{backend}.json", pred)
                valid[str(size)] = dict(pt=perfect,onnx=perfect,conversion=dict(
                    delta_ap=0.,delta_small_recall=0.,passed=True))
            save(out/"metrics.json",dict(split="valid",run=key,best_sha256=sha(w/"best.pt"),
                 valid=valid,provider=["CPUExecutionProvider"],hashes={t.name:sha(t) for t in out.iterdir()}))
            save(f/"complete.json",dict(directory=out.name,sha256=sha(out/"metrics.json")))

    def test_full_recheck_and_split_reports(self):
        self.make_all()
        save(self.root/"26_4/batch8/valid.csv", {"stale": True})
        before = {f:sha(f) for f in self.root.rglob("*") if f.is_file()}
        fast, empty = self.app.inspect_runs(self.root)
        self.assertIsNone(self.app.publish(self.root, fast, empty))
        state, rows = self.app.inspect_runs(self.root, full=True)
        self.assertEqual([s["status"] for s in state], ["VERIFIED"]*6, state)
        dest = self.app.publish(self.root, state, rows)
        self.assertEqual({f:sha(f) for f in before}, before)
        for name, count in [("valid_A.csv",4),("valid_B.csv",16)]:
            with (dest/name).open(encoding="utf-8-sig") as stream:
                table = list(csv.DictReader(stream))
            self.assertEqual(len(table),count)
            self.assertEqual({int(x["size"]) for x in table}, {320} if count==4 else {640,960})
            self.assertEqual({int(x["tp"]) for x in table}, {395})
        self.assertTrue((dest/"manifest.json").is_file())
        self.assertNotEqual(self.app.publish(self.root,state,rows),dest)

    def test_mixed_or_tampered_inputs_fail_closed(self):
        self.make_all()
        save(self.folder("A_ssdlite")/"complete.json",dict(directory="../outside",sha256="0"*64))
        (self.folder("A_26n")/"eval_0123456789/best.onnx").write_bytes(b"broken")
        save(self.folder("B_v8n")/"run.json",dict(batch=4))
        (self.folder("B_11n")/"epochs.json").write_bytes(b"[")
        (self.folder("B_12n")/"protocol.yaml").write_bytes(b"changed")
        self.revise("B_26n", lambda m: m["valid"]["640"]["pt"].update(ap=.71))
        state, rows = self.app.inspect_runs(self.root, full=True)
        self.assertEqual([x["status"] for x in state],["ERROR"]*6, state)
        self.assertIn("ap",state[-1]["detail"])
        self.assertEqual(rows,[])
        self.assertIsNone(self.app.publish(self.root,state,rows))

    def revise(self, key, change):
        f = self.folder(key)
        out = f/"eval_0123456789"
        m = read(out/"metrics.json")
        change(m)
        save(out/"metrics.json",m)
        save(f/"complete.json",dict(directory=out.name,sha256=sha(out/"metrics.json")))

    def test_onnx_regression_reported_even_if_metrics_are_authentic(self):
        self.make_all()
        def regression(m):
            path = self.folder("A_26n")/"eval_0123456789/valid_320_onnx.json"
            save(path,[])
            m["hashes"][path.name] = sha(path)
            pair = m["valid"]["320"]
            pair["onnx"].update(ap=0.,ap50=0.,tp=0,fn=395,precision=None,recall=0.,f1=0.,
                                small_tp=0,small_recall=0.)
            pair["conversion"].update(passed=False,delta_ap=1.,delta_small_recall=1.)
        self.revise("A_26n",regression)
        state, rows = self.app.inspect_runs(self.root, full=True)
        self.assertEqual(state[1]["status"],"ONNX_WARNING",state)
        self.assertEqual(len(rows),20)
        self.assertIsNotNone(self.app.publish(self.root,state,rows))


if __name__ == "__main__":
    unittest.main(verbosity=2)
