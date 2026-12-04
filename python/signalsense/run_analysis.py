from __future__ import annotations
import argparse
from pathlib import Path
from .pipeline import compare_models, load_and_prepare, make_outputs, select_model

def main() -> None:
    parser = argparse.ArgumentParser(description="Run reproducible SignalSense clustering analysis.")
    parser.add_argument("--input", required=True, help="Path to compatible traffic CSV")
    parser.add_argument("--output", default="analysis-output", help="Directory for CSV metrics and figures")
    parser.add_argument("--k-max", type=int, default=5, help="Largest k to evaluate")
    parser.add_argument("--features", default=None, help="Comma-separated numeric clustering features; omit for project default schema")
    parser.add_argument("--validation-column", default=None, help="Held-out numeric incident/problem column for Kruskal-Wallis validation")
    args = parser.parse_args()
    features = [f.strip() for f in args.features.split(",")] if args.features else None
    data = load_and_prepare(args.input, features=features)
    k_max = min(args.k_max, len(data.frame) - 1)
    metrics, fitted = compare_models(data, range(2, k_max + 1))
    winner = select_model(metrics)
    key = f"{winner['model']}_k{int(winner['k_requested'])}" if winner["model"] != "dbscan" else "dbscan"
    make_outputs(data, metrics, fitted[key], key, args.output, validation_column=args.validation_column)
    print(f"Selected {key}; silhouette={winner['silhouette']:.3f}; stability ARI={winner['stability_ari']:.3f}")

if __name__ == "__main__":
    main()
