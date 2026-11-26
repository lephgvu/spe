"""Runner checks for configuration, repeatability and saved-run integrity."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from experiments.run_experiments import load_configs, simulate, validate

ROOT = Path(__file__).resolve().parents[1]


def tiny_config():
    c = json.loads((ROOT / "configs/smoke.json").read_text())
    c.update(t0=0, t1=1.5, tend=2)
    return c


class RunnerTests(unittest.TestCase):
    def test_invalid_config_is_rejected(self):
        cases = []
        for key, value in [("alpha",-1), ("p",1), ("t1",0), ("tend",1),
                           ("replications",0), ("base_seed",1.5)]:
            c = tiny_config(); c[key] = value; cases.append(c)
        for key, value in [("c",1.9), ("B",2.9), ("mean_service_s",float("nan"))]:
            c = tiny_config(); c["resources"]["CPU"][key] = value; cases.append(c)
        for c in cases:
            with self.subTest(config=c), self.assertRaises(ValueError): validate(c)

    def test_same_seed_reproduces_business_results(self):
        c = tiny_config()
        first, second = simulate(c,261), simulate(c,261)
        for row in (first,second): row["whole_run"].pop("wall_time")
        self.assertEqual(first,second)
        self.assertEqual(first["status"],"COMPLETED")
        m = first["metrics"]
        self.assertEqual(m["N"],m["completed"]+m["dropped"]+m["unfinished"])

    def test_duplicate_config_ids_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"suite.json"
            path.write_text(json.dumps(dict(defaults=tiny_config(), cases=[{},{}])))
            with self.assertRaises(ValueError): load_configs(path)

    def test_cli_writes_manifest_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp)/"config.json"; out = Path(tmp)/"output"
            config.write_text(json.dumps(tiny_config()))
            command = [sys.executable,"-B",str(ROOT/"experiments/run_experiments.py"),
                       "--config",str(config),"--output",str(out)]
            first = subprocess.run(command,cwd=ROOT,capture_output=True,text=True)
            self.assertEqual(first.returncode,0,first.stderr)
            manifest = json.loads((out/"manifest.json").read_text())
            self.assertEqual(manifest["configs"],[tiny_config()])
            key = "src/spe_sim/network.py"
            self.assertEqual(manifest["source_sha256"][key],
                             hashlib.sha256((ROOT/key).read_bytes()).hexdigest())
            before = (out/"runs.jsonl").read_bytes()
            record = json.loads(before)
            self.assertEqual((record["seed"],record["replication"],record["status"]),(261,0,"COMPLETED"))
            second = subprocess.run(command,cwd=ROOT,capture_output=True,text=True)
            self.assertNotEqual(second.returncode,0)
            self.assertIn("choose a new directory",second.stderr)
            self.assertEqual((out/"runs.jsonl").read_bytes(),before)

    def test_single_queue_driver_supports_six_configurations(self):
        for model,servers,capacity in [("MM1",1,None),("MM1K",1,5),("MMinf",None,None),
                                       ("MMnn",3,3),("MMc",3,None),("MMcK",3,8)]:
            with self.subTest(model=model):
                c=tiny_config();c.update(kind="single",model=model,alpha=2,
                    resources={"Queue":dict(c=servers,B=capacity,mean_service_s=.1)})
                validate(c);row=simulate(c,261)
                self.assertEqual(row["status"],"COMPLETED")
                m=row["metrics"]
                self.assertEqual(m["N"],m["completed"]+m["dropped"]+m["unfinished"])
                if model in ("MMnn","MMinf"):self.assertEqual(m["stations"]["Queue"]["Lq"],0)
