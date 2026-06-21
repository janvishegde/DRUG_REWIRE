import { useState, useEffect } from 'react'

function Structure2D({ drugName }) {
  const [src, setSrc] = useState(null)
  const [imgError, setImgError] = useState(false)
  const [loaded, setLoaded] = useState(false)

  useEffect(() => {
    if (!drugName) return
    setImgError(false)
    setLoaded(false)
    setSrc(`/api/structure/${encodeURIComponent(drugName)}?t=${Date.now()}`)
  }, [drugName])

  if (!drugName || !src || imgError) return null

  return (
    <div className="structure-2d-wrap structure-2d-wrap--compact">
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

export default function ComparativeAnalysisPanel({ data }) {
  if (!data?.reference_drug?.name) return null

  const { reference_drug, suggestions = [], active_disease, method_label } = data
  const ranked = suggestions.filter(
    item => item.drug_name && typeof item.structural_similarity_to_reference === 'number'
  )
  if (!ranked.length) return null

  const maxSim = Math.max(...ranked.map(s => s.structural_similarity_to_reference), 0.001)

  return (
    <div className="comparative-panel">
      <div className="comparative-panel__header">
        <span className="composition-panel__icon">⇄</span>
        <h3 className="composition-panel__title">Comparative Analysis</h3>
      </div>

      <div className="comparative-panel__grid">
        <div className="comparative-panel__reference">
          <span className="comp-groups-label">Reference drug profile</span>
          <div className="comparative-reference-card">
            <div className="comparative-reference-title">
              <strong>{reference_drug.name}</strong>
              {reference_drug.description && (
                <span className="comparative-reference-sub"> — {reference_drug.description}</span>
              )}
              {!reference_drug.description && active_disease && (
                <span className="comparative-reference-sub">
                  {' '}— established {active_disease} treatment
                </span>
              )}
            </div>
            <div className="comparative-reference-body">
              <div className="comparative-reference-structure">
                <Structure2D drugName={reference_drug.name} />
              </div>
              {reference_drug.class && (
                <div className="comparative-reference-meta">
                  <div className="comp-meta-item">
                    <span className="comp-meta-label">Drug class</span>
                    <span className="comp-meta-value comp-meta-value--class">
                      {reference_drug.class}
                    </span>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>

        <div className="comparative-panel__suggestions">
          <span className="comp-groups-label">Pipeline suggestions vs. reference</span>
          <div className="comparative-suggestions-list">
            {ranked.map((item, i) => {
              const score = item.structural_similarity_to_reference
              const barPct = (score / maxSim) * 100
              return (
                <div
                  key={item.drug_name}
                  className="comparative-suggestion-row"
                  style={{ animationDelay: `${i * 0.05}s` }}
                >
                  <div className="comparative-suggestion-rank">{i + 1}</div>
                  <div className="comparative-suggestion-main">
                    <div className="comparative-suggestion-name">{item.drug_name}</div>
                    <div className="score-col comparative-suggestion-bar">
                      <div className="bar-track">
                        <div
                          className="bar-fill"
                          style={{ width: `${barPct.toFixed(1)}%` }}
                        />
                      </div>
                      <span className="score-num">{score.toFixed(2)}</span>
                    </div>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      </div>

      <p className="comparative-panel__caption">
        Similarity to <strong>{reference_drug.name}</strong>, computed with{' '}
        {method_label || 'chemical feature similarity'} from the composition fingerprints —
        independent of the network-based Rewiring Signature Vector ranking above.
      </p>
    </div>
  )
}
