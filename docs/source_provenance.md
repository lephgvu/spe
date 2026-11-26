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

## Logical processes and coroutine scheduler

`src/bkitevsim/core/logical_process.py`,
`src/bkitevsim/core/logical_coProcess.py` and
`tests/test_v02_continuation.py` are imported from the same upstream Dev1 commit
`e22f5bf`. Original notices are retained. Integration changes:

- Normalize trailing whitespace and update the queue implementation description.
- Retain the final handoff's guard against nonfinite and past event timestamps.
- Record actual later-event observations in the V02 coroutine test, replacing
  a prewritten expected-time string with handler evidence and assertions.
- Add scheduler boundary tests for past/nonfinite timestamps, an unknown receiver
  and cascading events created exactly at the simulation end time.

The scheduler currently drains ready callbacks through CPython's internal
`asyncio._ready` queue. Checks are run on CPython 3.14.6. This integration does
not claim compatibility with alternative event-loop implementations.

## Shared contracts and a single service station

`src/spe_sim/contracts.py`, `src/spe_sim/queue_node.py` and
`tests/test_v03_single_server.py` originate from Dev1's files at `e22f5bf`.
They are integrated using the versions retained in the YY-A handoff, including
these previously checked integration changes:

- Reject fractional/boolean server counts and capacities and invalid service means.
- Support `None` for unlimited capacity or servers, for later single-queue studies.
- Reject nonfinite or negative generated service durations.
- Describe the callback as reporting the new station state.

This step moves the model into `spe_sim`, updates its imports, and normalizes
trailing whitespace. The V03 labels now describe a deterministic verification
trace rather than an M/M/1/K experiment: its arrivals and service durations are
fixed, so no steady-state Markovian claim is made. The small collector in this
test is a verification helper; the experiment collector is integrated later.
Original copyright notices remain in the imported files.

## Two-server verification

`tests/test_v04_multi_server.py` originates from Dev1's test at `e22f5bf`,
as retained in the YY-A handoff. Integration changes update package imports,
label the fixed-arrival/fixed-service trace as deterministic, and shorten the
printed actions. The model counts busy identical servers; the trace does not
claim to observe persistent server IDs. An added assertion checks the complete
observed state sequence, so unexpected callbacks or incorrect state values
fail the test rather than merely printing a FAIL row. QueueNodeLP itself is
unchanged in this step.

## Simulation assembly and fail-fast tests

Simulation, the dispatcher module and the five fail-fast tests originate from
the teacher framework and Dev1 snapshot at `e22f5bf`, using the versions retained
in the YY-A handoff. The sequential dispatcher retains the handoff's timestamp
guard. Integration edits update QueueNodeLP imports, expose Simulation and
SimulationOptions through `bkitevsim.core`, normalize whitespace, correct
undefined LogicalProcess type names to BkSysLogicalProcess, and log the actual
selected dispatcher class. A new smoke test checks public model registration,
LP creation, dispatcher selection and event execution together. Existing notices
are retained. Inherited dispatcher alternatives remain framework code; the
project's coroutine LPs select BkSysCoEventLoop.

## Dev2 network and admission operations

`src/spe_sim/network.py`, `src/spe_sim/operations.py`,
`tests/net_test_utils.py` and `tests/test_v06_no_feedback_chain.py` originate
from the Dev2 contributions merged into upstream `main` at
[a86871d](https://github.com/archeswyrt/SPE_BTL/commit/a86871d65c68efb488143c086ef3de024fea8cd8).
The versions retained in the YY-A handoff include the local StationConfig
validation guard. This integration preserves those implementations, moves their
imports into `spe_sim`, removes references to private planning notes from module
documentation and normalizes whitespace. Existing copyright notices are retained.

This checkpoint integrates only the deterministic p=0 network test. The module
also contains feedback and operation lifecycle paths; their dedicated tests
are added in subsequent review steps. No experiment results are claimed here.

## Dev2 deterministic feedback trace

`tests/test_v05_feedback_coroutine_future.py` is imported from the Dev2 version
merged at upstream `a86871d`, as retained in the YY-A handoff. Integration edits
update imports for `spe_sim` and remove trailing whitespace. Model source is
unchanged. The test deliberately forces A through Disk exactly once; the p=0.3
argument is not the routing mechanism in this verification case. Assertions
check service intervals, visit IDs, actual wait/resume records, CPU state,
request conservation and operation/completion cleanup.

## Dev2 feedback rejection trace

`tests/test_v07_feedback_drop_cpu_full.py` is imported from upstream Dev2 at
`a86871d`, using the YY-A handoff version. Only package imports and trailing
whitespace are adapted. Model implementations are unchanged. The test checks
that a returning request is rejected exactly once at a full CPU, Disk has
already released its server, no retry occurs, and ACK rejection remains a
successful operation. It also distinguishes station visit rejection (1/3)
from end-to-end request loss (1/2).

## Operation lifecycle and delayed admission ACK checks

`tests/test_operations.py` adapts and expands the operation checks from the YY-A
handoff's `test_final_integration.py`. Separate cases now assert the waiter's
result/exception as well as final state, late/duplicate ACK classification and
pending-operation cleanup. Added boundary cases cover malformed/unknown ACKs,
visit mismatch, missing destination and close. `tests/test_delayed_ack.py` adapts
the handoff's three-LP delayed admission test and prints actual send/work/resume
observations. These are integration verification additions; they do not change
or replace Dev2's operation implementation. Same-time handler-order tests use
explicit unit-test injection; the delayed admission test runs the DES scheduler.

## Shared measurement collector

`src/spe_sim/metrics.py` is imported from the YY-A handoff collector, with added
method/class documentation and unchanged calculation logic. `tests/test_metrics.py`
adapts its hand-calculation, boundary, empty/unfinished checks from the handoff's
`test_final_integration.py`. The arrival-window selection test now feeds callbacks chronologically
and displays membership and completion-window inclusion separately. A new
integration check connects the shared collector to the existing p=0 network
trace. No stochastic experiment results are introduced by this checkpoint.

The metrics test output now uses explicit arrival-window wording instead of
cohort labels. Additional output displays actual collector areas, outcome
counts and an unfinished-request example, with assertions against the known
one-server trace. These changes affect verification output/documentation only;
the shared collector calculation code is unchanged.

## JSON runner and smoke configuration

`experiments/run_experiments.py`, `src/spe_sim/single_queue.py` and
`configs/smoke.json` are adapted from the YY-A handoff's run.py, single_queue.py
and smoke configuration. Imports follow the src package layout. Source hashes
now include the src framework/model packages and the relocated runner, using
repository-relative keys. JSON configuration reading accepts a UTF-8 BOM for
PowerShell-created files. The runner's measurement/replication logic is retained.
New runner checks cover invalid inputs, duplicate suite IDs, same-seed business
repeatability, CLI manifest/output protection and short execution of the six
single-queue configurations. Those short runs are not analytical validation.

## Single-queue analytical references

`src/spe_sim/theory.py` retains the YY-A handoff's reference formulas.
`configs/mm1_check.json` selects the handoff's lambda=5, mu=10 M/M/1 case
for one initial run. `tests/test_theory.py` checks hand-solvable analytical
examples for all six model types and unstable M/M/1 input. M/M/1 teaching
formulas are cross-checked with Bertsekas and Gallager, Data Networks, Chapter 3
(https://web.mit.edu/dimitrib/www/Queueing_Data_Nets.pdf). A single simulated run
is not reported as conclusive statistical validation.

## Replication analysis

`experiments/analyze_results.py` adapts analyze.py from the YY-A handoff,
including its controlled-factor selection guard. Imports follow the src layout;
a new analysis_manifest.json records analysis source/input hashes and library
versions. Mean/Student-t CI formulas and saved-run validation logic are retained.
Seven analysis checks cover a known-answer Student-t interval, missing/single
samples, zero observed variation, incomplete/duplicate/failed runs, mixed source
versions and factor controls. The statistical method is referenced to NIST's
confidence limits for the mean (linked in README). The new M/M/1 configuration
uses ten replications; no prior one-run record is pooled into that batch.

## Six-model validation suite

`configs/single_validation.json` is copied unchanged from the YY-A handoff.
Its 12 cases specify two arrival rates per model and ten replications per case.
This checkpoint adds configuration and workload documentation only; simulation,
reference and analysis code are unchanged. The full suite is run afresh in the
current repository. Earlier teaching outputs are not pooled into its samples.

## Network pilot configuration and trajectory checks

`configs/pilot.json` is copied unchanged from the YY-A handoff. Two new checks
verify the existing collector's bin integrals and the analyzer's pilot export
against a hand-specified state trace, without changing production code. Bins
before t0 are retained for startup inspection. Pilot evidence is separate from
single-queue validation and from the main network factor-study data.

## Main network factor-study configuration

`configs/network_study.json` is copied unchanged from the YY-A handoff. It
specifies seven configurations and ten replications per case, with one shared
BASE case for both factor studies. Configuration checks confirm that only the
intended factor changes, resources/windows remain fixed and each plotted study
contains four distinct numeric levels. Simulation and analysis code are unchanged.

## Final diagrams and reports

The four-page SPE.drawio document was exported from the user's open Drive
file, edited to match current entry points/classes, and saved back to that
same Drive document. Repository PNGs export the same graph models without
standalone titles, subtitles or prose notes. The original page IDs are retained.
Model/data diagrams add the shared collector, single-queue driver and whole-run
result type; NetworkResult.ok is shown as a read-only property.

README is a short entry point; the detailed English walkthrough was moved to
docs/walkthrough.md. The Phase 2 report is generated from current saved results
and the revised diagrams. The original Phase 1 PDF is retained with its cover
group identifier updated to YY-A. No simulation or analysis code was changed
while preparing these documentation artifacts.

Git attributes preserve the Python line endings used by the recorded source
hashes and treat PDF/PNG files as binary to prevent conversion during checkout.
