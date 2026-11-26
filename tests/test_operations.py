"""Operation lifecycle checks adapted and expanded from the YY-A handoff tests."""
import asyncio
import unittest

from bkitevsim.core.event import Event
from spe_sim.contracts import (
    Request, Visit, OperationPayload, EVENT_ADMISSION_ACK, EVENT_OP_TIMEOUT,
)
from spe_sim.operations import (
    OperationManager, OperationState, AckStatus, OperationTimeoutError,
    OperationCancelledError, OperationFailedError,
)
from tests.trace_utils import print_table


def ack(record, t=1, accepted=True, sender=2, visit=None):
    return Event(t, sender, 1, EVENT_ADMISSION_ACK,
                 OperationPayload(operation_id=record.operation_id,
                                  accepted=accepted, visit=visit))


def timeout(record, t=2):
    return Event(t, 1, 1, EVENT_OP_TIMEOUT,
                 OperationPayload(operation_id=record.operation_id))


class OperationLifecycleTests(unittest.IsolatedAsyncioTestCase):
    def manager(self, deadline=None):
        return OperationManager(
            1, lambda event: None,
            future_factory=asyncio.get_running_loop().create_future,
            lp_exists=lambda lp_id: lp_id == 2, deadline_s=deadline,
        )

    async def test_ack_pairing_and_duplicate(self):
        manager = self.manager()
        a, b = manager.create(0, 2), manager.create(0, 2)
        rows = []

        def record(label, result):
            rows.append([label, a.state.name, b.state.name, manager.pending_count, result])

        record("Create A and B", "waiting")
        status = manager.on_ack(ack(b))
        record("ACK B", status.value)
        self.assertEqual(status, AckStatus.RESOLVED)
        self.assertFalse(a.future.done())
        self.assertTrue(await manager.wait_ack(b))
        self.assertEqual(manager.pending_count, 1)
        status = manager.on_ack(ack(b))
        record("Duplicate ACK B", status.value)
        self.assertEqual(status, AckStatus.DUPLICATE)
        self.assertFalse(a.future.done())
        status = manager.on_ack(ack(a, t=2, accepted=False))
        record("ACK A: rejected", status.value)
        self.assertFalse(await manager.wait_ack(a))
        self.assertEqual((a.state, b.state), (OperationState.SUCCEEDED, OperationState.SUCCEEDED))
        self.assertEqual(manager.stats()["duplicate_acks"], 1)
        self.assertEqual(manager.stats()["succeeded"], 2)
        self.assertEqual(manager.pending_count, 0)
        print_table("Operation pairing: observed states", ["Event", "A", "B", "Pending", "ACK result"], rows)

    async def test_timeout_and_late_ack(self):
        manager = self.manager(deadline=2)
        request = Request("R1", 0)
        record = manager.create(0, 2, request=request)
        self.assertTrue(manager.on_timeout(timeout(record)))
        with self.assertRaises(OperationTimeoutError):
            await manager.wait_ack(record)
        self.assertEqual(manager.on_ack(ack(record, t=3)), AckStatus.LATE_AFTER_TIMEOUT)
        self.assertEqual(record.state, OperationState.TIMED_OUT)
        self.assertIsNone(request.outcome)
        self.assertEqual(manager.pending_count, 0)

    async def test_cancel_and_late_ack(self):
        manager = self.manager()
        request = Request("R1", 0)
        record = manager.create(0, 2, request=request)
        self.assertTrue(manager.cancel(record.operation_id, 1))
        self.assertFalse(manager.cancel(record.operation_id, 1.5))
        with self.assertRaises(OperationCancelledError):
            await manager.wait_ack(record)
        self.assertEqual(manager.on_ack(ack(record, t=2)), AckStatus.LATE_AFTER_CANCEL)
        self.assertEqual(record.state, OperationState.CANCELLED)
        self.assertIsNone(request.outcome)
        self.assertEqual(manager.pending_count, 0)

    async def test_invalid_ack_fails_all_pending_operations(self):
        for kind in ("sender", "visit", "unknown_id", "payload"):
            with self.subTest(kind=kind):
                manager = self.manager()
                request = Request("R1", 0)
                visit = Visit("R1", "R1-CPU-1", "CPU", 0)
                a = manager.create(0, 2, request=request, visit=visit)
                b = manager.create(0, 2)
                event = ack(a)
                if kind == "sender": event.sender_id = 99
                elif kind == "visit": event.payload.visit = Visit("R1", "wrong", "CPU", 0)
                elif kind == "unknown_id": event.payload.operation_id = "op-999"
                else: event.payload = "invalid payload"
                with self.assertRaises(OperationFailedError): manager.on_ack(event)
                self.assertTrue(manager.failed)
                self.assertEqual(manager.pending_count, 0)
                for record in (a, b):
                    self.assertEqual(record.state, OperationState.FAILED)
                    with self.assertRaises(OperationFailedError): await manager.wait_ack(record)

    async def test_ack_timeout_tie_first_terminal_event_wins(self):
        # Inject handlers in both possible scheduling orders at simulation time 2.
        for first in ("ack", "timeout"):
            with self.subTest(first=first):
                manager = self.manager(deadline=2)
                record = manager.create(0, 2)
                handlers = [(manager.on_ack, ack(record, t=2)),
                            (manager.on_timeout, timeout(record))]
                if first == "timeout": handlers.reverse()
                for handler, event in handlers: handler(event)
                if first == "ack":
                    self.assertTrue(await manager.wait_ack(record))
                    self.assertEqual(record.state, OperationState.SUCCEEDED)
                else:
                    with self.assertRaises(OperationTimeoutError): await manager.wait_ack(record)
                    self.assertEqual(record.state, OperationState.TIMED_OUT)
                self.assertEqual(manager.pending_count, 0)

    async def test_close_cancels_pending_and_prevents_new_operations(self):
        manager = self.manager()
        record = manager.create(0, 2)
        self.assertEqual(manager.close(t=1), 1)
        with self.assertRaises(OperationCancelledError): await manager.wait_ack(record)
        with self.assertRaises(OperationFailedError): manager.create(2, 2)
        self.assertEqual(manager.pending_count, 0)

    async def test_missing_destination_fails_at_creation(self):
        manager = self.manager()
        record = manager.create(0, 2)
        with self.assertRaises(OperationFailedError): manager.create(0, 99)
        with self.assertRaises(OperationFailedError): await manager.wait_ack(record)
        self.assertTrue(manager.failed)
        self.assertEqual(manager.pending_count, 0)
