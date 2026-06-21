import { useState, useMemo } from 'react'
import { RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar, Legend, Tooltip, ResponsiveContainer } from 'recharts'

/**
 * RSV Radar Chart Component
 * Displays the 4-dimensional Rewiring Signature Vector for a drug
 */
export default function RSVRadarChart({ drug, metrics = {} }) {
  if (!drug) {
    return (
      <div style={{ textAlign: 'center', padding: '2rem', color: '#64748b' }}>
        Select a drug to view its RSV profile
      </div>
    )
  }

  // Normalize metrics to 0-1 scale for radar visualization
  const data = [
    {
      metric: 'Betweenness\nShift',
      value: Math.abs(metrics.betweenness_shift || 0),
      fullMark: 1.0,
    },
    {
      metric: 'Community\nChange',
      value: Math.abs(metrics.community_change || 0),
      fullMark: 1.0,
    },
    {
      metric: 'Spectral\nGap',
      value: Math.abs(metrics.spectral_gap || 0),
      fullMark: 1.0,
    },
    {
      metric: 'Entropy\nDelta',
      value: Math.abs(metrics.entropy_delta || 0),
      fullMark: 1.0,
    },
  ]

  return (
    <div style={{ width: '100%', height: '400px' }}>
      <ResponsiveContainer width="100%" height="100%">
        <RadarChart data={data} margin={{ top: 20, right: 80, bottom: 20, left: 80 }}>
          <PolarGrid stroke="#cbd5e1" />
          <PolarAngleAxis
            dataKey="metric"
            tick={{ fontSize: 12, fill: '#475569' }}
            angle={90}
            orientation="outer"
          />
          <PolarRadiusAxis angle={90} domain={[0, 1.0]} tick={{ fontSize: 10 }} />
          <Radar
            name={drug}
            dataKey="value"
            stroke="#6366f1"
            fill="#6366f1"
            fillOpacity={0.6}
          />
          <Tooltip
            formatter={(value) => value?.toFixed(4)}
            contentStyle={{
              backgroundColor: '#1e293b',
              border: '1px solid #475569',
              borderRadius: '0.5rem',
              color: '#e2e8f0',
            }}
          />
          <Legend
            wrapperStyle={{ paddingTop: '1rem' }}
            iconType="circle"
          />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  )
}
