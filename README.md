# SignalSense — SIH26020

**K-Means and K-Medoids Clustering of Urban Intersections by Congestion Pattern for Signal-Timing Optimisation**

SignalSense is a browser-based demonstration dashboard plus a reproducible Python analysis pipeline. It groups intersections using traffic-demand and operating features, compares K-Means with a PAM-style K-Medoids implementation, and surfaces locations that merit further traffic-engineering review.

## Open the dashboard

1. Extract the project folder.
2. Double-click `index.html` (Chrome or Edge recommended).
3. Click **Load demo network** if the sample is not already loaded.
4. Select K-Means or K-Medoids, choose `k` (start with 3), then click **Run congestion analysis**.
5. Compare silhouette scores, inspect cluster profiles and review the intersection assignments.
6. Use **Export CSV** to save the record-level cluster results.

The dashboard uses local JavaScript and does not require a server or package installation. Google Fonts are optional; the dashboard falls back to system fonts if offline.

## Upload your own data

CSV header names supported by the dashboard:

- Required: `intersection`, `volume`
- At least one additional feature: `peak_hour`, `avg_delay_sec`, `queue_length`, `road_capacity`
- Optional held-out validation field: `incident_rate` (values may be 0–1 or 0–100)

Example:

```csv
intersection,volume,peak_hour,avg_delay_sec,queue_length,road_capacity,incident_rate
Junction A,1450,8.5,62,31,2100,0.42
Junction B,1900,9.2,95,54,2200,0.81
```

The incident-rate column is not used to form clusters. It is displayed separately as contextual validation information. Do not include incident rate as a clustering feature.

## Reproducible Python analysis

```powershell
cd python
python -m pip install -r requirements.txt
python -m signalsense.run_analysis --input ../test-urban-intersections.csv --output ../analysis-output
```

The Python pipeline evaluates K-Means, PAM-style K-Medoids, hierarchical clustering, Gaussian mixture models and DBSCAN. It exports model metrics, cluster assignments and profiles, a PCA projection, a profile heatmap, and (for a selected K-Means model) feature-ablation and noise-sensitivity outputs.

## Methodology and interpretation

- Features: volume, peak-hour value, average delay, queue length and road capacity.
- Z-score standardisation is applied before distance-based clustering.
- K-Means uses multiple initialisations in the Python pipeline; K-Medoids representatives are actual observations.
- Internal evaluation includes silhouette, Davies–Bouldin and Calinski–Harabasz scores. Stability is estimated using Adjusted Rand Index across seeds.
- When an incident-rate field is available, the Python pipeline performs a Kruskal–Wallis comparison across clusters. This is a held-out association check, not proof of causation or ground-truth classification.
- The dashboard's schematic network is intentionally **not a geographic map**. It is a visual index of records.
- The dashboard's signal-review cards are prioritisation prompts, not optimised signal plans. Actual timings require turning counts, saturation-flow estimates, pedestrian requirements, phase design, coordination and field validation.

## Data integrity

`test-urban-intersections.csv` and the built-in dashboard network are **synthetic demonstration/test data**. They verify the software workflow only. They must not be described as live traffic measurements, official police records, or a validated real-city deployment. For a real-world case study, document the source, collection period, units, coverage, cleaning steps and limitations of each dataset before drawing conclusions.

## Project deliverables

- `index.html`, `styles.css`, `app.js`: upgraded interactive dashboard.
- `python/signalsense/`: reproducible clustering and evaluation pipeline.
- `test-urban-intersections.csv`: synthetic test fixture.
- `DATA_SOURCES.md`: notes on sourcing and documenting real traffic data.
- `PRESENTATION_GUIDE.md`: demo flow and explanation guidance.
