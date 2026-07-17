import math
import joblib
import pandas as pd
from datetime import datetime

def haversine_distance(lat1, lon1, lat2, lon2):
    """Calculate the great-circle distance between two points on the Earth in kilometers."""
    # Convert latitude and longitude to radians
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    # Haversine formula
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a))
    r = 6371  # Radius of earth in kilometers
    return c * r

class BehavioralFeatureEngineer:
    def __init__(self):
        self.user_profiles = {}  # Store base locations and seen devices/IPs
        
    def fit(self, df):
        """Learn baseline behaviors for each user from historical logs (e.g. first 20-30 days)."""
        print("Fitting Feature Engineer: Building user baseline behavioral profiles...")
        
        # Sort by timestamp
        df = df.copy()
        df['dt'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values('dt')
        
        # Group by user to find baseline locations and devices
        for username, group in df.groupby('username'):
            # Baseline location is the most frequent coordinate (mode)
            most_frequent_loc = group.groupby(['latitude', 'longitude']).size().idxmax()
            base_lat, base_lon = most_frequent_loc
            
            # Seen devices
            seen_devices = set(group['user_agent'].unique())
            
            # Seen IPs
            seen_ips = set(group['ip_address'].unique())
            
            self.user_profiles[username] = {
                "base_lat": base_lat,
                "base_lon": base_lon,
                "seen_devices": seen_devices,
                "seen_ips": seen_ips,
                "last_lat": base_lat,
                "last_lon": base_lon,
                "last_timestamp": None,
                "failed_login_window": []  # List of (timestamp, success_flag)
            }
            
        return self

    def transform_single(self, log, update_state=True):
        """
        Transforms a single raw log dictionary into engineered features.
        If update_state is True, updates the rolling history for travel speed and session duration.
        """
        username = log.get("username")
        timestamp = log.get("timestamp")
        lat = float(log.get("latitude", 0))
        lon = float(log.get("longitude", 0))
        ip = log.get("ip_address", "")
        agent = log.get("user_agent", "")
        status = log.get("status", "success")
        
        dt = datetime.fromisoformat(timestamp) if isinstance(timestamp, str) else timestamp
        
        # Fallback if user is unknown (cold start / new employee baseline)
        if username not in self.user_profiles:
            # Map user to department/global baseline (mean coords)
            self.user_profiles[username] = {
                "base_lat": 22.0,  # Approximate center for our user list
                "base_lon": 78.0,
                "seen_devices": {agent},
                "seen_ips": {ip},
                "last_lat": lat,
                "last_lon": lon,
                "last_timestamp": dt,
                "failed_login_window": []
            }
            
        profile = self.user_profiles[username]
        
        # 1. Hour and Day of Week
        hour = dt.hour
        day_of_week = dt.weekday()
        
        # 2. Geo Distance from Home Location
        geo_distance = haversine_distance(lat, lon, profile["base_lat"], profile["base_lon"])
        
        # 3. Session Duration & Travel Speed (relative to last log)
        session_duration = 0.0
        travel_speed = 0.0
        
        if profile["last_timestamp"] is not None:
            time_diff_sec = (dt - profile["last_timestamp"]).total_seconds()
            if time_diff_sec > 0:
                session_duration = time_diff_sec / 60.0  # minutes
                
                # Distance from last log location
                dist_last = haversine_distance(lat, lon, profile["last_lat"], profile["last_lon"])
                time_diff_hr = time_diff_sec / 3600.0
                travel_speed = dist_last / time_diff_hr if time_diff_hr > 0 else 0.0
        
        # 4. Failed Login Ratio (rolling window of last 10 logs)
        # Keep window within the last 1 hour
        window = profile["failed_login_window"]
        window.append((dt, 0 if status == "failed" else 1))
        
        # Filter window: keep only last 1 hour
        cutoff = dt - pd.Timedelta(hours=1)
        window = [item for item in window if item[0] >= cutoff]
        
        # Cap window at last 10 items
        if len(window) > 10:
            window = window[-10:]
            
        profile["failed_login_window"] = window
        
        failed_count = sum(1 for item in window if item[1] == 0)
        total_attempts = len(window)
        failed_login_ratio = failed_count / total_attempts if total_attempts > 0 else 0.0
        
        # 5. New Device Flag
        is_new_device = 1 if agent not in profile["seen_devices"] else 0
        
        # 6. IP Reputation Score (198.51.100.x subnet is malicious)
        ip_reputation = 0.0
        if ip.startswith("198.51.100"):
            ip_reputation = 1.0
        elif ip.startswith("46.112") or ip.startswith("108.156") or ip.startswith("194.25") or ip.startswith("82.165"):
            ip_reputation = 0.5  # Foreign IP threat score
            
        # Update profile state
        if update_state:
            profile["last_lat"] = lat
            profile["last_lon"] = lon
            profile["last_timestamp"] = dt
            profile["seen_devices"].add(agent)
            profile["seen_ips"].add(ip)
            
        return {
            "hour": hour,
            "day_of_week": day_of_week,
            "failed_login_ratio": failed_login_ratio,
            "geo_distance": geo_distance,
            "travel_speed": travel_speed,
            "session_duration": session_duration,
            "is_new_device": is_new_device,
            "ip_reputation": ip_reputation
        }

    def transform_dataframe(self, df):
        """Transforms a full pandas DataFrame of access logs sequentially."""
        print("Transforming logs DataFrame into engineered features...")
        df_sorted = df.copy()
        df_sorted['dt'] = pd.to_datetime(df_sorted['timestamp'])
        df_sorted = df_sorted.sort_values('dt')
        
        features_list = []
        for idx, row in df_sorted.iterrows():
            feat = self.transform_single(row, update_state=True)
            feat["log_id"] = row["log_id"]
            feat["label"] = row["label"]
            features_list.append(feat)
            
        return pd.DataFrame(features_list)

    def save(self, filepath="src/feature_engineer.joblib"):
        joblib.dump(self, filepath)
        print(f"Saved Feature Engineer state to: {filepath}")

    @staticmethod
    def load(filepath="src/feature_engineer.joblib"):
        return joblib.load(filepath)
