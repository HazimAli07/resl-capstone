# RESL Capstone — Team 2B

Mortgage-risk research for INFO53883 at Sheridan. The current application uses a model trained on **real Freddie Mac mortgage records**. The selectable example profiles are invented. The tool does not approve, reject or price loans.

**[Open the application](https://hazimali07.github.io/resl-capstone/)**

**[Open the interactive presentation](https://hazimali07.github.io/resl-capstone/presentation/)**

**[Review the documentation](docs/README.md)**

## Review the project

1. Open the application and follow the [demonstration walkthrough](docs/mini_demo_walkthrough.md).
2. Read the [source mapping and evaluation review](docs/research_review_2026-11-27.md), [input contract](docs/data_contract.md) and [outcome rules](docs/label_policy.md).
3. Compare the [pre-test freeze](docs/research_freeze_2026-11-27.md) with the [published aggregate results](https://hazimali07.github.io/resl-capstone/study.json).
4. Run the software checks below. Source-level experiments require separately permitted data access and the matching private study records.

The hosted application uses the real-data logistic model. `resl/demo_web/` is an earlier synthetic-only implementation; its forest and example scores do not describe the current application.

## Deliverables — December 12, 2026

| Deliverable | Current status |
| --- | --- |
| PR1–PR6 | Earlier progress reports; PR6 submission is team-confirmed |
| PR7 | November 26 upload confirmed by a submission-history screenshot |
| D3 — Performance, Quality and Ethical Consideration Report | Five report pages plus the current GPS sheet prepared. Final review, fresh signatures and submission date remain. No D3 upload has been confirmed |
| D4 — Final Technical Report | 17-page editable report and unsigned GPS-first review PDF prepared privately. Student numbers, genuine signatures/date and final review remain. Due December 18 at 11:59 p.m. Toronto |
| D5 — Presentation and demonstration | 26-slide PDF and unsigned GPS-first review copy prepared privately. The public interactive version has 23 slides. Video, signatures/date, presentation-slot confirmation and timed rehearsal remain. Due December 15 at noon Toronto |

Prepared files are distinct from submitted work. No D3, D4 or D5 submission receipt is recorded here. Current deadlines were checked on SLATE on December 12; older planning dates in historical notes are superseded.

D4 and D5 are submitted to their respective SLATE assignments as single PDFs with a genuinely signed GPS first. D4 also requires a stapled printed copy; printed slides are not required. The December 11 announcement separately requests access to the GitHub link, unlisted YouTube demo link, slides PDF and technical report together on Teams. It does not identify a team or channel; that destination still needs clarification. See the [official course references](docs/README.md#course-submissions).

Reports, student numbers, submission screenshots and participation signatures stay outside this public repository. The team must review the final assessed material under the course requirements.

## Real-data study

Source: Freddie Mac Single-Family Loan-Level Dataset, Standard vintage samples, using the Release 48 guide and July 2026 layout. Each vintage starts with 50,000 source loans. After exclusions and censoring:

| Role | Vintage | Observed outcomes | Events |
| --- | ---: | ---: | ---: |
| Training | 2016 | 38,914 | 330 |
| Validation | 2019 | 22,957 | 2,290 |
| Final test | 2022 | 44,882 | 884 |

The target is a serious payment problem within the first 24 scheduled payment months from the recorded first-payment month. Early payoff, incomplete/unknown follow-up and calendar ambiguities affect the evaluated population. These are conditional observed-outcome results, not default rates for all applicants.

Nine origination inputs are allowed: credit score, original DTI, original LTV, original balance in USD, original annual rate, original term, purpose, occupancy and property type. IDs, dates, geography, later balances and repayment do not enter predictors. Preprocessing is fitted on training loans only.

Three L2 logistic candidates and four bounded random forests were compared. Early-2019 validation loans fitted calibration; later validation loans selected the candidate and review cutoff. **Logistic regression with C=0.1** was frozen before the 2022 outcomes were opened.

- [Accepted protocol](docs/research_protocol_2026-11-27.md)
- [Public freeze before final testing](docs/research_freeze_2026-11-27.md)
- [Source access record](docs/data_access.json)
- [Archive integrity manifest](docs/freddie_source_manifest.json)

## Measured final-test results

| Measure | Frozen selected model |
| --- | ---: |
| ROC AUC | 0.7518 |
| 95% loan-bootstrap AUC interval | 0.7366–0.7670 |
| Average precision | 0.06153 |
| Brier score | 0.02695 |
| Mean model estimate | 10.15% |
| Observed event rate | 1.97% |
| Event recall at the frozen cutoff | 59.28% |
| Precision at the frozen cutoff | 5.03% |
| Test loans flagged at that cutoff | 23.20% |

**Calibration did not transfer to the later vintage.** The probabilities substantially overestimate the observed event rate. The application makes this limitation visible. No calibrated lending bands or institutional suitability are claimed.

AUC is a ranking measure, not an accuracy percentage. At the frozen review cutoff, accuracy is 77.16%. Predicting no event for every test loan would produce 98.03% accuracy while missing all 884 events; a 97% accuracy headline alone would therefore be misleading.

The documented rules baseline uses inclusive thresholds. A post-test audit corrected exclusive comparisons in the first implementation. The original freeze and test records are retained, and the selected model, all learned-model validation results and primary test metrics reproduced unchanged. Corrected baseline results must be identified as a post-test erratum, not a new untouched evaluation.

## Application and verification

The black-and-gold website opens with an interactive 3D architectural scene, animated transitions and an editorial overview. The responsive workspace includes editable illustrative scenarios, strict input checks, missing-value feedback, model associations, example comparison, held-out performance and methodology. Motion can be paused; reduced-motion preferences are respected. The decorative scene uses WebGL with a perspective-rendered Canvas fallback and never changes the model output. GitHub Pages hosts the app; calculation runs in the visitor's browser without a laptop server. Source lives in `resl/research_web/`.

Python and browser inference matched across all 49,960 normalized test applications, with maximum absolute difference 2.22e-16. Regression tests cover outcome endpoints, source codes, missingness, chronology, calibration, cutoff ties, package integrity and inference parity. Software tests and predictive performance are reported separately.

The complete local suite passed **258 tests with no skips on December 12, 2026**. This is a software check, separate from the November 27 mortgage evaluation. For a full local check, use Python 3.12 and Node.js, then run from the repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-model.txt -r requirements-demo.txt
python -m unittest discover -s tests -v
```

Node is needed for browser-inference tests. Set `RESL_NODE` to its executable when Node is not on PATH. The original invented-data demo remains separately available through `resl.build_demo_site`; its synthetic-provenance checks remain intact.

The research build requires the matching private study evidence:

```sh
python -m resl.build_research_site \
  --model-dir models/d3_2026-11-27 \
  --cohort-dir data/processed/d3_2026-11-27 \
  --out agent_work/research-site \
  --offline-out agent_work/RESL_Offline.html
```

The builder selects explicit public assets and verifies the frozen model/test evidence. The self-contained offline HTML is a backup; the hosted URL remains the primary application.

See [verification and reproduction](docs/verification.md) for the check scopes and the distinction between public fixture tests, private research execution and browser demonstrations. Direct offline-file execution still requires a manual smoke test on the presentation computer.

## Data and operating boundaries

Raw archives, normalized loan rows, per-loan predictions, credentials, reports and signed GPS sheets are excluded from Git. Other team members must obtain their own permitted source access; this repository does not redistribute the dataset.

The current release contains historical corrections, so the study is not an authentic historical point-in-time underwriting backtest. Censoring changes population coverage. Protected-attribute fairness, Canadian applicability and live-bank suitability have not been established. Academic access does not establish commercial distribution rights.

Remaining GitHub implementation and follow-up are assigned to HazimAli07. Historical contributions remain in commit history. Issues close against actual acceptance evidence; future submissions, signatures and rehearsals stay open until completed.
