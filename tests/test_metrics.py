"""Known-answer measurement checks, independent of stochastic experiments."""
import random
import unittest
from spe_sim.contracts import Request
from spe_sim.metrics import MetricsCollector
from spe_sim.network import NetworkStreams, build_network
from tests.net_test_utils import ScriptedGaps
from tests.trace_utils import print_table


def resources():
    return {"Queue": dict(c=1, B=2, mean_service_s=2)}


class MetricsTests(unittest.TestCase):
    def test_cohort_differs_from_completion_window(self):
        collector = MetricsCollector(1, 3, resources())
        cases = [("A", 0, 2), ("B", 1, 3), ("C", 3, 5)]
        requests = {rid: Request(rid, born) for rid, born, end in cases}
        callbacks = []
        for rid, born, end in cases:
            callbacks.append((born, "arrival", rid))
            callbacks.append((end, "complete", rid))
        for t, kind, rid in sorted(callbacks):
            request = requests[rid]
            if kind == "arrival": collector.on_external_arrival(request, t)
            else:
                request.outcome, request.terminal_t = "COMPLETED", t
                collector.on_terminal(request, t)
        result = collector.finalize(5)
        self.assertEqual(set(collector.cohort), {"B"})
        self.assertEqual((result["N"], result["completed"], result["unfinished"]), (1, 1, 0))
        self.assertEqual(result["R"], 2)
        self.assertEqual(collector.exits, 1)
        self.assertEqual(result["X"], .5)
        rows = [[rid, born, end, rid in collector.cohort, 1 <= end < 3]
                for rid, born, end in cases]
        print_table("Measurement window [1,3): arrival selection versus completion",
                    ["Request", "Arrival", "Completion", "Arrives in window?", "Counts toward X?"], rows)
        print_table("Observed metric results", ["Metric", "Actual", "Expected"],
                    [["Selected requests N", result["N"], 1], ["Selected completed", result["completed"], 1],
                     ["R (s)", result["R"], 2], ["Window completions", collector.exits, 1],
                     ["X (requests/s)", result["X"], .5]])

    def test_hand_calculated_integrals_and_outcomes(self):
        collector = MetricsCollector(0, 5, resources())
        a, b, c = [Request(rid, t) for rid, t in [("A",0), ("B",.5), ("C",1)]]
        for request in (a,b,c): collector.on_external_arrival(request, request.external_arrival_t)
        collector.on_state_change("Queue", 0, 0, 1)
        collector.on_state_change("Queue", .5, 1, 1)
        c.outcome = "DROPPED"; collector.on_terminal(c, 1)
        collector.on_state_change("Queue", 2, 0, 1)
        a.outcome = "COMPLETED"; collector.on_terminal(a, 2)
        collector.on_state_change("Queue", 4, 0, 0)
        b.outcome = "COMPLETED"; collector.on_terminal(b, 4)
        result = collector.finalize(5)
        for metric, expected in [("R",2.75), ("P_drop",1/3), ("U_max",.8), ("X",.4)]:
            self.assertAlmostEqual(result[metric], expected)
        self.assertAlmostEqual(result["stations"]["Queue"]["Lq"], .3)
        self.assertEqual((result["N"], result["completed"], result["dropped"], result["unfinished"]), (3,2,1,0))
        node = collector.nodes["Queue"]
        self.assertAlmostEqual(node["area_s"], 4)
        self.assertAlmostEqual(node["area_q"], 1.5)
        print_table("Shared collector: fixed one-server trace over [0,5)",
                    ["Metric", "Actual", "Expected"], [
            ["Selected/completed/dropped/unfinished",
             str((result["N"], result["completed"], result["dropped"], result["unfinished"])), "(3, 2, 1, 0)"],
            ["Busy server-time (server*s)", node["area_s"], 4],
            ["Waiting request-time (request*s)", node["area_q"], 1.5],
            ["U", f"{result['U_max']:.4f}", "0.8000"],
            ["Lq", f"{result['stations']['Queue']['Lq']:.4f}", "0.3000"],
            ["R of completed requests (s)", result["R"], 2.75],
            ["Observed loss fraction", f"{result['P_drop']:.4f}", "0.3333"],
            ["X (requests/s)", result["X"], .4],
        ])

    def test_empty_window_reports_missing_response_and_loss(self):
        result = MetricsCollector(0, 5, resources()).finalize(6)
        self.assertEqual(result["N"], 0)
        self.assertIsNone(result["R"])
        self.assertIsNone(result["P_drop"])
        self.assertEqual(result["X"], 0)

    def test_unfinished_is_reported_separately(self):
        collector = MetricsCollector(0, 5, resources())
        collector.on_external_arrival(Request("pending", 1), 1)
        result = collector.finalize(6)
        self.assertEqual((result["N"], result["completed"], result["dropped"], result["unfinished"]), (1,0,0,1))
        self.assertIsNone(result["R"])
        self.assertEqual(result["P_drop"], 0)
        print_table("Unfinished request: observed outcome counts",
                    ["Selected", "Completed", "Dropped", "Unfinished", "R", "Observed loss"],
                    [[result["N"], result["completed"], result["dropped"], result["unfinished"], result["R"], result["P_drop"]]])

    def test_collector_integrates_with_no_feedback_network(self):
        specs = {n: dict(c=1, B=5, mean_service_s=mean)
                 for n,mean in [("Ingress",1), ("CPU",2), ("Disk",3)]}
        collector = MetricsCollector(0, 6, specs)
        streams = NetworkStreams(ScriptedGaps([0,.5]), random.Random(0),
                                 random.Random(1), random.Random(2), random.Random(3))
        network = build_network(alpha=1, p=0, ingress=specs["Ingress"], cpu=specs["CPU"],
            disk=specs["Disk"], end_time=6, streams=streams, metrics=collector,
            service_time_generators={"Ingress":lambda:1, "CPU":lambda:2, "Disk":lambda:3})
        outcome = network.run()
        self.assertEqual(outcome.status, "COMPLETED")
        result = collector.finalize(6)
        self.assertEqual((result["N"], result["completed"], result["dropped"], result["unfinished"]), (2,2,0,0))
        self.assertEqual(result["R"], 3.75)
        self.assertAlmostEqual(result["X"], 1/3)
        self.assertAlmostEqual(result["stations"]["CPU"]["U"], 2/3)
        self.assertAlmostEqual(result["stations"]["Ingress"]["Lq"], 1/12)
        self.assertEqual(result["stations"]["Disk"]["U"], 0)
