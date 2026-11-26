# Ingress-CPU-Disk Queueing Simulation

CO3007 | Group YY-A | Phase 2 | 26 November 2026

## 1. Problem and model

We implement the Phase 1 request-processing model and evaluate how external arrival rate alpha and feedback probability p affect response time, request loss and service resource use. The model is a local discrete-event simulation, not a benchmark of the host CPU or disk.

![](diagrams/network.png)

Requests pass through Ingress and CPU. After each CPU completion, routing selects Disk with probability p or Sink with probability 1-p; Disk always returns to CPU. A full station rejects the request, which leaves the network without retrying. Source and Sink are not service stations.

## 2. Workload and resources

| Station | Servers c | Total capacity B | Mean service/visit |
| --- | --- | --- | --- |
| Ingress | 1 | 20 | 0.005 s |
| CPU | 2 | 40 | 0.020 s |
| Disk | 1 | 20 | 0.030 s |

External arrivals are Poisson, service times are independent exponential samples, and each station uses FCFS non-preemptive service. Capacity includes waiting and service positions. Baseline alpha=40 requests/s and p=0.3. These values are design assumptions, with no physical-server calibration dataset.

## 3. Architecture and asynchronous flow

![](diagrams/architecture.png)

run_experiments.py validates JSON, builds a fresh model/collector per replication and saves manifest.json plus runs.jsonl. Network assembles SourceLP, RouterLP, SinkLP and three QueueNodeLP instances. SingleQueue reuses the source and station for analytical validation. analyze_results.py summarizes saved runs; theory.py supplies single-queue references.

Each external Request keeps its ID. Each station arrival gets a new Visit ID, including rejected arrivals. An operation pairs an admission ACK with a Future by operation_id. A separate completion Future belongs to each station visit. A station frees its server before notifying departure; awaiting a Future suspends that request flow while other eligible work proceeds.

## 4. Known-answer and failure checks

| Area | Tests | Evidence |
| --- | --- | --- |
| DES and stations | 19 | Timestamp order, continuations, past/nonfinite events, station traces, failure paths and Simulation assembly |
| Network routing | 3 | No feedback, one Disk loop, return to a full CPU |
| Operation lifecycle | 8 | ACK pairing, duplicates, late ACK, timeout/cancel, cleanup and independent work during ACK delay |
| Measurement | 5 | Selected arrivals vs completions, time integrals, missing/unfinished and network callbacks |
| Runner | 5 | Config validation, repeatability, output protection and shared driver |
| Theory / analysis / pilot | 16 | Known reference values, CI/integrity guards and known-state trajectory export |

The 56 tests pass. Deterministic traces check implementation behavior; single-queue comparisons assess agreement with analytical models. These checks do not establish accuracy for a physical server. Intentional handler/task failures must return FAILED; modeled station loss produces DROPPED requests while a valid run can remain COMPLETED.

## 5. Measurement definitions

Each run starts empty at time 0. The measurement window is [100,1100) s and follow-up continues to 1200 s with the external source active. Select requests by external arrival time for response/loss. Track those requests until completion, drop or the end of follow-up.

| Metric | Definition |
| --- | --- |
| R | Mean end-to-end duration of selected requests completed by follow-up end; report completed and unfinished counts |
| P_drop | Selected dropped requests / selected external arrivals; each request counted once |
| U_i / U_max | Busy-server time within the window / (c_i * window duration); max station utilization taken per replication |
| X | Sink completions inside the measurement window / window duration, including requests arriving before the window |
| L / Lq / P_b | Time-average requests in the system / waiting; station rejection fraction counts visits, including feedback |

A request arriving at the window end is excluded. A selected request completing after that end still contributes to response/loss follow-up. Request conservation is checked separately for whole-run counts and selected requests. Undefined averages are stored as None; unfinished outcomes are reported explicitly.

## 6. Replications, pilot and confidence intervals

| Study | Cases | Replications | Run count |
| --- | --- | --- | --- |
| Arrival rate | alpha=20,40,60,80 at p=0.3 | 10 | 40 |
| Feedback | p=0,0.3,0.5,0.7 at alpha=40 | 10 | 40, sharing 10 BASE runs |
| Single queues | 6 models, 2 arrival rates each | 10 | 120 |
| Separate pilot | BASE, A80, P07 | 3 | 9 |

Main runs use seeds 261..270. Arrival, routing and station-service streams are separated. Each point is the mean of independent replication estimates; CI 95%=mean +/- t(0.975,n-1)*s/sqrt(n), with sample deviation s between replications. Individual requests within a run are not treated as independent replications. The interval concerns the mean, not 95% of individual request latencies.

Pilot uses separate seeds 9001..9003; observations follow below.

### Pilot observations

![Pilot trajectories](../results/analysis/pilot/pilot.png)

### Reading the pilot figure

- Each point averages a 10-second time integral across the three replications.
- The point at x=0 summarizes [0,10), not the empty state at exactly time zero.
- The vertical dashed line marks the measurement start at t=100.
- The left column shows utilization, normalized by each station server count.
- The right column shows the time-average number of requests waiting (Lq).

BASE fluctuates around broadly similar levels after 100. A80 shows CPU near
full utilization and a persistently long CPU queue. P07 shows Disk near full
utilization and a persistently long Disk queue. In these plotted cases there
is no visible sustained startup trend after 100; this limited visual diagnostic
supports retaining the original window for the current study. It does not
establish an optimal warm-up. Early transients within a 10-second bin are not
resolved, and averaging three runs smooths individual paths.

### Pilot outcomes

| Case | Mean R (ms) | Observed request loss (%) | Selected unfinished |
| --- | ---: | ---: | ---: |
| BASE | 74.487 | 0.000 | 0 |
| A80 | 520.893 | 12.483 | 0 |
| P07 | 652.165 | 44.955 | 0 |

Near-constant high utilization does not imply low congestion. Request loss
is substantial in A80 and P07; read these outcomes together with the trajectories.
The pilot is kept separate from the main factor-study replications and their CIs.


## 7. Main results

| Case | R (s) | R 95% CI | Loss (%) | U_max (%) | X (/s) |
| --- | --- | --- | --- | --- | --- |
| A20 | 0.0538 | [0.0534, 0.0542] | 0.00 | 28.45 | 19.95 |
| BASE | 0.0748 | [0.0737, 0.0758] | 0.00 | 57.00 | 39.99 |
| A60 | 0.1656 | [0.1617, 0.1694] | 0.09 | 85.51 | 59.97 |
| A80 | 0.5170 | [0.5133, 0.5208] | 12.46 | 99.84 | 70.04 |
| P00 | 0.0299 | [0.0298, 0.0301] | 0.00 | 39.87 | 39.99 |
| P05 | 0.4730 | [0.4704, 0.4755] | 8.56 | 99.45 | 36.56 |
| P07 | 0.6550 | [0.6517, 0.6582] | 44.96 | 100.00 | 22.01 |

![](../results/analysis/network/alpha.png)

At p=0.3, increasing alpha from 40 to 80 raises mean R from 0.0748 to 0.5170 s. A80 has 12.46% loss, CPU utilization near 100% and successful throughput 70.04 requests/s, below offered arrivals of 80 requests/s.

![](../results/analysis/network/p.png)

At alpha=40 and p=0.7, Disk is near full utilization, request loss is 44.96% and throughput is 22.01 requests/s. Feedback increases requested CPU/Disk visits; rejection reduces actual routed traffic. Mean R describes completed requests and is read together with loss and throughput.

## 8. Six single-queue models

| Model | Servers c | Total capacity B | Max waiting | Arrival rates (/s) |
| --- | ---: | ---: | --- | --- |
| M/M/1 | 1 | unlimited | unlimited | 5, 8 |
| M/M/1/K | 1 | 5 | 4 | 5, 12 |
| M/M/infinity | unlimited | unlimited | 0 | 5, 20 |
| M/M/n/n | 3 | 3 | 0 | 15, 36 |
| M/M/c | 3 | unlimited | unlimited | 15, 24 |
| M/M/c/K | 3 | 8 | 5 | 15, 36 |

Every single-queue case has mean service 0.1 s per server (mu=10/s).

| Case | Theory R (s) | Mean R (s) | Relative error (%) |
| --- | --- | --- | --- |
| MM1_5 | 0.200000 | 0.200519 | 0.259 |
| MM1_8 | 0.500000 | 0.506843 | 1.369 |
| MM1K_5 | 0.183871 | 0.184557 | 0.373 |
| MM1K_12 | 0.335949 | 0.336561 | 0.182 |
| MMinf_5 | 0.100000 | 0.100114 | 0.114 |
| MMinf_20 | 0.100000 | 0.099964 | 0.036 |
| MMnn_15 | 0.100000 | 0.100047 | 0.047 |
| MMnn_36 | 0.100000 | 0.100040 | 0.040 |
| MMc_15 | 0.115789 | 0.115415 | 0.324 |
| MMc_24 | 0.207865 | 0.205589 | 1.095 |
| MMcK_15 | 0.114167 | 0.114045 | 0.107 |
| MMcK_36 | 0.193987 | 0.193410 | 0.297 |

The six models are M/M/1, M/M/1/K, M/M/infinity, M/M/n/n, M/M/c and M/M/c/K. Infinite-waiting finite-server cases use lambda<c*mu. Finite models use birth-death probabilities, effective throughput lambda*(1-P_b), R=L/throughput and W=Lq/throughput. Infinite-server service starts immediately; normalized utilization is undefined.

R relative errors range from 0.036% to 1.369%; all 12 R references lie inside their corresponding intervals in this batch. MMnn_15/X is outside its interval: mean 12.91910 requests/s, CI [12.85987,12.97833], theory 12.98507, relative error 0.508%. The discrepancy is retained; these observations alone do not identify sampling variation versus a systematic effect.

## 9. Conclusions and reproduction

The experiments distinguish arrival pressure at CPU from feedback pressure at Disk under the stated resources. Both high offered load and high feedback cause substantial loss. The model has no physical calibration and no controlled blocking-versus-async speed comparison. The coroutine scheduler uses CPython asyncio._ready; this package is checked on CPython 3.14.6.

[The walkthrough](walkthrough.md) gives installation, test commands and experiment reproduction. Raw records, effective configs, seeds, simulation/analysis hashes and library versions are retained under results/. The 70 network and 120 single-queue runs are separate from the nine pilot runs. Original copyright and license notices remain in the source files.

References: course assignment hk261_BKsyspeEvsim.pdf (PDF pages 2, 8-10); Phase 1 Spe-Ass-Spec-YY-A.pdf; teacher framework and group source; Bertsekas/Gallager, Data Networks Ch.3 (web.mit.edu/dimitrib/www/Queueing_Data_Nets.pdf); NIST mean confidence limits (itl.nist.gov/div898/handbook/eda/section3/eda352.htm); UML notation (drawio.com/docs/diagram-types/uml/class-diagrams/).

## 10. Diagram details

### Architecture

![](diagrams/architecture.png)

### Model classes

![](diagrams/classes_model.png)

### Request and operation data

![](diagrams/classes_data.png)

The diagrams show selected interfaces, not every implementation member.
The hollow triangle points to the parent class. Network uses three QueueNodeLP
instances registered in Simulation; its facade stores router, sink and operation
manager references. SingleQueue reuses the source, station and shared collector.
Request/Visit is a logical association through request_id. OperationPayload's
Visit reference is optional. NetworkResult contains whole-run counts, whereas
the collector applies the measurement-window selection rules in section 5.

## 11. Data integrity

All 190 main runs and nine pilot runs completed with valid replication/seed
sets. Whole-run and selected-request counts conserve requests; selected requests
have no unfinished outcomes at follow-up end. Station time averages satisfy
L >= Lq >= 0 and U in [0,1] for finite server counts. Simulation source hashes,
analysis hashes and input-manifest hashes match the retained data. Pilot CSV
values were checked against raw trajectories; factor CSV values match the
summary tables. Check snapshots are in [results/checks](../results/checks/).

| Evidence | Location |
| --- | --- |
| Network raw runs | [results/network](../results/network/) |
| Single-queue raw runs | [results/singles](../results/singles/) |
| Pilot raw runs | [results/pilot](../results/pilot/) |
| Network tables and plot data | [results/analysis/network](../results/analysis/network/) |
| Single-queue comparisons | [results/analysis/singles](../results/analysis/singles/) |
| Pilot trajectories | [results/analysis/pilot](../results/analysis/pilot/) |
