import numpy as np

class BehaviorDriftDetector:
    def __init__(self, window_size=500, warning_threshold=0.03, drift_threshold=0.05):
        """
        Monitors the rolling rate of flagged anomalies.
        Since normal baseline anomaly rate is ~1% (contamination=0.01),
        a sudden sustained spike above 3% (warning) or 5% (drift) signals concept drift.
        """
        self.window_size = window_size
        self.warning_threshold = warning_threshold
        self.drift_threshold = drift_threshold
        self.history = []  # List of 0 (normal) or 1 (anomaly)
        
    def add_prediction(self, is_anomaly: bool):
        """Adds a prediction indicator (True/1 for anomaly, False/0 for normal) to the window."""
        self.history.append(1 if is_anomaly else 0)
        # Keep window size fixed
        if len(self.history) > self.window_size:
            self.history.pop(0)
            
    def check_drift(self):
        """
        Returns 'normal', 'warning', or 'drift' based on rolling window anomaly rate.
        Also returns the current rolling anomaly rate.
        """
        if len(self.history) < 100:
            return "normal", 0.0  # Wait for enough sample sizes
            
        rolling_rate = np.mean(self.history)
        
        if rolling_rate >= self.drift_threshold:
            status = "drift"
        elif rolling_rate >= self.warning_threshold:
            status = "warning"
        else:
            status = "normal"
            
        return status, float(rolling_rate)
