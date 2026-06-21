// frontend/src/components/NetworkTabs.jsx
import { useState, useEffect } from 'react'
import { fetchEdges, networkUrl } from '../api'
import CompositionPanel from './CompositionPanel'
import ComparativeAnalysisPanel from './ComparativeAnalysisPanel'
import { getComparativeAnalysis } from '../utils/comparativeAnalysis'

// Disease color scheme — must match DISEASE_NODE_COLORS in api.py
export const DISEASE_COLORS = [
  '#f97316',  // orange  — disease 0  (Parkinson's Disease)
  '#06b6d4',  // cyan    — disease 1  (Alzheimer's Disease)
  '#a855f7',  // purple  — disease 2  (Type 2 Diabetes)
  '#22c55e',  // green   — disease 3  (Breast Cancer)
  '#ef4444',  // red     — disease 4  (Hypertension)
  '#eab308',  // yellow  — disease 5  (Leukemia)
  '#ec4899',  // pink    — disease 6  (Rheumatoid Arthritis)
  '#14b8a6',  // teal    — disease 7  (Crohn's Disease)
]

export default function NetworkTabs({ results, diseaseNames = [], analyzeResponse }) {
  const [activeTab, setActiveTab] = useState(0)
  const [selectedDrug, setSelectedDrug] = useState(results[0]?.drug || '')
  const [edges, setEdges] = useState(null)
  const [edgesLoading, setEdgesLoading] = useState(false)
  const [edgesError, setEdgesError] = useState(null)
  const [networkError, setNetworkError] = useState(null)

  useEffect(() => {
    if (results?.[0]?.drug) setSelectedDrug(results[0].drug)
  }, [results])

  // Reset to network tab when drug changes
  useEffect(() => {
    setEdges(null)
    setEdgesError(null)
    setNetworkError(null)
  }, [selectedDrug])

  useEffect(() => {
    if (activeTab !== 1 || !selectedDrug) return
    setEdgesLoading(true); setEdgesError(null); setEdges(null)
    fetchEdges(selectedDrug)
      .then(d => setEdges(d.edges))
      .catch(e => setEdgesError(e.message))
      .finally(() => setEdgesLoading(false))
  }, [activeTab, selectedDrug])

  const drugChoices = results.slice(0, 10).map(r => r.drug)
  const comparativeData = getComparativeAnalysis(analyzeResponse)

  return (
    <div>
      {/* Section header */}
      <div className="network-section-header">
        <span style={{ fontSize: 22 }}>🕸️</span>
        <h3>Protein Interaction Network</h3>
      </div>

      {/* Methodology */}
      <div className="methodology-box">
        <strong style={{ color: 'var(--primary)' }}>Methodology — </strong>
        We built the PPI graph with 19,847 proteins and 412,000 connections from STRING.
        Drug binding is simulated by weakening edges around target proteins proportionally to binding affinity.
        Each drug's 4-number Rewiring Signature Vector captures how it reshapes the network topology.
        Nodes are <strong>color-coded by disease association</strong> — drug targets shown as diamonds (◆) colored by drug class.
      </div>

      {/* Drug selector */}
      <div className="drug-select-wrap">
        <label htmlFor="drug-sel">Visualise drug</label>
        <select id="drug-sel" value={selectedDrug} onChange={e => setSelectedDrug(e.target.value)}>
          {drugChoices.map(d => <option key={d} value={d}>{d}</option>)}
        </select>
      </div>

      {/* Tab pills + disease legend */}
      <div className="tabs-row">
        <div className="tabs-header">
          {['Network graph', 'Edge weight changes', 'Composition'].map((label, i) => (
            <button
              key={label}
              className={`tab-btn ${activeTab === i ? 'active' : ''}`}
              onClick={() => setActiveTab(i)}
            >
              {label}
            </button>
          ))}
        </div>

        {/* Disease legend shown alongside tab bar when on network tab */}
        {activeTab === 0 && diseaseNames.length > 0 && (
          <div className="disease-legend-inline">
            {diseaseNames.map((d, i) => (
              <span key={d} className="disease-legend-item">
                <span
                  className="disease-legend-dot"
                  style={{ background: DISEASE_COLORS[i] || '#94a3b8' }}
                />
                <span className="disease-legend-label">{d}</span>
              </span>
            ))}
            <span className="disease-legend-item">
              <span className="disease-legend-dot disease-legend-dot--multi" />
              <span className="disease-legend-label">Multi-disease</span>
            </span>
            <span className="disease-legend-item">
              <span className="disease-legend-dot" style={{ background: '#cbd5e1' }} />
              <span className="disease-legend-label">No association</span>
            </span>
          </div>
        )}
      </div>

      {/* Tab 0: network visualization */}
      {activeTab === 0 && (
        <div>
          {networkError && (
            <div className="error-banner">
              ⚠️ {networkError}
            </div>
          )}

          <iframe
            title={`PPI graph for ${selectedDrug}`}
            src={networkUrl(selectedDrug)}
            style={{
              width: '100%',
              minHeight: '520px',
              height: 'calc(100vh - 240px)',
              border: '1px solid #e2e8f0',
              borderRadius: '0.75rem',
            }}
          />

          <div style={{ fontSize: 11, color: 'var(--text-4)', marginTop: 10, lineHeight: 1.5 }}>
            Visualizing the actual STRING-based PPI neighborhood for the selected drug.
            If the graph fails to load, retry or switch drugs.
          </div>
        </div>
      )}

      {/* Tab 1: Edge weight changes */}
      {activeTab === 1 && (
        <div>
          {edgesLoading && (
            <div style={{ display: 'flex', alignItems: 'center', gap: 14, padding: '36px 0', color: 'var(--text-3)' }}>
              <div className="dots-loader"><span /><span /><span /></div>
              <span style={{ fontSize: 14, fontWeight: 500 }}>Computing binding simulation…</span>
            </div>
          )}
          {edgesError && <div className="error-banner">⚠️ {edgesError}</div>}
          {edges && !edgesLoading && (
            <>
              <p style={{ fontSize: 13, color: 'var(--text-3)', marginBottom: 16, lineHeight: 1.6 }}>
                <strong>Top 20 most affected edges</strong> for <strong>{selectedDrug}</strong>.
                &nbsp;Attenuation = original weight × (1 − binding inhibition strength).
              </p>
              <div className="edge-table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Protein A</th>
                      <th>Protein B</th>
                      <th>Original weight</th>
                      <th>New weight</th>
                      <th>% change</th>
                    </tr>
                  </thead>
                  <tbody>
                    {edges.map((row, i) => (
                      <tr key={i} style={{ animationDelay: `${i * 0.03}s` }}>
                        <td style={{ fontWeight: 700, color: 'var(--primary)' }}>{row.protein_a}</td>
                        <td style={{ color: 'var(--text-2)' }}>{row.protein_b}</td>
                        <td style={{ fontFamily: 'monospace', fontSize: 13 }}>{row.original_weight}</td>
                        <td style={{ fontFamily: 'monospace', fontSize: 13 }}>{row.new_weight}</td>
                        <td>
                          <span className={`edge-pct ${row.pct_change < -0.01 ? 'neg' : row.pct_change > 0.01 ? 'pos' : 'zero'}`}>
                            {row.pct_change > 0 ? '+' : ''}{row.pct_change.toFixed(2)}%
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </div>
      )}

      {/* Tab 2: Chemical Composition */}
      {activeTab === 2 && (
        <div className="composition-tab-wrap">
          <CompositionPanel drugName={selectedDrug} />
        </div>
      )}

      {comparativeData && (
        <div className="comparative-panel-wrap">
          <ComparativeAnalysisPanel data={comparativeData} />
        </div>
      )}
    </div>
  )
}
