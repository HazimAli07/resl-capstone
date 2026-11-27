# Real-data research protocol

Study setup accepted by Hazim in the project conversation on November 27, 2026. Noncommercial academic research using permitted Freddie Mac Standard samples. No independent teammate approval is claimed.

## Target and calendar

- Serious payment problem during scheduled payment months 1-24 from the recorded First Payment Date. This field is a month, not an exact origination day.
- Positive: delinquency code 03 or higher, REO acquisition (RA), or distressed termination (zero-balance code 02, 03 or 09) within the window and reported by the partition cutoff.
- Negative: all 24 monthly statuses known, with no event. Early payoff, unknown/missing follow-up and early non-distressed removal are censored. A known positive remains positive despite other missing months.
- Exclude and count first-payment dates outside the vintage year through March of the next year. Audit calendar consistency where unmodified loan-age records permit it. Loan Age never defines the study clock because modifications can reset it.

## Partitions

- Train: 2016 vintage, labels available by December 31, 2018.
- Validate: 2019 vintage, labels available by December 31, 2021.
- Final test: 2022 vintage, through the acquired June 30, 2026 cutoff.
- Fit preprocessing only on observed training loans. Fit calibration on validation loans with first-payment months before July 2019; compare/select on the later validation loans.
- Freeze model, preprocessing, calibration and review cutoff before opening final-test outcomes. No tuning after final testing.

## Inputs and fixed experiments

Nine origination inputs: Classic FICO, original DTI, original LTV, original UPB, original rate, original term, loan purpose, occupancy and property type. IDs, dates, geography and subsequent repayment are excluded from predictors. Preserve UPB rounding, explicit missing codes and CP/CO property-code distinctions.

Candidates: L2 logistic regression with C=0.1, 1, 10; random forests with depth 4 or 8, unweighted or balanced-subsample weighting, 128 trees, minimum leaf 100, seed 42 and one CPU worker. Compare the documented rule-ranking baseline and constant-prevalence benchmarks on matching eligible loans. Rule points are not probabilities; probability comparisons require calibration.

Selection: lowest validation-selection Brier score, with model-name tie-break. Also report ROC AUC, average precision, log loss, calibration and precision/recall at a validation-defined 10% review-capacity cutoff. Accuracy alone is insufficient for rare events.

## Evidence and limits

The November 27 structural check read 150,000 distinct loans and 7,550,443 monthly rows with no duplicate origination IDs, duplicate loan/month rows or unmatched joins. These checks are not predictive-performance results. Model fitting is the next step.

The release contains corrected historical records: this is retrospective evaluation, not a historical point-in-time underwriting backtest. Censoring changes the evaluated population. U.S. mortgage results do not establish suitability for Canadian lending, other populations or live decisions. The tool does not approve, reject or price loans.

Raw records, prepared loan rows and loan-level predictions stay outside Git. A public academic demonstration uses fictional inputs and only permitted noncommercial derived artifacts that cannot recreate source records. Commercial distribution requires a separate data-rights assessment and any required Freddie Mac agreement.

## Sources

- Release 48 guide (October 2026): https://www.freddiemac.com/fmac-resources/research/pdf/user_guide.pdf
- July 2026 layout, 31 origination / 35 performance fields: https://www.freddiemac.com/fmac-resources/research/pdf/file_layout_july_2026.xlsx
- Dataset terms: https://capitalmarkets.freddiemac.com/crt/docs/pdfs/fre_terms_conditions_sflld.pdf
