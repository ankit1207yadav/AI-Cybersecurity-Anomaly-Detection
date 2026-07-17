import React from 'react';
import { Activity, ShieldAlert, Zap, RefreshCw } from 'lucide-react';
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip } from 'recharts';

export default function SystemMetrics({ metrics }) {
  const { total_logs = 0, total_threats = 0, threat_distribution = {}, concept_drift = {} } = metrics || {};

  // Formulate data for threat category breakdown
  const pieData = Object.entries(threat_distribution)
    .filter(([key, val]) => key !== 'normal' && val > 0)
    .map(([name, value]) => ({
      name: name.replace('_', ' ').toUpperCase(),
      value
    }));

  const COLORS = ['#ef4444', '#f59e0b', '#6366f1', '#10b981'];

  const anomalyRate = total_logs > 0 ? (total_threats / total_logs) * 100 : 0.0;

  const getDriftColor = (status) => {
    if (status === 'drift') return 'var(--danger)';
    if (status === 'warning') return 'var(--accent)';
    return 'var(--secondary)';
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
      
      {/* 4 Metric grid cards */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
        gap: '16px'
      }}>
        
        {/* Total Logs */}
        <div className="glass" style={{ padding: '20px', borderRadius: '16px', border: '1px solid var(--border-color)', display: 'flex', gap: '14px', alignItems: 'center' }}>
          <div style={{ width: '40px', height: '40px', borderRadius: '10px', background: 'rgba(99,102,241,0.1)', color: 'var(--primary)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <Activity size={20} />
          </div>
          <div>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Ingested Events</span>
            <h4 style={{ fontSize: '1.25rem', color: '#fff', fontWeight: 800, marginTop: '2px' }}>{total_logs.toLocaleString()}</h4>
          </div>
        </div>

        {/* Total Threats */}
        <div className="glass" style={{ padding: '20px', borderRadius: '16px', border: '1px solid var(--border-color)', display: 'flex', gap: '14px', alignItems: 'center' }}>
          <div style={{ width: '40px', height: '40px', borderRadius: '10px', background: 'rgba(239,68,68,0.1)', color: 'var(--danger)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <ShieldAlert size={20} />
          </div>
          <div>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Threat Alerts</span>
            <h4 style={{ fontSize: '1.25rem', color: '#fff', fontWeight: 800, marginTop: '2px' }}>{total_threats.toLocaleString()}</h4>
          </div>
        </div>

        {/* Anomaly Rate */}
        <div className="glass" style={{ padding: '20px', borderRadius: '16px', border: '1px solid var(--border-color)', display: 'flex', gap: '14px', alignItems: 'center' }}>
          <div style={{ width: '40px', height: '40px', borderRadius: '10px', background: 'rgba(245,158,11,0.1)', color: 'var(--accent)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <Zap size={20} />
          </div>
          <div>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Anomaly Ratio</span>
            <h4 style={{ fontSize: '1.25rem', color: '#fff', fontWeight: 800, marginTop: '2px' }}>{anomalyRate.toFixed(2)}%</h4>
          </div>
        </div>

        {/* Concept Drift Status */}
        <div className="glass" style={{ padding: '20px', borderRadius: '16px', border: '1px solid var(--border-color)', display: 'flex', gap: '14px', alignItems: 'center' }}>
          <div style={{
            width: '40px',
            height: '40px',
            borderRadius: '10px',
            background: 'rgba(16,185,129,0.1)',
            color: getDriftColor(concept_drift.status),
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center'
          }}>
            <RefreshCw size={20} />
          </div>
          <div>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Concept Drift</span>
            <h4 style={{
              fontSize: '0.95rem',
              color: getDriftColor(concept_drift.status),
              fontWeight: 800,
              marginTop: '4px',
              textTransform: 'uppercase',
              letterSpacing: '0.05em'
            }}>
              {concept_drift.status || "NORMAL"}
            </h4>
          </div>
        </div>

      </div>

      {/* Threat Distribution breakdown */}
      <div className="glass" style={{
        borderRadius: '20px',
        border: '1px solid var(--border-color)',
        padding: '24px',
        background: 'rgba(15, 23, 42, 0.45)',
        display: 'flex',
        flexDirection: 'column',
        gap: '16px'
      }}>
        <div>
          <h3 style={{ fontSize: '1rem', color: '#fff', fontWeight: 700 }}>Threat Classification Distribution</h3>
          <p style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>Breakdown of detected behaviors by attack categories.</p>
        </div>

        <div style={{ display: 'flex', gap: '20px', alignItems: 'center', flexWrap: 'wrap' }}>
          
          {/* Pie Chart */}
          <div style={{ width: '120px', height: '120px' }}>
            {pieData.length === 0 ? (
              <div style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-disabled)', fontSize: '0.75rem', textAlign: 'center' }}>
                No Threats Detected
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={pieData}
                    cx="50%"
                    cy="50%"
                    innerRadius={30}
                    outerRadius={50}
                    paddingAngle={3}
                    dataKey="value"
                  >
                    {pieData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      background: 'var(--bg-main)',
                      border: '1px solid var(--border-color)',
                      color: '#fff',
                      fontSize: '0.72rem'
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            )}
          </div>

          {/* Details list legend */}
          <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: '8px' }}>
            {pieData.length === 0 ? (
              <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Activity consists of normal access sequences.</span>
            ) : (
              pieData.map((item, idx) => (
                <div key={item.name} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.78rem' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <span style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: COLORS[idx % COLORS.length] }} />
                    <span style={{ color: 'var(--text-primary)', fontWeight: 600 }}>{item.name}</span>
                  </div>
                  <span style={{ color: 'var(--text-muted)' }}>{item.value} alerts ({((item.value / total_threats) * 100).toFixed(0)}%)</span>
                </div>
              ))
            )}
          </div>

        </div>
      </div>

    </div>
  );
}
