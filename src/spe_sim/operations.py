# Copyright (C) 2026 SPE Team - Dev 2 (Queueing Network & Asynchronous Operations)
# Asynchronous operation management for the Ingress-CPU-Disk queueing network.
"""
Operations for the communication between LPs.

An operation is one exchange: send ARRIVAL, wait for ADMISSION_ACK. It is not a request:
a request has a request_id, each station visit has a visit_id, each operation has an operation_id.

An operation ends only once, as SUCCEEDED, TIMED_OUT, CANCELLED or FAILED, and its Future
is set only once. Accepted and rejected ACKs both give SUCCEEDED (a rejection drops the
request, it is not an error). Timeout and cancel only stop the waiting, the request is not
changed. Timeouts use simulation time. Duplicate or late ACKs are counted and ignored.
A communication error makes the whole run FAILED.
"""

from __future__ import annotations

import asyncio
import math
from dataclasses import dataclass
from enum import Enum, IntEnum
from typing import Any, Callable, NoReturn, Optional

from bkitevsim.core.event import Event
from .contracts import (
    EVENT_ADMISSION_ACK,
    EVENT_OP_TIMEOUT,
    OperationPayload,
    Request,
    Visit,
)


#Exceptions
class OperationError(Exception):
    """Base class of all operation-level errors."""


class OperationTimeoutError(OperationError):
    """Delivered to waiters when the ACK deadline (simulation time) expires."""


class OperationCancelledError(OperationError):
    """Delivered to waiters when the operation is cancelled."""


class OperationFailedError(OperationError):
    """
    Communication failure.

    Delivered to waiters of every pending operation, and also raised to the caller
    so that the event loop aborts the replication (status FAILED, failure_reason).
    """

#State and records
class OperationState(IntEnum):
    """Operation lifecycle. The integer value is stored compactly per operation."""
    PENDING = 0
    SUCCEEDED = 1
    TIMED_OUT = 2
    CANCELLED = 3
    FAILED = 4


class AckStatus(Enum):
    """Result of OperationManager.on_ack()."""
    RESOLVED = "resolved"                      # pending operation finished by this ACK
    DUPLICATE = "duplicate"                    # operation already SUCCEEDED
    LATE_AFTER_TIMEOUT = "late_after_timeout"  # operation already TIMED_OUT
    LATE_AFTER_CANCEL = "late_after_cancel"    # operation already CANCELLED
    LATE_AFTER_FAIL = "late_after_fail"        # operation already FAILED


@dataclass(slots=True)
class OperationRecord:
    """
    operation_id: Fixed id for the operation ("op-N").
    request_id: Id of the request carried by this operation.
        None for operations that do not belong to a request.
    visit_id: Id of the visit at the destination station.
        None if the destination is Sink.
    sender_id: LP id that created the operation and waits for the ACK.
    receiver_id: LP id that receives the ARRIVAL event.
    created_at: Simulation time when the operation was created.
    deadline_at: Simulation time when OP_TIMEOUT is scheduled.
        None if timeout is disabled.
    state: Current OperationState.
    accepted: Result from the admission ACK.
        None until the operation succeeds.
    future: Future that is resolved only once.
        Its result is the accepted flag. It raises an exception if
        the operation times out, is cancelled or fails.
        None only if creation fails. In that case, create() raises
        an exception and the caller does not receive the operation.
    reason: Text explaining why the operation failed, was cancelled
        or timed out.
    """
    operation_id: str
    request_id: Optional[str]
    visit_id: Optional[str]
    sender_id: int
    receiver_id: int
    created_at: float
    deadline_at: Optional[float]
    state: OperationState = OperationState.PENDING
    accepted: Optional[bool] = None
    future: Optional[asyncio.Future] = None
    reason: Optional[str] = None


_OP_PREFIX = "op-"

# Manager
class OperationManager:
    """
    Manages the operations of one replication, owned by the router.

    The router must pass ADMISSION_ACK events to on_ack() and OP_TIMEOUT events to on_timeout().

    Args:
        owner_lp_id: LP that creates the operations and waits for the ACKs.
        schedule_event: function that schedules an event (the owner's send_event).
        future_factory: creates a Future on the running event loop.
        lp_exists: returns True if an LP id is registered.
        deadline_s: ACK deadline in seconds, None for no timeout (baseline).
        retain_records: keep finished records (for tests).
        trace_enabled: record (t, kind, operation_id, detail) tuples.
    """

    def __init__(
        self,
        owner_lp_id: int,
        schedule_event: Callable[[Event], None],
        future_factory: Callable[[], asyncio.Future],
        lp_exists: Callable[[int], bool],
        deadline_s: Optional[float] = None,
        retain_records: bool = False,
        trace_enabled: bool = False,
    ):
        if deadline_s is not None:
            if not isinstance(deadline_s, (int, float)) or not math.isfinite(deadline_s) or deadline_s <= 0:
                raise ValueError(f"operation deadline must be finite and > 0, got {deadline_s!r}")

        self.owner_lp_id = owner_lp_id
        self._schedule_event = schedule_event
        self._future_factory = future_factory
        self.deadline_s = float(deadline_s) if deadline_s is not None else None
        self._lp_exists = lp_exists

        self._pending: dict[str, OperationRecord] = {}
        self._issued = 0
        # One byte per issued operation: final OperationState (0 while pending).
        # Lets us classify duplicate / late ACKs without keeping every record.
        self._state_codes = bytearray()
        self._records: Optional[dict[str, OperationRecord]] = {} if retain_records else None

        self._failed = False
        self._failure_reason: Optional[str] = None
        self._closed = False
        self._last_t = 0.0

        self.trace_enabled = trace_enabled
        self.trace: list[tuple[float, str, Optional[str], str]] = []

        self._counters = {
            "created": 0,
            "succeeded": 0,
            "acks_accepted": 0,
            "acks_rejected": 0,
            "duplicate_acks": 0,
            "late_acks_after_timeout": 0,
            "late_acks_after_cancel": 0,
            "late_acks_after_fail": 0,
            "timeouts_scheduled": 0,
            "timeouts_processed": 0,
            "timeouts_ignored": 0,
            "timed_out": 0,
            "cancelled": 0,
            "failed": 0,
            "pending_at_close": 0,
        }

    @property
    def pending_count(self) -> int:
        """Number of operations still waiting for an ACK."""
        return len(self._pending)

    @property
    def failed(self) -> bool:
        """True once a communication failure has been signalled."""
        return self._failed

    @property
    def failure_reason(self) -> Optional[str]:
        """Diagnostic text of the first communication failure, if any."""
        return self._failure_reason

    def get_record(self, operation_id: str) -> Optional[OperationRecord]:
        """Return a pending record, or a finished one if retain_records=True."""
        rec = self._pending.get(operation_id)
        if rec is not None:
            return rec
        if self._records is not None:
            return self._records.get(operation_id)
        return None

    def stats(self) -> dict[str, Any]:
        """Snapshot of counters plus failure information."""
        out: dict[str, Any] = dict(self._counters)
        out["pending"] = len(self._pending)
        out["failed_run"] = self._failed
        out["failure_reason"] = self._failure_reason
        return out

    def create(
        self,
        t: float,
        receiver_id: int,
        request: Optional[Request] = None,
        visit: Optional[Visit] = None,
    ) -> OperationRecord:
        """
        Create a PENDING operation at time t, and schedule its OP_TIMEOUT if there is a deadline.

        The caller sends the ARRIVAL itself, using payload_for().

        Raises:
            OperationFailedError: the manager failed or is closed, or the receiver LP does not exist.
        """
        if self._failed:
            raise OperationFailedError(f"manager already failed: {self._failure_reason}")
        if self._closed:
            raise OperationFailedError("operation manager is closed")
        if not isinstance(t, (int, float)) or not math.isfinite(t) or t < 0:
            raise ValueError(f"invalid operation creation time {t!r}")

        self._last_t = t
        self._issued += 1
        op_id = f"{_OP_PREFIX}{self._issued}"
        self._state_codes.append(int(OperationState.PENDING))

        deadline_at = (t + self.deadline_s) if self.deadline_s is not None else None
        rec = OperationRecord(
            operation_id=op_id,
            request_id=request.request_id if request is not None else None,
            visit_id=visit.visit_id if visit is not None else None,
            sender_id=self.owner_lp_id,
            receiver_id=receiver_id,
            created_at=float(t),
            deadline_at=deadline_at,
        )
        self._pending[op_id] = rec
        self._counters["created"] += 1
        self._trace(t, "create", op_id, f"to LP {receiver_id}")

        if not self._lp_exists(receiver_id):
            self.fail(f"destination LP {receiver_id} does not exist", operation_id=op_id, t=t)

        rec.future = self._future_factory()

        if deadline_at is not None:
            self._schedule_event(Event(
                timestamp=deadline_at,
                sender_id=self.owner_lp_id,
                receiver_id=self.owner_lp_id,
                event_type=EVENT_OP_TIMEOUT,
                payload=OperationPayload(operation_id=op_id),
            ))
            self._counters["timeouts_scheduled"] += 1
            self._trace(t, "timeout_scheduled", op_id, f"at {deadline_at}")

        return rec

    @staticmethod
    def payload_for(
        record: OperationRecord,
        request: Optional[Request] = None,
        visit: Optional[Visit] = None,
    ) -> OperationPayload:
        """Build the ARRIVAL payload that carries record.operation_id to the destination."""
        return OperationPayload(operation_id=record.operation_id, request=request, visit=visit)

    async def wait_ack(self, record: OperationRecord) -> bool:
        """
        Wait for the ACK. Returns True if accepted, False if rejected.

        Non-blocking for the simulator: only this coroutine is suspended; the
        dispatcher keeps processing events of other LPs. Returns the admission flag
        (True = accepted, False = rejected; both are successful communication).

        Raises:
            OperationTimeoutError / OperationCancelledError / OperationFailedError.
        """
        return await record.future

    #ACK
    def on_ack(self, event: Event) -> AckStatus:
        """
        Handle an ADMISSION_ACK event.

        * Pending operation: SUCCEEDED, Future resolved once with the accepted flag.
        * Already finished operation (duplicate or late ACK): counted and ignored,
        * Unknown operation id or malformed payload: communication failure.
        """
        t = event.timestamp
        self._last_t = t
        if event.event_type != EVENT_ADMISSION_ACK:
            self.fail(f"on_ack received event type {event.event_type!r}", t=t)
        payload = self._payload_of(event)
        op_id = payload.operation_id
        if op_id is None:
            self.fail("ACK payload without operation_id", t=t)

        rec = self._pending.get(op_id)
        if rec is None:
            return self._classify_unmatched_ack(op_id, t)

        if payload.accepted is None:
            self.fail(f"ACK for {op_id} carries no admission result", operation_id=op_id, t=t)

        # Pairing check: the ACK must come from the receiver of this operation and, when it
        # carries a visit, from the same visit.
        if event.sender_id != rec.receiver_id:
            self.fail(
                f"ACK for {op_id} sent by LP {event.sender_id}, expected LP {rec.receiver_id}",
                operation_id=op_id, t=t)
        if (payload.visit is not None and rec.visit_id is not None
                and payload.visit.visit_id != rec.visit_id):
            self.fail(
                f"ACK for {op_id} carries visit {payload.visit.visit_id}, expected {rec.visit_id}",
                operation_id=op_id, t=t)

        accepted = bool(payload.accepted)
        self._finish(rec, OperationState.SUCCEEDED, t, accepted=accepted)
        self._counters["acks_accepted" if accepted else "acks_rejected"] += 1
        return AckStatus.RESOLVED

    def _classify_unmatched_ack(self, op_id: str, t: float) -> AckStatus:
        # op_id was validated by _payload_of: it is an id this manager issued earlier
        state = OperationState(self._state_codes[self._index_of(op_id) - 1])
        if state is OperationState.SUCCEEDED:
            self._counters["duplicate_acks"] += 1
            status = AckStatus.DUPLICATE
        elif state is OperationState.TIMED_OUT:
            self._counters["late_acks_after_timeout"] += 1
            status = AckStatus.LATE_AFTER_TIMEOUT
        elif state is OperationState.CANCELLED:
            self._counters["late_acks_after_cancel"] += 1
            status = AckStatus.LATE_AFTER_CANCEL
        else:
            self._counters["late_acks_after_fail"] += 1
            status = AckStatus.LATE_AFTER_FAIL
        self._trace(t, "ack_ignored", op_id, status.value)
        return status

    def on_timeout(self, event: Event) -> bool:
        """
        Handle an OP_TIMEOUT event.

        Returns True if a pending operation timed out, False if it had already finished.
        """
        t = event.timestamp
        self._last_t = t
        if event.event_type != EVENT_OP_TIMEOUT:
            self.fail(f"on_timeout received event type {event.event_type!r}", t=t)
        payload = self._payload_of(event)
        op_id = payload.operation_id
        if op_id is None:
            self.fail("timeout payload without operation_id", t=t)

        rec = self._pending.get(op_id)
        if rec is None:
            self._counters["timeouts_ignored"] += 1
            self._trace(t, "timeout_ignored", op_id, "already finished")
            return False

        self._counters["timeouts_processed"] += 1
        self._finish(rec, OperationState.TIMED_OUT, t, reason=f"ACK deadline {self.deadline_s}s expired")
        return True

    def cancel(self, operation_id: str, t: Optional[float] = None, reason: str = "cancelled") -> bool:
        """
        Cancel a pending operation (only stops the waiting).

        Returns False if the operation had already finished.
        """
        t = self._last_t if t is None else t
        self._last_t = t
        rec = self._pending.get(operation_id)
        if rec is None:
            return False
        self._finish(rec, OperationState.CANCELLED, t, reason=reason)
        return True

    def fail(self, reason: str, operation_id: Optional[str] = None, t: Optional[float] = None) -> NoReturn:
        """
        Signal a communication failure and abort the replication in a controlled way.

        The named operation and all other pending operations become FAILED, the first reason is
        kept, and OperationFailedError is raised so the event loop ends the run as FAILED.
        The failure is not counted as a DROPPED request.
        """
        t = self._last_t if t is None else t
        if self._failure_reason is None:
            self._failure_reason = reason
        self._failed = True
        rec = self._pending.get(operation_id) if operation_id is not None else None
        if rec is not None:
            self._finish(rec, OperationState.FAILED, t, reason=reason)
        self._abort_pending(OperationState.FAILED, t, reason)
        self._trace(t, "failed", operation_id, reason)
        raise OperationFailedError(reason)

    def close(self, t: Optional[float] = None, reason: str = "simulation_end") -> int:
        """
        Cancel all pending operations during cleanup.

        Pending operations become CANCELLED, and their waiters receive
        OperationCancelledError. No new operations can be created afterward.

        This does not change request outcomes and is safe to call
        after a loop failure.

        Returns:
            Number of pending operations cancelled.
        """
        t = self._last_t if t is None else t
        n = self._abort_pending(OperationState.CANCELLED, t, reason)
        self._counters["pending_at_close"] += n
        self._closed = True
        return n

    #helpers
    def _abort_pending(self, state: OperationState, t: float, reason: str) -> int:
        recs = list(self._pending.values())
        for rec in recs:
            self._finish(rec, state, t, reason=reason)
        return len(recs)

    def _finish(
        self,
        rec: OperationRecord,
        state: OperationState,
        t: float,
        accepted: Optional[bool] = None,
        reason: Optional[str] = None,
    ) -> None:
        """Single exit point of the lifecycle: PENDING -> final state, exactly once."""
        if rec.state is not OperationState.PENDING:
            return  # already finished; never resolve a Future twice
        rec.state = state
        rec.accepted = accepted
        rec.reason = reason
        self._pending.pop(rec.operation_id, None)
        self._state_codes[self._index_of(rec.operation_id) - 1] = int(state)
        if self._records is not None:
            self._records[rec.operation_id] = rec

        key = {
            OperationState.SUCCEEDED: "succeeded",
            OperationState.TIMED_OUT: "timed_out",
            OperationState.CANCELLED: "cancelled",
            OperationState.FAILED: "failed",
        }[state]
        self._counters[key] += 1
        self._resolve_future(rec, state, accepted, reason)
        self._trace(t, state.name.lower(), rec.operation_id,
                    f"accepted={accepted}" if state is OperationState.SUCCEEDED else (reason or ""))

    @staticmethod
    def _resolve_future(rec: OperationRecord, state: OperationState,
                        accepted: Optional[bool], reason: Optional[str]) -> None:
        fut = rec.future
        if fut is None or fut.done():
            return
        try:
            if state is OperationState.SUCCEEDED:
                fut.set_result(bool(accepted))
                return
            if state is OperationState.TIMED_OUT:
                exc: Exception = OperationTimeoutError(reason or "operation timed out")
            elif state is OperationState.CANCELLED:
                exc = OperationCancelledError(reason or "operation cancelled")
            else:
                exc = OperationFailedError(reason or "operation failed")
            fut.set_exception(exc)
            # Mark the exception as retrieved so asyncio does not log "Future exception
            # was never retrieved" when nobody is awaiting this operation. Waiters that
            # await it later still receive the exception.
            fut.exception()
        except RuntimeError:
            # The asyncio loop that owns the Future is already closed (cleanup after
            # Simulation.run()). Nobody can be waiting any more; the operation state
            # itself has already been updated, so there is nothing else to do.
            pass

    @staticmethod
    def _index_of(operation_id: Optional[str]) -> Optional[int]:
        """Parse 'op-N' into N; None if the text is not of the form 'op-<positive integer>'."""
        if not isinstance(operation_id, str) or not operation_id.startswith(_OP_PREFIX):
            return None
        digits = operation_id[len(_OP_PREFIX):]
        if not digits.isdigit():
            return None
        n = int(digits)
        return n if n >= 1 else None

    def _payload_of(self, event: Event) -> OperationPayload:
        """Normalise event.payload to OperationPayload; malformed payload is a failure."""
        p = event.payload
        if isinstance(p, OperationPayload):
            payload = p
        elif isinstance(p, dict):
            payload = OperationPayload(
                operation_id=p.get("operation_id"),
                request=p.get("request"),
                visit=p.get("visit"),
                accepted=p.get("accepted"),
                details=p.get("details"),
            )
        else:
            self.fail(f"malformed payload type {type(p).__name__} in {event.event_type}",
                      t=event.timestamp)
        if payload.operation_id is not None:
            idx = self._index_of(payload.operation_id)
            if idx is None or idx > self._issued:  # malformed id, or never issued by this manager
                self.fail(f"unknown operation id {payload.operation_id!r}", t=event.timestamp)
        return payload

    def _trace(self, t: float, kind: str, operation_id: Optional[str], detail: str) -> None:
        if self.trace_enabled:
            self.trace.append((t, kind, operation_id, detail))
