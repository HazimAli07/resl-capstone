# Research outcome and censoring policy

This describes the study accepted November 27, 2026, and implemented in [`research_cohort.py`](../resl/research_cohort.py). The D2 plan proposed Sweta for outcome design and Tommy for independent review. The accepted study is an owner-led technical review; their independent approval is not claimed.

## Calendar

Payment month 1 is the recorded first-payment month. The target contains scheduled months 1–24, inclusive. A report must be available by the partition cutoff. First-payment dates outside the vintage year through March of the following year are excluded and counted. Unmodified Loan Age can audit alignment, but Loan Age never defines or resets the study clock.

## Label order

1. Exclude and count ambiguous calendar, invalid origination inputs or ambiguous performance. Performance ambiguity includes duplicate target-window months, records after terminal reporting or unclear terminal codes/dates. These checks precede event labelling.
2. Assign an observed positive for delinquency code 03 or greater, REO acquisition RA, or distressed termination code 02, 03 or 09 in the window and reported by the cutoff. A known event remains positive despite other missing months when the preceding ambiguity checks pass.
3. Without a known event, censor payoff or noncredit exit before month 24. Unknown status is censored rather than assumed negative.
4. Assign a negative only when all 24 statuses are known, no qualifying event occurs and month 24 is available by the cutoff. A month-24 payoff is not an early-payoff censor; complete follow-up is still required.
5. Otherwise record a follow-up gap or incomplete-follow-up reason. Never silently convert a missing outcome to zero.

Distressed zero-balance codes use their effective month for the horizon and reporting month for availability. A terminal date after its report is ambiguous. Row order must not change the post-termination audit.

## Evaluation boundaries

Training uses 2016 labels available by December 31, 2018. Validation uses 2019 labels available by December 31, 2021. The 2022 test uses the acquired June 30, 2026 cutoff. Validation loans first paid before July 2019 fit calibration; later validation loans select the candidate and review cutoff.

In the 2022 source sample, 884 events and 43,998 observed no-event outcomes give 44,882 evaluated loans. The other 5,118 are censored or excluded and counted. See the [source/evaluation review](research_review_2026-11-27.md) for reconciliation and limitations.

This is an observed-outcome conditional cohort. Censoring and acquired-loan sampling affect coverage and estimated rates. The frozen model and original test results remain unchanged; later corrections are disclosed separately and are not a fresh untouched test.
