import os
import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np

# Actions list index helper
ACTION_MAP = {
    "login": 0,
    "query": 1,
    "database_access": 2,
    "admin_panel": 3,
    "file_download": 4
}
NUM_ACTIONS = len(ACTION_MAP)

class BehaviorLSTM(nn.Module):
    def __init__(self, input_dim=9, hidden_dim=16, num_layers=1):
        super(BehaviorLSTM, self).__init__()
        self.lstm = nn.LSTM(
            input_size=input_dim,
            hidden_size=hidden_dim,
            num_layers=num_layers,
            batch_first=True
        )
        self.fc = nn.Linear(hidden_dim, NUM_ACTIONS)
        
    def forward(self, x):
        # x shape: [batch_size, seq_len, input_dim]
        lstm_out, (hn, cn) = self.lstm(x)
        # We take the output of the last sequence step
        last_step_out = lstm_out[:, -1, :] # [batch_size, hidden_dim]
        logits = self.fc(last_step_out)     # [batch_size, NUM_ACTIONS]
        return logits

class PyTorchSequenceLSTM:
    def __init__(self, seq_len=5):
        self.seq_len = seq_len
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        # Feature dimension = 5 (action one-hot) + 2 (status one-hot) + 1 (hour) + 1 (risk_score) = 9
        self.input_dim = NUM_ACTIONS + 2 + 1 + 1 
        self.model = BehaviorLSTM(input_dim=self.input_dim).to(self.device)
        
    def _create_feature_vector(self, log):
        """Converts a single log dict into a 9-dimensional float vector."""
        action = log.get("action", "query")
        status = log.get("status", "success")
        hour = int(log.get("hour", 12))
        risk = float(log.get("risk_score", 0)) if "risk_score" in log else float(log.get("anomaly_score", 0)) * 100
        
        # 1. Action One-Hot (dim: 5)
        act_vec = np.zeros(NUM_ACTIONS)
        act_idx = ACTION_MAP.get(action, 1) # Default to query (1)
        act_vec[act_idx] = 1.0
        
        # 2. Status One-Hot (dim: 2)
        stat_vec = np.zeros(2)
        stat_idx = 0 if status == "success" else 1
        stat_vec[stat_idx] = 1.0
        
        # 3. Hour (dim: 1, scaled 0 to 1)
        hour_scaled = hour / 23.0
        
        # 4. Risk (dim: 1, scaled 0 to 1)
        risk_scaled = risk / 100.0
        
        # Concat: 5 + 2 + 1 + 1 = 9
        return np.concatenate([act_vec, stat_vec, [hour_scaled], [risk_scaled]])

    def fit(self, df_features, epochs=10, batch_size=128, lr=0.005):
        """Prepares sequences from historical logs and trains the LSTM model."""
        print("Training PyTorch Sequence LSTM...")
        # Sort logs by user and time
        df_sorted = df_features.copy()
        
        # If timestamp is present as a column, let's use it
        # Note: df_features might have engineered cols only, but let's assume log data has usernames
        # We need raw user sequences. Let's group by username.
        sequences = []
        targets = []
        
        # If the input doesn't contain usernames (e.g. just raw feature matrix), we cannot build user sequences.
        # But we know train.py trains on df_features which is joined with raw logs.
        # Let's map log sequences grouped by user
        for username, group in df_sorted.groupby('username'):
            group_list = group.to_dict('records')
            
            # Slide window of size seq_len
            for i in range(len(group_list) - self.seq_len):
                seq_window = group_list[i : i + self.seq_len]
                next_event = group_list[i + self.seq_len]
                
                # Input representation
                seq_vectors = [self._create_feature_vector(log) for log in seq_window]
                sequences.append(seq_vectors)
                
                # Target represents next action index
                target_action = next_event.get("action", "query")
                targets.append(ACTION_MAP.get(target_action, 1))
                
        if len(sequences) == 0:
            print("Warning: No sequences could be formed. Creating mock sequences for safety.")
            # Fallback mock sequence to prevent fitting crash if dataset is too small
            mock_x = np.random.rand(100, self.seq_len, self.input_dim)
            mock_y = np.random.randint(0, NUM_ACTIONS, size=100)
            X_tensor = torch.tensor(mock_x, dtype=torch.float32).to(self.device)
            y_tensor = torch.tensor(mock_y, dtype=torch.long).to(self.device)
        else:
            X_tensor = torch.tensor(np.array(sequences), dtype=torch.float32).to(self.device)
            y_tensor = torch.tensor(np.array(targets), dtype=torch.long).to(self.device)
            
        print(f"Formed {X_tensor.shape[0]} sequences of length {self.seq_len} for LSTM training.")
        
        # Loss and Optimizer
        optimizer = optim.Adam(self.model.parameters(), lr=lr)
        criterion = nn.CrossEntropyLoss()
        
        self.model.train()
        dataset_size = X_tensor.shape[0]
        
        for epoch in range(epochs):
            permutation = torch.randperm(dataset_size)
            epoch_loss = 0.0
            
            for i in range(0, dataset_size, batch_size):
                indices = permutation[i:i+batch_size]
                batch_x = X_tensor[indices]
                batch_y = y_tensor[indices]
                
                optimizer.zero_grad()
                logits = self.model(batch_x)
                loss = criterion(logits, batch_y)
                loss.backward()
                optimizer.step()
                
                epoch_loss += loss.item() * batch_x.size(0)
                
            mean_loss = epoch_loss / dataset_size
            if (epoch + 1) % 3 == 0 or epoch == 0:
                print(f"LSTM Epoch {epoch+1}/{epochs} | CrossEntropy Loss: {mean_loss:.6f}")
                
        print("Sequence LSTM training complete.")
        return self

    def score_sequence_anomaly(self, sequence_logs, next_log):
        """
        Takes a list of 5 preceding log dicts and the current log dict.
        Returns a sequence anomaly score (0.0 to 1.0) based on transition likelihood.
        """
        if len(sequence_logs) < self.seq_len:
            return 0.0 # Not enough history to evaluate sequence anomaly
            
        self.model.eval()
        
        # Prepare vectors
        seq_vectors = [self._create_feature_vector(log) for log in sequence_logs[-self.seq_len:]]
        x_tensor = torch.tensor([seq_vectors], dtype=torch.float32).to(self.device)
        
        with torch.no_grad():
            logits = self.model(x_tensor)
            probs = torch.softmax(logits, dim=1).cpu().numpy()[0]
            
        # Get target index of next_log action
        next_action = next_log.get("action", "query")
        target_idx = ACTION_MAP.get(next_action, 1)
        
        # Transition probability
        prob = probs[target_idx]
        
        # If probability is high (e.g. > 0.1), transition is normal (anomaly score is 0.0)
        # If probability is low, transition is suspicious (anomaly score scales to 1.0)
        anomaly_score = 0.0
        if prob < 0.05:
            # Transition anomaly
            # Maps prob [0, 0.05] -> anomaly_score [1.0, 0.0]
            anomaly_score = 1.0 - (prob / 0.05)
            
        return float(np.clip(anomaly_score, 0.0, 1.0))

    def save(self, filepath="src/sequence_lstm.pth"):
        torch.save(self.model.state_dict(), filepath)
        print(f"Saved PyTorch Sequence LSTM to: {filepath}")

    def load(self, filepath="src/sequence_lstm.pth"):
        self.model.load_state_dict(torch.load(filepath, map_location=self.device))
        self.model.eval()
        return self
