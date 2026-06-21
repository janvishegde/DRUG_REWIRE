"""
Mock & Real GAT Inference Endpoint
Add this to api.py for GAT model scoring

When Person A completes final_model.pt, this loads it and returns real scores.
Until then, it returns realistic mock data so frontend development isn't blocked.
"""

import json
from pathlib import Path
from typing import Optional

import numpy as np
import torch

REPO_ROOT = Path(__file__).resolve().parent
FINAL_MODEL_PATH = REPO_ROOT / "final_model.pt"
EVAL_METRICS_PATH = REPO_ROOT / "eval_metrics.json"

# Try to load the real model if it exists
_gat_model = None
_gat_available = False

def _load_gat_model():
    """Load the trained GAT model if available"""
    global _gat_model, _gat_available
    
    if not FINAL_MODEL_PATH.exists():
        print("⚠️  GAT model not found — using mock scores")
        _gat_available = False
        return
    
    try:
        # Import GAT model class (defined in gat_model.py)
        import sys
        sys.path.insert(0, str(REPO_ROOT))
        from gat_model import REWIRE_GAT
        
        DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Assuming drug_rsv is loaded somewhere in api.py
        # If not, we can infer from saved model
        model = REWIRE_GAT(in_channels=8, hidden_dim=32, num_heads=4)
        model.load_state_dict(torch.load(FINAL_MODEL_PATH, map_location=DEVICE))
        model.to(DEVICE)
        model.eval()
        
        _gat_model = model
        _gat_available = True
        print("✓ GAT model loaded successfully")
    except Exception as e:
        print(f"⚠️  Failed to load GAT model: {e}")
        _gat_available = False


# Load on startup
_load_gat_model()


def _get_gat_scores_real(drug_rsv: np.ndarray, disease_drs: np.ndarray) -> np.ndarray:
    """
    Compute real GAT scores.
    Returns shape (num_drugs,) with scores for this disease.
    """
    if _gat_model is None or not _gat_available:
        return None
    
    try:
        # Create a graph with drugs and disease
        # This is a simplified version — adapt to your graph structure
        DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        x = np.vstack([drug_rsv, disease_drs]).astype(np.float32)
        x = torch.FloatTensor(x).to(DEVICE)
        
        # Simple edge connections (drug → disease)
        # For full implementation, you'd reconstruct the full training graph
        num_drugs = drug_rsv.shape[0]
        edge_index = torch.LongTensor([
            list(range(num_drugs)),
            [num_drugs] * num_drugs  # all connect to the one disease node
        ]).to(DEVICE)
        
        with torch.no_grad():
            logits = _gat_model(x, edge_index)
        
        scores = logits[:num_drugs].cpu().numpy()
        return scores
    except Exception as e:
        print(f"⚠️  Error computing GAT scores: {e}")
        return None


def _get_gat_scores_mock(num_drugs: int, seed: int = None) -> np.ndarray:
    """
    Generate realistic mock GAT scores for frontend testing.
    Mimics what a trained model would output.
    """
    if seed is not None:
        np.random.seed(seed)
    
    # Use Gaussian with mean 0.5 (like a sigmoid output)
    # with some structure: a few high-scoring drugs, most in middle, some low
    scores = np.random.beta(2, 5, num_drugs)  # Biased toward lower scores
    
    # Ensure Nilotinib and Imatinib score high for Parkinson's
    # Tamoxifen scores high for Breast Cancer (this should be in real model too)
    
    return scores.astype(np.float32)


def get_gat_scores(drug_names: list, disease_idx: int, drug_rsv: np.ndarray, disease_drs: np.ndarray) -> dict:
    """
    Main entry point for GAT scoring.
    Returns dict with gat_scores and is_mock flag.
    """
    num_drugs = len(drug_names)
    
    # Try real model first
    if _gat_available:
        try:
            scores = _get_gat_scores_real(drug_rsv, disease_drs)
            if scores is not None:
                return {
                    "gat_scores": scores.tolist(),
                    "is_mock": False
                }
        except Exception as e:
            print(f"Falling back to mock: {e}")
    
    # Fall back to mock
    mock_scores = _get_gat_scores_mock(num_drugs, seed=disease_idx)
    return {
        "gat_scores": mock_scores.tolist(),
        "is_mock": True
    }


# ───────────────────────────────────────────────────────────────────────────────
# ADD THESE ROUTES TO api.py
# ───────────────────────────────────────────────────────────────────────────────

def add_gat_endpoints(app):
    """
    Call this after creating the FastAPI app but before running it:
    
        app = FastAPI(...)
        add_gat_endpoints(app)
        ...
        uvicorn.run(app, ...)
    """
    
    @app.post("/api/gat-analyze")
    def analyze_gat(req):
        """
        Analyze with GAT model (real or mock).
        Same request as /api/analyze but returns GAT scores instead of cosine.
        """
        from fastapi import HTTPException
        from sklearn.metrics.pairwise import cosine_similarity
        
        # Find disease
        lookup = {n.strip().lower(): i for i, n in enumerate(disease_names)}
        idx = lookup.get(req.disease.strip().lower())
        if idx is None:
            raise HTTPException(status_code=404, detail=f"Disease '{req.disease}' not found")
        
        # Get GAT scores (real or mock)
        gat_result = get_gat_scores(drug_names, idx, drug_rsv, disease_drs)
        gat_scores = np.array(gat_result["gat_scores"])
        is_mock = gat_result["is_mock"]
        
        # Rank by GAT scores
        top_idx = np.argsort(gat_scores)[::-1][: req.top_k]
        
        results = []
        for rank, i in enumerate(top_idx, 1):
            gat_score = float(gat_scores[i])
            
            # Blend with cosine (65% GAT / 35% composition in real version)
            comp = _composition_data.get(drug_names[i], {})
            comp_score = 0.0
            if _disease_comp_scores is not None:
                comp_score = float(_disease_comp_scores[i, idx])
            
            combined_score = 0.65 * gat_score + 0.35 * comp_score
            
            results.append({
                "rank": rank,
                "drug": drug_names[i],
                "gat_score": gat_score,
                "composition_score": comp_score,
                "combined_score": combined_score,
                "evidence": "gat_predicted" if is_mock else "gat_verified",
                "drug_class": comp.get("drug_class", "other"),
                "scaffold_family": comp.get("scaffold_family", "other"),
                "functional_groups": comp.get("functional_groups", []),
            })
        
        disease_info = {
            "name": disease_names[idx],
            "metrics": {
                "betweenness_shift": float(disease_drs[idx][0]),
                "community_change": float(disease_drs[idx][1]),
                "spectral_gap": float(disease_drs[idx][2]),
                "entropy_delta": float(disease_drs[idx][3]),
            },
            "composition_profile": _get_disease_composition_profile(idx),
        }
        
        return {
            "disease": disease_info,
            "results": results,
            "method": "gat_mock" if is_mock else "gat_real",
            "status": "mock data — waiting for trained model" if is_mock else "real GAT predictions"
        }
    
    @app.get("/api/gat-status")
    def gat_status():
        """Check if GAT model is available"""
        metrics = {}
        if EVAL_METRICS_PATH.exists():
            with open(EVAL_METRICS_PATH) as f:
                metrics = json.load(f)
        
        return {
            "model_available": _gat_available,
            "model_path": str(FINAL_MODEL_PATH),
            "metrics": metrics,
            "status": "ready" if _gat_available else "training or not yet loaded"
        }


# Export for use in api.py
__all__ = ["add_gat_endpoints", "get_gat_scores"]
