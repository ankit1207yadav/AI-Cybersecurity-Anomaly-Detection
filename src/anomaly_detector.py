import os
import sys
import joblib
import numpy as np
from sklearn.ensemble import IsolationForest

# Add project root to path for local imports
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.append(PROJECT_ROOT)

from src.autoencoder import PyTorchAutoencoderWrapper

class CyberAnomalyDetector:
    def __init__(self, contamination=0.01):
        self.model = IsolationForest(contamination=contamination, random_state=42, n_jobs=-1)
        self.ae = PyTorchAutoencoderWrapper()
        self.ae_threshold = 1.0  # Threshold to scale AE reconstruction loss
        self.feature_cols = [
            "hour", "day_of_week", "failed_login_ratio", 
            "geo_distance", "travel_speed", "session_duration", 
            "is_new_device", "ip_reputation"
        ]
        
    def fit(self, df_features):
        """Train both the Isolation Forest and PyTorch Autoencoder on normal logs."""
        print("Training Ensemble Anomaly Detector...")
        # 1. Fit Isolation Forest
        normal_data = df_features[df_features["label"] == "normal"]
        if len(normal_data) == 0:
            normal_data = df_features
            
        X = normal_data[self.feature_cols]
        self.model.fit(X)
        
        # 2. Fit PyTorch Autoencoder
        self.ae.fit(df_features, epochs=15)
        
        # 3. Calculate AE threshold from normal data reconstruction losses
        # Threshold = mean + 3 * std of normal logs reconstruction loss
        normal_ae_losses = self.ae.get_reconstruction_loss(normal_data)
        mean_loss = np.mean(normal_ae_losses)
        std_loss = np.std(normal_ae_losses)
        self.ae_threshold = float(mean_loss + 3.0 * std_loss)
        if self.ae_threshold <= 0:
            self.ae_threshold = 1.0
            
        print(f"AE Normal Reconstruction Loss mean={mean_loss:.6f}, std={std_loss:.6f}. Statistical threshold set to: {self.ae_threshold:.6f}")
        print("Ensemble Anomaly Detector training complete.")
        return self
        
    def predict_outlier(self, X):
        """
        Returns -1 for outliers and 1 for inliers.
        We check if either Isolation Forest or Autoencoder flags it as an outlier.
        """
        if hasattr(X, "columns"):
            X_feats = X[self.feature_cols]
        else:
            X_feats = X
            
        iforest_outlier = self.model.predict(X_feats)
        
        # Autoencoder outlier: loss exceeds threshold
        ae_losses = self.ae.get_reconstruction_loss(X_feats)
        ae_outlier = np.array([-1 if loss > self.ae_threshold else 1 for loss in ae_losses])
        
        # Ensemble: if either flags as outlier (-1), mark as outlier
        ensemble_outlier = np.array([-1 if (iforest == -1 or ae == -1) else 1 
                                     for iforest, ae in zip(iforest_outlier, ae_outlier)])
        return ensemble_outlier
        
    def score_anomaly(self, X):
        """
        Ensemble Anomaly Score = 0.5 * IsolationForestScore + 0.5 * AutoencoderScore.
        Returns a numpy array of score floats between 0.0 and 1.0.
        """
        if hasattr(X, "columns"):
            X_feats = X[self.feature_cols]
        else:
            X_feats = X
            
        # 1. Isolation Forest Anomaly Score
        raw_iforest = self.model.decision_function(X_feats)
        iforest_scores = []
        for score in raw_iforest:
            if score >= 0.15:
                mapped = 0.0
            elif score <= -0.15:
                mapped = 1.0
            else:
                mapped = 1.0 - (score - (-0.15)) / (0.15 - (-0.15))
            iforest_scores.append(float(np.clip(mapped, 0.0, 1.0)))
        iforest_scores = np.array(iforest_scores)
        
        # 2. PyTorch Autoencoder Anomaly Score
        ae_losses = self.ae.get_reconstruction_loss(X_feats)
        # Scale: Loss / Threshold capped at 1.0
        # If loss is at threshold, score is 0.8. If loss is twice threshold, score is 1.0.
        ae_scores = []
        for loss in ae_losses:
            scaled = (loss / self.ae_threshold) * 0.8
            ae_scores.append(float(np.clip(scaled, 0.0, 1.0)))
        ae_scores = np.array(ae_scores)
        
        # 3. Ensemble average
        ensemble_scores = 0.5 * iforest_scores + 0.5 * ae_scores
        return np.clip(ensemble_scores, 0.0, 1.0)

    def save(self, filepath="src/anomaly_detector.joblib"):
        # Save Scikit-Learn IsolationForest model and the AE threshold
        joblib.dump({
            "iforest": self.model,
            "ae_threshold": self.ae_threshold
        }, filepath)
        
        # Save PyTorch Autoencoder state inside same folder
        ae_path = filepath.replace("anomaly_detector.joblib", "autoencoder")
        self.ae.save(ae_path)
        print(f"Saved Ensemble Anomaly Detector to: {filepath}")

    @staticmethod
    def load(filepath="src/anomaly_detector.joblib"):
        detector = CyberAnomalyDetector()
        
        # Load Scikit-Learn details
        data = joblib.load(filepath)
        detector.model = data["iforest"]
        detector.ae_threshold = data["ae_threshold"]
        
        # Load PyTorch Autoencoder
        ae_path = filepath.replace("anomaly_detector.joblib", "autoencoder")
        detector.ae.load(ae_path)
        return detector
