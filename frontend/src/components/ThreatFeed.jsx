import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Shield, AlertTriangle, CheckCircle, ShieldAlert, Search } from 'lucide-react';

export default function ThreatFeed({ logs, selectedThreat, onSelectThreat }) {
  const [filterType, setFilterType] = useState('all'); // 'all', 'anomalies'
  const [searchQuery, setSearchQuery] = useState('');

  // Filter and search logic
  const filteredLogs = logs.filter(log => {
    const matchesFilter = filterType === 'all' || log.risk_score > 30;
    const matchesSearch = 
      log.username.toLowerCase().includes(searchQuery.toLowerCase()) ||
      log.ip_address.includes(searchQuery) ||
      log.city.toLowerCase().includes(searchQuery.toLowerCase()) ||
      log.attack_type.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesFilter && matchesSearch;
  });

  const getRiskBadgeColor = (score) => {
    if (score > 70) return { bg: 'rgba(239, 68, 68, 0.15)', border: '1px solid rgba(239, 68, 68, 0.4)', text: '#fca5a5' };
    if (score > 30) return { bg: 'rgba(245, 158, 11, 0.15)', border: '1px solid rgba(245, 158, 11, 0.4)', text: '#fde047' };
    return { bg: 'rgba(16, 185, 129, 0.15)', border: '1px solid rgba(16, 185, 129, 0.3)', text: '#6ee7b7' };
  };

  const getIcon = (score, type) => {
    if (score > 70) return <ShieldAlert size={16} color="var(--danger)" />;
    if (score > 30) return <AlertTriangle size={16} color="var(--accent)" />;
    return <CheckCircle size={16} color="var(--secondary)" />;
  };

  return (
    <div className="glass" style={{
      borderRadius: '24px',
      border: '1px solid var(--border-color)',
      padding: '24px',
      background: 'rgba(10, 15, 30, 0.55)',
      height: '100%',
      display: 'flex',
      flexDirection: 'column',
      overflow: 'hidden'
    }}>
      {/* Feed Header */}
      <div style={{ marginBottom: '16px' }}>
        <h3 style={{ fontSize: '1.15rem', color: '#fff', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Shield size={18} color="var(--primary)" /> Live Security Activity Feed
        </h3>
        <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginTop: '2px' }}>
          Real-time network access events parsed by the anomaly detection engine.
        </p>
      </div>

      {/* Controls: Filter Buttons and Search */}
      <div style={{ display: 'flex', gap: '10px', marginBottom: '16px', flexWrap: 'wrap' }}>
        <div style={{ display: 'flex', background: 'rgba(0,0,0,0.2)', padding: '3px', borderRadius: '10px', border: '1px solid var(--border-color)' }}>
          <button
            onClick={() => setFilterType('all')}
            style={{
              padding: '6px 14px',
              borderRadius: '8px',
              border: 'none',
              background: filterType === 'all' ? 'rgba(99, 102, 241, 0.15)' : 'transparent',
              color: filterType === 'all' ? '#fff' : 'var(--text-muted)',
              fontSize: '0.78rem',
              fontWeight: 600,
              cursor: 'pointer',
              transition: 'var(--transition-fast)'
            }}
          >
            All Activity
          </button>
          <button
            onClick={() => setFilterType('anomalies')}
            style={{
              padding: '6px 14px',
              borderRadius: '8px',
              border: 'none',
              background: filterType === 'anomalies' ? 'rgba(239, 68, 68, 0.15)' : 'transparent',
              color: filterType === 'anomalies' ? 'var(--danger)' : 'var(--text-muted)',
              fontSize: '0.78rem',
              fontWeight: 600,
              cursor: 'pointer',
              transition: 'var(--transition-fast)'
            }}
          >
            Alerts Only
          </button>
        </div>

        {/* Search */}
        <div style={{ position: 'relative', flex: 1, minWidth: '150px' }}>
          <input
            type="text"
            placeholder="Search IP, User, Threat..."
            value={searchQuery}
            onChange={e => setSearchQuery(e.target.value)}
            style={{
              width: '100%',
              padding: '8px 12px 8px 32px',
              background: 'rgba(0,0,0,0.25)',
              border: '1px solid var(--border-color)',
              borderRadius: '10px',
              fontSize: '0.8rem',
              color: '#fff',
              outline: 'none'
            }}
          />
          <Search size={14} color="var(--text-muted)" style={{ position: 'absolute', left: '10px', top: '11px' }} />
        </div>
      </div>

      {/* Feed List */}
      <div style={{
        flex: 1,
        overflowY: 'auto',
        display: 'flex',
        flexDirection: 'column',
        gap: '10px',
        paddingRight: '6px'
      }}>
        {filteredLogs.length === 0 ? (
          <div style={{
            textAlign: 'center',
            padding: '40px',
            color: 'var(--text-muted)',
            fontSize: '0.85rem',
            border: '1px dashed var(--border-color)',
            borderRadius: '16px'
          }}>
            No matching events found. Waiting for log stream...
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            <AnimatePresence initial={false}>
              {filteredLogs.map((log, index) => {
                const riskBadge = getRiskBadgeColor(log.risk_score);
                const isSelected = selectedThreat && selectedThreat.log_id === log.log_id;
                const isCritical = log.risk_score > 70;
                
                // Format Timestamp to Time
                const logTime = new Date(log.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });

                return (
                  <motion.div
                    key={log.log_id}
                    onClick={() => onSelectThreat(log)}
                    className="glass-interactive"
                    initial={{ opacity: 0, y: 15, scale: 0.98 }}
                    animate={{ opacity: 1, y: 0, scale: 1 }}
                    exit={{ opacity: 0, scale: 0.95, y: -10 }}
                    transition={{ duration: 0.25, cubicBezier: [0.4, 0, 0.2, 1] }}
                    style={{
                      padding: '12px 16px',
                      borderRadius: '12px',
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      gap: '12px',
                      background: isSelected 
                        ? 'rgba(99, 102, 241, 0.12)' 
                        : isCritical 
                          ? 'rgba(239, 68, 68, 0.04)' 
                          : 'rgba(0,0,0,0.15)',
                      borderColor: isSelected 
                        ? 'var(--primary)' 
                        : isCritical 
                          ? 'rgba(239, 68, 68, 0.25)' 
                          : 'var(--glass-border)',
                      boxShadow: isCritical && !isSelected ? '0 0 10px rgba(239, 68, 68, 0.05)' : 'none'
                    }}
                  >
                    {/* Details */}
                    <div style={{ display: 'flex', gap: '12px', alignItems: 'center', overflow: 'hidden' }}>
                      <div style={{ flexShrink: 0 }}>
                        {getIcon(log.risk_score, log.attack_type)}
                      </div>
                      <div style={{ display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                          <span style={{ fontWeight: 700, fontSize: '0.85rem', color: '#fff' }}>
                            {log.username}
                          </span>
                          <span style={{ fontSize: '0.7rem', color: 'var(--text-disabled)' }}>
                            {logTime}
                          </span>
                        </div>
                        <span style={{ 
                          fontSize: '0.75rem', 
                          color: 'var(--text-muted)', 
                          whiteSpace: 'nowrap', 
                          overflow: 'hidden', 
                          textOverflow: 'ellipsis' 
                        }}>
                          {log.action.toUpperCase()} • {log.ip_address} ({log.city}, {log.country})
                        </span>
                      </div>
                    </div>

                    {/* Score badge */}
                    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', flexShrink: 0 }}>
                      <div style={{
                        padding: '3px 8px',
                        borderRadius: '8px',
                        fontSize: '0.72rem',
                        fontWeight: 800,
                        background: riskBadge.bg,
                        border: riskBadge.border,
                        color: riskBadge.text,
                        letterSpacing: '0.02em'
                      }}>
                        {log.risk_score > 0 ? `${log.risk_score.toFixed(0)}% RISK` : 'SECURE'}
                      </div>
                      {log.risk_score > 30 && (
                        <span style={{ fontSize: '0.62rem', color: 'var(--text-muted)', marginTop: '4px', textTransform: 'uppercase', fontWeight: 600 }}>
                          {log.attack_type.replace('_', ' ')}
                        </span>
                      )}
                    </div>
                  </motion.div>
                );
              })}
            </AnimatePresence>
          </div>
        )}
      </div>
    </div>
  );
}
