# Hosted research demonstration

Open [the live application](https://hazimali07.github.io/resl-capstone/). GitHub Pages serves it and the visitor's browser calculates the result. No local Python server is required. Use fictional application inputs.

The current model is L2 logistic regression with C=0.1, trained on real permitted Freddie Mac records, with training-fitted preprocessing and validation-fitted calibration. The earlier 64-tree synthetic mini demo in `resl/demo_web/` is separate; its 8.1/49.2/16.8 scores do not describe the current app.

## Four-to-five-minute walkthrough

1. **Introduce the study.** Nine origination fields predict a serious payment problem within 24 scheduled payment months. Train/validation/test use 2016/2019/2022. Demonstration application profiles are invented.
2. **Open Workspace and run Purchase.** The recorded preset result is approximately 6.78%. A lower output means a lower event tendency within this model; it is not a credit score or a validated individual lending probability.
3. **Compare profiles.** Refinance gives approximately 17.87%; Missing Credit gives approximately 6.66%. Several fields differ across presets; this is not a causal effect of refinancing. Missing credit uses saved training imputation and a missing indicator.
4. **Show validation.** Credit 1000 or DTI 80 is rejected and the previous result is cleared. Restore a valid preset.
5. **Inspect Performance.** AUC is 0.7518 on 44,882 observed test loans with 884 events. Mean estimate is 10.15% versus 1.97% observed. At the frozen cutoff, 23.20% are flagged; recall is 59.28% and precision 5.03%.
6. **Explain the limit.** Ranking exceeds random, but calibration and the intended 10% review workload did not transfer. No approval, rejection or pricing is produced. Model changes need new validation and unused evaluation data.

Nine inputs expand to 29 terms. The estimator calculates a weighted logistic score, then applies saved calibration. [Python/browser agreement](verification.md) verifies calculation, not predictive quality. Explanations describe model associations relative to a stated reference profile, not causal effects or lending reason codes.

## Questions to expect

- **Accuracy?** 77.16% at the frozen cutoff. Always predicting no event gives 98.03% and misses all events. Report ranking, calibration, precision/recall and review load together.
- **Can banks use it?** It is a research prototype. Institutional validation, appropriate rights/data, fairness, security, governance and user evidence remain.
- **Where are the real records?** In private permitted storage. Public GitHub and the app contain code, derived settings and aggregate results, not licensed rows or private predictions.
- **Must a laptop stay on?** No. GitHub serves the assets and each visitor calculates in their browser.
- **Internet failure?** Use the supplied self-contained backup after manually testing it on the presentation computer. Package/syntax checks do not establish direct offline execution.

## Before presenting

Confirm the slot and allowed duration. Rehearse the final slides, three valid presets and an invalid-input case; check the actual presentation computer and backup. Record the demo separately, upload it unlisted on YouTube and provide its real link. No video has been recorded by this repository review.
