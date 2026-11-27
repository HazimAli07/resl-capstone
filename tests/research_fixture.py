"""Invented packages for boundary tests; never a licensed-data study artifact."""
from resl.data_checks import FEATURES
from resl.hazim_training import synthetic_cohort
from resl.mannan_preprocessing import TrainPreprocessor, NUMERIC
from resl.research_model import FORMAT


def payload():
    train, _, _ = synthetic_cohort()
    prep = TrainPreprocessor().fit([r for r in train if r['target'] is not None])
    return dict(format=FORMAT,purpose='noncommercial_academic_research',synthetic=False,
        features=list(FEATURES),preprocessing=prep.metadata(),family='logistic_regression',
        estimator=dict(coefficients=[.1]*len(prep.feature_names()),intercept=-3.),
        calibration=dict(method='sigmoid_on_logit',slope=.7,intercept=.2),review_cutoff=.1,
        training_ranges={f:[min(r[f] for r in train),max(r[f] for r in train)] for f in NUMERIC},
        model_name='invented-boundary-test',population='Invented software fixture only',
        target='Invented binary outcome',study='Invented fixture',release='Invented fixture',
        protocol='Invented fixture')
