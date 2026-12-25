"""Unit tests for the common threshold decision, independent of measured scores."""
from copy import deepcopy
import unittest
from analyze34 import GRID, MODELS, RATES, choose, gate


class RuleTests(unittest.TestCase):
    def setUp(self):
        self.before = dict(
            official=[dict(object_id="v",eval_result="TP"),
                      dict(object_id="a",eval_result="FP",video_id="c",matched_track_id="10")],
            events=[dict(kind="hit",scene="c",track="1",assigned="v",repeat_at_positive="False"),
                    dict(kind="hit",scene="S03",track="4",assigned="03.1",repeat_at_positive="False")],
            truck=[dict(truck_alerts="0",id_pre="4",id_back="4",alert_s="[3.0]")])
        self.after = deepcopy(self.before)
        self.rows = [dict(pct=p,model=k,hz=h,flags="",gain=0,reg_delta=0,fp_delta=0,extras_delta=0)
                     for p in GRID for k in MODELS for h in RATES]

    def test_preexisting_error_cannot_hide_a_new_one(self):
        self.assertEqual(gate(self.before,self.after), [])
        self.after["official"][1]["matched_track_id"] = "12"
        self.assertIn("new_fp",gate(self.before,self.after))

    def test_lost_positive_or_emission(self):
        self.after["official"][0]["eval_result"] = "FN"
        self.after["events"].pop()
        self.assertEqual(gate(self.before,self.after),["lost_tp","lost_hit"])

    def test_vehicle_false_alarm_and_recovery(self):
        self.after["truck"][0].update(truck_alerts="1",id_back="2")
        self.assertEqual(gate(self.before,self.after),["truck","sign_03.1"])

    def test_duplicate_or_unmatched(self):
        for kind in ("unmatched","outside","moving","review","duplicate","NORMAL"):
            self.after["events"].append(dict(self.before["events"][0],kind=kind,ref="v",repeat_at_positive="True"))
            self.assertEqual(gate(self.before,self.after),["new_extras","new_repeats"])
            self.after["events"].pop()

    def test_sensitivity_only_can_veto(self):
        for r in self.rows:
            if r["hz"]==8 and r["pct"]==30:
                r["gain"]=9
        self.assertEqual(choose(self.rows)[1],40)
        for r in self.rows:
            if r["hz"]==2 and r["pct"]<=37:
                r["gain"]=1
        self.assertEqual(choose(self.rows)[1],37)
        next(r for r in self.rows if r["hz"]==8 and r["pct"]==37)["flags"]="new_fp"
        self.assertEqual(choose(self.rows)[1],36)

    def test_incomplete_refused(self):
        with self.assertRaises(ValueError):
            choose(self.rows[:-1])


if __name__ == "__main__":
    unittest.main(verbosity=2)