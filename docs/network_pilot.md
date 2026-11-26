# Network pilot observations

The pilot contains BASE, A80 and P07, three replications per case using seeds
9001..9003. Each run starts empty, runs to 1200 s and keeps the source active.
The measurement window remains [100,1100). Trajectories begin at time zero.

![Pilot utilization and waiting counts](../results/analysis/pilot/pilot.png)

## Reading the figure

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

## Measured pilot outcomes

| Case | Mean R (ms) | Observed request loss (%) | Selected unfinished |
| --- | ---: | ---: | ---: |
| BASE | 74.487 | 0.000 | 0 |
| A80 | 520.893 | 12.483 | 0 |
| P07 | 652.165 | 44.955 | 0 |

Near-constant high utilization does not imply low congestion. Request loss
is substantial in A80 and P07; read these outcomes together with the trajectories.
The pilot is kept separate from the main factor-study replications and their CIs.

## Evidence and checks

All nine runs are COMPLETED and satisfy request conservation. Selected requests
have no unfinished outcomes at the follow-up end. Source/analysis hashes and
input manifest hashes match. Trajectory CSV values and pilot summaries were
cross-checked against the raw per-run metrics. See results/pilot/,
results/analysis/pilot/ and results/checks/pilot_check.json.
