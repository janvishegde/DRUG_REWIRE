"""
GAT Model Training & Inference for REWIRE
Person A's responsibility — skeleton provided for quick iteration

This file trains a Graph Attention Network on drug-disease pairs and exports final_model.pt
"""

import json
import pickle
from pathlib import Path
from typing import Optional, Tuple

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from sklearn.metrics import roc_auc_score, ndcg_score
from torch.optim import Adam
from torch_geometric.data import Data, DataLoader
from torch_geometric.nn import GATConv, global_mean_pool

# ───────────────────────────────────────────────────────────────────────────────
# CONFIGURATION
# ───────────────────────────────────────────────────────────────────────────────

REPO_ROOT = Path(__file__).resolve().parent
PAIRS_CSV = REPO_ROOT / "pairs.csv"
FINAL_MODEL_PATH = REPO_ROOT / "final_model.pt"
EVAL_METRICS_PATH = REPO_ROOT / "eval_metrics.json"

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
HIDDEN_DIM = 32
NUM_HEADS = 4
EPOCHS = 50
BATCH_SIZE = 32
LR = 1e-3
DROPOUT = 0.2

print(f"🚀 Using device: {DEVICE}")

# ───────────────────────────────────────────────────────────────────────────────
# DATA LOADING
# ───────────────────────────────────────────────────────────────────────────────

def load_pairs_csv() -> pd.DataFrame:
    """Load pairs.csv (must be created by Person A kickoff)"""
    if not PAIRS_CSV.exists():
        raise FileNotFoundError(
            f"{PAIRS_CSV} not found. "
            "Person A must assemble this from DrugBank/RepoDB first."
        )
    df = pd.read_csv(PAIRS_CSV)
    print(f"✓ Loaded {len(df)} pairs from {PAIRS_CSV}")
    print(f"  Columns: {df.columns.tolist()}")
    return df


def load_rsv_matrix() -> np.ndarray:
    """Load pre-computed drug RSV vectors (16,201 → 50 drugs, 4D each)"""
    rsv_path = REPO_ROOT / "drug_rsv_matrix.npy"
    if not rsv_path.exists():
        raise FileNotFoundError(f"{rsv_path} not found")
    rsv = np.load(rsv_path).astype(np.float32)
    print(f"✓ Loaded RSV matrix: shape {rsv.shape}")
    return rsv


def load_drs_matrix() -> np.ndarray:
    """Load pre-computed disease DRS vectors"""
    drs_path = REPO_ROOT / "disease_drs.npy"
    if not drs_path.exists():
        raise FileNotFoundError(f"{drs_path} not found")
    drs = np.load(drs_path).astype(np.float32)
    print(f"✓ Loaded DRS matrix: shape {drs.shape}")
    return drs


def create_torch_geometric_graph(
    pairs_df: pd.DataFrame, drug_rsv: np.ndarray, disease_drs: np.ndarray
) -> Tuple[Data, dict, dict]:
    """
    Convert (drug, disease, label) pairs into a torch_geometric Data object.
    Assumes pairs_df has columns: drug_idx, disease_idx, label
    """
    # Extract indices and labels
    drug_indices = pairs_df["drug_idx"].values
    disease_indices = pairs_df["disease_idx"].values
    labels = pairs_df["label"].values.astype(np.float32)

    num_drugs = drug_rsv.shape[0]
    num_diseases = disease_drs.shape[0]
    num_nodes = num_drugs + num_diseases

    # Create node features: concatenate RSV + DRS
    x = np.vstack([drug_rsv, disease_drs]).astype(np.float32)

    # Create edges: (drug, disease) pairs
    edge_index = np.array([drug_indices, num_drugs + disease_indices])
    edge_index = torch.LongTensor(edge_index)

    # Node features
    x = torch.FloatTensor(x)

    # Labels for edges
    y = torch.FloatTensor(labels)

    graph = Data(x=x, edge_index=edge_index, y=y, num_nodes=num_nodes)

    idx_map = {
        "drug_idx_map": {i: drug_indices[i] for i in range(len(drug_indices))},
        "disease_idx_map": {i: disease_indices[i] for i in range(len(disease_indices))},
    }

    return graph, idx_map, {"num_drugs": num_drugs, "num_diseases": num_diseases}


# ───────────────────────────────────────────────────────────────────────────────
# GAT MODEL
# ───────────────────────────────────────────────────────────────────────────────

class REWIRE_GAT(torch.nn.Module):
    """Graph Attention Network for drug-disease ranking"""

    def __init__(
        self,
        in_channels: int,
        hidden_dim: int = 32,
        num_heads: int = 4,
        dropout: float = 0.2,
    ):
        super().__init__()
        self.conv1 = GATConv(in_channels, hidden_dim, heads=num_heads, dropout=dropout)
        self.conv2 = GATConv(hidden_dim * num_heads, hidden_dim, heads=1, dropout=dropout)
        self.out = torch.nn.Linear(hidden_dim, 1)

    def forward(self, x, edge_index):
        # First GAT layer with attention
        x = self.conv1(x, edge_index)
        x = F.elu(x)
        x = F.dropout(x, p=0.2, training=self.training)

        # Second GAT layer
        x = self.conv2(x, edge_index)
        x = F.elu(x)

        # Output layer
        x = self.out(x)
        return torch.sigmoid(x).squeeze(-1)


# ───────────────────────────────────────────────────────────────────────────────
# TRAINING
# ───────────────────────────────────────────────────────────────────────────────

def train_gat(graph: Data, model: torch.nn.Module, epochs: int = 50):
    """Train the GAT model on drug-disease pairs"""
    optimizer = Adam(model.parameters(), lr=LR)
    criterion = torch.nn.BCELoss()

    model.train()
    for epoch in range(epochs):
        optimizer.zero_grad()

        # Forward pass
        logits = model(graph.x, graph.edge_index)

        # Loss
        loss = criterion(logits, graph.y)

        # Backward
        loss.backward()
        optimizer.step()

        if (epoch + 1) % max(1, epochs // 10) == 0:
            print(f"  Epoch {epoch+1:3d}/{epochs} | Loss: {loss.item():.4f}")

    print(f"✓ Training complete")


def evaluate_gat(graph: Data, model: torch.nn.Module) -> dict:
    """Evaluate model on the same data (train set for now — proper validation set in v2)"""
    model.eval()
    with torch.no_grad():
        logits = model(graph.x, graph.edge_index)
    
    logits_np = logits.cpu().numpy()
    y_np = graph.y.cpu().numpy()

    auroc = roc_auc_score(y_np, logits_np)
    print(f"✓ AUROC: {auroc:.4f}")

    return {"auroc": float(auroc), "loss": "BCE"}


def save_model(model: torch.nn.Module, path: Path):
    """Save model to disk"""
    torch.save(model.state_dict(), path)
    print(f"✓ Model saved to {path}")


def load_model(path: Path, in_channels: int) -> torch.nn.Module:
    """Load model from disk"""
    if not path.exists():
        raise FileNotFoundError(f"Model not found at {path}")
    model = REWIRE_GAT(in_channels, HIDDEN_DIM, NUM_HEADS, DROPOUT)
    model.load_state_dict(torch.load(path, map_location=DEVICE))
    model.to(DEVICE)
    return model


# ───────────────────────────────────────────────────────────────────────────────
# MAIN TRAINING PIPELINE
# ───────────────────────────────────────────────────────────────────────────────

def main():
    """Train the GAT model end-to-end"""
    print("\n" + "="*60)
    print("REWIRE GAT Model Training")
    print("="*60)

    # 1. Load data
    print("\n📂 Loading data...")
    try:
        pairs_df = load_pairs_csv()
        drug_rsv = load_rsv_matrix()
        disease_drs = load_drs_matrix()
    except FileNotFoundError as e:
        print(f"❌ ERROR: {e}")
        return

    # 2. Create graph
    print("\n🔗 Building graph...")
    graph, idx_map, meta = create_torch_geometric_graph(pairs_df, drug_rsv, disease_drs)
    graph = graph.to(DEVICE)
    print(f"  Nodes: {graph.num_nodes}, Edges: {graph.num_edges}")
    print(f"  Drugs: {meta['num_drugs']}, Diseases: {meta['num_diseases']}")

    # 3. Initialize model
    print("\n🧠 Initializing GAT model...")
    in_channels = graph.x.shape[1]
    model = REWIRE_GAT(in_channels, HIDDEN_DIM, NUM_HEADS, DROPOUT).to(DEVICE)
    print(f"  Model: GAT(in={in_channels}, hidden={HIDDEN_DIM}, heads={NUM_HEADS})")
    print(f"  Parameters: {sum(p.numel() for p in model.parameters()):,}")

    # 4. Train
    print(f"\n⚙️  Training for {EPOCHS} epochs...")
    train_gat(graph, model, epochs=EPOCHS)

    # 5. Evaluate
    print("\n📊 Evaluating...")
    metrics = evaluate_gat(graph, model)

    # 6. Save
    print(f"\n💾 Saving model...")
    save_model(model, FINAL_MODEL_PATH)
    with open(EVAL_METRICS_PATH, "w") as f:
        json.dump(metrics, f, indent=2)
    print(f"✓ Metrics saved to {EVAL_METRICS_PATH}")

    # 7. Summary
    print("\n" + "="*60)
    print("Training Summary")
    print("="*60)
    print(f"Model saved: {FINAL_MODEL_PATH}")
    print(f"AUROC: {metrics['auroc']:.4f}")
    if metrics['auroc'] >= 0.70:
        print("✅ AUROC >= 0.70 — Ready for submission!")
    else:
        print("⚠️  AUROC < 0.70 — Will document as fallback to cosine-only baseline")
    print()


if __name__ == "__main__":
    main()
