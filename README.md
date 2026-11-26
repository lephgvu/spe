# Ingress-CPU-Disk Simulation

CO3007 - System Performance Evaluation | Group YY-A

We simulate a request-processing system with Ingress, CPU and Disk service
stations. We study how arrival rate alpha and feedback probability p affect
response time, request loss, throughput and resource utilization.

## Model and implementation

Requests follow Source -> Ingress -> CPU -> Sink, with CPU -> Disk -> CPU
feedback. After each CPU visit, Disk is selected with probability p. Stations
use FCFS, non-preemptive service; a full station drops the request without retry.

| Station | Servers | Total capacity | Mean service/visit |
| --- | ---: | ---: | ---: |
| Ingress | 1 | 20 | 0.005 s |
| CPU | 2 | 40 | 0.020 s |
| Disk | 1 | 20 | 0.030 s |

The external source is Poisson; service times are exponential. Capacity includes
waiting and service positions. These are model assumptions, not host measurements.

![Software architecture](docs/diagrams/architecture.png)

The runner creates a fresh model and collector for each replication. The DES
scheduler controls simulated time. Admission ACK and service completion use
separate Futures, so waiting request coroutines do not block other eligible work.

### Class diagram

![Model classes](docs/diagrams/classes_model.png)


[Edit diagrams in draw.io](https://app.diagrams.net/#G17IQZJKUwo-n-FFWly3ED94lCBUA024Mz)

## Quick start

Checked on Windows with CPython 3.14.6. From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
python -m pip install -r requirements.txt
$env:SHOW_TRACE = "0"
python -m unittest discover -s tests -v
python experiments/run_experiments.py --config configs/smoke.json --output results/local/readme_smoke
```

Expected: 56 tests finish with `OK`, followed by `SMOKE 0 COMPLETED`.
Intentional failure tests print error messages; their assertions must still pass.
Use a fresh output folder when repeating a run; existing runs.jsonl is protected.
Activate `.venv` again in each new terminal.

## Results and reproduction

The main study has 70 network runs and 120 single-queue validation runs,
with ten replications per configuration. Nine pilot runs are kept separate.

| Network case | Mean R (s) | Loss (%) | Mean U_max (%) | X (requests/s) |
| --- | ---: | ---: | ---: | ---: |
| BASE: alpha=40, p=0.3 | 0.0748 | 0.00 | 57.00 | 39.99 |
| A80: alpha=80, p=0.3 | 0.5170 | 12.46 | 99.84 | 70.04 |
| P07: alpha=40, p=0.7 | 0.6550 | 44.96 | 100.00 | 22.01 |

Higher arrival load puts CPU near full utilization in A80. High feedback puts
Disk near full utilization in P07. Read completed-request response together
with loss and throughput; response alone does not describe rejected requests.

### Arrival-rate and feedback plots

![Arrival-rate study](results/analysis/network/alpha.png)

![Feedback study](results/analysis/network/p.png)


To regenerate the network tables and plots from saved runs:

```powershell
python experiments/analyze_results.py --input results/network --output results/local/network_analysis
```

Measurement uses [100,1100) s with follow-up until 1200. R/loss select requests
by external arrival time; X counts completions in the measurement window.
Utilization and mean request counts use time integrals. CIs use replication
estimates, not individual requests. [Full results and CI interpretation](docs/network_results.md).

Single-queue R errors range from 0.036% to 1.369%. One throughput reference
(MMnn_15/X) is outside its 95% CI with 0.508% relative error; it is retained and
[documented](docs/single_queue_validation.md). No physical-server calibration is claimed.

## Repository and documents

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

- [User manual and test walkthrough](docs/walkthrough.md)
- [Phase 2 report](docs/report.md)
- [Phase 1 specification](docs/Spe-Ass-Spec-YY-A.pdf)
- [Pilot observations](docs/network_pilot.md)

Original notices and the course framework [license](LICENSE) are retained.
