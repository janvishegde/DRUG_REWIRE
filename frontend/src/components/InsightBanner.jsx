export default function InsightBanner({ disease, results }) {
  if (!results?.length) return null

  const top5 = new Set(results.slice(0, 5).map(r => r.drug))
  let text

  if (disease === "Parkinson's Disease" && top5.has('Nilotinib') && top5.has('Imatinib')) {
    text = `Nilotinib and Imatinib show matching community reorganisation and spectral fragmentation 
    patterns to the Parkinson's disease network disruption, consistent with their Phase II 
    clinical trial evidence for neuroprotection.`
  } else {
    text = `The top-ranked drugs share network rewiring patterns with ${disease}. 
    Candidates with Phase II evidence have validated clinical signals aligned with the disease RSV.`
  }

  return (
    <div className="insight-banner">
      <span className="insight-icon">💡</span>
      <strong>Topological insight — </strong>{text}
    </div>
  )
}
