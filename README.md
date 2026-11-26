# Ingress-CPU-Disk Simulation

CO3007 - System Performance Evaluation | Group YY-A

We simulate a request-processing system with Ingress, CPU and Disk service
stations. We study how arrival rate alpha and feedback probability p affect
response time, request loss, throughput and resource utilization.

## Model and implementation

Requests follow Source -> Ingress -> CPU -> Sink, with CPU -> Disk -> CPU
feedback. After each CPU visit, Disk is selected with probability p. Stations
use FCFS, non-preemptive service; a full station drops the request without retry.

![Software architecture](docs/diagrams/architecture.png)

[Model, measurement rules and results](docs/report.md)

### Class diagram

![Model classes](docs/diagrams/classes_model.png)


[Edit diagrams in draw.io](https://app.diagrams.net/#G17IQZJKUwo-n-FFWly3ED94lCBUA024Mz)

## Quick start

Complete [environment setup](docs/walkthrough.md#1-environment-setup) first.
Then run from the repository root with `.venv` activated:

```powershell
$env:SHOW_TRACE = "0"
python -m unittest discover -s tests -v
python experiments/run_experiments.py --config configs/smoke.json --output results/local/quick_smoke
```

Expect 56 tests with `OK` and `SMOKE 0 COMPLETED`. Use a fresh output directory.

## Results and reproduction

The [report](docs/report.md) contains the experiment design, all result tables,
interpretation and retained discrepancies. Raw runs and plot data are in results/.

### Arrival-rate and feedback plots

![Arrival-rate study](results/analysis/network/alpha.png)

![Feedback study](results/analysis/network/p.png)


To regenerate the network tables and plots from saved runs:

```powershell
python experiments/analyze_results.py --input results/network --output results/local/network_analysis
```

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

Original notices and the course framework [license](LICENSE) are retained.
