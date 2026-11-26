# Setup, verification and reproduction

CO3007 | Group YY-A. This manual owns the runnable instructions. The
[report](report.md) owns model definitions, metric formulas and result interpretation.
Run all commands from the repository root; later sections assume `.venv` is active.

## 1. Environment setup

### Prerequisites and source

Use Windows and CPython 3.14 (checked on 3.14.6). Install
[Python](https://docs.python.org/3.14/using/windows.html) and
[Git](https://git-scm.com/install/windows), then open a new PowerShell terminal:

```powershell
python --version
git --version
git clone https://github.com/lephgvu/spe.git
cd spe
Test-Path pyproject.toml
Test-Path requirements.txt
```

Both Test-Path checks must return True. Cloning requires an account with repo
access. For a ZIP, extract it and enter the folder containing these files;
skip cloning. If a command is missing, finish its official PATH setup and reopen
PowerShell. With the current Python install manager, select 3.14 explicitly if needed:

```powershell
py install 3.14
py -V:3.14 --version
```

Older launchers may not support `py install`; follow the linked Python guide.

### Create the environment and install everything

Confirm `python --version` reports 3.14 before creating the environment. If it
points to another runtime, replace the first command below with
`py -V:3.14 -m venv .venv`.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -c "import sys; print(sys.executable)"
python -m pip install -e .
python -m pip install -r requirements.txt
python -c "import bkitevsim, spe_sim, scipy, matplotlib; print('Environment ready')"
```

The interpreter must end in `spe\.venv\Scripts\python.exe`.
The editable install exposes src/; requirements.txt adds SciPy/Matplotlib and
their dependencies. Install both before running the full suite. Internet is
needed for source/dependency downloads; runs are local and require no API keys,
Docker, database or cloud services.

If activation is blocked by PowerShell, allow local scripts for this session only:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

Activate again in each new terminal; do not recreate the environment each time.
Use `deactivate` to leave it. The prompt normally shows `(.venv)`.

### Verify installation

```powershell
$env:SHOW_TRACE = "0"
python -m unittest discover -s tests -v
python experiments/run_experiments.py --config configs/smoke.json --output results/local/setup_smoke_01
```

Expected: 56 tests with OK, then `SMOKE 0 COMPLETED`. Intentional failure tests
log errors but must still pass. The output contains manifest.json and runs.jsonl.

## 2. Read the implementation

Use the [repository tree](../README.md#repository-and-documents) for navigation.

| Source | Responsibility |
| --- | --- |
| [event.py](../src/bkitevsim/core/event.py), [queues](../src/bkitevsim/queues/) | Timestamped messages and insertion-order tie breaking |
| [logical_coProcess.py](../src/bkitevsim/core/logical_coProcess.py) | Event delivery, coroutine continuation and simulated time |
| [simulation.py](../src/bkitevsim/core/simulation.py) | LP construction/registration and dispatcher selection |
| [contracts.py](../src/spe_sim/contracts.py) | Request, Visit and event payloads |
| [queue_node.py](../src/spe_sim/queue_node.py) | Admission, FCFS and service start/completion |
| [network.py](../src/spe_sim/network.py) | Source, Router, Sink and feedback |
| [operations.py](../src/spe_sim/operations.py) | Admission ACK Futures, timeout/cancel and cleanup |
| [metrics.py](../src/spe_sim/metrics.py) | Arrival-window selection, outcome counts and time integrals |
| [single_queue.py](../src/spe_sim/single_queue.py), [theory.py](../src/spe_sim/theory.py) | Shared single-station driver and analytical references |
| [experiments](../experiments/) | JSON batch execution and saved-run analysis |

Follow one request through Source, Router, station admission, service completion
and Sink using the design in [report sections 1-3](report.md#1-problem-and-model).

## 3. Observe known-answer traces

Set SHOW_TRACE=1 to print verification tables. Select a module from the table:

```powershell
$env:SHOW_TRACE = "1"
python -m unittest tests.test_v03_single_server -v
```

| Module under tests/ | What to inspect |
| --- | --- |
| test_v01_heap_boundary | Chronological order and same-time insertion order |
| test_v02_continuation | Current-time events/continuations finish before time advances |
| test_v03_single_server | A served, B queued, C rejected; known time integrals |
| test_v04_multi_server | Two overlapping services, one shared FCFS queue |
| test_simulation_smoke, test_fail_fast | Assembly, errors and pending-task cleanup |
| test_v06_no_feedback_chain | p=0 end-to-end routing |
| test_v05_feedback_coroutine_future | A visits Disk while B progresses; new CPU Visit on return |
| test_v07_feedback_drop_cpu_full | Returning request drops once; Disk is free; no retry |
| test_operations, test_delayed_ack | ACK pairing, timeout/cancel and progress during admission wait |
| test_metrics | Arrival selection versus throughput completion counts; empty/unfinished |
| test_theory | Known analytical values for six single-queue models |
| test_runner, test_analysis, test_pilot | Config/provenance guards, CIs and trajectory export |

These cases use scripted inputs for verification. Expected timelines and
calculations are documented next to the assertions. For the complete suite,
use section 1's command with SHOW_TRACE=0.

## 4. Configuration and outputs

[Workload configuration index](../workloads/README.md) maps the four suites.
JSON defaults are copied into each case, then case keys override them. Nested
resource objects are replaced as a whole, not deep-merged. In single-queue
configs alpha is lambda; null represents unlimited B or c. Assumptions and
measurement definitions are maintained in [the report](report.md#5-measurement-definitions).

- manifest.json: effective configs, Python version and simulation source hashes.
- runs.jsonl: config_id, replication index, seed, status, whole_run and metrics.
- analysis_manifest.json: analyzer/library versions, source/input-manifest hashes.

whole_run counts the entire run; metrics applies the measurement rules.
COMPLETED is a run status, not a claim that all requests finished. Inspect
selected completed/dropped/unfinished counts. FAILED runs cannot enter valid
analysis. Keep raw values unchanged and avoid mixed source versions. Runtime
wall_time is not simulated response time and need not reproduce exactly.

## 5. Reproduce the experiments

Saved evidence already exists under results/. Use a fresh directory for reruns.
These examples use results/local/replay_01, ignored by Git; change the suffix
if already used. Output containing runs.jsonl is protected from overwrite.

### Six single-queue models

```powershell
python experiments/run_experiments.py --config configs/single_validation.json --output results/local/replay_01/singles
python experiments/analyze_results.py --input results/local/replay_01/singles --output results/local/replay_01/single_analysis
```

Expect 120 completed runs in 12 configurations. Do not add earlier teaching
runs to the replication set. Inspect response and outcome counts:

```powershell
Import-Csv results/local/replay_01/single_analysis/summary.csv | Where-Object metric -eq 'R' | Format-Table config, mean, CI_low, CI_high, theory, relative_error_percent
Import-Csv results/local/replay_01/single_analysis/counts.csv | Format-Table config, N_sum, completed_sum, dropped_sum, unfinished_sum
```

### Pilot

```powershell
python experiments/run_experiments.py --config configs/pilot.json --output results/local/replay_01/pilot
python experiments/analyze_results.py --input results/local/replay_01/pilot --output results/local/replay_01/pilot_analysis --pilot
Invoke-Item results/local/replay_01/pilot_analysis/pilot.png
```

Expect nine runs in three configurations. Keep pilot data separate from main
means/CIs. See the [pilot interpretation](report.md#pilot-observations).

### Network alpha/p studies

```powershell
python experiments/run_experiments.py --config configs/network_study.json --output results/local/replay_01/network
python experiments/analyze_results.py --input results/local/replay_01/network --output results/local/replay_01/network_analysis
Invoke-Item results/local/replay_01/network_analysis/alpha.png
Invoke-Item results/local/replay_01/network_analysis/p.png
```

Expect 70 runs in seven configurations. BASE is shared between both studies.
For tables/plots alone, skip simulation and analyze saved evidence:

```powershell
python experiments/analyze_results.py --input results/network --output results/local/saved_network_analysis
```

The analyzer checks declared seed/replication sets and rejects failed, incomplete
or mixed-source inputs. summary.csv holds mean/CI/reference comparisons;
stations.csv holds per-station measurements; counts.csv holds outcome totals.
Missing values reduce replications_used; fewer than two valid values yield no CI.
Statistical interpretation and discrepancies belong in the report.

## 6. Common problems

| Symptom | Check |
| --- | --- |
| Missing bkitevsim/spe_sim | Activate .venv, verify sys.executable, install -e . from repo root |
| Missing SciPy/Matplotlib | Install requirements.txt in that same environment |
| Output already contains runs.jsonl | Choose a fresh folder; preserve existing evidence |
| CSV/PNG path missing | Run the analyzer and check its --output path |
| FAILED run | Inspect reason/failure_reason, fix the cause and rerun into a new folder |
| None/blank metric | Check sample counts, unfinished and metric applicability |
