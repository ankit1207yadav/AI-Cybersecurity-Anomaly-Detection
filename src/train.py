import os
import sys
import joblib
import pandas as pd

# Add project root to path for local imports
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.append(PROJECT_ROOT)

from src.feature_engineering import BehavioralFeatureEngineer
from src.anomaly_detector import CyberAnomalyDetector
from src.attack_classifier import ThreatClassifier
from src.sequence_lstm import PyTorchSequenceLSTM

def train_and_save_pipeline(csv_path="data/synthetic_logs.csv"):
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Synthetic logs file not found at: {csv_path}. Run generator first.")
        
    print(f"Loading synthetic dataset from {csv_path}...")
    df = pd.read_csv(csv_path)
    
    # 1. Fit Feature Engineering baseline profiles
    engineer = BehavioralFeatureEngineer()
    engineer.fit(df)
    
    # Transform logs into feature vectors
    df_features = engineer.transform_dataframe(df)
    
    # 2. Train Ensemble Anomaly Detector (Isolation Forest + PyTorch Autoencoder)
    detector = CyberAnomalyDetector(contamination=0.01)
    detector.fit(df_features)
    
    # Score features to evaluate anomaly scores
    anomaly_scores = detector.score_anomaly(df_features)
    df_features["anomaly_score"] = anomaly_scores
    
    # 3. Train Threat Classifier (RandomForest)
    classifier = ThreatClassifier()
    classifier.fit(df_features)
    
    # 4. Train PyTorch Sequence LSTM
    # Merge engineered features with original logs to get usernames, actions, and statuses for sequences
    df_merged = df_features.merge(df[['log_id', 'username', 'action', 'status', 'timestamp']], on='log_id')
    lstm = PyTorchSequenceLSTM(seq_len=5)
    lstm.fit(df_merged, epochs=10)
    
    # 5. Save all model objects
    os.makedirs("src", exist_ok=True)
    engineer.save("src/feature_engineer.joblib")
    detector.save("src/anomaly_detector.joblib")
    classifier.save("src/attack_classifier.joblib")
    lstm.save("src/sequence_lstm.pth")
    
    print("\n=============================================")
    print("Training Completed and Model Binaries Saved:")
    print(" - src/feature_engineer.joblib")
    print(" - src/anomaly_detector.joblib (with autoencoder models)")
    print(" - src/attack_classifier.joblib")
    print(" - src/sequence_lstm.pth")
    print("=============================================")
    
    # Evaluate threat classifier predictions
    pred_labels = classifier.predict_class(df_features)
    df_features["pred_label"] = pred_labels
    
    print("\nSample evaluation of threat classifications:")
    print(pd.crosstab(df_features['label'], df_features['pred_label']))

if __name__ == "__main__":
    train_and_save_pipeline()
