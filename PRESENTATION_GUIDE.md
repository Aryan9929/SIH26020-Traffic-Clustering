# SignalSense — College Demonstration Guide

## 90-second opening

“SignalSense is an unsupervised-learning prototype for grouping urban intersections by traffic-congestion patterns. It uses traffic volume, peak-hour demand, average delay, queue length and road capacity. We standardise the features so that variables with larger numeric ranges do not dominate the distance calculation. We compare K-Means, which represents groups using centroids, with K-Medoids, whose representatives are actual observations. The output is intended to help prioritise locations for further signal-engineering review.”

## Live dashboard walkthrough

1. Start with the **demonstration dataset** notice. Explain clearly that the bundled data is synthetic and used to demonstrate the workflow.
2. Show the configurable algorithm and cluster count.
3. Run K-Means and point out the silhouette score and discovered congestion profiles.
4. Switch to K-Medoids and rerun. Compare the scores and explain that neither algorithm is guaranteed to win on every dataset.
5. Show the cluster profile bars and schematic network. Clarify that the schematic is not a map and marker positions are illustrative.
6. Search the intersection table and export the cluster assignments.
7. Explain that signal-review cards prioritise investigation; they do not automatically calculate safe green times.

## Important concepts for viva

- **Unsupervised learning:** finds structure in data without pre-existing class labels.
- **K-Means:** assigns points to the nearest centroid and updates each centroid to the mean of its assigned points. It is sensitive to outliers and initialisation.
- **K-Medoids:** uses an actual data point as each cluster representative; it can be more robust to outliers, though computationally more expensive.
- **Feature scaling:** standardisation puts variables on comparable scales before distance calculations.
- **Silhouette score:** ranges from −1 to 1; higher values generally indicate better separation and cohesion.
- **Held-out incident rate:** not used to create clusters. It can be examined after clustering for association, but it does not establish causality or independently prove cluster correctness.
- **Limitations:** synthetic demo data, no live signal-controller connection, no turning-movement counts or pedestrian-phase modelling, and no geographic coordinates in the demo network.

## If asked how signal timings are optimised

Be precise: this prototype does **not** compute engineering-grade signal timings. It identifies high-demand clusters and produces review prompts. A real timing plan would need approach-wise turning movements, saturation flow, lost time, pedestrian clearance, phase sequence, cycle constraints and field validation. A future version could integrate a traffic simulator such as SUMO and compare candidate plans using delay and queue metrics.

## Suggested next steps for a research extension

1. Obtain a documented intersection-level dataset with a clear time window and units.
2. Add approach-wise turning counts and phase information.
3. Compare clustering quality across multiple values of k and random seeds.
4. Validate against independently labelled problem intersections, where available.
5. Connect candidate clusters to SUMO simulation before claiming signal-timing improvement.
