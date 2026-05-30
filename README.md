# REWIRE — Drug Repurposing via PPI Network Rewiring

REWIRE is a computational drug-repurposing platform that ranks existing drugs against diseases by analysing how each drug rewires the human Protein-Protein Interaction (PPI) network. It combines **network topology scoring** (Rewiring Signature Vectors) with **chemical composition similarity** to surface candidate drugs that are both topologically and structurally relevant to a target disease.

---

## Architecture

| Layer | Technology | Purpose |
|---|---|---|
| PPI engine | Python · NetworkX | Graph load, binding simulation, RSV/DRS computation |
| REST API | FastAPI · Uvicorn | All data endpoints |
| Frontend | React 18 · Vite | Interactive UI |

---

## How It Works

1. **PPI graph** — STRING interactome (16,201 proteins, 236,930 edges) loaded from `src/P2/ppi_genes.csv`
2. **Drug binding simulation** — edge weights around target proteins are attenuated proportionally to binding affinity (Ki/Kd in nM)
3. **Rewiring Signature Vector (RSV)** — 4D vector per drug capturing betweenness shift, community change, spectral gap, entropy delta
4. **Disease RSV (DRS)** — same 4D vector derived from disease-associated gene perturbations
5. **Ranking** — cosine similarity between drug RSV and disease DRS, blended with chemical composition Jaccard similarity (65 / 35 split)

---

## Project Structure

```
rewire/
├── api.py                          # FastAPI backend (port 8000)
├── app.py                          # Streamlit UI (legacy, optional)
├── requirements.txt                # Python dependencies
│
├── src/
│   ├── P2/
│   │   ├── ppi_graph.py            # Graph build + drug binding simulation
│   │   ├── ppi_genes.csv           # STRING PPI data (16k proteins)
│   │   └── disease_ranker.py       # DRS computation
│   └── P1/                         # Data ingestion / preprocessing scripts
│
├── data/processed/
│   ├── canonical_drug_targets.csv  # Drug → target gene + affinity_nm + action
│   └── disease_genes_expanded.csv  # Disease → gene + association score
│
├── drug_rsv_matrix.npy             # Pre-computed RSV (50 drugs × 4)
├── disease_drs.npy                 # Pre-computed DRS (5 diseases × 4)
├── drug_names.txt                  # Drug name list (50 entries)
├── disease_names.txt               # Disease name list (5 entries)
├── drug_chemical_compositions.csv  # Drug → class, scaffold, functional groups
├── composition_feature_matrix.npy  # Binary feature matrix (50 × 32)
├── composition_similarity_matrix.npy
├── disease_composition_scores.npy
│
└── frontend/                       # React + Vite UI
    ├── src/
    │   ├── App.jsx
    │   ├── api.js
    │   └── components/
    │       ├── ResultsTable.jsx     # Drug ranking table
    │       ├── NetworkTabs.jsx      # PPI graph + edge changes + composition tab
    │       └── CompositionPanel.jsx # 2D structure, composition scores, similar drugs
    └── package.json
```

---

## Setup & Run

### Prerequisites

- Python 3.10+
- Node.js 18+

### 1 — Install Python dependencies

```bash
pip install -r requirements.txt
```

### 2 — Install frontend dependencies

```bash
cd frontend
npm install
```

### 3 — Start the backend API

```bash
# from repo root
python api.py
```

Backend runs at **http://localhost:8000**  
API docs available at **http://localhost:8000/docs**

### 4 — Start the frontend

```bash
cd frontend
npm run dev
```

Frontend runs at **http://localhost:5173**

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/meta` | Disease list + graph stats |
| `POST` | `/api/analyze` | Rank drugs for a disease |
| `GET` | `/api/network/{drug}` | PPI neighbourhood (pyvis HTML) |
| `GET` | `/api/edges/{drug}` | Edge weight changes after binding |
| `GET` | `/api/composition/{drug}` | Chemical composition + disease scores |
| `GET` | `/api/compositions` | Composition data for all drugs |
| `GET` | `/api/structure/{drug}` | 2D molecular structure (PubChem proxy) |

---

## Features

- **Drug ranking table** — Network Score (RSV cosine similarity), Composition Score, Combined Score, Drug Class badge
- **PPI network viewer** — Interactive pyvis graph of 1-hop neighbourhood
- **Edge weight analysis** — Top 20 most affected protein interactions after drug binding
- **Composition tab** — 2D molecular structure (PubChem), functional-group badges, disease pathway match bars, structurally similar drugs

---

## Data Sources

| Source | Usage |
|---|---|
| [STRING](https://string-db.org/) | PPI graph (scored interactions ≥ 400) |
| [ChEMBL](https://www.ebi.ac.uk/chembl/) | Drug targets + binding affinities |
| [Open Targets](https://platform.opentargets.org/) | Disease–gene associations |
| [PubChem](https://pubchem.ncbi.nlm.nih.gov/) | 2D molecular structure images |
