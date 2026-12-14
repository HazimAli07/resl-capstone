# RESL · Mortgage risk research

**[Explore the live model](https://hazimali07.github.io/resl-capstone/) · [View the interactive presentation](https://hazimali07.github.io/resl-capstone/presentation/) · [Read the study](docs/README.md)**

Can nine fields recorded at the start of a mortgage help identify which loans will face serious payment problems within two years?

On 44,882 mortgages with known outcomes, the model ranked a loan with a payment problem above one without a problem about three times in four. **It also estimated an average event rate of 10.15% when only 1.97% experienced an event.** The difference matters for anyone deciding how much confidence to place in a risk score.

[![2022 test results. The ROC curve has an area of 0.7518. Observed event rates fall below estimates in all ten score groups.](docs/figures/holdout.svg)](https://hazimali07.github.io/resl-capstone/#results)

## Try a mortgage scenario

Open the [assessment workspace](https://hazimali07.github.io/resl-capstone/#application), select **Purchase** and click **Run assessment**. The estimate starts at **6.78%**. Change only the credit score from 740 to 640 and run it again. The estimate rises to **14.00%**, crossing the study’s review cutoff.

The example profiles are fictional. JavaScript calculates each score in the browser using the saved model. The application makes no approval, rejection or pricing decisions.

[Compare example profiles](docs/mini_demo_walkthrough.md) · [Change one input at a time](https://hazimali07.github.io/resl-capstone/presentation/#s18)

## What happened on the 2022 test

| Question | Result |
| --- | --- |
| How well did scores order the loans? | ROC AUC **0.7518** with a 95% bootstrap interval of 0.7366–0.7670. Average precision was 0.06153. |
| How close were the estimates? | The model’s Brier score was **0.02695**. Predicting the training event rate for every loan did better at **0.01943**. Lower is better. |
| How much review work did the cutoff create? | The 13.49% score cutoff flagged **10,414 loans (23.20%)**, more than twice the intended 10% share. |
| How many events did the flags capture? | **524 of 884** events, or 59.28% recall. Only 5.03% of flagged loans experienced the outcome. |

Explore the [ROC curve](https://hazimali07.github.io/resl-capstone/presentation/#s13), [calibration by score group](https://hazimali07.github.io/resl-capstone/presentation/#s14) and [review capacity trade-offs](https://hazimali07.github.io/resl-capstone/presentation/#s16). The [published results](https://hazimali07.github.io/resl-capstone/study.json) contain the aggregate data behind the charts.

## Study design

Each Freddie Mac Standard sample began with 50,000 U.S. mortgages. An event means 90 or more days of delinquency, acquisition as real estate owned, or a qualifying distressed termination during the first 24 scheduled payment months. A negative label requires complete follow-up. Early payoffs and incomplete histories can leave outcomes unknown.

| Vintage | Role | Eligible loans | Events |
| --- | --- | ---: | ---: |
| 2016 | Fit preprocessing and candidate models | 38,914 | 330 |
| 2019 | Calibrate, compare models and choose the cutoff | 22,957 | 2,290 |
| 2022 | Evaluate the frozen model | 44,882 | 884 |

Three logistic regressions and four random forests competed on the same validation loans. L2 logistic regression with `C = 0.1` had the lowest calibrated Brier score. The team fixed the preprocessing, coefficients, calibration and cutoff before opening the 2022 outcomes.

The findings apply to acquired mortgages with observable outcomes in these corrected historical records. The study does not establish reliability for individual borrowers, fairness across protected groups or applicability to Canadian lending. A [post-test correction](docs/research_review_2026-11-27.md) to a separate rule benchmark left the selected model and primary results unchanged.

## Inspect the implementation

| Component | Source and evidence |
| --- | --- |
| Data and labels | [Cohort builder](resl/research_cohort.py) · [Field definitions](docs/data_contract.md) · [Outcome rules](docs/label_policy.md) |
| Model selection | [Experiment code](resl/research_experiment.py) · [Study protocol](docs/research_protocol_2026-11-27.md) · [Pre-test freeze](docs/research_freeze_2026-11-27.md) |
| Browser scoring | [JavaScript predictor](resl/research_web/model.mjs) · [Model parameters](https://hazimali07.github.io/resl-capstone/model.json) · [Application builder](resl/build_research_site.py) |
| Verification | [Run the tests](docs/verification.md) · [Test suite](tests/) · [Automated checks](https://github.com/HazimAli07/resl-capstone/actions) |

The public tests use controlled fixtures. Reproducing the full training study requires [permitted source access](docs/freddie_source_workflow.md). Raw mortgage records, loan identifiers and individual predictions remain private.

---

**Sheridan College · Team 2B**<br>
Residential Real Estate Secured Lending · INFO53883<br>
Hazim Ali · Sweta Chowdary · Mannan · Tommy
