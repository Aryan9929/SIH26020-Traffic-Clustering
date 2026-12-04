# Reproducible ML pipeline

This folder contains the analysis layer for SignalSense. The browser dashboard remains the demonstration interface; this Python pipeline is the reproducible ML implementation for experiments, plots, and reportable metrics. It runs on Python 3.12 through 3.14 and does not depend on `scikit-learn-extra`.

## Run with the included test fixture

```powershell
python -m pip install -r requirements.txt
python -m signalsense.run_analysis --input ../test-urban-intersections.csv --output ../analysis-output
```

The command creates `metrics.csv`, `cluster_assignments.csv`, `cluster_profiles.csv`, PCA and heatmap figures, an incident-validation report, and a model-comparison plot. For a selected K-Means result it also creates feature-ablation and noise-sensitivity CSV/PNG outputs. It evaluates `k` from 2 through 5 where the dataset allows it.

## Data contract

Required numeric traffic features are `volume`, `peak_hour`, `avg_delay_sec`, `queue_length`, and `road_capacity`. `intersection` is an identifier. `incident_rate` is optional and **must not be included in the feature list**. It is held out for the Kruskal-Wallis external validation test after clustering.

## Real-data route

For a real-data version, use the [NYC DOT Automated Traffic Volume Counts dataset](https://data.cityofnewyork.us/Transportation/Automated-Traffic-Volume-Counts/7ym2-wayt), which publishes 15-minute traffic-volume observations and location fields, or the [historical count dataset](https://data.cityofnewyork.us/Transportation/Traffic-Volume-Counts-Historical-/btm5-ppia). Aggregate repeated observations by location and engineer the required features before running this pipeline. The UCI [Metro Interstate Traffic Volume dataset](https://archive.ics.uci.edu/dataset/492/metro%2Binterstate%2Btraffic%2Bvolume) is useful for time-pattern clustering, but it represents one I-94 sensor rather than separate intersections, so it should not be presented as an intersection-prioritisation study.

### NYC official-data command

The project includes a transparent prep script for the NYC DOT historical source. It derives mean hourly volume, peak hour, peak hourly volume, volume standard deviation, and AM/PM ratio at each traffic count location. These are measured or derived from counts; it does not invent delay, queue length, capacity, or incident rates.

```powershell
python -m signalsense.prepare_nyc_counts --output ../data/nyc_traffic_count_locations.csv
python -m signalsense.run_analysis --input ../data/nyc_traffic_count_locations.csv --features mean_hourly_volume,peak_hour,peak_hourly_volume,volume_std,am_pm_volume_ratio --output ../analysis-output-nyc
```

The prepared dataset represents **NYC DOT traffic count locations**, not verified signal-controlled intersections. Keep that exact scope in the report and presentation.

### SIH26020 intersection and police-validation route

For the closest match to SIH26020, use the included junction builder. It turns each DOT roadway segment into its two named endpoint intersections, creates traffic-profile features at each endpoint, then matches a normalized pair of street names to the official NYPD police-reported motor-vehicle-collision dataset. Collision count is held out from clustering and passed to the Kruskal-Wallis validation test.

```powershell
python -m signalsense.prepare_nyc_intersections --output ../data/nyc_intersection_traffic_and_police_collisions.csv
python -m signalsense.run_analysis --input ../data/nyc_intersection_traffic_and_police_collisions.csv --features mean_hourly_volume,peak_hour,peak_hourly_volume,volume_std,am_pm_volume_ratio --validation-column police_reported_collision_count --output ../analysis-output-nyc-intersections
```

Read the matched-row count printed by the preparation step. The match uses normalized street-name pairs rather than geocoded coordinates, so it is a reproducible prototype join. Report its limitations and do not call unmatched rows a zero-collision intersection.

## Method notes

- K-Means uses k-means++ initialization with 30 restarts.
- K-Medoids uses a small, reproducible PAM-style implementation that selects real observations as medoids. It avoids an unsupported dependency on recent Python versions.
- Hierarchical clustering, Gaussian mixture models, and DBSCAN are included as baselines.
- Each seed-based model receives a stability score based on mean pairwise Adjusted Rand Index across random seeds.
- Models with invalid one-cluster results receive blank internal metrics rather than misleading values.
- Feature ablation drops one traffic feature at a time and compares its silhouette score and ARI to the full selected model.
- Noise sensitivity perturbs standardized features at increasing Gaussian-noise levels and compares K-Means to K-Medoids. Treat this as a robustness demonstration, not a substitute for field validation.
