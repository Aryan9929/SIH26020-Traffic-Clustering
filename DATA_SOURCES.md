# Real data plan

The bundled `test-urban-intersections.csv` is synthetic. Keep it for regression testing only.

## Recommended source

NYC DOT's [Automated Traffic Volume Counts](https://data.cityofnewyork.us/Transportation/Automated-Traffic-Volume-Counts/7ym2-wayt) contains 15-minute automated traffic-record observations and location fields, including SegmentID, street, cross streets, time fields, and traffic volume. The official dataset page describes it as sample counts collected by Automated Traffic Recorders; it also notes that coverage varies by location and time. This means missingness needs to be reported rather than ignored.

The [NYC historical counts dataset](https://data.cityofnewyork.us/Transportation/Traffic-Volume-Counts-Historical-/btm5-ppia) provides roadway and intersecting-street fields plus hourly count columns. It is a convenient option for constructing per-location traffic profiles.

## Engineering a compatible CSV

1. Choose one location key, such as `SegmentID` plus the roadway and cross-street names.
2. Aggregate repeated observations by location and a fixed time window.
3. Set `volume` to mean or peak hourly volume.
4. Derive `peak_hour` from the hour with highest average volume.
5. If travel-time data are available, calculate `avg_delay_sec` relative to a free-flow baseline.
6. Derive `queue_length` and `road_capacity` only from documented sources. Do not invent them for a real-data report.
7. Join incident data by a documented spatial/time matching rule. Store that field as `incident_rate` and keep it out of the clustering feature list.
8. Save the prepared CSV, an accompanying data dictionary, the source URL, access date, aggregation choices, and missing-data policy.

## UCI alternative

The [UCI Metro Interstate Traffic Volume dataset](https://archive.ics.uci.edu/dataset/492/metro%2Binterstate%2Btraffic%2Bvolume) has 48,200 hourly observations with traffic volume, weather, and holiday features. It is excellent for clustering *time periods* or traffic states, but it represents a westbound I-94 sensor, not multiple intersections. Rename the project scope if you use it; do not claim it clusters urban intersections.

## Police-reported problem-junction validation

The official [NYPD Motor Vehicle Collisions Crashes dataset](https://data.cityofnewyork.us/Public-Safety/Motor-Vehicle-Collisions-Crashes/h9gi-nx95) contains records for police-reported motor-vehicle collisions. The included `prepare_nyc_intersections` script aggregates collisions by normalized `on_street_name` and `cross_street_name`, then joins those street pairs to traffic-count segment endpoints. `police_reported_collision_count` is held out from clustering and tested after clustering with Kruskal-Wallis and epsilon-squared effect size.

The join matches street names, not coordinates. It can miss naming variants and therefore requires inspection of matched rows before publication. It does not treat a non-match as an absence of crashes.
