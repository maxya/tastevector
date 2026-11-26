import copy
import tempfile
import unittest
from pathlib import Path
from tastevector.core import Invalid, load, train, rank, next_pair, evaluate, validate_data

ROOT=Path(__file__).resolve().parents[1]/"examples"
class TestCore(unittest.TestCase):
    def setUp(self):
        self.d=load(ROOT/"feedback.json");self.new=load(ROOT/"candidates.json");self.p=train(self.d)
    def test_direction(self):
        self.assertGreater(self.p["weights"][0],0);self.assertLess(self.p["weights"][3],0)
    def test_deterministic(self): self.assertEqual(self.p,train(self.d))
    def test_unseen(self):
        result=rank(self.p,self.new,"unseen");self.assertFalse(result["abstain"]);self.assertEqual(result["preferred_id"],"brief")
    def test_opposite(self):
        p=train(load(ROOT/"opposite-feedback.json"));self.assertEqual(rank(p,self.new,"unseen")["preferred_id"],"elaborate")
    def test_cold_start(self):
        p=train(dict(self.d,votes=[]));self.assertEqual(rank(p,self.new,"unseen")["reason"],"insufficient_feedback")
    def test_scope_mismatch(self):
        with self.assertRaises(Invalid): rank(self.p,dict(self.new,scope="other"),"unseen")
    def test_out_of_range(self):
        d=copy.deepcopy(self.new);d["candidates"][0]["features"][1]=1
        self.assertEqual(rank(self.p,d,"unseen")["reason"],"outside_training_range")
    def test_low_margin(self):
        d=copy.deepcopy(self.new)
        for c in d["candidates"]:c["features"]=[.5,.5,.5,.5]
        self.assertEqual(rank(self.p,d,"unseen")["reason"],"low_margin")
    def test_cross_task(self):
        d=dict(self.d,votes=[{"a":"t0-a","b":"t1-b","choice":"a"}])
        with self.assertRaises(Invalid): validate_data(d)
    def test_duplicate(self):
        v=self.d["votes"][0];d=dict(self.d,votes=[v,dict(a=v["b"],b=v["a"],choice="b")])
        with self.assertRaises(Invalid): validate_data(d)
    def test_bad_feature(self):
        for val in [float("nan"),True,-1,2]:
            d=copy.deepcopy(self.new);d["candidates"][0]["features"][0]=val
            with self.subTest(val=val),self.assertRaises(Invalid): validate_data(d)
    def test_ties_and_skips(self):
        d=dict(self.d,votes=[dict(v,choice="tie" if i%2 else "skip") for i,v in enumerate(self.d["votes"])])
        p=train(d);self.assertEqual(p["decisive_votes"],0);self.assertEqual(p["nondecisive_votes"],18)
    def test_next(self):
        pair=next_pair(self.p,self.new,"unseen")["pair"];self.assertIsNotNone(pair)
        d=dict(self.new,votes=[dict(pair,choice="skip")]);self.assertNotEqual(pair,next_pair(self.p,d,"unseen")["pair"])
    def test_evaluate(self):
        ev=evaluate(self.d);self.assertEqual(ev["tasks"],6);self.assertEqual(ev["decisive_pairs"],18);self.assertEqual(ev["accuracy"],1.0)
    def test_duplicate_json(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"x.json";p.write_text('{"a":1,"a":2}')
            with self.assertRaises(Invalid): load(p)
