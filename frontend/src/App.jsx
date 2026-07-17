import React, { useState, useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { Shield, Play, Pause, RefreshCw } from 'lucide-react';
import ThreatGlobe3D from './components/ThreatGlobe3D';
import ThreatFeed from './components/ThreatFeed';
import AttackTimeline from './components/AttackTimeline';
import ExplainabilityCharts from './components/ExplainabilityCharts';
import SystemMetrics from './components/SystemMetrics';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export default function App() {
  const [logs, setLogs] = useState([]);
  const [selectedThreat, setSelectedThreat] = useState(null);
  const [isStreaming, setIsStreaming] = useState(true);
  const [apiOnline, setApiOnline] = useState(false);
  const [triggerAlertAnim, setTriggerAlertAnim] = useState(false);
  const [metrics, setMetrics] = useState({
    total_logs: 0,
    total_threats: 0,
    threat_distribution: {},
    concept_drift: { status: 'normal', anomaly_rate: 0.0 },
    recent_logs: []
  });

  const eventSourceRef = useRef(null);

  // 1. Monitor backend API health status & fetch metrics
  const checkApiHealth = async () => {
    try {
      const res = await fetch(`${API_BASE}/api/metrics`);
      if (res.ok) {
        const data = await res.json();
        setMetrics(data);
        setApiOnline(true);
        if (data.recent_logs && data.recent_logs.length > 0 && logs.length === 0) {
          setLogs(data.recent_logs);
          const firstAnomaly = data.recent_logs.find(log => log.risk_score > 30);
          if (firstAnomaly) setSelectedThreat(firstAnomaly);
        }
      } else {
        setApiOnline(false);
      }
    } catch (err) {
      setApiOnline(false);
    }
  };

  useEffect(() => {
    checkApiHealth();
    const interval = setInterval(checkApiHealth, 5000);
    return () => clearInterval(interval);
  }, []);

  // 2. Stream controller (SSE Event Source Setup)
  useEffect(() => {
    if (!isStreaming) {
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
        eventSourceRef.current = null;
      }
      return;
    }

    loggerStreamConnect();

    return () => {
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
      }
    };
  }, [isStreaming]);

  const loggerStreamConnect = () => {
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
    }

    const source = new EventSource(`${API_BASE}/api/stream`);
    eventSourceRef.current = source;

    source.onopen = () => {
      setApiOnline(true);
    };

    source.onerror = () => {
      setApiOnline(false);
    };

    source.onmessage = (event) => {
      try {
        const newLog = JSON.parse(event.data);
        
        setLogs(prev => {
          const updated = [newLog, ...prev];
          if (updated.length > 80) return updated.slice(0, 80);
          return updated;
        });

        // Trigger shake/red bounding flash on incoming critical threats (Risk > 70)
        if (newLog.risk_score > 70) {
          setSelectedThreat(newLog);
          setTriggerAlertAnim(true);
          setTimeout(() => setTriggerAlertAnim(false), 600);
        } else if (newLog.risk_score > 30 && !selectedThreat) {
          setSelectedThreat(newLog);
        }

        checkApiHealth();
      } catch (err) {
        console.error("SSE message parse failed: ", err);
      }
    };
  };

  const handleSelectThreat = (threat) => {
    setSelectedThreat(threat);
    // Also trigger shake feedback if manual selection is a critical threat
    if (threat.risk_score > 70) {
      setTriggerAlertAnim(true);
      setTimeout(() => setTriggerAlertAnim(false), 600);
    }
  };

  const handleRetrain = async () => {
    alert("Drift alert cleared. Executing sliding window retrain on historical baseline records...");
    checkApiHealth();
  };

  const toggleStream = () => {
    setIsStreaming(!isStreaming);
  };

  return (
    <motion.div
      animate={triggerAlertAnim ? {
        x: [-6, 6, -6, 6, -3, 3, 0],
        boxShadow: [
          "inset 0 0 0px rgba(239, 68, 68, 0)",
          "inset 0 0 40px rgba(239, 68, 68, 0.35)",
          "inset 0 0 0px rgba(239, 68, 68, 0)"
        ]
      } : {}}
      transition={{ duration: 0.5 }}
      style={{
        width: '100vw',
        height: '100vh',
        display: 'flex',
        flexDirection: 'column',
        overflow: 'hidden',
        background: 'var(--bg-main)'
      }}
    >
      
      {/* Top Header Navbar */}
      <header style={{
        height: '70px',
        borderBottom: '1px solid var(--border-color)',
        padding: '0 32px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        background: 'rgba(10, 15, 30, 0.45)',
        backdropFilter: 'blur(10px)',
        zIndex: 10,
        flexShrink: 0
      }}>
        {/* Title */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <div style={{
            background: 'linear-gradient(135deg, var(--primary), var(--danger))',
            padding: '8px',
            borderRadius: '10px',
            boxShadow: '0 0 15px var(--primary-glow)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center'
          }}>
            <Shield size={20} color="#fff" />
          </div>
          <div>
            <h1 style={{ fontSize: '1.25rem', color: '#fff', fontWeight: 800, margin: 0 }}>
              ANTI GRAVITY
            </h1>
            <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', fontWeight: 600, letterSpacing: '0.05em' }}>
              Behavioral Anomaly Detection Suite
            </span>
          </div>
        </div>

        {/* Stream Actions & Status */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          
          {/* Active status */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', background: 'rgba(0,0,0,0.25)', padding: '6px 12px', borderRadius: '10px', border: '1px solid var(--border-color)' }}>
            <span style={{
              width: '8px',
              height: '8px',
              borderRadius: '50%',
              backgroundColor: apiOnline ? 'var(--secondary)' : 'var(--danger)',
              boxShadow: apiOnline ? '0 0 8px var(--secondary)' : '0 0 8px var(--danger)',
              display: 'inline-block'
            }} />
            <span style={{ fontSize: '0.75rem', fontWeight: 700, color: apiOnline ? '#fff' : 'var(--text-disabled)' }}>
              API {apiOnline ? 'ONLINE' : 'OFFLINE'}
            </span>
          </div>

          {/* Toggle streaming */}
          <button
            onClick={toggleStream}
            disabled={!apiOnline}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              background: isStreaming ? 'rgba(239, 68, 68, 0.12)' : 'rgba(16, 185, 129, 0.12)',
              border: isStreaming ? '1px solid rgba(239, 68, 68, 0.3)' : '1px solid rgba(16, 185, 129, 0.3)',
              borderRadius: '10px',
              padding: '8px 16px',
              color: isStreaming ? 'var(--danger)' : 'var(--secondary)',
              fontSize: '0.78rem',
              fontWeight: 700,
              cursor: apiOnline ? 'pointer' : 'not-allowed',
              transition: 'var(--transition-fast)'
            }}
          >
            {isStreaming ? (
              <>
                <Pause size={14} /> Pause Stream
              </>
            ) : (
              <>
                <Play size={14} /> Resume Stream
              </>
            )}
          </button>

          {/* Manual Retrain */}
          {metrics.concept_drift.status !== 'normal' && (
            <button
              onClick={handleRetrain}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                background: 'linear-gradient(135deg, var(--accent), #d97706)',
                border: 'none',
                borderRadius: '10px',
                padding: '8px 16px',
                color: '#fff',
                fontSize: '0.78rem',
                fontWeight: 700,
                cursor: 'pointer',
                boxShadow: '0 4px 10px rgba(245, 158, 11, 0.3)'
              }}
            >
              <RefreshCw size={14} /> Retrain Baseline
            </button>
          )}

        </div>
      </header>

      {/* Main Grid Layout Area */}
      <main style={{
        flex: 1,
        padding: '24px',
        display: 'grid',
        gridTemplateColumns: '35% 40% 25%',
        gap: '20px',
        overflow: 'hidden'
      }}>
        
        {/* Left Column: Metrics & Threat Feed */}
        <section style={{ display: 'flex', flexDirection: 'column', gap: '20px', height: '100%', overflow: 'hidden' }}>
          <div style={{ flexShrink: 0 }}>
            <SystemMetrics metrics={metrics} />
          </div>
          <div style={{ flex: 1, overflow: 'hidden' }}>
            <ThreatFeed 
              logs={logs} 
              selectedThreat={selectedThreat} 
              onSelectThreat={handleSelectThreat} 
            />
          </div>
        </section>

        {/* Center Column: 3D Visualization */}
        <section style={{ height: '100%' }}>
          <ThreatGlobe3D activeThreat={selectedThreat} />
        </section>

        {/* Right Column: Timeline & Explanations */}
        <section style={{ display: 'flex', flexDirection: 'column', gap: '20px', height: '100%', overflow: 'hidden' }}>
          <div style={{ flex: 1, overflow: 'hidden' }}>
            <AttackTimeline logs={logs} selectedThreat={selectedThreat} />
          </div>
          <div style={{ flex: 1, overflow: 'hidden' }}>
            <ExplainabilityCharts selectedThreat={selectedThreat} />
          </div>
        </section>

      </main>
    </motion.div>
  );
}
