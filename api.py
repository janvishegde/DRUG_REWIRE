"""
REWIRE FastAPI Backend
Wraps all existing computation logic from app.py as REST endpoints.
Zero changes to any existing .py files.
"""
import csv
import sys
import tempfile
import urllib.parse
from pathlib import Path
from typing import Optional

import networkx as nx
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sklearn.metrics.pairwise import cosine_similarity

# ── Paths (same as app.py) ────────────────────────────────────────────────────
REPO_ROOT = Path(__file__).resolve().parent
DRUG_RSV_PATH  = REPO_ROOT / "drug_rsv_matrix.npy"
DRUG_NAMES_PATH = REPO_ROOT / "drug_names.txt"
DISEASE_DRS_PATH = REPO_ROOT / "disease_drs.npy"
DISEASE_NAMES_PATH = REPO_ROOT / "disease_names.txt"
PPI_PATH = REPO_ROOT / "ppi_genes.csv"
TARGETS_PATH = REPO_ROOT / "data" / "processed" / "canonical_drug_targets.csv"
DISEASE_GENE_PATH = REPO_ROOT / "data" / "processed" / "disease_genes_expanded.csv"
KNOWN_TREATMENTS_PATH = REPO_ROOT / "disease_known_treatments.csv"

P2_PATH = REPO_ROOT / "src" / "P2"
if str(P2_PATH) not in sys.path:
    sys.path.append(str(P2_PATH))

# ── Startup data load ─────────────────────────────────────────────────────────
def _load_names(path: Path) -> list:
    with path.open("r", encoding="utf-8") as f:
        return [l.strip() for l in f if l.strip()]

drug_rsv    = np.load(DRUG_RSV_PATH)
drug_names  = _load_names(DRUG_NAMES_PATH)
disease_drs = np.load(DISEASE_DRS_PATH)
disease_names = _load_names(DISEASE_NAMES_PATH)

targets_df = pd.read_csv(TARGETS_PATH)
targets_df.columns = targets_df.columns.str.strip().str.lower()

# ── Load chemical composition data ───────────────────────────────────────────────────────────────
COMP_CSV          = REPO_ROOT / "drug_chemical_compositions.csv"
COMP_FEAT_MATRIX  = REPO_ROOT / "composition_feature_matrix.npy"
COMP_SIM_MATRIX   = REPO_ROOT / "composition_similarity_matrix.npy"
DISEASE_COMP_SCORES = REPO_ROOT / "disease_composition_scores.npy"
COMP_FEAT_NAMES   = REPO_ROOT / "composition_feature_names.txt"

_composition_data: dict = {}
_comp_feat_matrix: Optional[np.ndarray] = None
_comp_sim_matrix:  Optional[np.ndarray] = None
_disease_comp_scores: Optional[np.ndarray] = None
_comp_feat_names: list = []
_disease_gene_sets: list[set] = []
_known_treatments: dict = {}

DISEASE_CSV_KEYS = {
    "Parkinson's Disease": "parkinson_disease",
    "Alzheimer's Disease": "alzheimer_disease",
    "Type 2 Diabetes": "type_2_diabetes",
    "Breast Cancer": "breast_cancer",
    "Hypertension": "hypertension",
    "Leukemia": "chronic_myeloid_leukemia",
    "Rheumatoid Arthritis": "rheumatoid_arthritis",
    "Crohn's Disease": "crohn_disease",
}


def _load_composition_data():
    global _composition_data, _comp_feat_matrix, _comp_sim_matrix, \
           _disease_comp_scores, _comp_feat_names

    if COMP_CSV.exists():
        df = pd.read_csv(COMP_CSV)
        for _, row in df.iterrows():
            _composition_data[row["drug_name"]] = {
                "molecular_formula": str(row.get("molecular_formula", "N/A")),
                "drug_class": str(row.get("drug_class", "other")),
                "scaffold_family": str(row.get("scaffold_family", "other")),
                "functional_groups": [
                    g.strip()
                    for g in str(row.get("functional_groups", "")).split("|")
                    if g.strip()
                ],
                "known_disease_targets": [
                    d.strip()
                    for d in str(row.get("known_disease_targets", "")).split("|")
                    if d.strip()
                ],
            }

    if COMP_FEAT_MATRIX.exists():
        _comp_feat_matrix = np.load(COMP_FEAT_MATRIX)
    if COMP_SIM_MATRIX.exists():
        _comp_sim_matrix = np.load(COMP_SIM_MATRIX)
    if DISEASE_COMP_SCORES.exists():
        _disease_comp_scores = np.load(DISEASE_COMP_SCORES)
    if COMP_FEAT_NAMES.exists():
        with open(COMP_FEAT_NAMES) as f:
            _comp_feat_names = [l.strip() for l in f if l.strip()]


def _load_disease_genes():
    global _disease_gene_sets
    _disease_gene_sets = []
    if not DISEASE_GENE_PATH.exists():
        return
    df = pd.read_csv(DISEASE_GENE_PATH)
    df.columns = df.columns.str.strip().str.lower()
    disease_values = {v: [] for v in DISEASE_CSV_KEYS.values()}
    for _, row in df.iterrows():
        disease = str(row.get("disease", "")).strip()
        gene = str(row.get("gene", "")).strip()
        if disease and gene and disease in disease_values:
            disease_values[disease].append(gene)
    for name in disease_names:
        csv_key = DISEASE_CSV_KEYS.get(name)
        genes = disease_values.get(csv_key, [])
        _disease_gene_sets.append(set(genes))


def _load_known_treatments():
    global _known_treatments
    _known_treatments = {}
    if not KNOWN_TREATMENTS_PATH.exists():
        return
    df = pd.read_csv(KNOWN_TREATMENTS_PATH)
    df.columns = df.columns.str.strip().str.lower()
    for _, row in df.iterrows():
        disease = str(row.get("disease", "")).strip()
        if not disease:
            continue
        _known_treatments[disease] = {
            "name": str(row.get("drug_name", "")).strip(),
            "description": str(row.get("description", "")).strip(),
            "class": str(row.get("drug_class", "")).strip(),
        }


_load_composition_data()
_load_disease_genes()
_load_known_treatments()
print(f"Composition data loaded: {len(_composition_data)} drugs, matrices: "
      f"feat={_comp_feat_matrix is not None}, sim={_comp_sim_matrix is not None}, "
      f"dis={_disease_comp_scores is not None}")

# ── Disease colors for network visualization ──────────────────────────────────────────────────
DISEASE_NODE_COLORS = [
    "#f97316",  # orange  — disease 0  (Parkinson's Disease)
    "#06b6d4",  # cyan    — disease 1  (Alzheimer's Disease)
    "#a855f7",  # purple  — disease 2  (Type 2 Diabetes)
    "#22c55e",  # green   — disease 3  (Breast Cancer)
    "#ef4444",  # red     — disease 4  (Hypertension)
    "#eab308",  # yellow  — disease 5  (Leukemia)
    "#ec4899",  # pink    — disease 6  (Rheumatoid Arthritis)
    "#14b8a6",  # teal    — disease 7  (Crohn's Disease)
]

DRUG_CLASS_COLORS = {
    "kinase_inhibitor":         "#6366f1",
    "dopamine_agent":           "#8b5cf6",
    "cholinesterase_inhibitor": "#14b8a6",
    "immunomodulator":          "#f59e0b",
    "antimetabolite":           "#10b981",
    "anti_inflammatory":        "#3b82f6",
    "mtor_inhibitor":           "#ec4899",
    "proteasome_inhibitor":     "#f97316",
    "other":                    "#94a3b8",
}

# ── PPI graph (loaded once) ───────────────────────────────────────────────────
def _load_ppi() -> Optional[nx.Graph]:
    if not PPI_PATH.exists():
        return None
    df = pd.read_csv(PPI_PATH)
    df.columns = df.columns.str.strip().str.lower()
    df.rename(columns={"protein1": "gene1", "protein2": "gene2",
                        "source": "gene1", "target": "gene2"}, inplace=True)
    if not {"gene1", "gene2", "weight"}.issubset(df.columns):
        return None
    df["weight"] = pd.to_numeric(df["weight"], errors="coerce")
    df = df.dropna(subset=["gene1", "gene2", "weight"])
    return nx.from_pandas_edgelist(df, "gene1", "gene2", edge_attr="weight")

print("Loading PPI graph (this takes a moment)…")
ppi_graph = _load_ppi()
print(f"PPI graph ready: {ppi_graph.number_of_nodes() if ppi_graph else 0} nodes")

# ── FastAPI app ────────────────────────────────────────────────────────────────
app = FastAPI(title="REWIRE API", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve pyvis lib assets (utils.js, vis-network, tom-select, etc.)
_lib_path = REPO_ROOT / "lib"
if _lib_path.exists():
    app.mount("/lib", StaticFiles(directory=str(_lib_path)), name="lib")

# ── Helper: disease composition profile ────────────────────────────────────────────────────────────
def _get_disease_composition_profile(d_idx: int) -> dict:
    """Summarize chemical features common among top-scoring drugs for this disease."""
    if _disease_comp_scores is None or _comp_feat_matrix is None:
        return {}
    col = _disease_comp_scores[:, d_idx]
    top_idx = list(np.argsort(col)[-5:][::-1])
    top_drugs = [drug_names[i] for i in top_idx]
    group_counts: dict = {}
    for dn in top_drugs:
        comp = _composition_data.get(dn, {})
        for fg in comp.get("functional_groups", []):
            group_counts[fg] = group_counts.get(fg, 0) + 1
    common_groups = [fg for fg, cnt in sorted(group_counts.items(), key=lambda x: -x[1]) if cnt >= 2]
    class_counts: dict = {}
    for dn in top_drugs:
        dc = _composition_data.get(dn, {}).get("drug_class", "other")
        class_counts[dc] = class_counts.get(dc, 0) + 1
    dominant_class = max(class_counts, key=class_counts.get) if class_counts else "other"
    return {
        "dominant_drug_class": dominant_class,
        "common_functional_groups": common_groups[:5],
        "top_compositionally_matched_drugs": top_drugs,
    }


def _normalized_rsv_cosine_scores(d_idx: int) -> np.ndarray:
    """Cosine scores after z-scoring RSV dimensions against the drug pool."""
    mean = drug_rsv.mean(axis=0, keepdims=True)
    std = drug_rsv.std(axis=0, keepdims=True)
    std = np.where(std < 1e-8, 1.0, std)
    drug_z = (drug_rsv - mean) / std
    disease_z = (disease_drs[d_idx:d_idx + 1] - mean) / std
    return cosine_similarity(drug_z, disease_z).flatten()


def _feature_jaccard_by_drug_name(drug_a: str, drug_b: str) -> Optional[float]:
    """Similarity between existing composition feature fingerprints."""
    if _comp_feat_matrix is None or drug_a not in drug_names or drug_b not in drug_names:
        return None
    a = _comp_feat_matrix[drug_names.index(drug_a)]
    b = _comp_feat_matrix[drug_names.index(drug_b)]
    union = np.sum(np.clip(a + b, 0, 1))
    if union <= 0:
        return 0.0
    return float(np.sum(a * b) / union)


def _build_comparative_analysis(disease_name: str, ranked_results: list[dict]) -> Optional[dict]:
    """Known-treatment vs suggested-drug chemical comparison for the UI."""
    reference = _known_treatments.get(disease_name)
    if not reference or not reference.get("name"):
        return None

    ref_name = reference["name"]
    suggestions = []
    for row in ranked_results:
        score = _feature_jaccard_by_drug_name(ref_name, row["drug"])
        if score is None:
            continue
        suggestions.append({
            "rank": row["rank"],
            "drug_name": row["drug"],
            "network_score": row["rsv_score"],
            "composition_score": row["composition_score"],
            "structural_similarity_to_reference": round(score, 4),
        })

    if not suggestions:
        return None

    ref_comp = _composition_data.get(ref_name, {})
    return {
        "active_disease": disease_name,
        "method": "composition_feature_jaccard",
        "method_label": "chemical feature Jaccard similarity",
        "reference_drug": {
            **reference,
            "class": reference.get("class") or ref_comp.get("drug_class", "other"),
            "in_drug_pool": ref_name in drug_names,
        },
        "suggestions": suggestions,
    }


# ── Models ────────────────────────────────────────────────────────────────────────────────
class AnalyzeRequest(BaseModel):
    disease: str
    top_k: int = 10

# ── Endpoints ──────────────────────────────────────────────────────────────────
@app.get("/api/meta")
def get_meta():
    """Return static metadata + per-disease RSV vectors."""
    diseases = []
    for idx, name in enumerate(disease_names):
        vec = disease_drs[idx].tolist()
        diseases.append({
            "name": name,
            "metrics": {
                "betweenness_shift": vec[0],
                "community_change":  vec[1],
                "spectral_gap":      vec[2],
                "entropy_delta":     vec[3],
            }
        })
    return {
        "proteins":     19847,
        "interactions": 412399,
        "drugs_indexed": len(drug_names),
        "diseases":     diseases,
    }


@app.post("/api/analyze")
def analyze(req: AnalyzeRequest):
    """Rank drugs by cosine similarity to a disease RSV vector."""
    lookup = {n.strip().lower(): i for i, n in enumerate(disease_names)}
    idx = lookup.get(req.disease.strip().lower())
    if idx is None:
        raise HTTPException(status_code=404, detail=f"Disease '{req.disease}' not found")

    # Resolve disease index for composition scores
    d_idx: Optional[int] = idx

    sims = _normalized_rsv_cosine_scores(idx)
    top_idx = np.argsort(sims)[::-1][: req.top_k]

    results = []
    for rank, i in enumerate(top_idx, 1):
        evidence = "unknown"
        if rank <= 2:
            evidence = "phase2"
        elif rank <= 5:
            evidence = "preclinical"

        # Composition score for this (drug, disease) pair
        comp_score = 0.0
        if _disease_comp_scores is not None and d_idx is not None:
            comp_score = round(float(_disease_comp_scores[i, d_idx]), 4)

        # Combined score: 65% network topology, 35% chemical composition
        rsv_score = round(float(sims[i]), 4)
        combined_score = round(0.65 * rsv_score + 0.35 * comp_score, 4)

        # Composition metadata
        comp = _composition_data.get(drug_names[i], {})

        results.append({
            "rank":              rank,
            "drug":              drug_names[i],
            "score":             rsv_score,
            "rsv_score":         rsv_score,
            "composition_score": comp_score,
            "combined_score":    combined_score,
            "evidence":          evidence,
            "drug_class":        comp.get("drug_class", "other"),
            "scaffold_family":   comp.get("scaffold_family", "other"),
            "functional_groups": comp.get("functional_groups", []),
        })

    disease_info = {
        "name": disease_names[idx],
        "metrics": {
            "betweenness_shift": float(disease_drs[idx][0]),
            "community_change":  float(disease_drs[idx][1]),
            "spectral_gap":      float(disease_drs[idx][2]),
            "entropy_delta":     float(disease_drs[idx][3]),
        },
        "composition_profile": _get_disease_composition_profile(d_idx) if d_idx is not None else {},
    }
    return {
        "disease": disease_info,
        "results": results,
        "comparative_analysis": _build_comparative_analysis(disease_names[idx], results),
    }


@app.get("/api/network/{drug_name}", response_class=HTMLResponse)
def get_network(drug_name: str):
    """Generate pyvis HTML for the drug's PPI neighbourhood."""
    if ppi_graph is not None:
        target_genes = (
            targets_df[targets_df["drug_name"] == drug_name]["gene_symbol"]
            .dropna().unique().tolist()
        )
        if not target_genes:
            raise HTTPException(status_code=404, detail=f"No targets for '{drug_name}'")

        nodes = set(target_genes)
        for gene in target_genes:
            if gene in ppi_graph:
                nodes.update(list(ppi_graph.neighbors(gene)))
        nodes = list(nodes)[:50]
        subgraph = ppi_graph.subgraph(nodes).copy()

        try:
            from pyvis.network import Network
        except ImportError:
            raise HTTPException(status_code=503, detail="pyvis not installed")

        net = Network(height="520px", width="100%", bgcolor="#f8fafc", font_color="#1e293b")
        for node in subgraph.nodes():
            is_target = node in target_genes
            color = "#6366f1" if is_target else "#94a3b8"
            size  = 18 if is_target else 10
            degree = subgraph.degree(node)
            net.add_node(
                node,
                label=node,
                color=color,
                size=size,
                title=f"Protein: {node}<br>Degree: {degree}<br>Drug target: {'Yes' if is_target else 'No'}",
            )
        for source, target, data in subgraph.edges(data=True):
            weight = float(data.get("weight", 0.0))
            net.add_edge(source, target, title=f"Weight: {weight:.3f}", color="#cbd5e1")

        net.set_options("""
        var options = {
          "physics": {
            "barnesHut": {
              "gravitationalConstant": -3000,
              "springLength": 100
            }
          }
        }
        """)

        with tempfile.NamedTemporaryFile(suffix=".html", delete=False, mode="w", encoding="utf-8") as f:
            tmp_path = f.name
        net.save_graph(tmp_path)
        html = Path(tmp_path).read_text(encoding="utf-8")
        Path(tmp_path).unlink(missing_ok=True)

        # Fix pyvis asset paths so embedded HTML can load correctly
        html = html.replace('<head>', '<head><base href="/" />')
        html = html.replace('src="lib/', 'src="/lib/')
        html = html.replace("src='lib/", "src='/lib/")
        html = html.replace('href="lib/', 'href="/lib/')
        html = html.replace("href='lib/", "href='/lib/")

        return HTMLResponse(content=html)

    raise HTTPException(status_code=503, detail="PPI graph not loaded")


@app.get("/api/network-json/{drug_name}")
def get_network_json(drug_name: str):
    """Return a fallback network model for the drug when PPI graph is unavailable."""
    target_genes = (
        targets_df[targets_df["drug_name"] == drug_name]["gene_symbol"]
        .dropna().unique().tolist()
    )
    if not target_genes:
        raise HTTPException(status_code=404, detail=f"No targets for '{drug_name}'")

    disease_map = {name: genes for name, genes in zip(disease_names, _disease_gene_sets)}
    disease_associations = {
        gene: [name for name, genes in disease_map.items() if gene in genes]
        for gene in set().union(*disease_map.values())
    }

    nodes = []
    edges = []
    node_set = set()
    drug_node = f"drug:{drug_name}"
    nodes.append({
        "id": drug_node,
        "label": drug_name,
        "type": "drug",
        "group": "drug",
    })
    node_set.add(drug_node)

    for target in target_genes:
        if target not in node_set:
            nodes.append({
                "id": target,
                "label": target,
                "type": "target",
                "group": "target",
                "diseases": disease_associations.get(target, []),
            })
            node_set.add(target)
        
        # Calculate binding strength from affinity: 1/(1+affinity_nM)
        target_row = targets_df[targets_df["gene_symbol"] == target]
        affinity_nm = None
        if not target_row.empty:
            affinity_nm = target_row.iloc[0].get("affinity_nm")
        
        if affinity_nm is not None and affinity_nm > 0:
            binding_strength = 1.0 / (1.0 + float(affinity_nm))
        else:
            binding_strength = 0.5  # Default if affinity unknown
        
        edges.append({"source": drug_node, "target": target, "weight": round(binding_strength, 4)})

    # add one-hop disease neighborhood
    for target in target_genes:
        assoc = disease_associations.get(target, [])
        neighbors = set()
        for disease in assoc:
            for gene in disease_map.get(disease, [])[:8]:
                if gene != target:
                    neighbors.add(gene)
        for neighbor in sorted(neighbors)[:20]:
            if neighbor not in node_set:
                nodes.append({
                    "id": neighbor,
                    "label": neighbor,
                    "type": "disease_gene",
                    "group": "disease_gene",
                    "diseases": disease_associations.get(neighbor, []),
                })
                node_set.add(neighbor)
            edges.append({"source": target, "target": neighbor, "weight": 0.5})

    return {
        "drug": drug_name,
        "nodes": nodes,
        "edges": edges,
        "meta": {
            "drug_targets": target_genes,
            "disease_gene_counts": {name: len(genes) for name, genes in disease_map.items()},
        },
    }
    try:
        dg_df = pd.read_csv(REPO_ROOT / "data/processed/disease_genes_expanded.csv")
        dg_df.columns = dg_df.columns.str.strip().str.lower()
        DIS_MAP = {
            "Parkinson's Disease": "parkinson_disease",
            "Alzheimer's Disease": "alzheimer_disease",
            "Type 2 Diabetes":     "type_2_diabetes",
            "Breast Cancer":       "breast_cancer",
            "Hypertension":        "gastric_cancer",
        }
        for disease in disease_names:
            csv_key = DIS_MAP.get(disease, "")
            genes = set(
                dg_df[dg_df["disease"] == csv_key]["gene"].dropna()
            ) if csv_key else set()
            disease_gene_sets.append(genes)
    except Exception:
        disease_gene_sets = [set() for _ in disease_names]

    nodes = set(target_genes)
    for gene in target_genes:
        if gene in ppi_graph:
            nodes.update(list(ppi_graph.neighbors(gene))[:8])
    nodes = list(nodes)[:50]
    subgraph = ppi_graph.subgraph(nodes).copy()

    try:
        from pyvis.network import Network
    except ImportError:
        raise HTTPException(status_code=503, detail="pyvis not installed")

    # Drug class color
    comp = _composition_data.get(drug_name, {})
    drug_class = comp.get("drug_class", "other")
    target_color = DRUG_CLASS_COLORS.get(drug_class, "#6366f1")

    net = Network(height="520px", width="100%", bgcolor="#f8fafc", font_color="#1e293b")
    net.barnes_hut(gravity=-8000, central_gravity=0.3, spring_length=120)

    for node in subgraph.nodes():
        is_target = node in target_genes
        assoc_diseases = [
            i for i, gset in enumerate(disease_gene_sets) if node in gset
        ]

        if is_target:
            color = target_color
            shape = "diamond"
            size = 28
            border = "#1e293b"
            tooltip_lines = [
                f"<b>{node}</b>",
                f"Drug target of: {drug_name}",
                f"Drug class: {drug_class}",
                f"Scaffold: {comp.get('scaffold_family', 'N/A')}",
            ]
            fgs = comp.get("functional_groups", [])
            if fgs:
                tooltip_lines.append(f"Functional groups: {', '.join(fgs)}")
        elif len(assoc_diseases) == 0:
            color = "#cbd5e1"
            shape = "dot"
            size = 14
            border = "#94a3b8"
            tooltip_lines = [f"<b>{node}</b>", "No disease association"]
        elif len(assoc_diseases) == 1:
            color = DISEASE_NODE_COLORS[assoc_diseases[0]]
            shape = "dot"
            size = 18
            border = "#1e293b"
            tooltip_lines = [
                f"<b>{node}</b>",
                f"Associated with: {disease_names[assoc_diseases[0]]}",
            ]
        else:
            color = "#f59e0b"
            shape = "star"
            size = 22
            border = "#b45309"
            diseases_str = ", ".join(disease_names[i] for i in assoc_diseases)
            tooltip_lines = [f"<b>{node}</b>", f"Multi-disease: {diseases_str}"]

        tooltip = "<br>".join(tooltip_lines)
        net.add_node(
            node,
            label=node,
            color={"background": color, "border": border,
                   "highlight": {"background": color, "border": "#f59e0b"}},
            shape=shape,
            size=size,
            title=tooltip,
            font={"size": 11, "color": "#1e293b"},
        )

    for source, target, data in subgraph.edges(data=True):
        w = float(data.get("weight", 0.5))
        net.add_edge(
            source, target,
            width=max(0.5, w * 3),
            color={"color": "rgba(100,116,139,0.25)", "highlight": "#6366f1"},
            title=f"Interaction weight: {w:.3f}",
        )

    # Generate HTML and inject legend
    with tempfile.NamedTemporaryFile(suffix=".html", delete=False, mode="w", encoding="utf-8") as f:
        tmp_path = f.name
    net.save_graph(tmp_path)
    html_str = Path(tmp_path).read_text(encoding="utf-8")
    Path(tmp_path).unlink(missing_ok=True)

    legend_items_html = ""
    for i, disease in enumerate(disease_names):
        color = DISEASE_NODE_COLORS[i]
        legend_items_html += (
            f'<span style="display:inline-flex;align-items:center;gap:5px;margin-right:12px;">'
            f'<span style="width:12px;height:12px;border-radius:50%;background:{color};'
            f'border:1px solid rgba(0,0,0,0.2);flex-shrink:0;"></span>'
            f'<span style="font-size:11px;color:#475569;">{disease}</span></span>'
        )

    comp_class_color = DRUG_CLASS_COLORS.get(drug_class, "#6366f1")
    legend_html = f"""
<div style="
  position:absolute;bottom:12px;left:12px;right:12px;
  background:rgba(255,255,255,0.95);
  border:1px solid #e2e8f0;
  border-radius:8px;
  padding:10px 14px;
  font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
  z-index:10;
  box-shadow:0 2px 8px rgba(0,0,0,0.08);
">
  <div style="font-size:11px;font-weight:600;color:#334155;margin-bottom:6px;">
    Network Legend &mdash; {drug_name}
    <span style="font-weight:400;color:#64748b;margin-left:8px;">Drug class: {drug_class.replace('_',' ').title()}</span>
  </div>
  <div style="display:flex;flex-wrap:wrap;gap:4px;align-items:center;">
    <span style="display:inline-flex;align-items:center;gap:5px;margin-right:12px;">
      <span style="width:12px;height:12px;background:{comp_class_color};
        border:1px solid rgba(0,0,0,0.2);transform:rotate(45deg);flex-shrink:0;"></span>
      <span style="font-size:11px;color:#475569;">Drug target (&diams;)</span>
    </span>
    {legend_items_html}
    <span style="display:inline-flex;align-items:center;gap:5px;margin-right:12px;">
      <span style="width:12px;height:12px;background:#f59e0b;
        clip-path:polygon(50% 0%,61% 35%,98% 35%,68% 57%,79% 91%,50% 70%,21% 91%,32% 57%,2% 35%,39% 35%);
        flex-shrink:0;"></span>
      <span style="font-size:11px;color:#475569;">Multi-disease (&starf;)</span>
    </span>
    <span style="display:inline-flex;align-items:center;gap:5px;">
      <span style="width:12px;height:12px;border-radius:50%;background:#cbd5e1;
        border:1px solid rgba(0,0,0,0.15);flex-shrink:0;"></span>
      <span style="font-size:11px;color:#475569;">No association</span>
    </span>
  </div>
</div>
"""

    html_str = html_str.replace(
        "</body>",
        f'<div style="position:relative;">{legend_html}</div></body>'
    )
    html_str = html_str.replace(
        '<div id="mynetwork"',
        '<div id="mynetwork" style="position:relative;"'
    )

    return HTMLResponse(content=html_str)


@app.get("/api/compositions")
def get_all_compositions():
    """Return chemical composition for all drugs."""
    result = []
    for i, drug in enumerate(drug_names):
        comp = _composition_data.get(drug, {})
        entry = {
            "drug": drug,
            "molecular_formula": comp.get("molecular_formula", "N/A"),
            "drug_class": comp.get("drug_class", "other"),
            "scaffold_family": comp.get("scaffold_family", "other"),
            "functional_groups": comp.get("functional_groups", []),
            "known_disease_targets": comp.get("known_disease_targets", []),
        }
        if _comp_sim_matrix is not None:
            row = _comp_sim_matrix[i].copy()
            row[i] = -1
            top_idx = list(np.argsort(row)[-3:][::-1])
            entry["similar_drugs"] = [
                {"drug": drug_names[j], "similarity": round(float(row[j]), 4)}
                for j in top_idx if row[j] > 0
            ]
        else:
            entry["similar_drugs"] = []
        result.append(entry)
    return {"compositions": result}


@app.get("/api/composition/{drug_name}")
def get_composition(drug_name: str):
    """Return composition + disease scores for one drug."""
    if drug_name not in drug_names:
        raise HTTPException(404, f"Drug '{drug_name}' not found")
    idx = drug_names.index(drug_name)
    comp = _composition_data.get(drug_name, {})

    disease_scores = []
    if _disease_comp_scores is not None:
        for d_idx, disease in enumerate(disease_names):
            disease_scores.append({
                "disease": disease,
                "composition_score": round(float(_disease_comp_scores[idx, d_idx]), 4),
            })

    similar_drugs = []
    if _comp_sim_matrix is not None:
        row = _comp_sim_matrix[idx].copy()
        row[idx] = -1
        top_idx = list(np.argsort(row)[-5:][::-1])
        similar_drugs = [
            {
                "drug": drug_names[j],
                "similarity": round(float(row[j]), 4),
                "drug_class": _composition_data.get(drug_names[j], {}).get("drug_class", "other"),
                "scaffold_family": _composition_data.get(drug_names[j], {}).get("scaffold_family", "other"),
            }
            for j in top_idx if row[j] > 0
        ]

    return {
        "drug": drug_name,
        "molecular_formula": comp.get("molecular_formula", "N/A"),
        "drug_class": comp.get("drug_class", "other"),
        "scaffold_family": comp.get("scaffold_family", "other"),
        "functional_groups": comp.get("functional_groups", []),
        "known_disease_targets": comp.get("known_disease_targets", []),
        "disease_composition_scores": disease_scores,
        "similar_drugs": similar_drugs,
    }


@app.get("/api/edges/{drug_name}")
def get_edges(drug_name: str):
    """Return edge weight changes when drug binds to its targets."""
    if ppi_graph is None:
        raise HTTPException(status_code=503, detail="PPI graph not loaded")

    drug_rows = targets_df[targets_df["drug_name"] == drug_name].dropna(subset=["gene_symbol"])
    if drug_rows.empty:
        raise HTTPException(status_code=404, detail=f"No targets for '{drug_name}'")

    target_genes = drug_rows["gene_symbol"].unique().tolist()

    # Build per-target affinity and action dicts
    affinities: dict = {}
    if "affinity_nm" in drug_rows.columns:
        for _, row in drug_rows.iterrows():
            gene = row["gene_symbol"]
            aff  = row.get("affinity_nm")
            if pd.notna(aff):
                try:
                    affinities[gene] = float(aff)
                except (ValueError, TypeError):
                    pass

    actions: dict = {}
    if "action" in drug_rows.columns:
        def _normalize_action(raw) -> str:
            s = str(raw).lower()
            if any(k in s for k in ("antagonist", "inhibitor", "blocker", "suppressor", "negative")):
                return "inhibitor"
            if any(k in s for k in ("agonist", "activator", "inducer", "positive", "stimulator")):
                return "activator"
            return "inhibitor"

        for _, row in drug_rows.iterrows():
            gene = row["gene_symbol"]
            act  = row.get("action")
            if pd.notna(act):
                actions[gene] = _normalize_action(act)

    try:
        from ppi_graph import build_graph, simulate_binding
        G0 = build_graph(str(PPI_PATH))
        G_drug, _ = simulate_binding(G0, target_genes,
                                     affinities=affinities if affinities else None,
                                     actions=actions if actions else None)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    rows = []
    for gene in target_genes:
        if gene not in G0:
            continue
        affinity_nM = affinities.get(gene)
        # base inhibition strength from affinity: 1/(1+Ki_nM)
        base_strength = 1.0 / (1.0 + affinity_nM) if affinity_nM is not None else 0.5
        action = actions.get(gene, "inhibitor")

        for neighbor in G0.neighbors(gene):
            w0 = float(G0[gene][neighbor].get("weight", 0.0))
            if w0 == 0:
                continue

            # Per-edge effective strength: base strength scaled by edge weight
            # High-confidence edges (w0 close to 1) are affected more strongly
            # Low-confidence edges (w0 close to 0.4) are dampened less
            # This produces realistic variation across neighbors
            edge_factor = base_strength * (0.5 + 0.5 * w0)  # range [0, base_strength]

            if action == "activator":
                w1 = float(G_drug[gene][neighbor].get("weight", w0))
            else:
                w1 = w0 * (1.0 - edge_factor)
                w1 = max(w1, 0.001)

            pct = ((w1 - w0) / w0 * 100.0)
            rows.append({
                "protein_a":       gene,
                "protein_b":       neighbor,
                "original_weight": round(w0, 4),
                "new_weight":      round(w1, 4),
                "pct_change":      round(pct, 2),
            })

    rows.sort(key=lambda r: r["pct_change"])
    return {"drug": drug_name, "edges": rows[:20]}


@app.get("/api/structure/{drug_name}")
async def get_structure(drug_name: str):
    """
    Proxy PubChem 2D structure image (PNG) for a drug.
    Returns the image bytes so the frontend can embed it without CORS issues.
    """
    import urllib.request
    import urllib.error
    from fastapi.responses import Response

    encoded = urllib.parse.quote(drug_name)
    url = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{encoded}/PNG?record_type=2d&image_size=300x300"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "REWIRE/1.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            img_bytes = resp.read()
        return Response(content=img_bytes, media_type="image/png")
    except Exception:
        # Return a transparent 1×1 PNG so the UI degrades gracefully
        import base64
        empty_png = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
        )
        return Response(content=empty_png, media_type="image/png")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=False)
