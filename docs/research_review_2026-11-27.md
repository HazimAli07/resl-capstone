# Real-data source and evaluation review — November 27, 2026

Hazim accepted the study setup before fitting. This is an owner-led technical review using official documentation and regression checks. No independent teammate or institutional approval is claimed. The original acquisition manifest remains a provenance record; study acceptance is recorded separately in the [protocol](research_protocol_2026-11-27.md) and private versioned source review.

## Nine-field source mapping

Origination attributes are as disclosed in the corrected historical release. Availability at origination is a study assumption supported by the source definitions, not proof of an authentic point-in-time snapshot. First Payment Date is a month; it is not an exact origination day. The legacy `origination_date` CSV column encodes that month as its first day only.

| Model input | Source field | Unit / conversion | Missing codes |
| --- | --- | --- | --- |
| credit_score | Classic FICO credit score | Score unchanged; 9999 missing | blank, 9999 |
| dti | Original debt-to-income ratio | Percent unchanged, 0-65; 999 missing | blank, 999 |
| ltv | Original loan-to-value ratio | Percent unchanged, 1-998; 999 missing; changing release coverage retained | blank, 999 |
| original_balance | Original UPB | USD unchanged, source rounded to nearest 1000 dollars; do not multiply | blank |
| original_rate | Original interest rate | Original annual coupon percentage unchanged | blank |
| original_term | Original loan term | Months unchanged | blank |
| loan_purpose | Loan purpose | P purchase; C cash_out; N refinance; R unknown/missing | blank, 9 |
| occupancy | Occupancy status | P primary; I investment; S second_home | blank, 9 |
| property_type | Property type | CP cooperative; CO condo; PU pud; SF single_family; MH manufactured | blank, 99 |

Reference: [Freddie Mac Release 48 guide](https://www.freddiemac.com/fmac-resources/research/pdf/user_guide.pdf) and [July 2026 layout](https://www.freddiemac.com/fmac-resources/research/pdf/file_layout_july_2026.xlsx). The strict allowlist is shared by training, packaging and browser inference. Source IDs, dates, location and later performance do not enter the predictors.

## Quality and chronology

All three 50,000-loan archives passed byte-size, SHA-256, member-name and CRC checks. Streaming checks read 7,550,443 performance rows with no duplicate origination keys, duplicate loan/month rows or orphan joins. Exclusions and censoring are counted rather than silently converted to negative outcomes.

| Partition | Observed | Events | Reason counts across all 50,000 source loans |
| --- | ---: | ---: | --- |
| train 2016 | 38,914 | 330 | censored_early_payoff: 5,723; censored_followup_gap: 1,381; censored_incomplete_followup: 3,872; censored_noncredit_exit: 52; complete_followup_no_event: 38,584; excluded_calendar_ambiguity: 58; observed_adverse_outcome: 330 |
| validation 2019 | 22,957 | 2,290 | censored_early_payoff: 24,289; censored_followup_gap: 651; censored_incomplete_followup: 1,953; censored_noncredit_exit: 88; complete_followup_no_event: 20,667; excluded_ambiguous_performance: 8; excluded_calendar_ambiguity: 54; observed_adverse_outcome: 2,290 |
| test 2022 | 44,882 | 884 | censored_early_payoff: 4,329; censored_followup_gap: 517; censored_incomplete_followup: 55; censored_noncredit_exit: 177; complete_followup_no_event: 43,998; excluded_ambiguous_performance: 17; excluded_calendar_ambiguity: 23; observed_adverse_outcome: 884 |

The 2016/2019/2022 vintages are train/validation/test, with outcome-availability cutoffs December 31, 2018 / December 31, 2021 / June 30, 2026. Validation first-payment months before July 2019 fit calibration; later validation loans select the candidate and cutoff. The model freeze was [published before opening the final-test outcomes](research_freeze_2026-11-27.md). Reuse of a consumed freeze is rejected. Prepared-file checksums and disjoint loan identifiers are verified before future final-test evaluation. No held-out model retuning is claimed.

## Rules-baseline correction

The documented score uses one point per inclusive crossed boundary: FICO <=620/680, DTI >=36/43, LTV >=80/90. Missing required fields cause abstention. Points are a ranking, not probabilities or an underwriting policy.

The first research implementation used exclusive comparisons. A post-test audit corrected that error, reproduced the fixed validation experiments and saved their private predictions. Every learned-model validation result and the exact selected-model checksum reproduced unchanged. The primary final-test metrics also reproduced unchanged. Original selection, freeze and test files were retained. Only the separate rules comparison is corrected; this is a post-test erratum, not a fresh untouched-test claim.

On the same 44,873 rule-eligible test loans: selected-model AUC 0.751786, Brier 0.026955; corrected-rule AUC 0.621672, Brier 0.026629. The selected model was chosen among the seven learned candidates using validation Brier; the rule baseline was not used to select it.

## Explanations and group errors

Browser contributions are additive logistic-score differences relative to training-average numeric inputs and a primary-home purchase in a single-family property. They describe associations, not causal effects or legally sufficient lending reasons. Missing values and extrapolation outside the observed training ranges are displayed.

The following checks use the unchanged frozen cutoff. Counts below 200 were not reported. Small event counts make rates uncertain; these are descriptive occupancy/purpose checks, not tests of protected-attribute fairness.

| Group field | Group | Loans | Events | ROC AUC | Precision | Recall |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| loan_purpose | cash_out | 10,742 | 348 | 0.7286 | 0.0663 | 0.6609 |
| loan_purpose | purchase | 30,164 | 473 | 0.7574 | 0.0411 | 0.5793 |
| loan_purpose | refinance | 3,976 | 63 | 0.7400 | 0.0702 | 0.3175 |
| occupancy | investment | 3,488 | 25 | 0.6668 | 0.0056 | 0.0800 |
| occupancy | primary | 40,240 | 853 | 0.7473 | 0.0522 | 0.6120 |
| occupancy | second_home | 1,154 | 6 | 0.8118 | 0.0000 | 0.0000 |

Credit and affordability inputs can still proxy for protected traits. Corrected historical data, acquired-loan sampling, censoring, U.S.-to-Canada transfer and changing event prevalence limit conclusions. Removing demographic predictors does not establish fairness. No automatic approval, rejection or pricing is produced.

## Calibration finding remains unresolved

The later test mean estimate is 10.15%, versus 1.97% observed events. At the frozen 13.49% threshold, 23.20% of test loans are flagged, precision is 5.03% and event recall 59.28%. Neither probability reliability nor the intended 10% review capacity transferred. The app exposes that failure and does not invent calibrated risk bands. Any new calibration/model needs a new validation plan and an unused evaluation cohort. The original results remain the D3 evidence.

Raw records, per-loan predictions, reports, GPS signatures and credentials remain private. Public artifacts are code, permitted noncommercial derived model settings and aggregate results. Commercial distribution requires a separate data-rights assessment.
