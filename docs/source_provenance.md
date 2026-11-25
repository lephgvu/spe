# Source provenance

## Event and priority queues

The course framework and Dev1 contributions were taken from
[archeswyrt/SPE_BTL at e22f5bf](https://github.com/archeswyrt/SPE_BTL/commit/e22f5bf).
The source commit records the author as Gia Huy. Copyright comments identify
the original teacher framework and Dev1 modifications; those notices are retained.

| Upstream path | Path in this repository |
| --- | --- |
| `bkitevsim/core/event.py` | `src/bkitevsim/core/event.py` |
| `bkitevsim/queues/` | `src/bkitevsim/queues/` |
| `tests/test_v01_heap_boundary.py` | `tests/test_v01_heap_boundary.py` |
| `tests/trace_utils.py` | `tests/trace_utils.py` |
| `tests/__init__.py` | `tests/__init__.py` |

Integration changes in this step:

- Add package discovery for the src layout and small package initializers.
- Clarify that Event dataclass comparisons include additional fields, while
  simulation queues break timestamp ties using an insertion sequence.
- Correct an outdated PriorityQueue header referring to LadderQueue.
- Remove trailing whitespace from the imported Event module.
- Add one regression test that reverses sender IDs and event types to ensure
  these fields cannot reorder events with the same priority.

The four upstream V01 tests remain present. Scheduler, queueing stations,
request contracts and network operations are integrated in subsequent steps.
This is a source import with explicit attribution; it does not recreate the
upstream commit history or reassign its authorship to the integrator.
