"""Known-state checks for pilot time bins and trajectory export."""
from pathlib import Path
import csv
import tempfile
import unittest
from spe_sim.metrics import MetricsCollector
from experiments.analyze_results import plot_pilot


def known_pilot():
    resources={"Queue":dict(c=1,B=2,mean_service_s=1)}
    collector=MetricsCollector(10,20,resources,bin_width=10)
    collector.on_state_change("Queue",0,0,1)
    collector.on_state_change("Queue",5,1,1)
    collector.on_state_change("Queue",15,0,0)
    return resources,collector.finalize(30)


class PilotTests(unittest.TestCase):
    def test_bins_include_startup_and_use_time_integrals(self):
        _,result=known_pilot()
        bins={row["t"]:row for row in result["trajectory"]}
        self.assertEqual(set(bins),{0,10,20})
        for t,busy,waiting in [(0,1,.5),(10,.5,.5),(20,0,0)]:
            self.assertAlmostEqual(bins[t]["busy"],busy)
            self.assertAlmostEqual(bins[t]["Lq"],waiting)
        self.assertAlmostEqual(result["U_max"],.5)
        self.assertAlmostEqual(result["stations"]["Queue"]["Lq"],.5)

    def test_pilot_export_preserves_observed_bin_values(self):
        resources,result=known_pilot()
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            plot_pilot({"CHECK":dict(resources=resources,t0=10)},
                       {"CHECK":[dict(metrics=result)]},out)
            self.assertGreater((out/"pilot.png").stat().st_size,0)
            with (out/"pilot_trajectory.csv").open(encoding="utf-8-sig") as f:
                rows=list(csv.DictReader(f))
            self.assertEqual([float(v["t"]) for v in rows],[0,10,20])
            self.assertEqual([float(v["busy"]) for v in rows],[1,.5,0])
            self.assertEqual([float(v["Lq"]) for v in rows],[.5,.5,0])
