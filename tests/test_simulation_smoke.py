"""Check the public Simulation controller through registration and execution."""
import unittest
from bkitevsim.core import Event, Simulation, SimulationOptions
from bkitevsim.core.logical_coProcess import BkSysCoEventLoop, BkSysCoLogicalProcess


class SelfStartingLP(BkSysCoLogicalProcess):
    def __init__(self, lp_id):
        super().__init__(lp_id)
        self.observed = []

    async def coroutine_run(self):
        self.send_event(Event(1, self.lp_id, self.lp_id, "FIRST"))

    def handle_event(self, event):
        self.observed.append((self._event_loop.current_time, event.event_type))
        if event.event_type == "FIRST":
            self.send_event(Event(2, self.lp_id, self.lp_id, "SECOND"))


class SimulationSmokeTests(unittest.TestCase):
    def test_create_register_and_run_coroutine_lp(self):
        sim = Simulation(SimulationOptions(end_time=3), models={"trace": SelfStartingLP})
        lp = sim.create_lp(lp_id=1, model_name="trace")
        result = sim.run()
        self.assertIsInstance(sim.dispatcher, BkSysCoEventLoop)
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(result["events_processed"], 2)
        self.assertEqual(lp.observed, [(1, "FIRST"), (2, "SECOND")])
