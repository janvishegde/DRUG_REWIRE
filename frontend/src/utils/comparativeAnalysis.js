/**
 * Returns comparative analysis only when the backend includes it on /api/analyze.
 * No mock or synthetic fallback.
 */
export function getComparativeAnalysis(analyzeResponse) {
  const data = analyzeResponse?.comparative_analysis
  if (!data?.reference_drug?.name) return null
  if (!Array.isArray(data.suggestions) || data.suggestions.length === 0) return null
  return data
}
