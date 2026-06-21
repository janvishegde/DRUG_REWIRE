/**
 * Sidebar disease categories — UI grouping only.
 * Diseases are filtered to those returned by /api/meta; nothing is invented client-side.
 */
export const DISEASE_GROUPS = [
  {
    category: 'Neurological',
    diseases: [
      { label: "Parkinson's", apiName: "Parkinson's Disease" },
      { label: "Alzheimer's", apiName: "Alzheimer's Disease" },
    ],
  },
  {
    category: 'Oncology',
    diseases: [
      { label: 'Breast Cancer', apiName: 'Breast Cancer' },
      { label: 'Leukemia', apiName: 'Leukemia' },
    ],
  },
  {
    category: 'Autoimmune',
    diseases: [
      { label: 'Rheumatoid Arthritis', apiName: 'Rheumatoid Arthritis' },
      { label: "Crohn's", apiName: "Crohn's Disease" },
    ],
  },
  {
    category: 'Metabolic/Cardiovascular',
    diseases: [
      { label: 'Type 2 Diabetes', apiName: 'Type 2 Diabetes' },
      { label: 'Hypertension', apiName: 'Hypertension' },
    ],
  },
]

export function normalizeDiseaseKey(name) {
  return (name || '').trim().toLowerCase().replace(/['']/g, "'")
}

export function diseasesMatch(a, b) {
  const na = normalizeDiseaseKey(a)
  const nb = normalizeDiseaseKey(b)
  if (na === nb) return true
  if (na.replace(/ disease$/, '') === nb.replace(/ disease$/, '')) return true
  return false
}

export function isDiseaseSelected(selectedDisease, apiName) {
  return diseasesMatch(selectedDisease, apiName)
}

/** Build accordion groups from live /api/meta diseases only. */
export function groupDiseasesFromMeta(metaDiseases = []) {
  const metaNames = new Set(metaDiseases.map(d => d.name))
  const grouped = DISEASE_GROUPS
    .map(group => ({
      ...group,
      diseases: group.diseases.filter(d => metaNames.has(d.apiName)),
    }))
    .filter(group => group.diseases.length > 0)

  const placed = new Set(grouped.flatMap(g => g.diseases.map(d => d.apiName)))
  const ungrouped = metaDiseases
    .filter(d => !placed.has(d.name))
    .map(d => ({ label: d.name, apiName: d.name }))

  if (ungrouped.length > 0) {
    grouped.push({ category: 'Other', diseases: ungrouped })
  }

  return grouped
}