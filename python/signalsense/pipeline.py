from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd
from scipy.stats import kruskal
from sklearn.cluster import AgglomerativeClustering, DBSCAN, KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, calinski_harabasz_score, davies_bouldin_score, silhouette_score, pairwise_distances
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler

TRAFFIC_FEATURES = ["volume", "peak_hour", "avg_delay_sec", "queue_length", "road_capacity"]

@dataclass
class PreparedData:
    frame: pd.DataFrame
    features: list[str]
    scaled: np.ndarray

def load_and_prepare(path: str | Path, features: list[str] | None = None) -> PreparedData:
    frame = pd.read_csv(path)
    features = features or TRAFFIC_FEATURES
    missing = [c for c in ["intersection", *features] if c not in frame.columns]
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")
    cleaned = frame.dropna(subset=features).copy()
    if len(cleaned) < 6:
        raise ValueError("At least six complete traffic records are required.")
    if "incident_rate" in features:
        raise ValueError("incident_rate is held out for validation and cannot be a clustering feature.")
    return PreparedData(cleaned, features, StandardScaler().fit_transform(cleaned[features]))

def internal_metrics(X: np.ndarray, labels: np.ndarray) -> dict[str, float]:
    groups = np.unique(labels)
    usable = len(groups) >= 2 and len(groups) < len(X) and -1 not in groups
    if not usable:
        return {"silhouette": np.nan, "davies_bouldin": np.nan, "calinski_harabasz": np.nan, "clusters_found": len(groups)}
    return {"silhouette": silhouette_score(X, labels), "davies_bouldin": davies_bouldin_score(X, labels), "calinski_harabasz": calinski_harabasz_score(X, labels), "clusters_found": len(groups)}

def mean_stability(fit: Callable[[int], np.ndarray], seeds: range = range(10)) -> float:
    labels = [fit(seed) for seed in seeds]
    scores = [adjusted_rand_score(a, b) for a, b in combinations(labels, 2)]
    return float(np.mean(scores)) if scores else np.nan

def kmedoids_pam(X: np.ndarray, n_clusters: int, random_state: int = 42, max_iter: int = 100) -> np.ndarray:
    """Small PAM-style K-Medoids implementation using only NumPy and scikit-learn distances.

    Every cluster representative is a real observation, which makes the result
    easy to inspect in a transport-engineering report and keeps the package
    compatible with current Python versions.
    """
    rng = np.random.default_rng(random_state)
    distances = pairwise_distances(X, metric="euclidean")
    medoids = rng.choice(len(X), size=n_clusters, replace=False)
    for _ in range(max_iter):
        labels = distances[:, medoids].argmin(axis=1)
        updated = medoids.copy()
        for cluster in range(n_clusters):
            members = np.flatnonzero(labels == cluster)
            if len(members):
                updated[cluster] = members[np.argmin(distances[np.ix_(members, members)].sum(axis=1))]
        if np.array_equal(np.sort(updated), np.sort(medoids)):
            break
        medoids = updated
    return distances[:, medoids].argmin(axis=1)

def compare_models(data: PreparedData, k_values: range) -> tuple[pd.DataFrame, dict[str, np.ndarray]]:
    X = data.scaled
    records: list[dict] = []
    fitted: dict[str, np.ndarray] = {}
    for k in k_values:
        models: list[tuple[str, Callable[[int], np.ndarray]]] = [
            ("kmeans", lambda seed, k=k: KMeans(n_clusters=k, init="k-means++", n_init=30, random_state=seed).fit_predict(X)),
            ("hierarchical", lambda seed, k=k: AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(X)),
            ("gmm", lambda seed, k=k: GaussianMixture(n_components=k, n_init=10, random_state=seed).fit_predict(X)),
        ]
        models.insert(1, ("kmedoids", lambda seed, k=k: kmedoids_pam(X, n_clusters=k, random_state=seed)))
        for name, fit in models:
            labels = fit(42)
            row = {"model": name, "k_requested": k, **internal_metrics(X, labels), "stability_ari": mean_stability(fit)}
            records.append(row); fitted[f"{name}_k{k}"] = labels
    # DBSCAN chooses its own number of clusters; values are selected on scaled-space nearest-neighbour distance inspection.
    labels = DBSCAN(eps=1.15, min_samples=3).fit_predict(X)
    records.append({"model": "dbscan", "k_requested": np.nan, **internal_metrics(X, labels), "stability_ari": 1.0})
    fitted["dbscan"] = labels
    return pd.DataFrame(records), fitted

def select_model(metrics: pd.DataFrame) -> pd.Series:
    valid = metrics.dropna(subset=["silhouette"]).copy()
    if valid.empty:
        raise ValueError("No model produced at least two valid non-noise clusters.")
    # Primary selection criterion is silhouette; DB and stability stay visible for judgement, not hidden in an arbitrary composite score.
    return valid.sort_values(["silhouette", "stability_ari"], ascending=[False, False]).iloc[0]

def incident_validation(frame: pd.DataFrame, labels: np.ndarray, validation_column: str | None = None) -> dict[str, float | str]:
    validation_column = validation_column or ("incident_rate" if "incident_rate" in frame.columns else None)
    if not validation_column or validation_column not in frame.columns:
        return {"test": "not run", "reason": "held-out incident column unavailable"}
    groups = [g[validation_column].to_numpy() for _, g in frame.assign(cluster=labels).query("cluster != -1").groupby("cluster")]
    if len(groups) < 2 or any(len(g) < 2 for g in groups):
        return {"test": "not run", "reason": "fewer than two comparable non-noise clusters"}
    statistic, p_value = kruskal(*groups)
    n = sum(map(len, groups)); k = len(groups)
    epsilon_squared = max(0.0, (statistic - k + 1) / (n - k)) if n > k else np.nan
    return {"test": "Kruskal-Wallis", "validation_column": validation_column, "statistic": float(statistic), "p_value": float(p_value), "epsilon_squared": float(epsilon_squared), "clusters_compared": k}

def feature_ablation(data: PreparedData, labels: np.ndarray, k: int) -> pd.DataFrame:
    """Quantify the effect of dropping one traffic feature from the selected K-Means model."""
    rows = []
    for removed in data.features:
        kept = [f for f in data.features if f != removed]
        X = StandardScaler().fit_transform(data.frame[kept])
        ablated = KMeans(n_clusters=k, init="k-means++", n_init=30, random_state=42).fit_predict(X)
        rows.append({
            "removed_feature": removed,
            "features_used": ", ".join(kept),
            **internal_metrics(X, ablated),
            "ari_vs_full_model": adjusted_rand_score(labels, ablated),
        })
    return pd.DataFrame(rows)

def sensitivity_check(X: np.ndarray, k: int) -> pd.DataFrame:
    """Compare K-Means and K-Medoids under controlled Gaussian feature noise."""
    records = []
    rng = np.random.default_rng(42)
    for noise_sd in (0.0, 0.10, 0.20, 0.40):
        noisy = X + rng.normal(0, noise_sd, size=X.shape)
        for name, fit in (
            ("kmeans", lambda seed: KMeans(n_clusters=k, init="k-means++", n_init=30, random_state=seed).fit_predict(noisy)),
            ("kmedoids", lambda seed: kmedoids_pam(noisy, n_clusters=k, random_state=seed)),
        ):
            labels = fit(42)
            records.append({"model": name, "noise_sd": noise_sd, **internal_metrics(noisy, labels), "stability_ari": mean_stability(fit)})
    return pd.DataFrame(records)

def make_outputs(data: PreparedData, metrics: pd.DataFrame, labels: np.ndarray, model_name: str, output: str | Path, validation_column: str | None = None) -> None:
    output = Path(output); output.mkdir(parents=True, exist_ok=True)
    metrics.to_csv(output / "metrics.csv", index=False)
    assigned = data.frame.copy(); assigned["cluster"] = labels; assigned.to_csv(output / "cluster_assignments.csv", index=False)
    profiles = assigned.groupby("cluster", dropna=False)[data.features].mean().round(3); profiles.to_csv(output / "cluster_profiles.csv")
    pd.DataFrame([incident_validation(data.frame, labels, validation_column)]).to_csv(output / "incident_validation.csv", index=False)
    import matplotlib.pyplot as plt
    import seaborn as sns
    pca = PCA(n_components=2, random_state=42).fit_transform(data.scaled)
    fig, ax = plt.subplots(figsize=(8, 5)); scatter = ax.scatter(pca[:,0], pca[:,1], c=labels, cmap="tab10", s=60)
    ax.set(title=f"PCA cluster view: {model_name}", xlabel="Principal component 1", ylabel="Principal component 2"); fig.colorbar(scatter, ax=ax, label="Cluster"); fig.tight_layout(); fig.savefig(output / "pca_clusters.png", dpi=180); plt.close(fig)
    fig, ax = plt.subplots(figsize=(9, 4)); sns.heatmap(profiles, annot=True, fmt=".1f", cmap="YlGnBu", ax=ax); ax.set_title(f"Cluster profiles: {model_name}"); fig.tight_layout(); fig.savefig(output / "cluster_profiles_heatmap.png", dpi=180); plt.close(fig)
    chart = metrics.dropna(subset=["silhouette"]); fig, ax = plt.subplots(figsize=(9, 5)); sns.barplot(chart, x="model", y="silhouette", hue="k_requested", ax=ax); ax.set_title("Silhouette comparison across models and k"); ax.set_ylabel("Silhouette score"); fig.tight_layout(); fig.savefig(output / "model_comparison.png", dpi=180); plt.close(fig)
    if model_name.startswith("kmeans_k"):
        k = int(model_name.rsplit("k", 1)[1])
        ablation = feature_ablation(data, labels, k); ablation.to_csv(output / "feature_ablation.csv", index=False)
        fig, ax = plt.subplots(figsize=(8, 4)); sns.barplot(ablation, x="removed_feature", y="silhouette", ax=ax, color="#2563A8"); ax.set_title("Feature ablation: silhouette after removing one feature"); ax.tick_params(axis="x", rotation=25); fig.tight_layout(); fig.savefig(output / "feature_ablation.png", dpi=180); plt.close(fig)
        sensitivity = sensitivity_check(data.scaled, k); sensitivity.to_csv(output / "sensitivity_check.csv", index=False)
        fig, ax = plt.subplots(figsize=(7, 4)); sns.lineplot(sensitivity, x="noise_sd", y="silhouette", hue="model", marker="o", ax=ax); ax.set_title("Noise sensitivity: K-Means vs K-Medoids"); ax.set_ylabel("Silhouette score"); fig.tight_layout(); fig.savefig(output / "noise_sensitivity.png", dpi=180); plt.close(fig)
