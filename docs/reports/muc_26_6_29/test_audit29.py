"""Check L1 and DFL support against the actual artifacts. No GPU or pickle."""
import copy
import json
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import audit29 as adapter


class TestGroup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=json.loads((adapter.HERE/"group_b/audit.json").read_text("utf8"))

    def test_frozen(self):
        adapter.verify_policy()
        self.assertFalse(self.a["ready"])
        self.assertEqual(self.a["issues"],[])
        self.assertEqual({k for k,r in self.a["runs"].items() if r["status"]=="missing"},{"A_26n","A_ssdlite"})

    def test_real_history(self):
        for name,r in self.a["runs"].items():
            if not name.startswith("B_"):
                continue
            with self.subTest(model=name):
                archive,prefix=r["sources"][0].split("!/")
                with zipfile.ZipFile(archive) as z:
                    states=json.loads(z.read(prefix+"/state.json"))
                    history=states["history"]
                    raw=copy.deepcopy(history)
                    adapter.history(zipfile.Path(z)/prefix,adapter.original.RUNS[name],states)
                    if name=="B_26n":
                        with self.assertRaisesRegex(KeyError,"train/dfl_loss"):
                            adapter.trends24(history,False)
                    else:
                        self.assertEqual(adapter.trends(history,False),adapter.trends24(history,False))
                    self.assertEqual(adapter.trends(history,False),r["curves"])
                    self.assertEqual(history,raw)
                    self.assertEqual(len(history),100)
                    self.assertEqual(r["status"],"ok")
                    self.assertEqual(set(r["valid"]),{"640","960"})
                    for p in r["valid"].values():
                        self.assertTrue(p["conversion"]["passed"])
                        self.assertEqual(p["onnx"]["tp"]+p["onnx"]["fn"],598)
                        self.assertEqual(p["onnx"]["small_gt"],127)

    def test_schema(self):
        state={"history":[{part+"/"+k+"_loss":1 for part in ("train","val") for k in ("box","cls","l1")}]}
        state['history'][0]['epoch']=1
        with patch.object(adapter,"history24",return_value=("test",1)):
            for k in ("A_26n","B_26n"):
                adapter.history(None,{"id":k},state)
            with self.assertRaises(ValueError):
                adapter.history(None,{"id":"B_11n"},state)
            state["history"][0]["train/dfl_loss"]=1
            with self.assertRaises(ValueError):
                adapter.history(None,{"id":"B_26n"},state)
            del state["history"][0]["train/dfl_loss"]
            del state["history"][0]["val/l1_loss"]
            with self.assertRaises(ValueError):
                adapter.history(None,{"id":"B_26n"},state)

    def test_ssd_unchanged(self):
        rows=[dict(ap_native=.4,loss=1)]
        self.assertEqual(adapter.trends(rows,True),adapter.trends24(rows,True))


if __name__=="__main__":
    unittest.main(verbosity=2)
