// frontend/src/components/ResultsTable.jsx
const DRUG_CLASS_COLORS = {
  kinase_inhibitor:         '#6366f1',
  dopamine_agent:           '#8b5cf6',
  cholinesterase_inhibitor: '#14b8a6',
  immunomodulator:          '#f59e0b',
  antimetabolite:           '#10b981',
  anti_inflammatory:        '#3b82f6',
  mtor_inhibitor:           '#ec4899',
  proteasome_inhibitor:     '#f97316',
  other:                    '#94a3b8',
}

function Badge({ evidence }) {
  if (evidence === 'phase2')
    return <span className="badge badge-phase2"><span className="badge-dot" />Phase II</span>
  if (evidence === 'preclinical')
    return <span className="badge badge-pre"><span className="badge-dot" />Preclinical</span>
  return <span className="badge badge-unk">—</span>
}

export default function ResultsTable({ results }) {
  const maxScore = results.length ? Math.max(...results.map(r => r.score)) : 1
  const maxComp  = results.length ? Math.max(...results.map(r => r.composition_score ?? 0), 0.001) : 1

  return (
    <>
      <div className="results-header">
        <div className="results-title">Drug candidates</div>
        <div className="results-count">{results.length} ranked</div>
      </div>

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th style={{ width: 52 }}>#</th>
              <th>Drug</th>
              <th>Network Score (RSV)</th>
              <th>Composition</th>
              <th>Combined</th>
              <th>Drug Class</th>
              <th>Evidence</th>
            </tr>
          </thead>
          <tbody>
            {results.map((row, i) => {
              const barPct      = maxScore > 0 ? (row.score / maxScore) * 100 : 0
              const compPct     = maxComp > 0  ? ((row.composition_score ?? 0) / maxComp) * 100 : 0
              const isTop       = row.rank <= 2
              const drugClass   = row.drug_class || 'other'
              const classColor  = DRUG_CLASS_COLORS[drugClass] || '#94a3b8'

              return (
                <tr key={row.drug} style={{ animationDelay: `${i * 0.045}s` }}>
                  {/* Rank */}
                  <td>
                    <div className={`rank-bubble${isTop ? ' top' : ''}`}>{row.rank}</div>
                  </td>

                  {/* Drug name with functional-groups tooltip */}
                  <td>
                    <div
                      className="drug-name-cell"
                      title={
                        row.functional_groups?.length
                          ? `Functional groups: ${row.functional_groups.join(', ')}\nScaffold: ${row.scaffold_family || 'N/A'}`
                          : row.drug
                      }
                      style={{ cursor: 'help' }}
                    >
                      {row.drug}
                    </div>
                    <div className="drug-id">ChEMBL candidate · rank #{row.rank}</div>
                  </td>

                  {/* RSV / Network score */}
                  <td className="score-col">
                    <div className="bar-track">
                      <div className="bar-fill" style={{ width: `${barPct.toFixed(1)}%` }} />
                    </div>
                    <span className="score-num">{row.score.toFixed(4)}</span>
                  </td>

                  {/* Composition score */}
                  <td className="score-col">
                    <div className="bar-track">
                      <div
                        className="bar-fill bar-fill--comp"
                        style={{ width: `${compPct.toFixed(1)}%` }}
                      />
                    </div>
                    <span className="score-num">{(row.composition_score ?? 0).toFixed(3)}</span>
                  </td>

                  {/* Combined score */}
                  <td>
                    <span className="combined-score-badge">
                      {(row.combined_score ?? row.score ?? 0).toFixed(3)}
                    </span>
                  </td>

                  {/* Drug class pill */}
                  <td>
                    <span
                      className="drug-class-pill"
                      style={{
                        background: classColor + '18',
                        border: `1px solid ${classColor}44`,
                        color: classColor,
                      }}
                    >
                      {drugClass.replace(/_/g, ' ')}
                    </span>
                  </td>

                  {/* Evidence badge */}
                  <td>
                    <Badge evidence={row.evidence} />
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </>
  )
}
