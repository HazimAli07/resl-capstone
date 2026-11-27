# Frozen selection before the final test

Frozen at 2026-11-27T21:36:55.481427+00:00.

- Protocol: `docs/research_protocol_2026-11-27.md`, commit `d672f47`.
- Selected model: `logistic-C-0.1` (L2 logistic regression, C=0.1).
- Exact model-file SHA-256: `b74a9a6002fc67cece93f19b5b9ccc0897c06ffb7e4a48944608e6eb815bef2c`.
- Training: 38,914 observed 2016 loans, including 330 events.
- Calibration: 7,657 early-2019 observed loans, including 764 events.
- Selection: 15,300 later validation loans, including 1526 events.
- Calibration: sigmoid on raw logit; slope `0.5051922016323875`, intercept `0.0049730327672755795`.
- Frozen review cutoff: `0.13493830239687593`; target capacity 10% of selection loans, including boundary ties.
- Preprocessing fit only on observed training loans.
- Selection metric: calibrated validation-selection Brier ascending, model-name tie-break.

| Candidate | Selection Brier | Selection ROC AUC |
| --- | ---: | ---: |
| logistic-C-0.1 | 0.088052 | 0.6505 |
| logistic-C-1 | 0.088117 | 0.6477 |
| logistic-C-10 | 0.088131 | 0.6471 |
| forest-depth-8-balanced_subsample | 0.088259 | 0.6403 |
| forest-depth-4-balanced_subsample | 0.088268 | 0.6396 |
| forest-depth-8-unweighted | 0.088514 | 0.6435 |
| forest-depth-4-unweighted | 0.088517 | 0.6337 |

**Final-test outcomes have not been opened at this checkpoint.** No final-test metrics are claimed. The final-test reader checks the exact model checksum and a fresh unused freeze record before reading labels. The model, calibration and cutoff will not be retuned after the test.

Observed cohorts exclude calendar ambiguities and censor early payoffs or incomplete follow-up. Evaluation is conditional on observed outcomes, with changing population coverage and historical corrections. These are academic validation results, not production or lending approval.

No source loan rows, IDs or per-loan predictions are included.
