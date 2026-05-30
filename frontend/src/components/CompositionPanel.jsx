// frontend/src/components/CompositionPanel.jsx
import { useState, useEffect } from 'react'
import { fetchComposition } from '../api'

const FUNCTIONAL_GROUP_COLORS = {
  hydroxyl:    '#06b6d4',
  amine:       '#8b5cf6',
  carboxyl:    '#ef4444',
  ester:       '#f97316',
  amide:       '#14b8a6',
  ketone:      '#f59e0b',
  halogen:     '#6366f1',
  nitro:       '#ec4899',
  sulfide:     '#10b981',
  sulfonyl:    '#3b82f6',
  phosphate:   '#a855f7',
  methoxy:     '#22c55e',
  phenyl:      '#64748b',
  heterocycle: '#0ea5e9',
}

const DRUG_CLASS_LABELS = {
  kinase_inhibitor:         'Kinase Inhibitor',
  dopamine_agent:           'Dopamine Agent',
  cholinesterase_inhibitor: 'Cholinesterase Inhibitor',
  immunomodulator:          'Immunomodulator',
  antimetabolite:           'Antimetabolite',
  anti_inflammatory:        'Anti-inflammatory',
  mtor_inhibitor:           'mTOR Inhibitor',
  proteasome_inhibitor:     'Proteasome Inhibitor',
  other:                    'Other',
}

const DISEASE_COLORS = ['#f97316', '#06b6d4', '#a855f7', '#22c55e', '#ef4444']

function Structure2D({ drugName }) {
  const [src, setSrc] = useState(null)
  const [imgError, setImgError] = useState(false)
  const [loaded, setLoaded] = useState(false)

  useEffect(() => {
    if (!drugName) return
    setImgError(false)
    setLoaded(false)
    // Use our backend proxy to avoid CORS — falls back to empty PNG on failure
    setSrc(`/api/structure/${encodeURIComponent(drugName)}?t=${Date.now()}`)
  }, [drugName])

  if (!src || imgError) return null

  return (
    <div className="structure-2d-wrap">
      <span className="comp-groups-label">2D Molecular Structure</span>
      <div className="structure-2d-frame">
        {!loaded && (
          <div className="structure-2d-loading">
            <div className="dots-loader"><span /><span /><span /></div>
            <span style={{ fontSize: 12, color: 'var(--text-4)', marginTop: 6 }}>Loading structure…</span>
          </div>
        )}
        <img
          src={src}
          alt={`2D structure of ${drugName}`}
          className="structure-2d-img"
          style={{ display: loaded ? 'block' : 'none' }}
          onLoad={() => setLoaded(true)}
          onError={() => setImgError(true)}
        />
        {loaded && (
          <div className="structure-2d-caption">
            Source: PubChem · {drugName}
            <a
              href={`https://pubchem.ncbi.nlm.nih.gov/compound/${encodeURIComponent(drugName)}`}
              target="_blank"
              rel="noopener noreferrer"
              className="structure-2d-link"
            >↗ View on PubChem</a>
          </div>
        )}
      </div>
    </div>
  )
}

export default function CompositionPanel({ drugName }) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!drugName) return
    setLoading(true)
    setError(null)
    setData(null)
    fetchComposition(drugName)
      .then(setData)
      .catch(() => setError('Composition data unavailable'))
      .finally(() => setLoading(false))
  }, [drugName])

  if (!drugName) return null

  return (
    <div className="composition-panel">
      {/* Header */}
      <div className="composition-panel__header">
        <span className="composition-panel__icon">⬡</span>
        <h3 className="composition-panel__title">Chemical Composition — {drugName}</h3>
      </div>

      {loading && (
        <div className="composition-panel__loading">
          <div className="dots-loader"><span /><span /><span /></div>
          <span>Loading composition data…</span>
        </div>
      )}
      {error && (
        <div className="composition-panel__error">⚠️ {error}</div>
      )}

      {data && !loading && (
        <div className="composition-panel__body">
          {/* 2-column layout: structure image left, metadata right */}
          <div className="composition-panel__top-row">
            {/* Left: 2D structure image */}
            <Structure2D drugName={drugName} />

            {/* Right: metadata */}
            <div className="composition-panel__right">
              {/* Drug class + scaffold */}
              <div className="composition-panel__meta">
                <div className="comp-meta-item">
                  <span className="comp-meta-label">Drug class</span>
                  <span className="comp-meta-value comp-meta-value--class">
                    {DRUG_CLASS_LABELS[data.drug_class] || data.drug_class}
                  </span>
                </div>
                <div className="comp-meta-item">
                  <span className="comp-meta-label">Scaffold family</span>
                  <span className="comp-meta-value">{data.scaffold_family}</span>
                </div>
                {data.molecular_formula && data.molecular_formula !== 'UNKNOWN' && (
                  <div className="comp-meta-item">
                    <span className="comp-meta-label">Formula</span>
                    <span className="comp-meta-value" style={{ fontFamily: 'monospace', color: 'var(--primary)' }}>
                      {data.molecular_formula}
                    </span>
                  </div>
                )}
              </div>

              {/* Functional groups */}
              {data.functional_groups?.length > 0 && (
                <div className="composition-panel__groups">
                  <span className="comp-groups-label">Functional groups present</span>
                  <div className="comp-groups-list">
                    {data.functional_groups.map((fg) => (
                      <span
                        key={fg}
                        className="comp-group-badge"
                        style={{
                          background: (FUNCTIONAL_GROUP_COLORS[fg] || '#94a3b8') + '22',
                          border: `1px solid ${FUNCTIONAL_GROUP_COLORS[fg] || '#94a3b8'}55`,
                          color: FUNCTIONAL_GROUP_COLORS[fg] || '#64748b',
                        }}
                      >
                        {fg}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Known disease use */}
              {data.known_disease_targets?.length > 0 && (
                <div className="composition-panel__known">
                  <span className="comp-groups-label">Documented clinical use</span>
                  <div className="comp-known-list">
                    {data.known_disease_targets.map((d) => (
                      <span key={d} className="comp-known-badge">{d}</span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Full-width sections below */}

          {/* Disease composition scores — bar chart */}
          {data.disease_composition_scores?.length > 0 && (
            <div className="composition-panel__disease-scores">
              <span className="comp-groups-label">Composition similarity to disease pathway profiles</span>
              <div className="comp-disease-bars">
                {data.disease_composition_scores.map(({ disease, composition_score }, dIdx) => (
                  <div key={disease} className="comp-disease-bar-row">
                    <span
                      className="comp-disease-name"
                      style={{ borderLeft: `3px solid ${DISEASE_COLORS[dIdx] || '#94a3b8'}`, paddingLeft: 6 }}
                    >
                      {disease}
                    </span>
                    <div className="comp-disease-bar-track">
                      <div
                        className="comp-disease-bar-fill"
                        style={{
                          width: `${composition_score * 100}%`,
                          background: `linear-gradient(90deg, ${DISEASE_COLORS[dIdx] || '#6366f1'}88, ${DISEASE_COLORS[dIdx] || '#6366f1'})`,
                        }}
                      />
                    </div>
                    <span className="comp-disease-score">
                      {composition_score.toFixed(3)}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Compositionally similar drugs */}
          {data.similar_drugs?.length > 0 && (
            <div className="composition-panel__similar">
              <span className="comp-groups-label">Structurally similar drugs (Jaccard similarity)</span>
              <div className="comp-similar-list">
                {data.similar_drugs.slice(0, 5).map(({ drug, similarity, drug_class }) => (
                  <div key={drug} className="comp-similar-item">
                    <span className="comp-similar-name">{drug}</span>
                    <span className="comp-similar-class">
                      {DRUG_CLASS_LABELS[drug_class] || drug_class}
                    </span>
                    <span className="comp-similar-score">{similarity.toFixed(3)}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
