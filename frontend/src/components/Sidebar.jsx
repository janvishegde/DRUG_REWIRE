import { useState, useEffect } from 'react'

function AnimatedNumber({ value }) {
  const [display, setDisplay] = useState(0)
  useEffect(() => {
    if (!value) return
    let start = 0
    const end = typeof value === 'number' ? value : parseInt(value.replace(/,/g, '')) || 0
    if (end === 0) { setDisplay(value); return }
    const duration = 900
    const step = end / (duration / 16)
    const timer = setInterval(() => {
      start += step
      if (start >= end) { setDisplay(value); clearInterval(timer) }
      else setDisplay(Math.floor(start).toLocaleString())
    }, 16)
    return () => clearInterval(timer)
  }, [value])
  return <>{typeof value === 'number' ? display : value}</>
}

export default function Sidebar({ meta, metaError, selectedDisease, onSelectDisease }) {
  return (
    <aside className="sidebar">
      <div className="logo-block">
        <div className="logo-mark">R</div>
        <div className="logo-text">
          <span className="logo-title">REWIRE</span>
          <span className="logo-sub">Drug Repurposing Engine</span>
        </div>
      </div>

      {metaError ? (
        <div className="error-banner" style={{ fontSize: 12, marginBottom: 16 }}>⚠️ {metaError}</div>
      ) : !meta ? (
        <div className="stat-grid">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="skeleton" style={{ height: 46, borderRadius: 10 }} />
          ))}
        </div>
      ) : (
        <div className="stat-grid">
          <div className="stat-row">
            <span className="stat-label">Proteins</span>
            <span className="stat-val"><AnimatedNumber value={meta.proteins} /></span>
          </div>
          <div className="stat-row">
            <span className="stat-label">Interactions</span>
            <span className="stat-val"><AnimatedNumber value={meta.interactions} /></span>
          </div>
          <div className="stat-row">
            <span className="stat-label">Drugs indexed</span>
            <span className="stat-val"><AnimatedNumber value={meta.drugs_indexed} /></span>
          </div>
          <div className="stat-row">
            <span className="stat-label">Diseases</span>
            <span className="stat-val"><AnimatedNumber value={meta.diseases?.length ?? 0} /></span>
          </div>
        </div>
      )}

      <div className="section-label">Available diseases</div>
      <div className="disease-list">
        {meta?.diseases?.map((d, i) => (
          <button
            key={d.name}
            className={`disease-btn ${selectedDisease === d.name ? 'active' : ''}`}
            onClick={() => onSelectDisease(d.name)}
            style={{ animationDelay: `${i * 0.06}s` }}
          >
            <span className="disease-dot" />
            {d.name}
          </button>
        ))}
      </div>

      <div className="sidebar-footer">
        <strong>REWIRE</strong> · Sources: STRING · DrugBank · OpenTargets
      </div>
    </aside>
  )
}
