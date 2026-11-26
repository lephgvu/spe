"""Known-answer confidence intervals and integrity guards for saved batches."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from experiments.analyze_results import confidence, factor_data, load_runs


class AnalysisTests(unittest.TestCase):
    def write_batch(self, path, count=2, rows=None, hashes=None):
        path.mkdir()
        config=dict(id="unit",replications=count,base_seed=261)
        manifest=dict(configs=[config],source_sha256=hashes or {"model.py":"same"})
        if rows is None:
            rows=[dict(config_id="unit",replication=i,seed=261+i,status="COMPLETED") for i in range(count)]
        (path/"manifest.json").write_text(json.dumps(manifest))
        (path/"runs.jsonl").write_text("".join(json.dumps(row)+"\n" for row in rows))

    def test_student_t_interval_known_values(self):
        mean,low,high,n=confidence(list(range(1,11)))
        self.assertEqual((mean,n),(5.5,10))
        self.assertAlmostEqual(low,3.33414941028,places=8)
        self.assertAlmostEqual(high,7.66585058972,places=8)

    def test_missing_or_single_metric_has_no_interval(self):
        self.assertEqual(confidence([None]),(None,None,None,0))
        self.assertEqual(confidence([None,2]),(2,None,None,1))

    def test_zero_sample_variation_has_zero_width(self):
        self.assertEqual(confidence([2]*10),(2,2,2,10))

    def test_incomplete_batch_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"batch"
            self.write_batch(path,rows=[dict(config_id="unit",replication=0,seed=261,status="COMPLETED")])
            with self.assertRaises(ValueError):load_runs([path])

    def test_duplicate_seed_or_failed_run_is_rejected(self):
        for kind in ("duplicate","failed"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/"batch"
                rows=[dict(config_id="unit",replication=i,seed=261+i,status="COMPLETED") for i in range(2)]
                if kind=="duplicate":rows[1]=copy.deepcopy(rows[0])
                else:rows[1]["status"]="FAILED"
                self.write_batch(path,rows=rows)
                with self.assertRaises(ValueError):load_runs([path])

    def test_mixed_source_versions_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b=Path(tmp)/"a",Path(tmp)/"b"
            self.write_batch(a);self.write_batch(b,hashes={"model.py":"different"})
            with self.assertRaises(ValueError):load_runs([a,b])

    def test_factor_points_keep_controlled_parameters_fixed(self):
        base=dict(kind="network",alpha=40,p=.4,resources={"CPU":{"c":2}},t0=1,t1=10,tend=11)
        high=copy.deepcopy(base);high["alpha"]=80
        wrong=copy.deepcopy(high);wrong["resources"]["CPU"]["c"]=4
        configs={"BASE":base,"A80":high,"CPU4":wrong}
        summary=[dict(config=name,metric=k,mean=.5,CI_low=.4,CI_high=.6)
                 for name in configs for k in ("R","P_drop","U_max")]
        self.assertEqual([r["alpha"] for r in factor_data(configs,summary,"alpha")],[40,80])
        configs["A80"]=copy.deepcopy(base)
        with self.assertRaises(ValueError):factor_data(configs,summary,"alpha")
