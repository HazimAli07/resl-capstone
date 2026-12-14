# Explore the model

[Open the workspace](https://hazimali07.github.io/resl-capstone/#application). The browser runs the saved logistic regression locally. The examples are fictional. The fitted model and aggregate test results come from historical Freddie Mac records.

## Compare profiles

Choose a profile, then select **Run assessment**. The fixed research cutoff is 13.49%.

| Profile | Expected estimate | What changes |
| --- | ---: | --- |
| Purchase | 6.78% | Baseline with a credit score of 740, debt-to-income ratio of 28% and loan-to-value ratio of 70% |
| Refinance | 17.87% | Several inputs change together, taking the estimate above the cutoff |
| Missing information | 6.66% | The scorer substitutes the training median for the missing credit score and sets a missing-value indicator |

Try a debt-to-income ratio of 80%. It exceeds the selected source range of 0–65%, so validation stops the calculation. Restore the purchase profile after the check.

## Isolate one input

In the [interactive experiment](https://hazimali07.github.io/resl-capstone/presentation/#s18), raise debt to income to 54%. The estimate rises to 10.40%. Restore the purchase preset, then lower only the credit score to 640. The estimate reaches 14.00% and the review flag switches on. These differences describe the response of a fixed model. They cannot establish a causal effect on a borrower.

## Compare estimates with outcomes

Open [Performance](https://hazimali07.github.io/resl-capstone/#results). On the 2022 test loans, the average estimate was 10.15% and the observed event rate was 1.97%. Every score decile overestimated event frequency. The estimates are unsuitable for individual lending decisions.

[Inspect the ROC curve](https://hazimali07.github.io/resl-capstone/presentation/#s13) · [Explore calibration](https://hazimali07.github.io/resl-capstone/presentation/#s14) · [Compare review volumes](https://hazimali07.github.io/resl-capstone/presentation/#s16)
