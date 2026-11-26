# Workload configuration index

The [report](../docs/report.md#2-workload-and-resources) defines sampling,
station resources, measurement windows and analytical assumptions. JSON files
are the executable parameter source. Workload samples are generated inside the
simulator; a separate input-file generator is not needed.

| Configuration | Purpose | Cases x replications |
| --- | --- | --- |
| [smoke.json](../configs/smoke.json) | Short end-to-end pipeline check | 1 x 1 |
| [single_validation.json](../configs/single_validation.json) | Six single-queue analytical comparisons | 12 x 10 |
| [pilot.json](../configs/pilot.json) | Separate startup inspection | 3 x 3 |
| [network_study.json](../configs/network_study.json) | Arrival/feedback studies sharing BASE | 7 x 10 |

Commands are maintained in the [walkthrough](../docs/walkthrough.md#5-reproduce-the-experiments).
