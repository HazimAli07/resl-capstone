"""Validated portable research predictor; no executable serialized estimators."""
import json
import math
from pathlib import Path

from .data_checks import FEATURES
from .hazim_bundle import ModelBundle
from .hazim_contract import validate_application
from .mannan_preprocessing import TrainPreprocessor

FORMAT = 'resl-calibrated-research-v1'


def calibrate(probability, calibration):
    p = min(1-1e-12, max(1e-12, probability))
    z = calibration['slope'] * math.log(p/(1-p)) + calibration['intercept']
    return 1/(1+math.exp(-z)) if z >= 0 else math.exp(z)/(1+math.exp(z))


class ResearchModel:
    def __init__(self, payload):
        if (payload.get('format') != FORMAT or payload.get('synthetic') is not False
                or payload.get('features') != list(FEATURES)
                or payload.get('purpose') != 'noncommercial_academic_research'):
            raise ValueError('Expected the versioned academic research package')
        self.payload = payload
        self.preprocessor = TrainPreprocessor.from_metadata(payload['preprocessing'])
        calibration = payload['calibration']
        if (set(calibration) != {'method', 'slope', 'intercept'}
                or calibration['method'] != 'sigmoid_on_logit'
                or any(type(calibration[k]) not in (int, float) or not math.isfinite(calibration[k])
                       for k in ('slope', 'intercept')) or calibration['slope'] < 0):
            raise ValueError('Invalid calibration')
        cutoff = payload['review_cutoff']
        if type(cutoff) not in (int, float) or not math.isfinite(cutoff) or not 0 <= cutoff <= 1:
            raise ValueError('Invalid frozen review cutoff')
        self.forest = None
        if payload['family'] == 'random_forest':
            self.forest = ModelBundle(payload['estimator'])
            if self.forest.payload['synthetic'] or self.forest.payload['preprocessing'] != payload['preprocessing']:
                raise ValueError('Forest provenance/preprocessing mismatch')
        elif payload['family'] == 'logistic_regression':
            estimator = payload['estimator']
            if (set(estimator) != {'coefficients', 'intercept'}
                    or len(estimator['coefficients']) != len(self.preprocessor.feature_names())
                    or any(type(v) not in (int, float) or not math.isfinite(v)
                           for v in [*estimator['coefficients'], estimator['intercept']])):
                raise ValueError('Invalid logistic estimator')
        else:
            raise ValueError('Unsupported research model family')

    def predict(self, application):
        clean = validate_application(application)
        if clean['dti'] is not None and clean['dti'] > 65:
            raise ValueError('dti: outside selected-source bounds (0–65 percent)')
        if clean['ltv'] is not None and clean['ltv'] < 1:
            raise ValueError('ltv: outside selected-source bounds')
        if self.forest:
            raw = self.forest.predict(clean)['probability']
        else:
            vector = self.preprocessor.transform([clean])[0]
            estimator = self.payload['estimator']
            z = sum(a*b for a, b in zip(vector, estimator['coefficients'])) + estimator['intercept']
            raw = 1/(1+math.exp(-z)) if z >= 0 else math.exp(z)/(1+math.exp(z))
        probability = calibrate(raw, self.payload['calibration'])
        outside = [name for name, bounds in self.payload['training_ranges'].items()
                   if clean[name] is not None and not bounds[0] <= clean[name] <= bounds[1]]
        return {'probability': probability, 'raw_model_probability': raw,
                'review_priority': probability >= self.payload['review_cutoff'],
                'missing_fields': [name for name in FEATURES if clean[name] is None],
                'outside_training_ranges': outside, 'inputs': clean,
                'model_name': self.payload['model_name'], 'lending_decision': None,
                'scope': 'Conditional on observed 24-month outcomes in U.S. research samples; fictional demonstration inputs only'}

    @classmethod
    def load(cls, path):
        path = Path(path)
        if path.stat().st_size > 20_000_000:
            raise ValueError('Research package too large')
        return cls(json.loads(path.read_text()))
