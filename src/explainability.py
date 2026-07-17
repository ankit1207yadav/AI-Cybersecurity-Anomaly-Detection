class ThreatExplainer:
    def __init__(self):
        pass
        
    def calculate_risk(self, anomaly_score, classifier_score, is_new_device, geo_distance, travel_speed, is_attack):
        """
        Calculates risk score based on the formula:
        Risk = (0.35 * AnomalyScore) + (0.30 * ClassifierScore) + (0.20 * DeviceRisk) + (0.15 * GeoRisk)
        Returns a value between 0.0 and 100.0.
        """
        if not is_attack:
            return 0.0
            
        # DeviceRisk is high (1.0) if device is new, low (0.0) if it's a known device
        device_risk = 1.0 if is_new_device == 1 else 0.0
        
        # GeoRisk is high (1.0) if geo_distance is large or travel_speed is high
        geo_risk = 0.0
        if geo_distance > 5000 or travel_speed > 800:
            geo_risk = 1.0
        elif geo_distance > 500 or travel_speed > 100:
            geo_risk = 0.6
        elif geo_distance > 50:
            geo_risk = 0.2
            
        raw_risk = (
            (0.35 * anomaly_score) +
            (0.30 * classifier_score) +
            (0.20 * device_risk) +
            (0.15 * geo_risk)
        )
        
        # Scale risk to [0, 100]
        risk_percentage = min(max(raw_risk * 100.0, 0.0), 100.0)
        return float(risk_percentage)

    def explain_threat(self, features, label, risk_score):
        """
        Returns a natural language description and a dict of SHAP contribution weights
        indicating which features pushed up the risk score.
        """
        hour = features.get("hour")
        failed_login_ratio = features.get("failed_login_ratio")
        geo_distance = features.get("geo_distance")
        travel_speed = features.get("travel_speed")
        is_new_device = features.get("is_new_device")
        ip_reputation = features.get("ip_reputation")
        
        explanations = []
        shap_values = {
            "Location Deviation": 0.0,
            "Travel Speed": 0.0,
            "Failed Login Rate": 0.0,
            "Unrecognized Device": 0.0,
            "Abnormal Hours": 0.0,
            "IP Reputation": 0.0
        }
        
        if label == "normal":
            return "Activity patterns are consistent with baseline user behavior profile.", shap_values
            
        # 1. Check geo-distance / impossible travel
        if geo_distance > 5000:
            explanations.append(f"Impossible travel distance detected ({geo_distance:.1f} km)")
            shap_values["Location Deviation"] = 0.45
        elif geo_distance > 100:
            explanations.append(f"Location deviation from home base ({geo_distance:.1f} km)")
            shap_values["Location Deviation"] = 0.20
            
        if travel_speed > 100:
            explanations.append(f"Abnormal successive access speed ({travel_speed:.1f} km/h)")
            shap_values["Travel Speed"] = 0.40
            
        # 2. Check failed login ratio / brute force
        if failed_login_ratio > 0.5:
            explanations.append(f"High rolling failed login attempts ({failed_login_ratio*100:.0f}%)")
            shap_values["Failed Login Rate"] = 0.35
            
        # 3. Device check
        if is_new_device == 1:
            explanations.append("Unrecognized device fingerprint / user-agent signature")
            shap_values["Unrecognized Device"] = 0.25
            
        # 4. Unusual login hours (e.g. night logins 11 PM to 5 AM)
        if hour < 6 or hour > 22:
            explanations.append(f"Access initiated during abnormal hours ({hour:02d}:00)")
            shap_values["Abnormal Hours"] = 0.15
            
        # 5. IP Reputation
        if ip_reputation > 0.0:
            explanations.append("Source IP is associated with known malicious server blocks")
            shap_values["IP Reputation"] = 0.30
            
        # Normalize SHAP values so they sum to 100% of the active features
        total_shap = sum(shap_values.values())
        if total_shap > 0:
            for key in shap_values:
                shap_values[key] = round((shap_values[key] / total_shap) * risk_score, 1)
        
        if not explanations:
            explanations.append("Minor deviation from baseline session profiles.")
            shap_values["Abnormal Hours"] = risk_score
            
        explanation_text = " • ".join(explanations)
        return explanation_text, shap_values
