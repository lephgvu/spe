# User manual and verification walkthrough

CO3007 - System Performance Evaluation | Group YY-A

This project models a request-processing system with an ingress station, a CPU
station and a disk station. We study how the external arrival rate and the
probability of disk feedback affect response time, request loss and resource use.

Start with the environment setup below. All later PowerShell examples run
from the repository root with `.venv` activated.

## 1. Install and prepare the environment

### 1.1. Prerequisites

The complete project is checked on Windows with CPython 3.14.6. Use Python
3.14 for this walkthrough; the coroutine scheduler uses a CPython-specific
asyncio implementation detail. You need:

- [Python for Windows](https://docs.python.org/3.14/using/windows.html).
- [Git for Windows](https://git-scm.com/install/windows).
- A GitHub account with access to this repository if cloning it.

Install Python/Git using their official instructions, then open a **new
PowerShell terminal** and verify both commands:

```powershell
python --version
git --version
```

If you use the Python install manager, install/select the 3.14 runtime explicitly:

```powershell
py install 3.14
py -V:3.14 --version
```

The `py install` command above belongs to the current Python install manager.
An older Python launcher may not support it; use the official Windows guide
linked above rather than treating the command as a project dependency.
If the default `python` points to another runtime, create the project environment
with `py -V:3.14 -m venv .venv` in step 1.3 instead.

Python should report 3.14.x. If either command is not found, complete its PATH
setup in the official installation instructions and reopen PowerShell before
continuing. No Docker, database, cloud account, API key or separate traffic
generator is required. Internet is needed to clone/download dependencies;
simulation and analysis then run locally.

### 1.2. Obtain the source and enter its root directory

Clone into a parent folder of your choice:

```powershell
git clone https://github.com/lephgvu/spe.git
cd spe
```

If using the submission ZIP instead, extract it and open PowerShell in the
`spe` folder containing README.md and pyproject.toml. Do not clone again inside
that folder. Verify your location:

```powershell
Get-Location
Test-Path pyproject.toml
Test-Path requirements.txt
```

Both Test-Path commands must print True. All later commands run from this root.

### 1.3. Create and activate a project environment

Create `.venv` once, using the Python version verified above:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -c "import sys; print(sys.executable)"
```

The interpreter path must end in `spe\.venv\Scripts\python.exe`. The prompt
normally starts with `(.venv)`. If PowerShell blocks Activate.ps1, allow local
scripts for this terminal session only and retry:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

This policy override is scoped to the current process, not the machine. When
opening a new terminal, enter the repo and activate again; do not recreate
`.venv` each time. Use `deactivate` to leave the environment.

### 1.4. Install the local package and all dependencies

With `.venv` active, install **both** the editable project package and the
analysis/plotting libraries before running the full test suite:

```powershell
python -m pip install -e .
python -m pip install -r requirements.txt
python -c "import bkitevsim, spe_sim, scipy, matplotlib; print('Environment ready')"
```

`-e .` makes the packages under src/ importable and uses source edits directly.
requirements.txt installs SciPy for Student-t critical values and Matplotlib
for plots, together with their dependencies. Expected final output is
`Environment ready`. Installing only the local package is insufficient for
the full suite because analysis tests also import these libraries.

### 1.5. Check the installation end to end

```powershell
$env:SHOW_TRACE = "0"
python -m unittest discover -s tests -v
python experiments/run_experiments.py --config configs/smoke.json --output results/local/setup_smoke_01
```

Expect 56 passing tests with OK, then `SMOKE 0 COMPLETED`. Some tests deliberately
log an event-loop failure and assert that it is detected; the test summary must
still be OK. The smoke output directory contains manifest.json and runs.jsonl.
If that folder already contains a run, use setup_smoke_02 rather than overwriting
it. Personal outputs under results/local/ are ignored by Git.

If an import fails, check `sys.executable` first, activate the environment and
repeat the two installation commands above. For `No module named bkitevsim` or
`spe_sim`, verify that `pip install -e .` ran from this repository root. For a
SciPy/Matplotlib import error, verify the requirements installation completed.

After these checks, continue with the model, code walkthrough and experiments.

## 2. Objectives and scope

- Implement the queueing network specified in the Phase 1 design.
- Coordinate request flows with coroutines, admission ACKs and Futures.
- Check the implementation using deterministic traces and automated tests.
- Compare six single-queue models with their analytical references.
- Evaluate the network by varying arrival rate alpha and feedback probability p.

The model uses simulated time. CPU and Disk represent service resources in the
model; their utilization is not a measurement of the host computer.

## 3. Model and request flow

An external request follows this route:

```text
Source -> Ingress -> CPU -> Sink
                     | ^
                   p | | return
                     v |
                     Disk
```

After each CPU visit, the request visits Disk with probability p or completes at
Sink with probability 1-p. Disk always returns it to CPU. A full station rejects
the request, which leaves the network without retrying.

Each station uses FCFS and non-preemptive service. Capacity B includes waiting
requests and requests in service. Source and Sink are not service stations.

| Station | Servers c | Capacity B | Mean service per visit |
| --- | ---: | ---: | ---: |
| Ingress | 1 | 20 | 0.005 s |
| CPU | 2 | 40 | 0.020 s |
| Disk | 1 | 20 | 0.030 s |

The baseline arrival rate is 40 requests/s and p is 0.3. These parameters are
model assumptions rather than measurements of a physical server.

An admission ACK reports whether a station accepted a visit. A separate
completion Future reports that service for that visit has finished. Awaiting a
Future suspends that request's coroutine while other eligible events proceed.

## 4. Repository structure

```text
spe/
├── README.md                 # Overview, diagrams and quick start
├── LICENSE                   # Original course framework license
├── pyproject.toml            # Local Python package definition
├── requirements.txt          # Analysis and plotting dependencies
├── .gitignore
├── .gitattributes
├── src/
│   ├── bkitevsim/            # Course framework and DES scheduler
│   └── spe_sim/              # Stations, network, operations, metrics and theory
├── configs/                  # JSON configurations for runs and studies
├── experiments/              # Batch runner and saved-run analysis
├── workloads/                # Workload definitions
├── tests/                    # Known-answer and integration checks
├── docs/
│   ├── diagrams/             # Diagram images
│   ├── walkthrough.md        # Full setup and detailed user manual
│   ├── report.md             # Phase 2 report
│   └── Spe-Ass-Spec-YY-A.pdf  # Phase 1 specification
└── results/
    ├── network/              # Main network run records and manifest
    ├── singles/              # Single-queue run records and manifest
    ├── pilot/                # Separate startup diagnostics
    ├── analysis/             # Tables, plots and analysis manifests
    └── checks/               # Integrity and package verification snapshots
```

The framework, network, operations, measurement, experiment runner and analysis
are implemented and checked. Saved main-study data and reports are included.

The code layout is `src/bkitevsim/` for the teacher framework and
`src/spe_sim/` for the group's model. Small modules separate data contracts,
queue stations, routing, operation lifecycle and metrics. A module is added when
its implementation and checks are reviewed; placeholder implementations are not
part of this setup.

Workload parameters remain in `configs/`. `workloads/` explains their
meaning; arrivals and service times are sampled inside the simulation rather
than generated as a second, independent input dataset.

## 5. Configuration and workload

Configuration files use JSON to match the simulation runner.
The external source uses exponential interarrival times (a Poisson process).
Service times are exponential and routing decisions use probability p.
Internal CPU/Disk arrivals are determined by routing, feedback and admission.

Independent replications start with a new model state and recorded random seed.
Arrival, routing and station service streams are separated. No API credentials,
database connection or `.env` file is required by this model.

## 6. Running and testing

The editable install in the setup step lets Python import `bkitevsim` from
`src/` and use source edits directly. Run the following commands with `.venv`
activated, from the repository root.

Start with one chronological-order trace:

```powershell
$env:SHOW_TRACE = "1"
python -m unittest tests.test_v01_heap_boundary.TestV01HeapBoundary.test_ladder_queue_boundary_width_1 -v
```

The pushed times are 1024.1, 1023.9, 1024.0 and 1023.95. Expected pop order is
1023.9, 1023.95, 1024.0 and 1024.1. `peek` reads the next event without removing
it; `pop` removes it. These queues do not yet execute event handlers or advance
a simulation clock.

Run all tests currently integrated on this branch:

```powershell
$env:SHOW_TRACE = "0"
python -m unittest discover -s tests -v
```

The expected result is fifty-six passing tests. V01 checks queue ordering. V02
checks same-time cascading events and coroutine continuations. Additional
integration tests check tie order, invalid timestamps, missing receivers and
events created at the simulation end time. V03 checks a station against a
hand-calculated trace; V04 checks two overlapping services sharing one waiting
queue. The no-feedback network test checks end-to-end routing. Failure-path tests deliberately
produce `Event loop failure` log lines; their assertions must still pass.

### Scheduler walkthrough

A logical process (LP) is a simulation entity with an ID and event handler.
The scheduler registers LPs, takes pending events in timestamp order, moves
simulation time and delivers each event to its receiver's `handle_event`.
At a given time, it drains newly scheduled events and ready coroutine
continuations before advancing to a later timestamp.

Run this trace first:

```powershell
$env:SHOW_TRACE = "1"
python -m unittest tests.test_v02_continuation.TestV02Continuation.test_same_timestamp_cascading_events -v
```

The initial schedule contains CASCADE_1 and EXISTING_AT_T1 at time 1, followed
by FUTURE_AT_T2 at time 2. CASCADE_1 creates CASCADE_2, which creates CASCADE_3.
Expected dispatch order:

```text
1.0  CASCADE_1
1.0  EXISTING_AT_T1
1.0  CASCADE_2
1.0  CASCADE_3
2.0  FUTURE_AT_T2
```

The existing event at time 1 stays ahead of newly inserted events at time 1.
The scheduler must finish all four before processing the event at time 2.
These values are simulation times; the program does not wait one real second
between them.

Then check coroutine continuations:

```powershell
python -m unittest tests.test_v02_continuation.TestV02Continuation.test_multi_step_coroutine_continuation_at_same_timestamp -v
```

All 15 continuation steps occur at time 1. The later event's handler must
observe `(2.0, 15, True)`: simulation time 2, fifteen completed steps and a
finished coroutine. `asyncio.sleep(0)` yields execution; it does not represent
a service duration or advance the simulation clock.

A simulation event queue orders pending events across logical processes. It is
separate from the FCFS request queue inside a service station. The station queue
is implemented by QueueNodeLP using a deque.


### Single-server station walkthrough

The model package contains `spe_sim.contracts` and `spe_sim.queue_node`.
`Request` identifies the end-to-end job; `Visit` stores one arrival, service
start and completion at a station. A future return to the same station creates
a new Visit for the same Request.

QueueNodeLP exposes `nq` (waiting jobs), `ns` (busy servers) and `n = nq + ns`.
At ARRIVAL, a finite full station rejects the visit. Otherwise an idle server
starts service immediately, or the visit joins the FCFS deque. Service start
schedules SERVICE_COMPLETE at `t + duration`; it does not sleep in real time.
Completion frees the server, starts the first waiting visit and invokes the
departure callback. State callbacks report the new state after the transition.

Run the deterministic one-server trace:

```powershell
$env:SHOW_TRACE = "1"
python -m unittest tests.test_v03_single_server -v
```

This trace fixes service to 2 s and sets c=1, B=2. B includes service positions.

| Time (s) | Event | Expected action | nq | ns |
| ---: | --- | --- | ---: | ---: |
| 0 | A arrives | Start A | 0 | 1 |
| 0.5 | B arrives | Enqueue B | 1 | 1 |
| 1 | C arrives | Reject C: total occupancy is B | 1 | 1 |
| 2 | A completes | Free server, then start B | 0 | 1 |
| 4 | B completes | Server becomes idle | 0 | 0 |
| 5 | Measurement closes | Include the idle interval [4,5) | 0 | 0 |

Over [0,5), utilization is 4/5=0.8 and mean queue length is 1.5/5=0.3.
Completed response times are 2 s for A and 3.5 s for B, giving mean R=2.75 s.
Observed loss is 1/3 and throughput is 2/5=0.4 jobs/s. These are finite-trace
calculations, not steady-state analytical queueing results.


### Two servers sharing one waiting queue

The same QueueNodeLP implementation accepts c=2, B=3. Two requests can receive
service at overlapping simulation times, with space for one additional waiting
request. This changes modeled service capacity, not the number of Python threads.
The implementation counts busy identical servers; it does not assign server IDs.

```powershell
$env:SHOW_TRACE = "1"
python -m unittest tests.test_v04_multi_server -v
```

Each service takes exactly 2 s. Expected behavior:

| Time (s) | Event | Action | nq | ns |
| ---: | --- | --- | ---: | ---: |
| 0 | A arrives | Start A | 0 | 1 |
| 0.1 | B arrives | Start B on the other idle server | 0 | 2 |
| 0.2 | C arrives | Wait in the shared FCFS queue | 1 | 2 |
| 0.3 | D arrives | Reject: occupancy is already 3 | 1 | 2 |
| 2 | A completes | Start C immediately | 0 | 2 |
| 2.1 | B completes | One server remains busy with C | 0 | 1 |
| 4 | C completes | Both servers idle | 0 | 0 |

A and B start immediately. C waits 2-0.2=1.8 s. At time 2, the station frees
A's server and starts C before reporting its new state; ns therefore remains 2.
At every reported state, 0 <= ns <= c and 0 <= nq+ns <= B must hold.


### Simulation assembly and failure behavior

Simulation is the controller used to assemble the model. It creates LPs from
registered model classes, chooses a dispatcher, registers LPs and runs the
scheduler. A QueueNodeLP is a BkSysCoLogicalProcess, so Simulation selects
BkSysCoEventLoop automatically.

```powershell
python -m unittest tests.test_simulation_smoke -v
$env:SHOW_TRACE = "1"
python -m unittest tests.test_fail_fast -v
```

The smoke test executes the public create/run path: an LP schedules FIRST at
simulation time 1, its handler schedules SECOND at time 2, and both are observed
at the expected times. The failure suite checks:

| Case | Expected behavior |
| --- | --- |
| Handler raises an exception | Run returns FAILED with the failure reason |
| LP coroutine raises an exception | Run returns FAILED and pending LP tasks are cleaned up |
| Event receiver does not exist | Run returns FAILED with the missing LP ID |
| A wall-clock timeout is requested | NotImplementedError; model timeouts must use scheduled simulation events |
| Simulation contains QueueNodeLP | Select BkSysCoEventLoop |

FAILED reports a program or communication failure. A request rejected because a
station is full is a modeled loss (DROPPED); it does not by itself fail the run.
Error messages in intentional failure tests are expected, but the tests must
still finish with OK. This suite checks the coroutine scheduler used by this
project; inherited dispatcher alternatives are not the network's execution mode.


### Dev2: network without feedback

`src/spe_sim/network.py` assembles SourceLP, RouterLP, Ingress/CPU/Disk
QueueNodeLP instances and SinkLP. `operations.py` pairs each admission ACK with
its own operation_id and Future. The routing implementation supports p in
[0,1); the first integrated network test uses p=0.

```powershell
$env:SHOW_TRACE = "1"
python -m unittest tests.test_v06_no_feedback_chain -v
```

This is a deterministic verification case, not the baseline stochastic workload.
It uses one server and B=5 at each station. Ingress service is fixed to 1 s,
CPU to 2 s, and Disk is unused. A arrives at 0 s; B arrives at 0.5 s.

| Time (s) | A | B |
| ---: | --- | --- |
| 0 | Starts Ingress | Not arrived |
| 0.5 | Ingress service | Waits at Ingress |
| 1 | Starts CPU | Starts Ingress |
| 2 | CPU service | Leaves Ingress; waits at CPU |
| 3 | Completes at Sink | Starts CPU |
| 5 | Completed | Completes at Sink |

A's response is 3 s and B's is 5-0.5=4.5 s. Over [0,6), mean completed
response is 3.75 s, throughput is 2/6 requests/s, and loss is zero. Disk must
have no visits. The two external requests produce four station visits and six
admission operations: one for each Ingress/CPU/Sink transfer. Sink does not
create a station Visit. These counts describe different entities.

RouterLP waits for admission ACK before waiting for a visit's service completion.
ACK acceptance does not mean service has finished. Operations are control
exchanges; they do not add external requests. The helper collector in
`tests/net_test_utils.py` supports deterministic verification, not the later
experiment pipeline.

### Dev2: feedback and progress during an asynchronous wait

```powershell
$env:SHOW_TRACE = "1"
python -m unittest tests.test_v05_feedback_coroutine_future -v
```

Arrivals and service times are fixed. The test uses `force_route` so A takes
exactly one Disk round trip while B goes directly to Sink. The p=0.3 argument
is overridden by that test hook; this is not a probabilistic estimate at p=0.3.
CPU has two servers, Ingress and Disk each have one.

| Request | Ingress service | CPU service | Disk service | CPU revisit | Sink |
| --- | --- | --- | --- | --- | ---: |
| A (arrival 0) | [0,1) | [1,3) | [3,6) | [6,8) | 8 |
| B (arrival 3.5) | [3.5,4.5) | [4.5,6.5) | None | None | 6.5 |

At time 3, A releases its CPU service position and its coroutine awaits Disk
completion. B starts CPU service at 4.5 while A's coroutine remains suspended.
At time 6, Disk completion resolves A's completion Future; A resumes once and
creates a new CPU Visit with the same request_id. A and B then occupy both CPU
service positions until B completes at 6.5.

A's ID remains R1; its CPU visits are R1-CPU-1 and R1-CPU-2. Across both requests
there are six station visits and eight admission operations. All complete once,
with no pending completion Future or unresolved operation left at the end.

Waiting for a completion Future is not the same as waiting in a station queue.
Here A is being served by Disk during [3,6), so its coroutine waits but Disk's
nq remains zero. All station queue lengths are zero in this trace. This test
checks progress and resource release during an asynchronous wait; it does not
measure a speedup relative to blocking execution.

### Dev2: feedback rejected by a full CPU

```powershell
$env:SHOW_TRACE = "1"
python -m unittest tests.test_v07_feedback_drop_cpu_full -v
```

The routing path is forced for verification, not sampled from p. CPU uses c=1,
B=1: its sole service position consumes the entire capacity, so there is no
waiting room. Ingress service is fixed to 1 s and Disk to 3 s. A's first CPU
service takes 1 s; B's takes 10 s. A arrives at 0; B arrives at 1.5.

| Time (s) | Event | Expected behavior |
| ---: | --- | --- |
| 0 | A arrives | Start Ingress |
| 1 | A leaves Ingress | Start CPU |
| 1.5 | B arrives | Start Ingress |
| 2 | A leaves CPU | Start Disk; CPU is free |
| 2.5 | B leaves Ingress | Start CPU, finishing at 12.5 |
| 5 | A leaves Disk and returns to CPU | Disk frees its server; CPU rejects A |
| 12.5 | B leaves CPU | B completes at Sink |

At time 5, B occupies CPU's only position, so A's second CPU visit is rejected
without starting service. A becomes DROPPED once, leaves the network, never
retries and does not reach Sink. The rejected visit still receives a new visit ID.
Disk is already idle, and B's CPU service continues unchanged.

There are two external requests: one completes and one drops, with none
unfinished. The CPU sees three visits (A first, B first, A return), so its
visit-level rejection fraction is 1/3. Network request loss is 1/2. These ratios
have different denominators and must not be substituted for each other.

Seven admission operations succeed as communications: six carry acceptance and
one carries rejection. Rejection is a modeled loss, not an operation failure.
The run returns COMPLETED; no operation or completion Future is left pending.

### Dev2: admission operation lifecycle

Start with ACK pairing and duplicates:

```powershell
$env:SHOW_TRACE = "1"
python -m unittest tests.test_operations.OperationLifecycleTests.test_ack_pairing_and_duplicate -v
```

Two operations can wait for ACKs from the same destination. ACK B must complete
only B's Future; A remains pending. A duplicate ACK B is classified and ignored.
A later ACK A carrying accepted=False ends A's operation successfully with a
False result. The operation manager reports admission; the station/router own
the request outcome.

Then check lifecycle boundaries and progress during delayed admission:

```powershell
python -m unittest tests.test_operations tests.test_delayed_ack -v
```

The lifecycle tests cover timeout, cancellation, late/duplicate ACKs, sender/visit
mismatch, unknown operation IDs, malformed payload, missing destination and
end-of-run cleanup. Timeout/cancel end waiting and leave Request.outcome unchanged
in these unit tests. Communication failure aborts all pending operations.
The same-time ACK/timeout test injects handlers in both possible orders; the
first terminal event wins. Queue scheduling order is separately checked by V01.

The delayed-ACK test uses the DES scheduler: the sender waits from simulation
time 1 to 3, an independent LP handles WORK at time 2 while one operation is
still pending, and the sender resumes at time 3 with zero pending operations.
This checks admission waiting separately from the Disk service completion wait.

### Measurement: requests selected by arrival time versus completion time

`src/spe_sim/metrics.py` supplies the collector used by the network and later
single-queue experiments. Earlier test collectors were local verification helpers.

```powershell
$env:SHOW_TRACE = "1"
python -m unittest tests.test_metrics.MetricsTests.test_cohort_differs_from_completion_window -v
```

Use [1,3) as a small measurement window and follow requests until time 5.
Select requests by their **external arrival time** for response and loss:

| Request | External arrival | Completion | Arrives in [1,3)? | Completes in [1,3)? |
| --- | ---: | ---: | --- | --- |
| A | 0 | 2 | No | Yes |
| B | 1 | 3 | Yes | No |
| C | 3 | 5 | No | No |

Only B arrives during the window, so the selected set is {B} and N=1.
Follow B after the window closes to obtain its outcome. B completes at 3,
so its response time is 3-1=2 s. A is not selected for response/loss because
it arrived before the window; C is not selected because time 3 is excluded.

Throughput uses a different count: requests that **complete** in [1,3).
Only A completes inside that interval, so X=1/(3-1)=0.5 requests/s.
B's completion at exactly 3 is outside the throughput window even though B
is selected for response/loss. The interval includes its left endpoint and
excludes its right endpoint.

The output labels `Selected requests N` and `Arrives in window?` refer to
external requests whose arrival times are inside the measurement window.
The collection is still named `cohort` internally; this identifier does not
change the explicit arrival-time selection rule.

```powershell
$env:SHOW_TRACE = "0"
python -m unittest tests.test_metrics -v
```

The five checks cover arrival-window boundaries, hand-calculated time integrals,
empty windows, unfinished requests and integration with the no-feedback network.
If no external request arrives in the window, R and P_drop are None. Selected
requests still unfinished at the end of follow-up are counted separately; zero
observed loss does not establish that those requests will eventually complete.

Use concrete state descriptions for the time averages: L is the average number
of requests in the system (waiting plus in service), Lq is the average number
waiting, and U is the fraction of available server time used. L/Lq are computed
from state-duration integrals, not by averaging event snapshots. This describes
simulated requests and service positions, rather than people or host CPU usage.

### Shared collector: loss, unfinished and time averages

With traces enabled, the full metrics module prints the selected-request check,
the known one-server measurements and an unfinished-request example:

```powershell
$env:SHOW_TRACE = "1"
python -m unittest tests.test_metrics -v
```

The [0,5) one-server check feeds the same known state changes as V03 to the
shared collector. A completes at 2, B completes at 4 after arriving at 0.5,
and C drops at 1. There are 3 selected requests = 2 completed + 1 dropped +
0 unfinished. Observed loss is 1/3, R=(2+3.5)/2=2.75 s and X=2/5=0.4 requests/s.

The server is busy for 4 s, so U=4/(1*5)=0.8. One request waits from 0.5 to 2,
so waiting request-time is 1*1.5=1.5 request-seconds and Lq=1.5/5=0.3.
Each state is weighted by how long it lasts. The collector integrates its saved
old state up to the callback time, then stores the new state reported by the
station. It includes the final idle interval [4,5) in the window duration.

In the unfinished example, one selected request has no terminal outcome by the
follow-up end: completed=0, dropped=0, unfinished=1. R is None because no selected
request completed. Observed loss is 0, but the request has not been shown to
succeed. An empty selected set instead has N=0 and P_drop=None because its loss
denominator is zero. Both conditions need explicit counts when reporting results.

### Running a smoke experiment from JSON

```powershell
python experiments/run_experiments.py --config configs/smoke.json --output results/local/smoke_01
```

The expected console line is `SMOKE 0 COMPLETED`: configuration ID, replication
index (starting at zero), then run status. The runner writes:

- `manifest.json`: effective configurations, Python version, random-stream rule
  and SHA-256 hashes of the simulation source and runner.
- `runs.jsonl`: one JSON record per replication, including seed, status,
  whole-run counts and measurements for the selected window.

Smoke uses alpha=40, p=0.3, seed=261 and one replication. `t0=1` and `t1=9`
select external arrivals in [1,9); `tend=10` allows follow-up while the source
continues. Service means/resources match the design. This is a short pipeline
check with random arrivals, services and routing, not a steady-state estimate.
See [workload definitions](../workloads/README.md).

`whole_run` counts requests over the entire run. `metrics` uses the measurement
window and selected-request rules already verified; do not substitute whole-run
ratios for these measurements. Run status COMPLETED does not imply that every
request has a terminal outcome: always inspect unfinished counts.

Inspect selected measurements in PowerShell:

```powershell
$run = Get-Content results/local/smoke_01/runs.jsonl | ConvertFrom-Json
$run.metrics | Select-Object N, completed, dropped, unfinished, R, P_drop, U_max, X
```

The output directory must not already contain `runs.jsonl`. For a second run,
choose `results/local/smoke_02` instead of deleting or overwriting evidence.
Personal outputs under `results/local/` are ignored by Git. Repeating a seed
reproduces business results with the same source/config/runtime; wall_time is
execution time and need not match.

The runner also supports the shared SingleQueue driver. Its six configurations
have a short execution check; analytical validation and long experiments will
be introduced next. No simulation entry point needs API keys or external services.

### Single-queue analytical validation: start with M/M/1

M/M/1 has Poisson arrivals, exponential service, one server and unlimited waiting
capacity, with FCFS non-preemptive service. For a steady-state reference require
lambda < mu. The mean service duration is 1/mu, not the mean response duration.

At lambda=5 requests/s and mean service=0.1 s, mu=10 requests/s:

- R=1/(mu-lambda)=0.2 s (waiting plus service).
- W=R-1/mu=0.1 s (waiting only).
- U=lambda/mu=0.5; X=lambda=5 requests/s; L=lambda*R=1; Lq=lambda*W=0.5.
- There is no capacity rejection in this unlimited-buffer model.

Reference: [Bertsekas and Gallager, Data Networks, Chapter 3](https://web.mit.edu/dimitrib/www/Queueing_Data_Nets.pdf), section on M/M/1.
The code uses R for total response and W for queue waiting; some books use
different symbols, so follow the definition rather than the letter alone.

```powershell
$env:SHOW_TRACE = "1"
python -m unittest tests.test_theory.TheoryTests.test_mm1_known_values -v
python experiments/run_experiments.py --config configs/mm1_check.json --output results/local/mm1_01
```

`B: null` represents unlimited capacity. In single-queue configs, `alpha` is
lambda. The run measures [100,1100) and follows requests until 1200, seed 261.
One run is an initial comparison; random estimates need not equal theory exactly.
Later validation uses independent replications and confidence intervals.

```powershell
$mm1Run = Get-Content results/local/mm1_01/runs.jsonl | ConvertFrom-Json
$mm1Run.metrics | Select-Object N, completed, dropped, unfinished, R, U_max, X
```

`src/spe_sim/theory.py` also supplies finite-capacity birth-death, Erlang-C,
Erlang-B and infinite-server references for the other single-queue models.
Seven small known-answer tests check all six model types and the M/M/1 stability
boundary. These single-queue references are not applied independently to the
internal arrival streams of the feedback network.

### Ten independent replications and a confidence interval for the mean

Analysis uses SciPy and Matplotlib from requirements.txt:

```powershell
python -m pip install -r requirements.txt
python experiments/run_experiments.py --config configs/mm1_replications.json --output results/local/mm1_replications_01
python experiments/analyze_results.py --input results/local/mm1_replications_01 --output results/local/mm1_analysis_01
```

The configuration keeps the M/M/1 workload and measurement window fixed and
starts ten new model instances with seeds 261..270. Each replication produces
one R estimate. The analysis averages those ten estimates with equal weight
and constructs a Student-t interval: mean +/- t(0.975,n-1)*s/sqrt(n), where s
is the sample standard deviation between replication estimates. For ten valid
estimates, n=10 and degrees of freedom=9. Requests within one run are not treated
as independent replications. The approximation relies on independent run
estimates whose mean is adequately described by this interval method; it does
not remove initialization bias or replace checks of the measurement design.
Reference: [NIST confidence limits for the mean](https://www.itl.nist.gov/div898/handbook/eda/section3/eda352.htm).

```powershell
Import-Csv results/local/mm1_analysis_01/summary.csv | Where-Object metric -eq 'R' | Format-List
```

`replications_used` reports the valid sample count, `mean` the mean run estimate,
`CI_low/CI_high` the 95% interval limits and `theory` the analytical reference.
`theory_inside_CI` is a comparison, not a pass/fail correctness proof. The interval
estimates uncertainty of the mean; it does not contain 95% of request response
times. Missing metric values reduce the sample count. With fewer than two valid
values, no CI is reported. Zero observed variation can yield a zero-width CI.

The analyzer writes summary.csv, stations.csv, counts.csv and analysis_manifest.json.
It rejects failed/incomplete replication sets, duplicate/unexpected seeds and
mixed simulation source versions. The analysis manifest records analysis-source
hashes, input manifest hashes and analysis library versions. Only the specified
input batch is analyzed; the earlier one-run check is not added as an eleventh
replication. No network factor plots are generated from a single-queue batch.

### Full six-model single-queue validation

`configs/single_validation.json` contains 12 cases: two arrival rates for each
of six models, ten independent replications per case (120 runs total).
All use mean service=0.1 s per server (mu=10/s), window [100,1100), follow-up
until 1200, and seeds 261..270. K is total capacity and is represented by B.

| Model | c | B | Maximum waiting jobs | lambda (requests/s) |
| --- | ---: | ---: | --- | --- |
| M/M/1 | 1 | unlimited | unlimited | 5, 8 |
| M/M/1/K | 1 | 5 | 4 | 5, 12 |
| M/M/infinity | unlimited | unlimited | 0 | 5, 20 |
| M/M/n/n | 3 | 3 | 0 | 15, 36 |
| M/M/c | 3 | unlimited | unlimited | 15, 24 |
| M/M/c/K | 3 | 8 | 5 | 15, 36 |

JSON null denotes unlimited capacity or server count. Infinite-server service
starts immediately, so R=1/mu and Lq=0; normalized utilization is not defined and
is left blank in the analysis. M/M/n/n also has no waiting, but finite server
capacity causes rejection when all servers are busy. For infinite waiting space
with finite c, use lambda<c*mu for a steady-state comparison. Finite-capacity
models can reject offered load above c*mu rather than grow without bound.

Run and analyze only the new full suite:

```powershell
python experiments/run_experiments.py --config configs/single_validation.json --output results/singles
python experiments/analyze_results.py --input results/singles --output results/analysis/singles
```

Do not combine the earlier M/M/1 prototype batches with this suite: the M/M/1
lambda=5 case repeats the same seed/settings as the teaching batch. Including
both would not provide additional independent replications.

Inspect response comparisons and request counts:

```powershell
Import-Csv results/analysis/singles/summary.csv | Where-Object metric -eq 'R' | Format-Table config, mean, CI_low, CI_high, theory, relative_error_percent
Import-Csv results/analysis/singles/counts.csv | Format-Table config, N_sum, completed_sum, dropped_sum, unfinished_sum
```

Each mean/CI uses the ten replications of that case, not the number of requests.
Record relative errors and theory/CI comparisons for all applicable metrics.
An interval containing theory is supporting evidence, not a complete correctness
proof. Preserve any discrepancy and examine its magnitude, sampling uncertainty
and relevant verification checks. Outputs under results/singles and
results/analysis/singles are intended as reviewable validation evidence, unlike
personal outputs under results/local. Add these files only after reviewing them.
The configuration and reference code reuse the same QueueNodeLP; there are not
six separately implemented simulators. The completed batch and retained
throughput discrepancy are described in [single-queue validation results](single_queue_validation.md).

### Network pilot: inspect startup before the factor studies

The network starts empty. A pilot records utilization and waiting counts from
time zero, including the initialization period excluded from the main window.
`configs/pilot.json` uses BASE (alpha=40,p=0.3), A80 (alpha=80,p=0.3) and P07
(alpha=40,p=0.7), three replications each, seeds 9001..9003. Resources remain at
the design settings. Measurement uses [100,1100), with simulation until 1200.

```powershell
python experiments/run_experiments.py --config configs/pilot.json --output results/pilot
python experiments/analyze_results.py --input results/pilot --output results/analysis/pilot --pilot
Invoke-Item results/analysis/pilot/pilot.png
```

The figure has three rows (BASE/A80/P07) and two columns: station utilization
and mean waiting count Lq. The x-axis is simulation time. Each point first
integrates state over a 10-second bin, then averages that bin across the three
replications. The dashed line marks t0=100. Busy counts are normalized by the
station's finite server count when plotted as utilization.

Inspect the startup region and the behavior after 100. A persistent startup
trend beyond the chosen boundary calls for reassessing the measurement plan.
This is a visual diagnostic with three seeds and 10-second resolution, not
proof of an optimal warm-up or validation against a real server. A flat line
near full utilization at high load can coexist with substantial request loss;
read the pilot's response/loss/counts as well as its trajectories.

The analyzer also writes pilot_summary.csv and pilot_trajectory.csv. Pilot data
are kept separate and are not pooled into the main-study mean or confidence
intervals. The two pilot tests verify known time-bin integrals, inclusion of
startup bins, final idle time and faithful CSV/figure export. The completed pilot
is discussed in [network pilot observations](network_pilot.md).

### Main network factor studies: alpha and p

`configs/network_study.json` contains seven distinct cases. Resources, service
means and measurement windows are fixed. Each case uses ten new model instances
with seeds 261..270, window [100,1100), follow-up until 1200 and a continuing source.

| Study | Cases | Vary | Hold fixed |
| --- | --- | --- | --- |
| Arrival rate | A20, BASE, A60, A80 | alpha=20,40,60,80 requests/s | p=0.3 and resources |
| Feedback | P00, BASE, P05, P07 | p=0,0.3,0.5,0.7 | alpha=40 requests/s and resources |

BASE (alpha=40,p=0.3) is shared by both studies. There are 4+4-1=7 distinct
configurations, so 7*10=70 runs, not 80. The two factors are varied separately;
this is not a full alpha-by-p factorial grid. p is the probability of visiting
Disk after each CPU service completion; Disk always returns to CPU.

```powershell
python experiments/run_experiments.py --config configs/network_study.json --output results/network
python experiments/analyze_results.py --input results/network --output results/analysis/network
Invoke-Item results/analysis/network/alpha.png
Invoke-Item results/analysis/network/p.png
```

Each figure has three panels: mean completed response R in seconds, request
loss in percent and maximum station utilization in percent. Each point is the
mean of ten run estimates; error bars are 95% CIs across those replications.
The alpha points are 20/40/60/80; p points are 0/0.3/0.5/0.7, plotted at their
actual numeric positions. Connecting lines help read the sampled levels; they
are not extra measurements or fitted performance models.

The analyzer selects points sharing BASE's controlled parameters and measurement
window. Summary/stations/counts CSVs provide throughput X, individual station
utilization, waiting counts and terminal outcomes to interpret the plots.
Read R alongside loss and unfinished counts: it covers selected completed
requests, not the rejected ones. No independent single-queue reference is assigned
to CPU/Disk arrivals inside the feedback network.

```powershell
Import-Csv results/analysis/network/summary.csv | Where-Object metric -eq 'R' | Format-Table config, mean, CI_low, CI_high
Import-Csv results/analysis/network/counts.csv | Format-Table config, N_sum, completed_sum, dropped_sum, unfinished_sum
```

Use only the main batch above for these network means/CIs; pilot and personal
smoke outputs remain separate. Reruns need a new raw output directory because
existing runs.jsonl files are protected from overwrite.

## 7. Experiments and results

The planned network studies vary one factor at a time:

| Study | Vary | Hold fixed |
| --- | --- | --- |
| Arrival rate | alpha = 20, 40, 60, 80 requests/s | p = 0.3 and station resources |
| Feedback | p = 0, 0.3, 0.5, 0.7 | alpha = 40 requests/s and station resources |

The principal metrics are mean response time R, request drop fraction P_drop and
maximum station utilization U_max. Throughput X and individual station metrics
support interpretation. R must be read together with loss and unfinished counts.

The measurement window is [100, 1100) s; simulation continues to 1200 s with the
source still active. Response time and loss use requests arriving within the
window; throughput counts completions within the window. Utilization uses time
integrals over the window. These definitions are checked by tests/test_metrics.py.

Completed results are recorded in network_results.md and single_queue_validation.md,
with raw runs and analysis under results/.

## 8. Verification, validation and evaluation

- Verification checks code against the model using known traces, boundary cases
  and request conservation.
- Single-queue validation compares simulation estimates with analytical values
  under matching assumptions.
- Network evaluation explains the measured effect of alpha and p.

There is no physical-server calibration dataset for this assignment.
A non-blocking trace demonstrates progress during a wait; a speed comparison
with blocking execution would require a separate controlled experiment.

## 9. Contributions and integration

| Branch | Scope |
| --- | --- |
| `feat/dev1-des-platform` | DES scheduler, contracts, queue stations and trace tests |
| `feat/dev2-network-operations` | Network routing, feedback and operation lifecycle |
| `feat/metrics-experiments` | Measurement, single-queue references and factor studies |
| `feat/report-diagrams` | Documentation, diagrams and submission package |

Source contributions retain their recorded authorship and provenance. Changes
made during integration are recorded separately. Each reviewed feature is merged
into `main` with a merge commit so its integration boundary remains visible.

## 10. License

`LICENSE` contains the original CO3007 framework license. Original copyright
and license notices are retained when integrating the course source.
