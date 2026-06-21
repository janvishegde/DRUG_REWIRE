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

/**
 * Fetch analysis using GAT model (real or mock)
 * Falls back to cosine if GAT not available
 */
export async function fetchAnalyzeGAT(disease, topK) {
  try {
    const res = await fetch(`${API}/api/gat-analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ disease, top_k: topK }),
    })
    if (!res.ok) throw new Error('GAT endpoint failed')
    return res.json()
  } catch (e) {
    console.warn('GAT endpoint unavailable, using cosine:', e)
    return fetchAnalyze(disease, topK)
  }
}

/**
 * Check if GAT model is trained and available
 */
export async function fetchGATStatus() {
  try {
    const res = await fetch(`${API}/api/gat-status`)
    if (!res.ok) return { model_available: false }
    return res.json()
  } catch {
    return { model_available: false }
  }
}

export async function fetchEdges(drugName) {
  const res = await fetch(`${API}/api/edges/${encodeURIComponent(drugName)}`)
  if (!res.ok) throw new Error('Failed to load edges')
  return res.json()
}

export async function fetchNetworkJson(drugName) {
  const res = await fetch(`${API}/api/network-json/${encodeURIComponent(drugName)}`)
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err.detail || 'Failed to load network data')
  }
  return res.json()
}

export async function fetchAllCompositions() {
  try {
    const res = await fetch(`${API}/api/compositions`)
    if (!res.ok) throw new Error('Failed to fetch compositions')
    return res.json()
  } catch {
    return { compositions: [] }
  }
}

export function networkUrl(drugName) {
  return `${API}/api/network/${encodeURIComponent(drugName)}`
}

export async function fetchComposition(drugName) {
  const res = await fetch(`${API}/api/composition/${encodeURIComponent(drugName)}`)
  if (!res.ok) throw new Error('Composition fetch failed')
  return res.json()
}

