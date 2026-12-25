"""Offline protocol tests using placeholders, never hardware measurements."""
from copy import deepcopy
import unittest

from decision import choose, pi_passes
from verify_protocol import read_yaml, PROTOCOL, validate_plan


class ProtocolTest(unittest.TestCase):
    def setUp(self):
        self.p = read_yaml(PROTOCOL)
        self.run = dict(label="MEASURED_ON_PI4", provenance_checked=True, mode="paced",
                        providers=["CPUExecutionProvider"], frame_skip=11, source_fps=24,
                        duration_requested_sec=1800, meets_file_rate=True, actual_infer_hz=2,
                        effective_throughput_fps=24, infer_latency_p95_ms=500,
                        rss_growth_mib=0, throttled_nonzero=False, save_failures=0,
                        confirmed_alerts_saved=1, verified_records=1, decoded_images=3)
        self.row = dict(status="measured", split="valid", valid_ap=.4, valid_small_recall=.5,
                        video_f1=.6, truck_fp=0, six_clips_checked=True, integrated=True,
                        max_abs_delta_ap=.005, max_abs_delta_small_recall=.02,
                        pi_runs=[dict(self.run, report_sha256=str(n)*64) for n in (1, 2, 3)])
        self.results = {r:dict(status="unavailable",reason="fixture")
                        for r in self.p["selection"]["deployable_runs"]}

    def test_valid(self):
        validate_plan(self.p)
        self.assertIsNone(choose(self.p, self.results))
        self.results["A_ssdlite"] = self.row
        self.assertEqual(choose(self.p, self.results), "A_ssdlite")

    def test_drift(self):
        for key, value in (("nms",None),("size",640),("weights","best.pt"),("eval",[960])):
            p = deepcopy(self.p)
            p["runs"][-1][key] = value
            with self.assertRaises(ValueError):
                validate_plan(p)

    def test_test_isolation(self):
        self.p["dataset"]["selection"] = "test"
        with self.assertRaises(ValueError):
            validate_plan(self.p)
        self.results["B_11n"] = dict(self.row,split="test")
        with self.assertRaises(ValueError):
            choose(self.p,self.results)

    def test_hardware(self):
        self.assertTrue(pi_passes(self.p["edge"],self.run))
        for k,v in (("label","DRY_RUN_NON_PI4_HOST"),("infer_latency_p95_ms",500.1),
                    ("actual_infer_hz",1.97),("effective_throughput_fps",23.75),
                    ("save_failures",1),("throttled_nonzero",None),("decoded_images",2),
                    ("mode","throughput"),("rss_growth_mib",33),("provenance_checked",False)):
            with self.subTest(key=k):
                self.assertFalse(pi_passes(self.p["edge"],dict(self.run,**{k:v})))

    def test_incomplete_and_failed_runs(self):
        for k,v in (("truck_fp",1),("valid_ap",float("nan")),("max_abs_delta_ap",.006),
                    ("max_abs_delta_small_recall",.03),("integrated",False),("six_clips_checked",False),
                    ("pi_runs",self.row["pi_runs"][:2]),("pi_runs",self.row["pi_runs"][:1]*3)):
            self.results["B_26n"] = dict(self.row,**{k:v})
            self.assertIsNone(choose(self.p,self.results))
        self.results.pop("A_ssdlite")
        with self.assertRaises(ValueError):
            choose(self.p,self.results)

    def test_ties(self):
        self.results["B_11n"] = self.row
        self.results["B_26n"] = dict(self.row,valid_ap=.9,video_f1=.5)
        self.assertEqual(choose(self.p,self.results),"B_11n")
        self.results["B_26n"] = dict(self.row,valid_ap=.2,valid_small_recall=.7)
        self.assertEqual(choose(self.p,self.results),"B_26n")
        self.results["B_26n"] = deepcopy(self.row)
        for r in self.results["B_26n"]["pi_runs"]:
            r["infer_latency_p95_ms"] = 400
        self.assertEqual(choose(self.p,self.results),"B_26n")


if __name__ == "__main__":
    unittest.main()

