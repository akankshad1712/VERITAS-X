
import numpy as np

from app.ml import anomaly


def test_ml_returns_empty_for_small_sample():
    rows = [
        {"id": i, "amount": float(i), "merchant_frequency": 1}
        for i in range(7)
    ]
    assert anomaly.anomaly_scores(rows) == {}


def test_ml_scores_eight_or_more_transactions():
    rows = [
        {
            "id": i,
            "amount": float(i * 100),
            "merchant_frequency": i + 1,
        }
        for i in range(10)
    ]

    scores = anomaly.anomaly_scores(rows)

    assert len(scores) == 10
    assert set(scores) == set(range(10))
    assert all(0.0 <= score <= 1.0 for score in scores.values())


def test_ml_constant_decision_scores(monkeypatch):
    class ConstantIsolationForest:
        def __init__(self, **kwargs):
            pass

        def fit(self, matrix):
            return self

        def decision_function(self, matrix):
            return np.ones(len(matrix))

    monkeypatch.setattr(
        anomaly,
        "IsolationForest",
        ConstantIsolationForest,
    )

    rows = [
        {"id": i, "amount": float(i), "merchant_frequency": 1}
        for i in range(8)
    ]

    scores = anomaly.anomaly_scores(rows)

    assert len(scores) == 8
    assert all(score == 0.0 for score in scores.values())
