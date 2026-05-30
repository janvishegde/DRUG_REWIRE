const METRIC_DEFS = [
  {
    key: 'betweenness_shift',
    label: 'Betweenness shift',
    icon: '⚡',
    desc: 'Mean abs centrality change',
    stripe: 'linear-gradient(90deg, #6366f1, #8b5cf6)',
    iconBg: 'rgba(99,102,241,0.1)',
  },
  {
    key: 'community_change',
    label: 'Community change',
    icon: '🔀',
    desc: '1 – NMI partition overlap',
    stripe: 'linear-gradient(90deg, #8b5cf6, #ec4899)',
    iconBg: 'rgba(139,92,246,0.1)',
  },
  {
    key: 'spectral_gap',
    label: 'Spectral gap Δ',
    icon: '📊',
    desc: 'Delta λ₂ connectivity',
    stripe: 'linear-gradient(90deg, #14b8a6, #06b6d4)',
    iconBg: 'rgba(20,184,166,0.1)',
  },
  {
    key: 'entropy_delta',
    label: 'Entropy Δ',
    icon: '🌀',
    desc: 'Entropy shift at targets',
    stripe: 'linear-gradient(90deg, #f59e0b, #f97316)',
    iconBg: 'rgba(245,158,11,0.1)',
  },
]

export default function MetricCards({ metrics }) {
  if (!metrics) return null
  return (
    <div className="metrics-grid">
      {METRIC_DEFS.map((def, i) => (
        <div
          key={def.key}
          className="metric-card"
          style={{ animationDelay: `${i * 0.08}s` }}
        >
          <div className="metric-card-stripe" style={{ '--stripe': def.stripe }} />
          <div className="metric-icon" style={{ '--icon-bg': def.iconBg }}>{def.icon}</div>
          <div className="metric-label">{def.label}</div>
          <div className="metric-value" key={metrics[def.key]}>
            {typeof metrics[def.key] === 'number'
              ? metrics[def.key].toFixed(4)
              : '—'}
          </div>
          <div className="metric-desc">{def.desc}</div>
        </div>
      ))}
    </div>
  )
}
