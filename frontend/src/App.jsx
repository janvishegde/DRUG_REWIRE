import { useState, useEffect, useCallback } from 'react'
import Sidebar from './components/Sidebar'
import HeroPanel from './components/HeroPanel'
import MetricCards from './components/MetricCards'
import ResultsTable from './components/ResultsTable'
import InsightBanner from './components/InsightBanner'
import NetworkTabs from './components/NetworkTabs'
import { fetchMeta, fetchAnalyze, fetchAllCompositions } from './api'

export default function App() {
  const [meta, setMeta] = useState(null)
  const [metaError, setMetaError] = useState(null)
  const [selectedDisease, setSelectedDisease] = useState('')
  const [topK, setTopK] = useState(10)
  const [loading, setLoading] = useState(false)
  const [results, setResults] = useState(null)
  const [error, setError] = useState(null)
  const [diseaseNamesList, setDiseaseNamesList] = useState([])
  const [allCompositions, setAllCompositions] = useState([])
  const [sidebarOpen, setSidebarOpen] = useState(false)

  useEffect(() => {
    fetchMeta()
      .then(d => {
        setMeta(d)
        if (d.diseases?.length) {
          setSelectedDisease(d.diseases[0].name)
          setDiseaseNamesList(d.diseases.map(dis => dis.name))
        }
      })
      .catch(e => setMetaError(e.message))
    fetchAllCompositions()
      .then(data => setAllCompositions(data.compositions || []))
      .catch(() => {})
  }, [])

  const currentDiseaseInfo = meta?.diseases?.find(
    d => d.name.toLowerCase() === selectedDisease.toLowerCase()
  )

  const handleSelectDisease = useCallback((name) => {
    setSelectedDisease(name)
    setResults(null)
    setError(null)
    setSidebarOpen(false)
  }, [])

  const handleRun = useCallback(async () => {
    if (!selectedDisease) return
    setLoading(true); setError(null); setResults(null)
    try {
      const data = await fetchAnalyze(selectedDisease, topK)
      setResults(data)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [selectedDisease, topK])

  return (
    <>
      <div className="bg-orbs" aria-hidden="true">
        <div className="orb orb-1" /><div className="orb orb-2" />
        <div className="orb orb-3" /><div className="orb orb-4" />
      </div>

      <div className="app-shell">
        <button
          type="button"
          className="sidebar-toggle"
          onClick={() => setSidebarOpen(open => !open)}
          aria-label={sidebarOpen ? 'Close sidebar' : 'Open sidebar'}
          aria-expanded={sidebarOpen}
        >
          <span />
          <span />
          <span />
        </button>

        {sidebarOpen && (
          <button
            type="button"
            className="sidebar-backdrop"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close sidebar"
          />
        )}

        <Sidebar
          meta={meta}
          metaError={metaError}
          selectedDisease={selectedDisease}
          onSelectDisease={handleSelectDisease}
          isOpen={sidebarOpen}
        />

        <main className="main">
          <HeroPanel
            selectedDisease={selectedDisease}
            onChangeDisease={setSelectedDisease}
            topK={topK}
            onChangeTopK={setTopK}
            onRun={handleRun}
            loading={loading}
          />

          {currentDiseaseInfo && (
            <MetricCards metrics={currentDiseaseInfo.metrics} />
          )}

          {error && (
            <div className="error-banner" style={{ marginBottom: 24 }}>
              <span>⚠️</span> {error}
            </div>
          )}

          {loading && (
            <div className="card" style={{ marginBottom: 24 }}>
              {[...Array(topK)].map((_, i) => (
                <div
                  key={i}
                  className="skeleton skeleton-row"
                  style={{ animationDelay: `${i * 0.06}s` }}
                />
              ))}
            </div>
          )}

          {results && !loading && (
            <>
              <div className="card" style={{ marginBottom: 22, animation: 'fadeUp 0.45s ease both' }}>
                <ResultsTable results={results.results} />
                <InsightBanner disease={results.disease.name} results={results.results} />
              </div>

              <div className="card" style={{ animation: 'fadeUp 0.45s 0.12s ease both' }}>
                <NetworkTabs
                  results={results.results}
                  diseaseNames={diseaseNamesList}
                  analyzeResponse={results}
                />
              </div>
            </>
          )}

          {!results && !loading && !error && (
            <div className="card">
              <div className="empty-state">
                <div className="empty-icon">🔬</div>
                <div className="empty-title">Ready to analyse</div>
                <div className="empty-sub">
                  Select a disease from the sidebar and click <strong>Run analysis</strong> to rank drug candidates by network rewiring similarity
                </div>
              </div>
            </div>
          )}
        </main>
      </div>
    </>
  )
}
