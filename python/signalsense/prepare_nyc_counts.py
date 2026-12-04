"""Prepare official NYC DOT historical traffic-count data for SignalSense.

The official source represents roadway traffic count locations, not controlled
signal intersections. This script therefore keeps the output scope honest:
it clusters traffic count locations by their daily volume profile.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path
import pandas as pd

NYC_HISTORICAL_API = "https://data.cityofnewyork.us/resource/btm5-ppia.json?$limit=50000"

def clean_name(value: object) -> str:
    return str(value).strip().replace(",", " ") if pd.notna(value) else ""

def hourly_columns(frame: pd.DataFrame) -> list[str]:
    # Socrata API names use forms such as _7_00_8_00am. Downloaded CSV headings
    # can instead use 7:00-8:00AM. Both indicate a counted one-hour interval.
    return [c for c in frame.columns if re.search(r"(?:^_|\d{1,2}:?00.*(?:am|pm)|_\d{1,2}_00_)", c, re.I)]

def hour_start(column: str) -> int | None:
    normalized = column.lower().replace("_", " ").replace(":", " ")
    m = re.search(r"(?:^|\s)(\d{1,2})\s+00\s*(?:-|to)?\s*(\d{1,2})?\s*(am|pm)", normalized)
    if not m:
        return None
    hour = int(m.group(1)) % 12
    return hour + (12 if m.group(3) == "pm" else 0)

def prepare(frame: pd.DataFrame) -> pd.DataFrame:
    cols = hourly_columns(frame)
    starts = {c: hour_start(c) for c in cols}
    cols = [c for c in cols if starts[c] is not None]
    if len(cols) < 6:
        raise ValueError("Could not identify enough hourly volume columns. Use the NYC DOT historical-count CSV/API schema.")
    values = frame[cols].apply(pd.to_numeric, errors="coerce")
    means = values.mean(axis=1); peaks = values.max(axis=1); stds = values.std(axis=1)
    peak_idx = values.idxmax(axis=1); peak_hour = peak_idx.map(starts)
    am = values[[c for c in cols if 6 <= starts[c] < 10]].mean(axis=1)
    pm = values[[c for c in cols if 16 <= starts[c] < 20]].mean(axis=1)
    ratio = am / pm.replace(0, pd.NA)
    segment = frame.get("segmentid", frame.get("segment_id", pd.Series(range(len(frame))))).astype(str)
    road = frame.get("roadway_name", frame.get("roadway", frame.get("street", "unknown"))).map(clean_name)
    frm = frame.get("from", frame.get("fromst", "")).map(clean_name)
    to = frame.get("to", frame.get("tost", "")).map(clean_name)
    result = pd.DataFrame({
        "intersection": road + " from " + frm + " to " + to + " (segment " + segment + ")",
        "mean_hourly_volume": means,
        "peak_hour": peak_hour,
        "peak_hourly_volume": peaks,
        "volume_std": stds,
        "am_pm_volume_ratio": ratio,
    }).replace([float("inf"), float("-inf")], pd.NA).dropna()
    # Repeated counts at a location are aggregated to one reproducible profile.
    numeric = [c for c in result.columns if c != "intersection"]
    return result.groupby("intersection", as_index=False)[numeric].mean().round(3)

def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare NYC DOT historical traffic counts for SignalSense.")
    parser.add_argument("--input", default=NYC_HISTORICAL_API, help="Official NYC CSV/API URL or a downloaded CSV path")
    parser.add_argument("--output", default="../data/nyc_traffic_count_locations.csv")
    args = parser.parse_args()
    raw = pd.read_json(args.input) if args.input.startswith("http") else pd.read_csv(args.input)
    prepared = prepare(raw)
    out = Path(args.output); out.parent.mkdir(parents=True, exist_ok=True); prepared.to_csv(out, index=False)
    print(f"Prepared {len(prepared)} traffic count locations at {out}")

if __name__ == "__main__":
    main()
