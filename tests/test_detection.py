from app.ml.anomaly import anomaly_scores


def test_ml_returns_empty_for_small_sample():
    rows = [{"id": i, "amount": float(i), "merchant_frequency": 1} for i in range(7)]
    assert anomaly_scores(rows) == {}
