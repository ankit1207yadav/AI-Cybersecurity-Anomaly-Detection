import os
import sys
import json
import sqlite3
import asyncio
import logging
from typing import Dict, List, Optional
from datetime import datetime
from fastapi import FastAPI, BackgroundTasks, HTTPException, status
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Add project root to path to import src modules
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(PROJECT_ROOT)

from src.explainability import ThreatExplainer
from src.drift_detector import BehaviorDriftDetector

# Initialize logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("anomaly-detection-api")

app = FastAPI(
    title="Anti Gravity - AI Behavioral Anomaly Detection API",
    description="Real-time behavioral security logs analysis and streaming engine.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ----------------- DB CONFIG & ADAPTORS -----------------
DB_PATH = os.path.join(PROJECT_ROOT, "logs.db")
POSTGRES_URL = os.environ.get("POSTGRES_URL")
MONGODB_URL = os.environ.get("MONGODB_URL")

use_postgres = False
use_mongodb = False
mongo_client = None
mongo_db = None

# Try loading PostgreSQL connection if configured
if POSTGRES_URL:
    try:
        import psycopg2
        # Verify connection
        pg_conn = psycopg2.connect(POSTGRES_URL)
        pg_curr = pg_conn.cursor()
        pg_curr.execute("""
            CREATE TABLE IF NOT EXISTS security_logs (
                id SERIAL PRIMARY KEY,
                log_id VARCHAR(50) UNIQUE,
                timestamp VARCHAR(50),
                username VARCHAR(50),
                ip_address VARCHAR(50),
                city VARCHAR(50),
                country VARCHAR(50),
                latitude REAL,
                longitude REAL,
                user_agent TEXT,
                device_type VARCHAR(50),
                action VARCHAR(50),
                status VARCHAR(50),
                risk_score REAL,
                attack_type VARCHAR(50),
                explanation TEXT,
                shap_json TEXT
            );
        """)
        pg_conn.commit()
        pg_conn.close()
        use_postgres = True
        logger.info("Enterprise PostgreSQL database connected and initialized successfully.")
    except Exception as e:
        logger.warning(f"PostgreSQL configured but connection failed: {e}. Falling back to SQLite.")

# Try loading MongoDB connection if configured
if MONGODB_URL:
    try:
        from pymongo import MongoClient
        mongo_client = MongoClient(MONGODB_URL, serverSelectionTimeoutMS=2000)
        # Verify connection
        mongo_client.server_info()
        mongo_db = mongo_client["anomaly_detection"]
        use_mongodb = True
        logger.info("Enterprise MongoDB cluster connected successfully.")
    except Exception as e:
        logger.warning(f"MongoDB configured but connection failed: {e}. Falling back to SQLite.")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL;")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS security_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            log_id TEXT UNIQUE,
            timestamp TEXT,
            username TEXT,
            ip_address TEXT,
            city TEXT,
            country TEXT,
            latitude REAL,
            longitude REAL,
            user_agent TEXT,
            device_type TEXT,
            action TEXT,
            status TEXT,
            risk_score REAL,
            attack_type TEXT,
            explanation TEXT,
            shap_json TEXT
        );
    """)
    conn.commit()
    conn.close()

init_db()

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.row_factory = sqlite3.Row
    return conn

# ----------------- LOAD MODELS -----------------
FEATURE_ENGINEER_PATH = os.path.join(PROJECT_ROOT, "src", "feature_engineer.joblib")
ANOMALY_DETECTOR_PATH = os.path.join(PROJECT_ROOT, "src", "anomaly_detector.joblib")
ATTACK_CLASSIFIER_PATH = os.path.join(PROJECT_ROOT, "src", "attack_classifier.joblib")
SEQUENCE_LSTM_PATH = os.path.join(PROJECT_ROOT, "src", "sequence_lstm.pth")

# Global instances loaded at startup
feature_engineer = None
anomaly_detector = None
attack_classifier = None
sequence_lstm = None
explainer = ThreatExplainer()
drift_detector = BehaviorDriftDetector(window_size=1000)

# Rolling sequence storage: username -> list of last 5 log dicts
user_sequence_buffers = {}

def load_pipelines():
    global feature_engineer, anomaly_detector, attack_classifier, sequence_lstm
    try:
        logger.info("Loading ML pipelines and model states...")
        from src.feature_engineering import BehavioralFeatureEngineer
        from src.anomaly_detector import CyberAnomalyDetector
        from src.attack_classifier import ThreatClassifier
        from src.sequence_lstm import PyTorchSequenceLSTM
        
        feature_engineer = BehavioralFeatureEngineer.load(FEATURE_ENGINEER_PATH)
        anomaly_detector = CyberAnomalyDetector.load(ANOMALY_DETECTOR_PATH)
        attack_classifier = ThreatClassifier.load(ATTACK_CLASSIFIER_PATH)
        
        sequence_lstm = PyTorchSequenceLSTM()
        sequence_lstm.load(SEQUENCE_LSTM_PATH)
        
        logger.info("ML Pipelines and PyTorch models loaded successfully.")
    except Exception as e:
        logger.error(f"Error loading ML pipelines: {e}. If this is a fresh setup, make sure to run 'python src/train.py' first.")

@app.on_event("startup")
def startup_event():
    load_pipelines()

# ----------------- SCHEMAS -----------------
class LogInput(BaseModel):
    log_id: Optional[str] = None
    timestamp: str
    username: str
    ip_address: str
    city: str
    country: str
    latitude: float
    longitude: float
    user_agent: str
    device_type: str
    action: str
    status: str

# ----------------- LOGIC WORKER -----------------
def analyze_log_sync(log: LogInput) -> Dict:
    """Core analysis logic running synchronously (called by HTTP and background task)"""
    global feature_engineer, anomaly_detector, attack_classifier, sequence_lstm, explainer, user_sequence_buffers
    
    if feature_engineer is None or anomaly_detector is None or attack_classifier is None or sequence_lstm is None:
        load_pipelines()
        if feature_engineer is None:
            return {
                "risk_score": 0.0,
                "attack_type": "normal",
                "explanation": "ML Models not loaded. Please train models.",
                "shap": {}
            }

    log_dict = log.dict()
    feats = feature_engineer.transform_single(log_dict, update_state=True)
    
    import pandas as pd
    feat_df = pd.DataFrame([feats])
    
    anomaly_score = float(anomaly_detector.score_anomaly(feat_df)[0])
    
    username = log.username
    seq_history = user_sequence_buffers.get(username, [])
    
    seq_anomaly_score = 0.0
    if len(seq_history) >= 5:
        seq_anomaly_score = sequence_lstm.score_sequence_anomaly(seq_history, log_dict)
        
    predicted_type = str(attack_classifier.predict_class(feat_df)[0])
    classifier_score = float(attack_classifier.predict_confidence(feat_df)[0])
    
    outlier_pred = anomaly_detector.predict_outlier(feat_df)[0]
    is_anomaly = (outlier_pred == -1) or (predicted_type != "normal") or (seq_anomaly_score > 0.4)
    
    blended_anomaly = 0.7 * anomaly_score + 0.3 * seq_anomaly_score
    
    risk_score = explainer.calculate_risk(
        anomaly_score=blended_anomaly,
        classifier_score=classifier_score,
        is_new_device=feats["is_new_device"],
        geo_distance=feats["geo_distance"],
        travel_speed=feats["travel_speed"],
        is_attack=is_anomaly
    )
    
    attack_type = predicted_type if (is_anomaly and risk_score > 10) else "normal"
    explanation, shap_vals = explainer.explain_threat(feats, attack_type, risk_score)
    
    if seq_anomaly_score > 0.4:
        explanation = f"Suspicious behavioral sequence sequence transition • {explanation}"
        shap_vals["Suspicious Sequence"] = round(seq_anomaly_score * 30.0, 1)
        total_shap = sum(shap_vals.values())
        if total_shap > 0:
            for key in shap_vals:
                shap_vals[key] = round((shap_vals[key] / total_shap) * risk_score, 1)
                
    seq_history.append(log_dict)
    if len(seq_history) > 5:
        seq_history.pop(0)
    user_sequence_buffers[username] = seq_history
    
    drift_detector.add_prediction(is_anomaly)
    
    return {
        "risk_score": risk_score,
        "attack_type": attack_type,
        "explanation": explanation,
        "shap": shap_vals
    }

def save_log_to_db(log: LogInput, analysis: Dict):
    log_id = log.log_id or f"log_{int(datetime.now().timestamp() * 1000)}"
    
    # 1. Standard SQLite logging (Required for local metrics dashboard)
    sqlite_conn = get_db_connection()
    cursor = sqlite_conn.cursor()
    try:
        cursor.execute("""
            INSERT OR REPLACE INTO security_logs (
                log_id, timestamp, username, ip_address, city, country,
                latitude, longitude, user_agent, device_type, action, status,
                risk_score, attack_type, explanation, shap_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            log_id, log.timestamp, log.username, log.ip_address, log.city, log.country,
            log.latitude, log.longitude, log.user_agent, log.device_type, log.action, log.status,
            analysis["risk_score"], analysis["attack_type"], analysis["explanation"], json.dumps(analysis["shap"])
        ))
        sqlite_conn.commit()
    except Exception as e:
        logger.error(f"Error saving log {log_id} to SQLite: {e}")
    finally:
        sqlite_conn.close()

    # 2. Enterprise PostgreSQL Logging (Replication)
    if use_postgres:
        try:
            import psycopg2
            pg_conn = psycopg2.connect(POSTGRES_URL)
            pg_curr = pg_conn.cursor()
            pg_curr.execute("""
                INSERT INTO security_logs (
                    log_id, timestamp, username, ip_address, city, country,
                    latitude, longitude, user_agent, device_type, action, status,
                    risk_score, attack_type, explanation, shap_json
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (log_id) DO NOTHING
            """, (
                log_id, log.timestamp, log.username, log.ip_address, log.city, log.country,
                log.latitude, log.longitude, log.user_agent, log.device_type, log.action, log.status,
                analysis["risk_score"], analysis["attack_type"], analysis["explanation"], json.dumps(analysis["shap"])
            ))
            pg_conn.commit()
            pg_conn.close()
        except Exception as e:
            logger.error(f"Error saving log {log_id} to PostgreSQL: {e}")

    # 3. Enterprise MongoDB High-Speed Ingestion (Detailed Document Store)
    if use_mongodb:
        try:
            log_document = {
                "log_id": log_id,
                "timestamp": log.timestamp,
                "username": log.username,
                "ip_address": log.ip_address,
                "location": {
                    "city": log.city,
                    "country": log.country,
                    "lat": log.latitude,
                    "lon": log.longitude
                },
                "device": {
                    "user_agent": log.user_agent,
                    "device_type": log.device_type
                },
                "event": {
                    "action": log.action,
                    "status": log.status
                },
                "analysis": {
                    "risk_score": analysis["risk_score"],
                    "attack_type": analysis["attack_type"],
                    "explanation": analysis["explanation"],
                    "shap": analysis["shap"]
                },
                "inserted_at": datetime.utcnow()
            }
            mongo_db["logs_collection"].insert_one(log_document)
        except Exception as e:
            logger.error(f"Error saving log {log_id} to MongoDB: {e}")

# ----------------- API ROUTES -----------------

@app.post("/api/analyze")
def analyze_endpoint(log: LogInput):
    """Synchronous endpoint to analyze an individual log and return real-time predictions."""
    try:
        analysis = analyze_log_sync(log)
        save_log_to_db(log, analysis)
        
        return {
            "log_id": log.log_id,
            "status": log.status,
            "risk_score": analysis["risk_score"],
            "attack_type": analysis["attack_type"],
            "explanation": analysis["explanation"],
            "shap": analysis["shap"]
        }
    except Exception as e:
        logger.error(f"Error in /analyze route: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Analysis failed: {str(e)}"
        )

@app.post("/api/ingest", status_code=status.HTTP_202_ACCEPTED)
def ingest_endpoint(log: LogInput, background_tasks: BackgroundTasks):
    """Asynchronous background-queued ingestion endpoint to prevent REST blocking."""
    
    def process_and_save(log_data: LogInput):
        analysis = analyze_log_sync(log_data)
        save_log_to_db(log_data, analysis)
        
    background_tasks.add_task(process_and_save, log)
    return {"status": "ingested", "log_id": log.log_id}

@app.get("/api/metrics")
def metrics_endpoint():
    """Aggregates logged threat feeds and yields running statistics and drift updates."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT COUNT(*) FROM security_logs")
        total_logs = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM security_logs WHERE risk_score > 50")
        total_threats = cursor.fetchone()[0]
        
        cursor.execute("""
            SELECT attack_type, COUNT(*) as count 
            FROM security_logs 
            GROUP BY attack_type
        """)
        attack_counts = {row["attack_type"]: row["count"] for row in cursor.fetchall()}
        
        cursor.execute("""
            SELECT * FROM security_logs 
            ORDER BY timestamp DESC 
            LIMIT 50
        """)
        recent_logs = []
        for row in cursor.fetchall():
            recent_logs.append({
                "log_id": row["log_id"],
                "timestamp": row["timestamp"],
                "username": row["username"],
                "ip_address": row["ip_address"],
                "city": row["city"],
                "country": row["country"],
                "latitude": row["latitude"],
                "longitude": row["longitude"],
                "device_type": row["device_type"],
                "action": row["action"],
                "status": row["status"],
                "risk_score": row["risk_score"],
                "attack_type": row["attack_type"],
                "explanation": row["explanation"],
                "shap": json.loads(row["shap_json"]) if row["shap_json"] else {}
            })
            
    except Exception as e:
        logger.error(f"Error fetching DB metrics: {e}")
        recent_logs = []
        total_logs = 0
        total_threats = 0
        attack_counts = {}
    finally:
        conn.close()
        
    drift_status, rolling_rate = drift_detector.check_drift()
    
    return {
        "total_logs": total_logs,
        "total_threats": total_threats,
        "threat_distribution": attack_counts,
        "concept_drift": {
            "status": drift_status,
            "anomaly_rate": round(rolling_rate * 100, 2)
        },
        "recent_logs": recent_logs
    }

@app.get("/api/stream")
def stream_endpoint():
    """Server-Sent Events streaming logger that simulates a Kafka feed using the synthetic CSV."""
    csv_file = os.path.join(PROJECT_ROOT, "data", "synthetic_logs.csv")
    
    if not os.path.exists(csv_file):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Synthetic data not generated yet. Please wait for generator task."
        )
        
    async def sse_event_generator():
        logger.info("SSE Stream started.")
        import csv
        
        while True:
            with open(csv_file, "r") as file:
                reader = csv.DictReader(file)
                for row in reader:
                    try:
                        log_in = LogInput(
                            log_id=row["log_id"],
                            timestamp=datetime.now().isoformat(),
                            username=row["username"],
                            ip_address=row["ip_address"],
                            city=row["city"],
                            country=row["country"],
                            latitude=float(row["latitude"]),
                            longitude=float(row["longitude"]),
                            user_agent=row["user_agent"],
                            device_type=row["device_type"],
                            action=row["action"],
                            status=row["status"]
                        )
                        
                        analysis = analyze_log_sync(log_in)
                        save_log_to_db(log_in, analysis)
                        
                        event_data = {
                            "log_id": log_in.log_id,
                            "timestamp": log_in.timestamp,
                            "username": log_in.username,
                            "ip_address": log_in.ip_address,
                            "city": log_in.city,
                            "country": log_in.country,
                            "latitude": log_in.latitude,
                            "longitude": log_in.longitude,
                            "device_type": log_in.device_type,
                            "action": log_in.action,
                            "status": log_in.status,
                            "risk_score": analysis["risk_score"],
                            "attack_type": analysis["attack_type"],
                            "explanation": analysis["explanation"],
                            "shap": analysis["shap"]
                        }
                        
                        yield f"data: {json.dumps(event_data)}\n\n"
                    except Exception as ex:
                        logger.error(f"SSE loop parser error: {ex}")
                        
                    sleep_time = 0.5
                    if analysis["risk_score"] > 60:
                        sleep_time = 1.2
                    await asyncio.sleep(sleep_time)

    return StreamingResponse(sse_event_generator(), media_type="text/event-stream")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
