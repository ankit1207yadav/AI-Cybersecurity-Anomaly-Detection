import os
import csv
import random
import math
from datetime import datetime, timedelta

def generate_synthetic_data(output_path="data/synthetic_logs.csv", num_records=105000):
    print(f"Starting synthetic dataset generation of {num_records} records...")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # 1. Base entities config
    users = [f"user_{i:03d}" for i in range(1, 101)]
    
    # User profiles: each user has a primary city, latitude, longitude, and device
    cities = [
        {"city": "Delhi", "country": "India", "lat": 28.6139, "lon": 77.2090},
        {"city": "Mumbai", "country": "India", "lat": 19.0760, "lon": 72.8777},
        {"city": "Bangalore", "country": "India", "lat": 12.9716, "lon": 77.5946},
        {"city": "Chennai", "country": "India", "lat": 13.0827, "lon": 80.2707},
        {"city": "Kolkata", "country": "India", "lat": 22.5726, "lon": 88.3639},
        {"city": "Hyderabad", "country": "India", "lat": 17.3850, "lon": 78.4867},
        {"city": "Pune", "country": "India", "lat": 18.5204, "lon": 73.8567},
        {"city": "Ahmedabad", "country": "India", "lat": 23.0225, "lon": 72.5714}
    ]
    
    user_devices = {
        "Macbook Pro": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "ThinkPad Windows": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "iPhone": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Mobile/15E148 Safari/604.1",
        "Ubuntu Laptop": "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:109.0) Gecko/20100101 Firefox/119.0"
    }
    
    # Establish baseline user profiles
    user_profiles = {}
    for user in users:
        base_city = random.choice(cities)
        primary_device_name = random.choice(list(user_devices.keys()))
        user_profiles[user] = {
            "base_city": base_city["city"],
            "base_country": base_city["country"],
            "base_lat": base_city["lat"],
            "base_lon": base_city["lon"],
            "primary_device": primary_device_name,
            "user_agent": user_devices[primary_device_name],
            "ip_prefix": f"192.168.{random.randint(1, 254)}"
        }

    # Anomalous context cities
    foreign_cities = [
        {"city": "Berlin", "country": "Germany", "lat": 52.5200, "lon": 13.4050, "ip": "46.112.5.12"},
        {"city": "New York", "country": "USA", "lat": 40.7128, "lon": -74.0060, "ip": "108.156.42.1"},
        {"city": "Frankfurt", "country": "Germany", "lat": 50.1109, "lon": 8.6821, "ip": "194.25.0.12"},
        {"city": "London", "country": "UK", "lat": 51.5074, "lon": -0.1278, "ip": "82.165.2.4"},
        {"city": "Beijing", "country": "China", "lat": 39.9042, "lon": 116.4074, "ip": "103.242.20.1"},
        {"city": "Moscow", "country": "Russia", "lat": 55.7558, "lon": 37.6173, "ip": "95.108.128.1"}
    ]
    
    device_spoofing_agents = [
        "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Mobile Safari/537.36",  # Cheap Android device
        "Mozilla/5.0 (iPad; CPU OS 16_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) FxiOS/113.0 Mobile/15E148 Safari/605.1.15"  # Unregistered iPad
    ]

    # Time frame config: last 30 days
    end_time = datetime.now()
    start_time = end_time - timedelta(days=30)
    current_time_cursor = start_time

    # Open CSV
    with open(output_path, "w", newline="") as csvfile:
        fieldnames = [
            "log_id", "timestamp", "username", "ip_address", "city", "country",
            "latitude", "longitude", "user_agent", "device_type",
            "action", "status", "label"
        ]
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()

        # We will generate sequential logs
        # Normal records: ~99% of total logs
        # Attacks records: ~1% of total logs, injected periodically
        
        # Calculate time step per normal record to span 30 days
        seconds_span = (end_time - start_time).total_seconds()
        step_seconds = seconds_span / num_records

        normal_count = 0
        attack_count = 0
        
        for i in range(num_records):
            current_time_cursor += timedelta(seconds=random.uniform(step_seconds * 0.5, step_seconds * 1.5))
            
            # Determine if we should inject an attack (every 1000 records approx)
            is_attack = (i > 5000) and (i % 800 == 0)
            
            if is_attack:
                attack_type = random.choice(["brute_force", "impossible_travel", "device_spoofing"])
                target_user = random.choice(users)
                profile = user_profiles[target_user]
                attack_count += 1
                
                if attack_type == "brute_force":
                    # Brute Force attack: multiple rapid failed logins followed by 1 successful login
                    brute_time = current_time_cursor
                    for attempt in range(8):
                        brute_time += timedelta(seconds=random.randint(2, 8))
                        writer.writerow({
                            "log_id": f"log_att_{attack_count:04d}_{attempt}",
                            "timestamp": brute_time.isoformat(),
                            "username": target_user,
                            "ip_address": f"198.51.100.{random.randint(1, 254)}",  # Suspicious IP range
                            "city": profile["base_city"],
                            "country": profile["base_country"],
                            "latitude": profile["base_lat"],
                            "longitude": profile["base_lon"],
                            "user_agent": profile["user_agent"],
                            "device_type": profile["primary_device"],
                            "action": "login",
                            "status": "failed",
                            "label": "brute_force"
                        })
                    # Final success login
                    brute_time += timedelta(seconds=random.randint(3, 5))
                    writer.writerow({
                        "log_id": f"log_att_{attack_count:04d}_success",
                        "timestamp": brute_time.isoformat(),
                        "username": target_user,
                        "ip_address": f"198.51.100.{random.randint(1, 254)}",
                        "city": profile["base_city"],
                        "country": profile["base_country"],
                        "latitude": profile["base_lat"],
                        "longitude": profile["base_lon"],
                        "user_agent": profile["user_agent"],
                        "device_type": profile["primary_device"],
                        "action": "login",
                        "status": "success",
                        "label": "brute_force"
                    })
                    # Skip time cursor forward past brute force window
                    current_time_cursor = brute_time
                    
                elif attack_type == "impossible_travel":
                    # Impossible Travel: Delhi login -> 15 mins later New York login
                    travel_start = current_time_cursor
                    # 1. Normal login from base city
                    writer.writerow({
                        "log_id": f"log_att_{attack_count:04d}_t1",
                        "timestamp": travel_start.isoformat(),
                        "username": target_user,
                        "ip_address": f"{profile['ip_prefix']}.{random.randint(2, 254)}",
                        "city": profile["base_city"],
                        "country": profile["base_country"],
                        "latitude": profile["base_lat"],
                        "longitude": profile["base_lon"],
                        "user_agent": profile["user_agent"],
                        "device_type": profile["primary_device"],
                        "action": "login",
                        "status": "success",
                        "label": "normal"  # First one is normal location
                    })
                    
                    # 2. 15 minutes later: Login from foreign country
                    travel_end = travel_start + timedelta(minutes=15)
                    foreign = random.choice(foreign_cities)
                    writer.writerow({
                        "log_id": f"log_att_{attack_count:04d}_t2",
                        "timestamp": travel_end.isoformat(),
                        "username": target_user,
                        "ip_address": foreign["ip"],
                        "city": foreign["city"],
                        "country": foreign["country"],
                        "latitude": foreign["lat"],
                        "longitude": foreign["lon"],
                        "user_agent": profile["user_agent"],
                        "device_type": profile["primary_device"],
                        "action": "login",
                        "status": "success",
                        "label": "impossible_travel"
                    })
                    current_time_cursor = travel_end
                    
                elif attack_type == "device_spoofing":
                    # Device Spoofing: Login using known User ID but unknown device and abnormal location/IP
                    foreign = random.choice(foreign_cities)
                    spoof_agent = random.choice(device_spoofing_agents)
                    writer.writerow({
                        "log_id": f"log_att_{attack_count:04d}_sp",
                        "timestamp": current_time_cursor.isoformat(),
                        "username": target_user,
                        "ip_address": foreign["ip"],
                        "city": foreign["city"],
                        "country": foreign["country"],
                        "latitude": foreign["lat"],
                        "longitude": foreign["lon"],
                        "user_agent": spoof_agent,
                        "device_type": "Unknown Mobile",
                        "action": "login",
                        "status": "success",
                        "label": "device_spoofing"
                    })
                    
            else:
                # Normal record: choose random user and generate log based on their profile
                user = random.choice(users)
                profile = user_profiles[user]
                
                # Check for standard hour of day (mostly 9am to 6pm, with a small percentage at night)
                hour = current_time_cursor.hour
                is_normal_hour = (9 <= hour <= 18) or (random.random() < 0.1)
                
                if not is_normal_hour:
                    # Adjust time slightly to make it fall into typical hours
                    current_time_cursor += timedelta(hours=random.randint(6, 12))
                
                # Setup IP address (mostly primary, occasionally a cellular IP)
                is_home_ip = random.random() < 0.85
                ip = f"{profile['ip_prefix']}.{random.randint(2, 254)}" if is_home_ip else f"103.88.{random.randint(10, 80)}.{random.randint(1, 254)}"
                
                # Action choice
                action = random.choices(
                    ["login", "query", "database_access", "admin_panel", "file_download"],
                    weights=[0.3, 0.4, 0.2, 0.05, 0.05],
                    k=1
                )[0]
                
                # Login failure rate is very low (e.g. 1%)
                status = "success"
                if action == "login" and random.random() < 0.015:
                    status = "failed"
                
                writer.writerow({
                    "log_id": f"log_norm_{normal_count:06d}",
                    "timestamp": current_time_cursor.isoformat(),
                    "username": user,
                    "ip_address": ip,
                    "city": profile["base_city"],
                    "country": profile["base_country"],
                    "latitude": profile["base_lat"],
                    "longitude": profile["base_lon"],
                    "user_agent": profile["user_agent"],
                    "device_type": profile["primary_device"],
                    "action": action,
                    "status": status,
                    "label": "normal"
                })
                normal_count += 1
                
    print(f"Generated {normal_count} normal logs and {attack_count} security attack sessions.")
    print(f"Saved synthetic dataset to: {output_path}")

if __name__ == "__main__":
    generate_synthetic_data()
