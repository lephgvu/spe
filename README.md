# Ingress-CPU-Disk Queueing Simulation

CO3007 - System Performance Evaluation | Group YY-A

This project models a request-processing system with an ingress station, a CPU
station and a disk station. We study how the external arrival rate and the
probability of disk feedback affect response time, request loss and resource use.

## 1. Objectives and scope

- Implement the queueing network specified in the Phase 1 design.
- Coordinate request flows with coroutines, admission ACKs and Futures.
- Check the implementation using deterministic traces and automated tests.
- Compare six single-queue models with their analytical references.
- Evaluate the network by varying arrival rate alpha and feedback probability p.

The model uses simulated time. CPU and Disk represent service resources in the
model; their utilization is not a measurement of the host computer.

## 2. Model and request flow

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

## 3. Repository structure

```text
spe/
|-- README.md              # Project overview and entry point for the walkthrough
|-- LICENSE                # Original course framework license
|-- .gitignore             # Local environments, caches and personal run outputs
|-- requirements.txt       # Analysis and plotting dependencies
|-- src/                   # Simulation code, integrated in subsequent steps
|-- configs/               # JSON parameters for smoke, pilot and main studies
|-- workloads/             # Arrival, service and routing workload definitions
|-- experiments/           # Experiment runners, theory comparison and plotting
|-- tests/                 # Deterministic, component and integration tests
|-- docs/
|   `-- diagrams/          # Architecture, topology and UML images
`-- results/               # Saved run data, summaries and figures
```

This commit establishes the repository layout. The implementation, configurations,
tests, diagrams and measured results will be integrated and checked in separate
steps. Empty directories contain `.gitkeep` so Git can retain the layout.

The intended code layout is `src/bkitevsim/` for the teacher framework and
`src/spe_sim/` for the group's model. Small modules will separate data contracts,
queue stations, routing, operation lifecycle and metrics. A module is added when
its implementation and checks are reviewed; placeholder implementations are not
part of this setup.

Workload parameters will remain in `configs/`. `workloads/` explains their
meaning; arrivals and service times are sampled inside the simulation rather
than generated as a second, independent input dataset.

## 4. Environment setup

The existing handoff was checked on Windows with CPython 3.14.6. This checkout
will be checked again as the implementation is integrated.

Run these commands from the repository root in PowerShell:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Calling the environment's Python directly avoids requiring shell activation.
The simulation uses the Python standard library; Matplotlib plots the results
and SciPy supplies Student-t critical values for confidence intervals.

## 5. Configuration and workload

Configuration files will use JSON to match the simulation runner.
The external source uses exponential interarrival times (a Poisson process).
Service times are exponential and routing decisions use probability p.
Internal CPU/Disk arrivals are determined by routing, feedback and admission.

Independent replications start with a new model state and recorded random seed.
Arrival, routing and station service streams are separated. No API credentials,
database connection or `.env` file is required by this model.

## 6. Running and testing

Runnable entry points and exact test commands will be added with their modules.
The test suite uses `unittest`. Each integration step must explain the expected
behavior, execute its checks and review the diff before it is merged.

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
integrals over the window. These definitions will be checked in the metrics step.

This checkout does not yet contain experiment results. Tables, confidence
intervals and figures will be added only with their corresponding saved data.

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
