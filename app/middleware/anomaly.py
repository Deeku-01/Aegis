import numpy as np
from sklearn.ensemble import IsolationForest


class AnomalyDetector:
    def __init__(self, threshold: float) -> None:
        self.threshold = threshold
        self.model = IsolationForest(contamination=0.1, random_state=42)
        # More realistic baseline: varied normal traffic patterns
        baseline = []
        for _ in range(100):
            baseline.append([
                np.random.randint(1, 5),      # rpm: 1-4 requests per minute (normal)
                np.random.uniform(0.1, 0.5), # uri_entropy: varied but normal
                np.random.randint(0, 200),   # payload_size: 0-200 bytes (GET/POST)
                np.random.randint(8, 15),     # header_count: 8-15 headers (normal)
                np.random.uniform(0.0, 0.2), # error_ratio: 0-20% errors (normal)
            ])
        baseline = np.array(baseline)
        self.model.fit(baseline)

    def score(self, features: dict) -> float:
        vector = np.array(
            [
                features["rpm"],
                features["uri_entropy"],
                features["payload_size"],
                features["header_count"],
                features["error_ratio"],
            ]
        ).reshape(1, -1)
        decision = self.model.decision_function(vector)[0]
        return float(1 - decision)

