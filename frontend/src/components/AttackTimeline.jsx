import React from 'react';
import { Clock, ArrowRight, ShieldAlert, CheckCircle, XCircle } from 'lucide-react';

export default function AttackTimeline({ logs, selectedThreat }) {
  if (!selectedThreat) {
    return (
      <div className="glass" style={{
        borderRadius: '24px',
        border: '1px solid var(--border-color)',
        padding: '24px',
        background: 'rgba(15, 23, 42, 0.45)',
        height: '100%',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        color: 'var(--text-disabled)',
        fontSize: '0.85rem'
      }}>
        Select an anomalous event from the activity feed to view its timeline.
      </div>
    );
  }

  // Filter logs associated with the selected threat's username, sorted by timestamp
  // We grab the last 6 logs of this user up to the selected threat's timestamp
  const targetUser = selectedThreat.username;
  const userLogs = logs
    .filter(log => log.username === targetUser && new Date(log.timestamp) <= new Date(selectedThreat.timestamp))
    .sort((a, b) => new Date(a.timestamp) - new Date(b.timestamp))
    .slice(-6); // Keep last 6 events

  const getTimelineStatusIcon = (status, score) => {
    if (score > 70) return <ShieldAlert size={14} color="var(--danger)" />;
    if (status === 'failed') return <XCircle size={14} color="var(--danger)" />;
    return <CheckCircle size={14} color="var(--secondary)" />;
  };

  const getStepColor = (log) => {
    if (log.log_id === selectedThreat.log_id) return 'rgba(239, 68, 68, 0.1)';
    if (log.risk_score > 30) return 'rgba(245, 158, 11, 0.05)';
    return 'rgba(255,255,255,0.02)';
  };

  return (
    <div className="glass" style={{
      borderRadius: '24px',
      border: '1px solid var(--border-color)',
      padding: '24px',
      background: 'rgba(15, 23, 42, 0.45)',
      height: '100%',
      display: 'flex',
      flexDirection: 'column',
      justifyContent: 'space-between',
      gap: '16px'
    }}>
      <div>
        <h3 style={{ fontSize: '1.15rem', color: '#fff', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
          <Clock size={18} color="var(--accent)" /> Attack Timeline Analysis
        </h3>
        <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
          Step-by-step audit chronology for user: <strong style={{ color: '#fff' }}>{targetUser}</strong>
        </p>
      </div>

      {/* Timeline Steps */}
      <div style={{
        flex: 1,
        display: 'flex',
        flexDirection: 'column',
        gap: '12px',
        position: 'relative',
        paddingLeft: '16px',
        borderLeft: '2px dashed rgba(255,255,255,0.1)'
      }}>
        {userLogs.map((log, index) => {
          const isTrigger = log.log_id === selectedThreat.log_id;
          const timeStr = new Date(log.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });

          return (
            <div
              key={log.log_id}
              style={{
                position: 'relative',
                display: 'flex',
                alignItems: 'flex-start',
                gap: '12px',
                padding: '10px 14px',
                borderRadius: '10px',
                background: getStepColor(log),
                border: isTrigger ? '1px solid rgba(239, 68, 68, 0.3)' : '1px solid var(--border-color)',
                transform: isTrigger ? 'scale(1.02)' : 'none',
                boxShadow: isTrigger ? '0 4px 12px rgba(239, 68, 68, 0.08)' : 'none',
                transition: 'var(--transition-normal)'
              }}
            >
              {/* Timeline Connector Dot */}
              <div style={{
                position: 'absolute',
                left: '-23px',
                top: '14px',
                width: '12px',
                height: '12px',
                borderRadius: '50%',
                background: isTrigger ? 'var(--danger)' : log.status === 'failed' ? 'var(--accent)' : 'var(--secondary)',
                border: '2px solid var(--bg-main)',
                boxShadow: isTrigger ? '0 0 8px var(--danger)' : 'none'
              }} />

              {/* Step info */}
              <div style={{ display: 'flex', flexDirection: 'column', flex: 1, overflow: 'hidden' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontSize: '0.8rem', fontWeight: 700, color: isTrigger ? 'var(--danger)' : '#fff' }}>
                    {log.action.toUpperCase()}
                  </span>
                  <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>{timeStr}</span>
                </div>
                
                <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '4px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  Location: {log.city}, {log.country} ({log.ip_address})
                </span>
                
                <span style={{ fontSize: '0.75rem', color: 'var(--text-disabled)', marginTop: '2px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  Device: {log.device_type}
                </span>
              </div>

              {/* Status Badge */}
              <div style={{ flexShrink: 0, marginTop: '2px' }}>
                {getTimelineStatusIcon(log.status, log.risk_score)}
              </div>
            </div>
          );
        })}
      </div>

      {/* Summary Alert Footer */}
      {selectedThreat.risk_score > 30 && (
        <div style={{
          background: 'rgba(239, 68, 68, 0.06)',
          border: '1px solid rgba(239, 68, 68, 0.2)',
          borderRadius: '12px',
          padding: '12px 16px',
          fontSize: '0.78rem',
          color: '#fca5a5',
          lineHeight: '1.4'
        }}>
          <strong>Incident Warning:</strong> Anomaly triggered due to {selectedThreat.explanation}.
        </div>
      )}
    </div>
  );
}
