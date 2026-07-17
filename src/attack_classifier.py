import joblib
from sklearn.ensemble import RandomForestClassifier

class ThreatClassifier:
    def __init__(self):
        self.model = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42)
        self.feature_cols = [
            "hour", "day_of_week", "failed_login_ratio", 
            "geo_distance", "travel_speed", "session_duration", 
            "is_new_device", "ip_reputation"
        ]
        
    def fit(self, df_features):
        """Train the classifier to identify attack classes."""
        print("Training Threat Classifier...")
        # Train on anomalous patterns. We exclude 'normal' logs or include them as 'normal' class.
        # It's better to train it on all labels (including normal) so it learns to separate normal from attacks.
        X = df_features[self.feature_cols]
        y = df_features["label"]
        
        self.model.fit(X, y)
        print("Threat Classifier model trained successfully.")
        return self
        
    def predict_class(self, X):
        """Predicts attack class ('normal', 'brute_force', 'impossible_travel', 'device_spoofing')."""
        if hasattr(X, "columns"):
            X = X[self.feature_cols]
        return self.model.predict(X)
        
    def predict_confidence(self, X):
        """Returns the probability confidence score of the predicted class."""
        if hasattr(X, "columns"):
            X = X[self.feature_cols]
        probs = self.model.predict_proba(X)
        # Return the max probability (confidence of the predicted class)
        return probs.max(axis=1)

    def save(self, filepath="src/attack_classifier.joblib"):
        joblib.dump(self, filepath)
        print(f"Saved Threat Classifier to: {filepath}")

    @staticmethod
    def load(filepath="src/attack_classifier.joblib"):
        return joblib.load(filepath)
