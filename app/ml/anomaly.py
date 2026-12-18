import numpy as np
from sklearn.ensemble import IsolationForest


def anomaly_scores(rows: list[dict]) -> dict[int, float]:
    """Return normalized anomaly scores keyed by transaction database ID.

    Isolation Forest is unsupervised; this score is a prioritization signal, not a
    probability of fraud. Fewer than eight rows returns no ML predictions.
    """
    if len(rows) < 8:
        return {}
    matrix = np.array(
        [[float(r["amount"]), float(r["merchant_frequency"])] for r in rows],
        dtype=float,
    )
    model = IsolationForest(
        n_estimators=150, contamination="auto", random_state=42
    )
    model.fit(matrix)
    raw = model.decision_function(matrix)
    low, high = float(raw.min()), float(raw.max())
    if high == low:
        normalized = np.zeros(len(raw))
    else:
        normalized = 1.0 - ((raw - low) / (high - low))
    return {int(row["id"]): float(score) for row, score in zip(rows, normalized)}
