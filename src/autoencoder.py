import os
import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np
import joblib
from sklearn.preprocessing import StandardScaler

class BehaviorAE(nn.Module):
    def __init__(self, input_dim=8):
        super(BehaviorAE, self).__init__()
        # Encoder: compress 8 features to 4
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, 16),
            nn.ReLU(),
            nn.Linear(16, 8),
            nn.ReLU(),
            nn.Linear(8, 4)
        )
        # Decoder: reconstruct 8 features
        self.decoder = nn.Sequential(
            nn.Linear(4, 8),
            nn.ReLU(),
            nn.Linear(8, 16),
            nn.ReLU(),
            nn.Linear(16, input_dim)
        )
        
    def forward(self, x):
        latent = self.encoder(x)
        reconstructed = self.decoder(latent)
        return reconstructed

class PyTorchAutoencoderWrapper:
    def __init__(self, input_dim=8):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = BehaviorAE(input_dim).to(self.device)
        self.scaler = StandardScaler()
        self.feature_cols = [
            "hour", "day_of_week", "failed_login_ratio", 
            "geo_distance", "travel_speed", "session_duration", 
            "is_new_device", "ip_reputation"
        ]
        
    def fit(self, df_features, epochs=15, batch_size=128, lr=0.005):
        """Train the Autoencoder model ONLY on normal access logs features."""
        print("Training PyTorch Autoencoder...")
        normal_data = df_features[df_features["label"] == "normal"]
        if len(normal_data) == 0:
            print("Warning: No normal logs found. Using all logs for Autoencoder training.")
            normal_data = df_features
            
        X = normal_data[self.feature_cols].values
        
        # 1. Scale features (essential for neural net stability and equal weighting)
        X_scaled = self.scaler.fit_transform(X)
        
        # 2. Convert to PyTorch Tensor
        X_tensor = torch.tensor(X_scaled, dtype=torch.float32).to(self.device)
        
        # 3. Setup Optimizer and Criterion
        optimizer = optim.Adam(self.model.parameters(), lr=lr)
        criterion = nn.MSELoss()
        
        self.model.train()
        
        dataset_size = X_tensor.shape[0]
        for epoch in range(epochs):
            permutation = torch.randperm(dataset_size)
            epoch_loss = 0.0
            
            for i in range(0, dataset_size, batch_size):
                indices = permutation[i:i+batch_size]
                batch_x = X_tensor[indices]
                
                optimizer.zero_grad()
                reconstructed = self.model(batch_x)
                loss = criterion(reconstructed, batch_x)
                loss.backward()
                optimizer.step()
                
                epoch_loss += loss.item() * batch_x.size(0)
                
            mean_loss = epoch_loss / dataset_size
            if (epoch + 1) % 5 == 0 or epoch == 0:
                print(f"Autoencoder Epoch {epoch+1}/{epochs} | Reconstruction Loss: {mean_loss:.6f}")
                
        print("Autoencoder training complete.")
        return self

    def get_reconstruction_loss(self, df_features):
        """Calculates reconstruction loss (MSE) for each input sample."""
        self.model.eval()
        
        # Handle single sample inputs or DataFrame inputs
        if isinstance(df_features, dict):
            # Single log dictionary
            X = np.array([[df_features[col] for col in self.feature_cols]])
        elif hasattr(df_features, "columns"):
            X = df_features[self.feature_cols].values
        else:
            X = np.array(df_features)
            
        X_scaled = self.scaler.transform(X)
        X_tensor = torch.tensor(X_scaled, dtype=torch.float32).to(self.device)
        
        with torch.no_grad():
            reconstructed = self.model(X_tensor)
            # Row-wise mean squared error (MSE)
            loss = torch.mean((reconstructed - X_tensor) ** 2, dim=1)
            
        return loss.cpu().numpy()

    def save(self, filepath_prefix="src/autoencoder"):
        """Saves PyTorch model state and Scaler binary state."""
        # Save model state dict
        torch.save(self.model.state_dict(), f"{filepath_prefix}_model.pth")
        # Save Scaler
        joblib.dump(self.scaler, f"{filepath_prefix}_scaler.joblib")
        print(f"Saved PyTorch Autoencoder pipeline state to: {filepath_prefix}")

    def load(self, filepath_prefix="src/autoencoder"):
        """Loads PyTorch model state and Scaler binary state."""
        self.model.load_state_dict(torch.load(f"{filepath_prefix}_model.pth", map_location=self.device))
        self.scaler = joblib.load(f"{filepath_prefix}_scaler.joblib")
        self.model.eval()
        return self
