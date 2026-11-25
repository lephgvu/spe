"""Integration checks for causality, delivery failures and the end-time boundary."""
import unittest
from bkitevsim.core.event import Event
from bkitevsim.core.logical_coProcess import BkSysCoEventLoop, BkSysCoLogicalProcess
from tests.test_v02_continuation import CascadingLP


class SchedulerBoundaryTests(unittest.TestCase):
    def test_past_event_fails_run(self):
        class BackwardLP(BkSysCoLogicalProcess):
            def handle_event(self, event):
                self.send_event(Event(.5, 1, 1, "PAST"))
        loop = BkSysCoEventLoop(end_time=2)
        loop.register_lp(BackwardLP(1))
        loop.schedule_event(Event(1, 1, 1, "FIRST"))
        result = loop.run()
        self.assertEqual(result["status"], "FAILED")
        self.assertIn("not in the past", result["failure_reason"])

    def test_nonfinite_timestamps_are_rejected(self):
        loop = BkSysCoEventLoop(end_time=2)
        for t in (float("nan"), float("inf")):
            with self.subTest(timestamp=t), self.assertRaises(ValueError):
                loop.schedule_event(Event(t, 1, 1, "INVALID"))

    def test_missing_receiver_fails_run(self):
        loop = BkSysCoEventLoop(end_time=2)
        loop.schedule_event(Event(1, 1, 99, "MISSING"))
        result = loop.run()
        self.assertEqual(result["status"], "FAILED")
        self.assertIn("99", result["failure_reason"])

    def test_new_events_at_end_time_are_processed(self):
        loop = BkSysCoEventLoop(end_time=1)
        lp = CascadingLP(1)
        loop.register_lp(lp)
        loop.schedule_event(Event(1, 1, 1, "CASCADE_1"))
        result = loop.run()
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(lp.received_events,
                         [("CASCADE_1", 1), ("CASCADE_2", 1), ("CASCADE_3", 1)])
