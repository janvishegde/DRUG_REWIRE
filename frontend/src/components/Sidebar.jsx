import { useState, useEffect, useMemo } from 'react'
import { groupDiseasesFromMeta, isDiseaseSelected } from '../constants/diseaseGroups'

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
  const diseaseGroups = useMemo(
    () => groupDiseasesFromMeta(meta?.diseases || []),
    [meta?.diseases]
  )

  const [openCategories, setOpenCategories] = useState({})

  useEffect(() => {
    setOpenCategories(prev => {
      const next = { ...prev }
      for (const group of diseaseGroups) {
        if (next[group.category] === undefined) next[group.category] = true
      }
      return next
    })
  }, [diseaseGroups])

  const toggleCategory = (category) => {
    setOpenCategories(prev => ({ ...prev, [category]: !prev[category] }))
  }

  let diseaseIndex = 0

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
      <div className="disease-list disease-list--grouped">
        {diseaseGroups.map(group => {
          const isOpen = openCategories[group.category] !== false
          return (
            <div key={group.category} className="disease-category">
              <button
                type="button"
                className={`disease-category-header${isOpen ? ' open' : ''}`}
                onClick={() => toggleCategory(group.category)}
                aria-expanded={isOpen}
              >
                <span className="disease-category-label">{group.category}</span>
                <span className="disease-category-chevron" aria-hidden="true">{isOpen ? '▾' : '▸'}</span>
              </button>
              {isOpen && (
                <div className="disease-category-items">
                  {group.diseases.map(({ label, apiName }) => {
                    const idx = diseaseIndex++
                    const active = isDiseaseSelected(selectedDisease, apiName)
                    return (
                      <button
                        key={apiName}
                        type="button"
                        className={`disease-btn disease-btn--nested${active ? ' active' : ''}`}
                        onClick={() => onSelectDisease(apiName)}
                        style={{ animationDelay: `${idx * 0.06}s` }}
                      >
                        <span className="disease-dot" />
                        {label}
                      </button>
                    )
                  })}
                </div>
              )}
            </div>
          )
        })}
      </div>

      <div className="sidebar-footer">
        <strong>REWIRE</strong> · Sources: STRING · DrugBank · OpenTargets
      </div>
    </aside>
  )
}
