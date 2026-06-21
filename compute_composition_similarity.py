#!/usr/bin/env python3
"""
compute_composition_similarity.py
Builds drug composition feature vectors and similarity matrices.
Outputs:
  - composition_feature_matrix.npy  (50 x F) binary feature matrix
  - composition_similarity_matrix.npy  (50 x 50) pairwise Jaccard similarity
  - disease_composition_scores.npy  (50 x D) drug-disease composition score
  - composition_feature_names.txt   F feature names
"""

import numpy as np
import pandas as pd
from pathlib import Path

REPO_ROOT = Path(__file__).parent

# ── Load data ──────────────────────────────────────────────────────────────
comp_df = pd.read_csv(REPO_ROOT / "drug_chemical_compositions.csv")
drug_targets_df = pd.read_csv(REPO_ROOT / "data/processed/canonical_drug_targets.csv")
disease_genes_df = pd.read_csv(REPO_ROOT / "data/processed/disease_genes_expanded.csv")

with open(REPO_ROOT / "drug_names.txt") as f:
    drug_names = [l.strip() for l in f if l.strip()]
with open(REPO_ROOT / "disease_names.txt") as f:
    disease_names = [l.strip() for l in f if l.strip()]

print(f"Loaded {len(drug_names)} drugs, {len(disease_names)} diseases")
print(f"Disease gene CSV columns: {list(disease_genes_df.columns)}")

# ── Map friendly disease names → CSV keys ─────────────────────────────────
# disease_genes_expanded.csv uses underscored lowercase keys like parkinson_disease
# disease_names.txt uses friendly names like "Parkinson's Disease"
DISEASE_NAME_MAP = {
    "Parkinson's Disease":  "parkinson_disease",
    "Alzheimer's Disease":  "alzheimer_disease",
    "Type 2 Diabetes":      "type_2_diabetes",
    "Breast Cancer":        "breast_cancer",
    "Hypertension":         "hypertension",
    "Leukemia":             "chronic_myeloid_leukemia",
    "Rheumatoid Arthritis": "rheumatoid_arthritis",
    "Crohn's Disease":      "crohn_disease",
}

# ── Build feature vocabulary ────────────────────────────────────────────────
FUNCTIONAL_GROUPS = [
    "hydroxyl", "amine", "carboxyl", "ester", "amide", "ketone",
    "halogen", "nitro", "sulfide", "sulfonyl", "phosphate", "methoxy", "phenyl", "heterocycle"
]

DRUG_CLASSES = [
    "kinase_inhibitor", "dopamine_agent", "cholinesterase_inhibitor", "immunomodulator",
    "antimetabolite", "anti_inflammatory", "mtor_inhibitor", "proteasome_inhibitor", "other"
]

SCAFFOLD_FAMILIES = [
    "benzimidazole", "quinoline", "pyrimidine", "indole", "piperidine",
    "steroid", "benzene", "purine", "other"
]

all_features = FUNCTIONAL_GROUPS + DRUG_CLASSES + SCAFFOLD_FAMILIES
F = len(all_features)
feat_idx = {f: i for i, f in enumerate(all_features)}

print(f"Feature vocabulary size: {F}")

# ── Build binary feature matrix (N_drugs x F) ─────────────────────────────
N = len(drug_names)
feature_matrix = np.zeros((N, F), dtype=np.float32)

for i, drug in enumerate(drug_names):
    row = comp_df[comp_df["drug_name"] == drug]
    if row.empty:
        print(f"  WARNING: no composition data for '{drug}'")
        continue
    row = row.iloc[0]

    # functional groups
    if pd.notna(row.get("functional_groups", "")):
        for fg in str(row["functional_groups"]).split("|"):
            fg = fg.strip()
            if fg in feat_idx:
                feature_matrix[i, feat_idx[fg]] = 1.0

    # drug class
    dc = str(row.get("drug_class", "other")).strip()
    if dc in feat_idx:
        feature_matrix[i, feat_idx[dc]] = 1.0

    # scaffold family
    sf = str(row.get("scaffold_family", "other")).strip()
    if sf in feat_idx:
        feature_matrix[i, feat_idx[sf]] = 1.0

print(f"Feature matrix built: {feature_matrix.shape}, non-zero drugs: {(feature_matrix.sum(axis=1) > 0).sum()}")


# ── Pairwise Jaccard similarity (50 x 50) ─────────────────────────────────
def jaccard(a, b):
    """Jaccard similarity between two binary vectors."""
    inter = np.sum(a * b)
    union = np.sum(np.clip(a + b, 0, 1))
    return float(inter / union) if union > 0 else 0.0


sim_matrix = np.zeros((N, N), dtype=np.float32)
for i in range(N):
    for j in range(N):
        sim_matrix[i, j] = jaccard(feature_matrix[i], feature_matrix[j])

print(f"Similarity matrix built: {sim_matrix.shape}")

# ── Disease–composition score (50 x 5) ────────────────────────────────────
D = len(disease_names)
disease_comp_scores = np.zeros((N, D), dtype=np.float32)

# normalise column names
drug_targets_df.columns = drug_targets_df.columns.str.strip().str.lower()
disease_genes_df.columns = disease_genes_df.columns.str.strip().str.lower()

# disease_genes_expanded uses "disease" and "gene" columns
dis_col  = "disease"
gene_dis_col = "gene"
drug_name_col = "drug_name"
gene_drug_col = "gene_symbol"

for d_idx, disease in enumerate(disease_names):
    csv_key = DISEASE_NAME_MAP.get(disease)
    if csv_key:
        d_genes = set(
            disease_genes_df[disease_genes_df[dis_col] == csv_key][gene_dis_col].dropna()
        )
    else:
        d_genes = set()

    # drugs that target at least one disease gene
    relevant_drug_names = set(
        drug_targets_df[drug_targets_df[gene_drug_col].isin(d_genes)][drug_name_col].dropna()
    )
    relevant_drug_indices = [
        i for i, dn in enumerate(drug_names) if dn in relevant_drug_names
    ]

    if not relevant_drug_indices:
        print(f"  No direct targets for '{disease}' (csv_key={csv_key}), using RSV fallback")
        rsv_matrix = np.load(REPO_ROOT / "drug_rsv_matrix.npy")
        disease_drs = np.load(REPO_ROOT / "disease_drs.npy")
        from sklearn.metrics.pairwise import cosine_similarity as cs
        scores = cs(rsv_matrix, disease_drs[d_idx:d_idx+1]).flatten()
        relevant_drug_indices = list(np.argsort(scores)[-5:])
    else:
        print(f"  Disease '{disease}': {len(relevant_drug_indices)} relevant drugs via gene overlap -> {list(relevant_drug_names)}")

    for q_idx in range(N):
        if relevant_drug_indices:
            disease_comp_scores[q_idx, d_idx] = max(
                jaccard(feature_matrix[q_idx], feature_matrix[r_idx])
                for r_idx in relevant_drug_indices
            )

print(f"Disease composition scores built: {disease_comp_scores.shape}")

# ── Save outputs ────────────────────────────────────────────────────────────
np.save(REPO_ROOT / "composition_feature_matrix.npy", feature_matrix)
np.save(REPO_ROOT / "composition_similarity_matrix.npy", sim_matrix)
np.save(REPO_ROOT / "disease_composition_scores.npy", disease_comp_scores)

with open(REPO_ROOT / "composition_feature_names.txt", "w") as f:
    f.write("\n".join(all_features))

print(f"\nSaved feature matrix:              {feature_matrix.shape}")
print(f"Saved similarity matrix:           {sim_matrix.shape}")
print(f"Saved disease composition scores:  {disease_comp_scores.shape}")
print("Done.")
