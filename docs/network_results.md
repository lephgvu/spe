# Network performance results

The main network study contains seven configurations, ten replications each
(70 completed runs). BASE is shared between the alpha and p studies. Seeds are
261..270 per case; station resources and measurement rules remain fixed.

| Case | Mean R (s) | R 95% CI (s) | Loss (%) | Mean U_max (%) | X (requests/s) |
| --- | ---: | --- | ---: | ---: | ---: |
| A20 | 0.0538 | [0.0534, 0.0542] | 0.00 | 28.45 | 19.95 |
| BASE | 0.0748 | [0.0737, 0.0758] | 0.00 | 57.00 | 39.99 |
| A60 | 0.1656 | [0.1617, 0.1694] | 0.09 | 85.51 | 59.97 |
| A80 | 0.5170 | [0.5133, 0.5208] | 12.46 | 99.84 | 70.04 |
| P00 | 0.0299 | [0.0298, 0.0301] | 0.00 | 39.87 | 39.99 |
| P05 | 0.4730 | [0.4704, 0.4755] | 8.56 | 99.45 | 36.56 |
| P07 | 0.6550 | [0.6517, 0.6582] | 44.96 | 100.00 | 22.01 |

## Arrival-rate study

![Arrival-rate study](../results/analysis/network/alpha.png)

At p=0.3, increasing alpha raises response and CPU utilization. In A80, CPU
is near full utilization and offered load exceeds the observed successful
completion throughput; request loss is substantial. Ingress/CPU/Disk resources
are unchanged between these points.

## Feedback study

![Feedback study](../results/analysis/network/p.png)

At alpha=40, higher feedback increases the number of CPU/Disk visits requested
by each external request. Disk becomes the most heavily utilized station at
high p. Request rejection reduces actual routed traffic, so high offered
demand does not imply that every station reaches full utilization. R covers
only selected requests that complete; read it with loss and throughput.

Each point summarizes ten replication estimates and its error bars show a
95% Student-t interval for the mean. The p levels use actual numeric positions.
Connecting segments do not constitute measurements between the sampled levels.
Zero observed loss is not evidence that the true loss probability is exactly zero.

## Integrity and reproduction

All declared replications/seeds are present. Source/analysis/input-manifest
hashes match. Whole-run and selected-request counts conserve requests; selected
requests have no unfinished outcomes. CSV factor values match summary.csv.
Pilot runs remain separate. See results/checks/network_check.json.

```powershell
python experiments/run_experiments.py --config configs/network_study.json --output results/network
python experiments/analyze_results.py --input results/network --output results/analysis/network
```

The raw output directory must be fresh. These are results of the assumed model,
not measurements or calibration of a physical server.
