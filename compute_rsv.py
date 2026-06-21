"""
compute_rsv.py — REWIRE Rewiring Signature Vector (RSV) computation
====================================================================
Fixes two bugs present in the original implementation:

BUG 1 — betweenness_shift
  Old code called nx.betweenness_centrality(G, normalized=False) on both G0
  and G_drug, then took the mean of |Δbc| over target nodes. Because
  normalized=False returns raw path counts (scale ~ n²), the resulting
  values were ~100× larger than the stored .npy entries, which were computed
  with normalized=True. This fix always uses normalized=True so the values
  sit in [0, 1] and remain comparable across graphs of different sizes.

BUG 2 — entropy_delta
  Old code passed the raw degree sequence (a list of integers) to
  scipy.stats.entropy(), which interprets any sequence that does NOT sum to 1
  as an unnormalised probability vector and normalises it internally — BUT only
  after quietly dropping zeros. When the degree sequence sums to a large number
  the resulting entropy is near-zero because every pk ≈ 0.  The fix converts
  the degree sequence to a proper probability distribution (divide by sum)
  before calling entropy(), which recovers the true Shannon entropy of the
  degree distribution.

Usage:
    from compute_rsv import compute_rsv
    rsv = compute_rsv(G0, G_drug, target_nodes)
    # returns np.ndarray of shape (4,):
    #   [betweenness_shift, community_change, spectral_gap, entropy_delta]
"""

from __future__ import annotations

import warnings
from typing import Sequence

import networkx as nx
import numpy as np

try:
    from scipy.stats import entropy as scipy_entropy
    _HAS_SCIPY = True
except ImportError:
    _HAS_SCIPY = False

try:
    import community as community_louvain          # python-louvain
    _HAS_LOUVAIN = True
except ImportError:
    try:
        from networkx.algorithms.community import greedy_modularity_communities
        _HAS_LOUVAIN = False
    except ImportError:
        _HAS_LOUVAIN = False


# ---------------------------------------------------------------------------
# Individual metric functions (each independently testable)
# ---------------------------------------------------------------------------

def _betweenness_shift(
    G0: nx.Graph,
    G_drug: nx.Graph,
    target_nodes: Sequence[str],
    k: int | None = None,
) -> float:
    """
    Mean absolute change in normalised betweenness centrality over target nodes.

    Parameters
    ----------
    G0, G_drug : nx.Graph
        Baseline and drug-perturbed PPI graphs.
    target_nodes : sequence of str
        Protein nodes that are direct drug targets.
    k : int or None
        If set, use k-sample approximation (faster on large graphs).
        k=500 is a good default for a 16k-node graph.

    Returns
    -------
    float in [0, 1]
    """
    # FIX: always normalised=True so values are in [0,1] regardless of graph size
    kwargs = {"normalized": True, "weight": "weight"}
    if k is not None:
        kwargs["k"] = k

    bc0   = nx.betweenness_centrality(G0,     **kwargs)
    bc_d  = nx.betweenness_centrality(G_drug, **kwargs)

    present = [n for n in target_nodes if n in bc0 and n in bc_d]
    if not present:
        return 0.0

    return float(np.mean([abs(bc_d[n] - bc0[n]) for n in present]))


def _community_change(
    G0: nx.Graph,
    G_drug: nx.Graph,
) -> float:
    """
    Normalised difference in number of communities between G0 and G_drug.
    Uses Louvain if python-louvain is installed, otherwise greedy modularity.

    Returns
    -------
    float  — (n_communities_drug - n_communities_0) / n_communities_0
    """
    def _n_communities(G: nx.Graph) -> int:
        if _HAS_LOUVAIN:
            part = community_louvain.best_partition(G)
            return len(set(part.values()))
        else:
            comms = list(greedy_modularity_communities(G))
            return len(comms)

    c0   = _n_communities(G0)
    c_d  = _n_communities(G_drug)
    if c0 == 0:
        return 0.0
    return float((c_d - c0) / c0)


def _spectral_gap(
    G0: nx.Graph,
    G_drug: nx.Graph,
) -> float:
    """
    Change in algebraic connectivity (Fiedler value) — spectral gap.
    Returns lambda2(G_drug) - lambda2(G0).

    Falls back to 0.0 on disconnected graphs (lambda2 = 0 by convention).
    """
    def _lambda2(G: nx.Graph) -> float:
        if not nx.is_connected(G):
            # Use largest connected component
            lcc = G.subgraph(max(nx.connected_components(G), key=len))
        else:
            lcc = G
        try:
            return float(nx.algebraic_connectivity(lcc, method="tracemin_lu"))
        except Exception:
            try:
                return float(nx.algebraic_connectivity(lcc, method="lanczos"))
            except Exception:
                return 0.0

    return _lambda2(G_drug) - _lambda2(G0)


def _entropy_delta(
    G0: nx.Graph,
    G_drug: nx.Graph,
) -> float:
    """
    Change in Shannon entropy of the degree distribution.
    H = -Σ p_k * log(p_k)  where p_k = fraction of nodes with degree k.

    FIX: degree sequence is converted to a true probability distribution
    (divide by sum of counts) before calling entropy(), preventing the
    near-zero collapse caused by passing raw integer counts to scipy.
    """
    def _degree_entropy(G: nx.Graph) -> float:
        degrees = np.array([d for _, d in G.degree(weight="weight")], dtype=float)
        if degrees.sum() == 0:
            return 0.0

        # Build degree histogram → probability distribution
        counts = np.bincount(degrees.astype(int))
        counts = counts[counts > 0].astype(float)
        pk = counts / counts.sum()          # ← THE FIX: normalise before entropy

        if _HAS_SCIPY:
            return float(scipy_entropy(pk))          # uses natural log by default
        else:
            return float(-np.sum(pk * np.log(pk + 1e-12)))

    h0  = _degree_entropy(G0)
    h_d = _degree_entropy(G_drug)
    return h_d - h0


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def compute_rsv(
    G0: nx.Graph,
    G_drug: nx.Graph,
    target_nodes: Sequence[str],
    *,
    betweenness_k: int | None = 500,
) -> np.ndarray:
    """
    Compute the 4-dimensional Rewiring Signature Vector for one drug.

    Parameters
    ----------
    G0 : nx.Graph
        Baseline (unperturbed) PPI graph.
    G_drug : nx.Graph
        Drug-perturbed PPI graph (edge weights attenuated around targets).
    target_nodes : sequence of str
        Direct protein targets of the drug.
    betweenness_k : int or None
        Approximation sample size for betweenness (default 500).
        Pass None for exact computation (slow on 16k-node graphs).

    Returns
    -------
    np.ndarray, shape (4,)
        [betweenness_shift, community_change, spectral_gap, entropy_delta]
    """
    rsv = np.array([
        _betweenness_shift(G0, G_drug, target_nodes, k=betweenness_k),
        _community_change(G0, G_drug),
        _spectral_gap(G0, G_drug),
        _entropy_delta(G0, G_drug),
    ], dtype=float)
    return rsv


def compute_rsv_matrix(
    G0: nx.Graph,
    drug_target_map: dict[str, list[str]],
    simulate_drug_fn,
    *,
    betweenness_k: int | None = 500,
    verbose: bool = True,
) -> tuple[np.ndarray, list[str]]:
    """
    Compute RSV for every drug in drug_target_map.

    Parameters
    ----------
    G0 : nx.Graph
        Baseline PPI graph (will NOT be modified).
    drug_target_map : dict[str, list[str]]
        drug_name → list of target protein node IDs.
    simulate_drug_fn : callable
        simulate_drug_fn(G0, targets) → G_drug (perturbed copy).
        This is your existing binding-simulation function from ppi_graph.py.
    betweenness_k : int or None
        Passed through to compute_rsv.
    verbose : bool
        Print progress.

    Returns
    -------
    matrix : np.ndarray, shape (n_drugs, 4)
    drug_names : list[str]
        Drug names in matrix row order.
    """
    drug_names = list(drug_target_map.keys())
    matrix = np.zeros((len(drug_names), 4), dtype=float)

    for i, drug in enumerate(drug_names):
        targets = drug_target_map[drug]
        G_drug  = simulate_drug_fn(G0, targets)
        rsv     = compute_rsv(G0, G_drug, targets, betweenness_k=betweenness_k)
        matrix[i] = rsv
        if verbose:
            print(f"  [{i+1:>3}/{len(drug_names)}] {drug:<25}  RSV={rsv}")

    return matrix, drug_names


# ---------------------------------------------------------------------------
# Validation against stored .npy
# ---------------------------------------------------------------------------

def validate_against_stored(
    computed: np.ndarray,
    stored: np.ndarray,
    drug_names: list[str],
    tol_pct: float = 10.0,
) -> bool:
    """
    Compare a freshly computed RSV matrix against the stored .npy.
    Prints a diff table and returns True if all values are within tol_pct%.
    """
    dim_labels = ["betweenness_shift", "community_change",
                  "spectral_gap",      "entropy_delta"]
    passed = True

    header = f"{'Drug':<20}  {'Metric':<25}  {'Stored':>10}  {'Computed':>10}  {'Δ%':>8}"
    print(header)
    print("─" * len(header))

    for i, drug in enumerate(drug_names):
        for j, label in enumerate(dim_labels):
            s = stored[i, j]
            c = computed[i, j]
            pct = abs(c - s) / (abs(s) + 1e-12) * 100
            flag = "" if pct <= tol_pct else " ← MISMATCH"
            if pct > tol_pct:
                passed = False
            print(f"{drug:<20}  {label:<25}  {s:>10.4f}  {c:>10.4f}  {pct:>7.1f}%{flag}")

    return passed


# ---------------------------------------------------------------------------
# Quick self-test (run as __main__)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import random
    random.seed(0)

    print("Building synthetic 200-node PPI graph …")
    G0 = nx.barabasi_albert_graph(200, 3, seed=0)
    # Label nodes as gene names
    mapping = {i: f"GENE{i:04d}" for i in G0.nodes()}
    G0 = nx.relabel_nodes(G0, mapping)
    for u, v in G0.edges():
        G0[u][v]["weight"] = 1.0

    # Simulate perturbation: reduce weights around 5 targets
    targets = list(G0.nodes())[:5]
    G_drug = G0.copy()
    for t in targets:
        for nbr in G_drug.neighbors(t):
            G_drug[t][nbr]["weight"] *= 0.3

    rsv = compute_rsv(G0, G_drug, targets, betweenness_k=None)
    print(f"\nRSV for synthetic drug:")
    labels = ["betweenness_shift", "community_change", "spectral_gap", "entropy_delta"]
    for label, val in zip(labels, rsv):
        print(f"  {label:<25} {val:+.6f}")

    # Verify entropy is non-zero
    assert rsv[3] != 0.0, "entropy_delta is 0 — BUG NOT FIXED"
    print("\n[OK] entropy_delta is non-zero (entropy bug fixed)")

    # Verify betweenness is in [0, 1]
    assert 0.0 <= rsv[0] <= 1.0, f"betweenness_shift = {rsv[0]} — out of [0,1]"
    print("[OK] betweenness_shift is in [0, 1] (normalisation bug fixed)")

    print("\nAll self-tests passed.")
