"""A delayed admission ACK must not prevent an independent LP from progressing."""
import unittest
from bkitevsim.core.event import Event
from bkitevsim.core.logical_coProcess import BkSysCoEventLoop, BkSysCoLogicalProcess
from spe_sim.contracts import OperationPayload, EVENT_ADMISSION_ACK
from spe_sim.operations import OperationManager
from tests.trace_utils import print_table


class DelayedAdmissionAckTests(unittest.TestCase):
    def test_other_lp_progresses_while_sender_waits(self):
        loop = BkSysCoEventLoop(end_time=4)
        trace = []

        class Sender(BkSysCoLogicalProcess):
            async def coroutine_run(self):
                await self.advance_time(1)
                record = manager.create(1, 2)
                trace.append((loop.current_time, "send", manager.pending_count))
                self.send_event(Event(1, 1, 2, "SEND", record.operation_id))
                await manager.wait_ack(record)
                trace.append((loop.current_time, "resume", manager.pending_count))

            def handle_event(self, event):
                manager.on_ack(event)

        class Receiver(BkSysCoLogicalProcess):
            def handle_event(self, event):
                self.send_event(Event(3, 2, 1, EVENT_ADMISSION_ACK,
                    OperationPayload(operation_id=event.payload, accepted=True)))

        class Independent(BkSysCoLogicalProcess):
            async def coroutine_run(self):
                self.send_event(Event(2, 3, 3, "WORK"))

            def handle_event(self, event):
                trace.append((loop.current_time, "work", manager.pending_count))

        sender = Sender(1)
        manager = OperationManager(1, lambda e: sender.send_event(e),
            future_factory=loop.create_future,
            lp_exists=lambda lp_id: lp_id in loop._lp_instances)
        for lp in (sender, Receiver(2), Independent(3)): loop.register_lp(lp)
        result = loop.run()
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(trace, [(1, "send", 1), (2, "work", 1), (3, "resume", 0)])
        print_table("Delayed admission ACK: observed progress", ["Sim time", "Action", "Pending operations"], trace)
