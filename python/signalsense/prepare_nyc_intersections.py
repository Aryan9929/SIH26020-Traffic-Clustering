"""Build a junction-level analysis dataset from official NYC DOT and NYPD data.

Traffic features come from NYC DOT historical traffic-count records. Each road
segment contributes profiles to both named endpoint intersections. NYPD collision
records are aggregated by the same normalized street-pair key, then retained as
a held-out police-reported problem signal rather than a clustering feature.
"""
from __future__ import annotations

import argparse, io, json, re
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
import numpy as np
import pandas as pd
from .prepare_nyc_counts import NYC_HISTORICAL_API, hourly_columns, hour_start

NYPD_CRASH_API = "https://data.cityofnewyork.us/resource/h9gi-nx95.json"

def norm(value: object) -> str:
    text = re.sub(r"[^A-Z0-9 ]", " ", str(value).upper())
    return re.sub(r"\s+", " ", text).strip()

def junction_key(a: object, b: object) -> str:
    x, y = norm(a), norm(b)
    return " | ".join(sorted((x, y))) if x and y else ""

def api_json(base: str, params: dict) -> pd.DataFrame:
    query = urlencode(params, safe="(),*' ")
    with urlopen(f"{base}?{query}", timeout=120) as response:
        return pd.DataFrame(json.load(response))

def traffic_intersections(raw: pd.DataFrame) -> pd.DataFrame:
    cols = [c for c in hourly_columns(raw) if hour_start(c) is not None]
    if len(cols) < 6: raise ValueError("NYC DOT hourly count columns were not found.")
    values = raw[cols].apply(pd.to_numeric, errors="coerce")
    starts = {c: hour_start(c) for c in cols}
    profile = pd.DataFrame({
        "mean_hourly_volume": values.mean(axis=1),
        "peak_hour": values.idxmax(axis=1).map(starts),
        "peak_hourly_volume": values.max(axis=1),
        "volume_std": values.std(axis=1),
        "am_pm_volume_ratio": values[[c for c in cols if 6 <= starts[c] < 10]].mean(axis=1) / values[[c for c in cols if 16 <= starts[c] < 20]].mean(axis=1).replace(0, np.nan),
    })
    road = raw["roadway_name"] if "roadway_name" in raw else raw["street"]
    endpoint = pd.concat([pd.DataFrame({"road":road, "cross":raw["from"]}), pd.DataFrame({"road":road, "cross":raw["to"]})], ignore_index=True)
    profile = pd.concat([profile, profile], ignore_index=True)
    endpoint["junction_key"] = [junction_key(a, b) for a, b in zip(endpoint["road"], endpoint["cross"])]
    endpoint["intersection"] = endpoint["road"].map(norm) + " & " + endpoint["cross"].map(norm)
    joined = pd.concat([endpoint[["junction_key", "intersection"]], profile], axis=1).replace([np.inf, -np.inf], np.nan).dropna()
    return joined.groupby(["junction_key", "intersection"], as_index=False).mean(numeric_only=True)

def police_collisions(start: str, end: str) -> pd.DataFrame:
    params = {
        "$select": "on_street_name,cross_street_name,count(*) as police_reported_collision_count,sum(number_of_persons_injured) as persons_injured",
        "$where": f"crash_date between '{start}T00:00:00.000' and '{end}T23:59:59.999' AND on_street_name IS NOT NULL AND cross_street_name IS NOT NULL",
        "$group": "on_street_name,cross_street_name",
        "$limit": "50000",
    }
    crashes = api_json(NYPD_CRASH_API, params)
    if crashes.empty: raise ValueError("NYPD collision query returned no street-pair rows.")
    crashes["junction_key"] = [junction_key(a, b) for a, b in zip(crashes.on_street_name, crashes.cross_street_name)]
    for c in ("police_reported_collision_count", "persons_injured"): crashes[c] = pd.to_numeric(crashes[c], errors="coerce").fillna(0)
    return crashes.groupby("junction_key", as_index=False)[["police_reported_collision_count", "persons_injured"]].sum()

def main() -> None:
    parser = argparse.ArgumentParser(description="Join NYC DOT counts to held-out NYPD police-reported collision data.")
    parser.add_argument("--traffic-input", default=NYC_HISTORICAL_API, help="NYC DOT historical CSV/API URL or downloaded CSV")
    parser.add_argument("--start-date", default="2020-01-01", help="NYPD collision start date, YYYY-MM-DD")
    parser.add_argument("--end-date", default="2022-12-31", help="NYPD collision end date, YYYY-MM-DD")
    parser.add_argument("--output", default="../data/nyc_intersection_traffic_and_police_collisions.csv")
    args = parser.parse_args()
    raw = api_json(args.traffic_input.split("?",1)[0], {"$limit":"50000"}) if args.traffic_input.startswith("http") else pd.read_csv(args.traffic_input)
    traffic = traffic_intersections(raw); crashes = police_collisions(args.start_date, args.end_date)
    result = traffic.merge(crashes, how="inner", on="junction_key")
    if len(result) < 10: raise ValueError("Fewer than 10 traffic/police street-pair matches. Download source CSVs and inspect street-name matching before reporting results.")
    threshold = result.police_reported_collision_count.quantile(.75)
    result["problem_junction"] = (result.police_reported_collision_count >= threshold).astype(int)
    result = result.drop(columns="junction_key").sort_values("police_reported_collision_count", ascending=False)
    out=Path(args.output); out.parent.mkdir(parents=True, exist_ok=True); result.to_csv(out, index=False)
    print(f"Prepared {len(result)} matched NYC intersections. Held-out police collision threshold: {threshold:.1f}")

if __name__ == "__main__": main()
