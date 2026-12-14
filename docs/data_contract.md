# Research input contract

The [cohort builder](../resl/research_cohort.py) normalizes loan records. The [November 27 review](research_review_2026-11-27.md) documents selected-release mapping and missing codes. The earlier starter CSV schema remains a synthetic-fixture interface, separate from the official Freddie Mac layout.

## Study unit and metadata

One row represents one loan. `loan_id` is a private unique join key and never enters predictors. `first_payment_month` is in `YYYYMM` form. The legacy `origination_date` column encodes that same month as `YYYY-MM-01` for existing interfaces. It is **not an observed origination day**.

Metadata include `vintage_year`, `split`, `target`, `label_reason` and `label_available_on`. Targets are 1, 0 or missing with an explicit reason. Censored rows remain separate from negatives. Normalized rows and identifiers stay outside public Git.

## Nine allowed predictors

| Input | Meaning and normalization |
| --- | --- |
| `credit_score` | Classic FICO, 300–850; blank or 9999 becomes missing |
| `dti` | Original DTI, percent, 0–65; blank or 999 becomes missing |
| `ltv` | Original LTV, percent, 1–998; blank or 999 becomes missing |
| `original_balance` | Original UPB in USD, retaining rounding to the nearest $1,000. Already in dollars; do not multiply by 1,000 |
| `original_rate` | Original annual interest rate, percent |
| `original_term` | Original term, scheduled months |
| `loan_purpose` | P purchase, C cash-out, N refinance; R is treated as missing |
| `occupancy` | P primary, I investment, S second home |
| `property_type` | CP cooperative, CO condominium, PU PUD, SF single family, MH manufactured |

Missing codes are normalized before validation. Unreviewed categories are rejected. The [source review](research_review_2026-11-27.md) lists all selected-release codes; browser checks are in [`validation.mjs`](../resl/research_web/validation.mjs) and [`model.mjs`](../resl/research_web/model.mjs). The research predictor rejects DTI above 65 and LTV below 1. High source-disclosed LTV values do not establish a useful operating domain; values outside observed training ranges are also reported.

Only origination attributes enter predictors. IDs, dates, geography, current balances and later repayment are excluded. The corrected historical release does not prove a point-in-time underwriting backtest.

## Outcomes, partitions and preprocessing

Performance records determine the [24-month outcome](label_policy.md), not model inputs. Training, validation and the frozen final test use 2016, 2019 and 2022 respectively. Availability cutoffs and the early/later validation split are defined in the [protocol](research_protocol_2026-11-27.md).

Training-only medians, means, scales, missing indicators and category order are saved and reused. Six numeric fields produce 12 terms; three categorical fields produce 17 terms, for a 29-term logistic vector. Missing and unknown slots are explicit. No test loan fits these transformations.

The 2022 final test has been consumed. Any new calibration, model or threshold selection needs a new validation plan and genuinely unused evaluation data. Preserve the original model, freeze and results.
