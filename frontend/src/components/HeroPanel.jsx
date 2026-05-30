export default function HeroPanel({
  selectedDisease, onChangeDisease,
  topK, onChangeTopK,
  onRun, loading
}) {
  const handleKey = (e) => { if (e.key === 'Enter') onRun() }

  return (
    <>
      <div className="hero">
        <div className="hero-eyebrow">
          <svg viewBox="0 0 13 13" fill="none" stroke="currentColor" strokeWidth="1.8">
            <circle cx="6.5" cy="6.5" r="5.5"/>
            <path d="M6.5 4v2.5l1.8 1.8" strokeLinecap="round"/>
          </svg>
          Network-based Drug Repurposing
        </div>
        <h1>Discover candidates for <span>{selectedDisease || '…'}</span></h1>
        <p className="hero-sub">
          Ranked by Rewiring Signature Vector cosine similarity · 19,847 proteins · 412,399 interactions
        </p>
      </div>

      <div className="card analysis-panel">
        <div className="field">
          <label htmlFor="disease-input">Disease name</label>
          <div className="input-wrap">
            <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.6">
              <circle cx="7" cy="7" r="5"/>
              <path d="M10.5 10.5l3 3" strokeLinecap="round"/>
            </svg>
            <input
              id="disease-input"
              type="text"
              value={selectedDisease}
              onChange={e => onChangeDisease(e.target.value)}
              onKeyDown={handleKey}
              placeholder="e.g. Parkinson's Disease"
            />
          </div>
        </div>

        <div className="field">
          <label htmlFor="topk-input">Top K</label>
          <input
            id="topk-input"
            type="number"
            min={3} max={50}
            value={topK}
            onChange={e => onChangeTopK(Number(e.target.value))}
          />
        </div>

        <button className="btn-run" onClick={onRun} disabled={loading || !selectedDisease}>
          {loading ? (
            <><span className="spinner" /> Analysing…</>
          ) : (
            <>
              <svg viewBox="0 0 16 16" fill="currentColor">
                <path d="M5.5 3.5l7 4.5-7 4.5V3.5z"/>
              </svg>
              Run analysis
            </>
          )}
        </button>
      </div>
    </>
  )
}
