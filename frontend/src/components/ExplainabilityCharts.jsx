import React from 'react';
import { Eye, Info } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts';

export default function ExplainabilityCharts({ selectedThreat }) {
  if (!selectedThreat || !selectedThreat.shap || Object.keys(selectedThreat.shap).length === 0) {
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
        Select an anomaly in the live feed to analyze SHAP explainability.
      </div>
    );
  }

  // Parse SHAP dictionary to chart array sorted descending
  const chartData = Object.entries(selectedThreat.shap)
    .map(([name, score]) => ({ name, score }))
    .filter(item => item.score > 0)
    .sort((a, b) => b.score - a.score);

  const getBarColor = (score) => {
    if (score > 30) return '#f87171'; // Red-ish for dominant features
    if (score > 15) return '#fbbf24'; // Amber
    return '#818cf8'; // Indigo for minor signals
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
          <Eye size={18} color="var(--primary)" /> Explainable AI (SHAP attributions)
        </h3>
        <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
          Attributing risk scores to specific features. Current Risk Score: <strong style={{ color: 'var(--danger)' }}>{selectedThreat.risk_score.toFixed(0)}%</strong>
        </p>
      </div>

      {/* Chart container */}
      <div style={{ flex: 1, minHeight: '220px', width: '100%' }}>
        {chartData.length === 0 ? (
          <div style={{
            height: '100%',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: 'var(--text-muted)',
            fontSize: '0.8rem'
          }}>
            No positive attributions computed for this anomaly level.
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={chartData}
              layout="vertical"
              margin={{ top: 5, right: 20, left: 20, bottom: 5 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" horizontal={true} vertical={false} />
              
              <XAxis 
                type="number" 
                domain={[0, 100]} 
                stroke="var(--text-disabled)" 
                fontSize={10} 
                tickLine={false} 
                axisLine={false}
              />
              
              <YAxis 
                dataKey="name" 
                type="category" 
                stroke="var(--text-primary)" 
                fontSize={11} 
                width={120}
                tickLine={false}
                axisLine={false}
                fontWeight={500}
              />
              
              <Tooltip
                cursor={{ fill: 'rgba(255, 255, 255, 0.02)' }}
                contentStyle={{
                  background: 'var(--bg-main)',
                  border: '1px solid var(--border-color)',
                  borderRadius: '10px',
                  color: '#fff',
                  fontSize: '0.78rem'
                }}
              />
              
              <Bar dataKey="score" radius={[0, 6, 6, 0]} barSize={14}>
                {chartData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={getBarColor(entry.score)} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>

      {/* Explanation Text */}
      <div style={{
        display: 'flex',
        gap: '8px',
        alignItems: 'flex-start',
        background: 'rgba(255,255,255,0.02)',
        border: '1px solid var(--border-color)',
        padding: '12px 14px',
        borderRadius: '12px',
        fontSize: '0.75rem',
        color: 'var(--text-muted)',
        lineHeight: '1.4'
      }}>
        <Info size={14} color="var(--primary)" style={{ flexShrink: 0, marginTop: '2px' }} />
        <div>
          <span style={{ color: '#fff', fontWeight: 600 }}>Heuristic Contribution:</span>
          <p style={{ marginTop: '2px' }}>
            {selectedThreat.explanation}. These factors explain the anomalous deviation from the user's normal baseline behavioral profile.
          </p>
        </div>
      </div>
    </div>
  );
}
