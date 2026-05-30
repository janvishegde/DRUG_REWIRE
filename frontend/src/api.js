const API = ''  // Vite proxy forwards /api → http://localhost:8000

export async function fetchMeta() {
  const res = await fetch(`${API}/api/meta`)
  if (!res.ok) throw new Error('Failed to load metadata')
  return res.json()
}

export async function fetchAnalyze(disease, topK) {
  const res = await fetch(`${API}/api/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ disease, top_k: topK }),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err.detail || 'Analysis failed')
  }
  return res.json()
}

export async function fetchEdges(drugName) {
  const res = await fetch(`${API}/api/edges/${encodeURIComponent(drugName)}`)
  if (!res.ok) throw new Error('Failed to load edges')
  return res.json()
}

export function networkUrl(drugName) {
  return `${API}/api/network/${encodeURIComponent(drugName)}`
}

export async function fetchComposition(drugName) {
  const res = await fetch(`${API}/api/composition/${encodeURIComponent(drugName)}`)
  if (!res.ok) throw new Error('Composition fetch failed')
  return res.json()
}

export async function fetchAllCompositions() {
  const res = await fetch(`${API}/api/compositions`)
  if (!res.ok) throw new Error('Compositions fetch failed')
  return res.json()
}
