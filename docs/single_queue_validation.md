# Single-queue validation results

The current repository ran 12 configurations across six single-queue models,
with ten replications per configuration (120 completed runs). Seeds are 261..270.
Mean service is 0.1 s per server. The measurement window is [100,1100) s,
with follow-up until 1200 s and the source remaining active.

## Reproduce

```powershell
python experiments/run_experiments.py --config configs/single_validation.json --output results/singles
python experiments/analyze_results.py --input results/singles --output results/analysis/singles
```

The runner rejects a directory that already contains runs.jsonl. Use a fresh
output directory when repeating the experiment.

## Response time comparison

| Configuration | Mean R (s) | Theory R (s) | Relative error (%) | Theory inside R CI? |
| --- | ---: | ---: | ---: | --- |
| MM1_5 | 0.200519 | 0.200000 | 0.259 | True |
| MM1_8 | 0.506843 | 0.500000 | 1.369 | True |
| MM1K_5 | 0.184557 | 0.183871 | 0.373 | True |
| MM1K_12 | 0.336561 | 0.335949 | 0.182 | True |
| MMinf_5 | 0.100114 | 0.100000 | 0.114 | True |
| MMinf_20 | 0.099964 | 0.100000 | 0.036 | True |
| MMnn_15 | 0.100047 | 0.100000 | 0.047 | True |
| MMnn_36 | 0.100040 | 0.100000 | 0.040 | True |
| MMc_15 | 0.115415 | 0.115789 | 0.324 | True |
| MMc_24 | 0.205589 | 0.207865 | 1.095 | True |
| MMcK_15 | 0.114045 | 0.114167 | 0.107 | True |
| MMcK_36 | 0.193410 | 0.193987 | 0.297 | True |

R relative errors range from 0.036% to 1.369%. Every R reference is inside
its corresponding 95% interval in this batch. This observation is considered
alongside deterministic traces and known-answer formula checks.

## Throughput discrepancy retained

For MMnn_15, mean X is 12.91910 requests/s, CI [12.85987,12.97833],
while theory is 12.98507 requests/s. Relative error is 0.508%; theory is outside
this interval. The result is retained. These observations alone do not establish
whether the deviation is sampling variation or a systematic effect. Interval
comparisons across related metrics are not independent correctness tests.

## Data checks

- All 120 runs are COMPLETED, with the declared replication/seed sets.
- Simulation hashes match the current source; analysis hashes and input manifest hashes match.
- External requests equal completed + dropped + unfinished in each whole run.
- Selected requests equal completed + dropped + unfinished in each measurement set.
- No selected request remains unfinished.
- Station time averages satisfy L >= Lq >= 0 and U in [0,1] for finite server counts.

Raw records and configuration/source provenance: results/singles/.
Full metric comparisons, station measurements and outcome counts: results/analysis/singles/.
Check snapshot: results/checks/single_validation_check.json.
These results concern the assumed single-queue models, not calibration against a physical server.
