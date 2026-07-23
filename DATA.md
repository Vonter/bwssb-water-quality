# bwssb-water-quality

The dataset is published in two versions under `data/`, each as a Parquet file
and a zipped CSV. Each zip contains a single CSV of the same name.

| Dataset | Grain |
| --- | --- |
| `bwssb-water-quality` | one row per station and timestamp |
| `bwssb-water-quality-long` | one row per station, timestamp and parameter |

## Columns for wide version

| Column | Type | Description |
| --- | --- | --- |
| `station` | string | Normalized treatment plant name. |
| `timestamp` | datetime | Time of the reading, in IST (UTC+05:30). |
| `ammonical_nitrogen` | float | Ammoniacal nitrogen, mg/l. |
| `bod` | float | Biochemical oxygen demand, mg/l. |
| `cod` | float | Chemical oxygen demand, mg/l. |
| `color` | float | Colour, Hazen units. |
| `dissolved_oxygen` | float | Dissolved oxygen, mg/l. |
| `inlet_flow` | float | Flow entering the plant. |
| `outlet_flow` | float | Flow leaving the plant. |
| `ph` | float | pH. |
| `temperature` | float | Temperature, °C. |
| `total_nitrogen` | float | Total nitrogen, mg/l. |
| `total_phosphorus` | float | Total phosphorus, mg/l. |
| `tss` | float | Total suspended solids, mg/l. |

## Columns for long version

| Column | Type | Description |
| --- | --- | --- |
| `station` | string | Normalized treatment plant name. |
| `timestamp` | datetime | Time of the reading, in IST (UTC+05:30). |
| `parameter` | string | Parameter name, matching a wide column. |
| `value` | float | Measured value, null when the station reported no reading. |
| `unit` | string | Unit as published by BWSSB. |
| `limit_min` | float | Lower bound of the permissible limit, null when unbounded. |
| `limit_max` | float | Upper bound of the permissible limit, null when unbounded. |
| `scraped_at` | datetime | Time the reading was scraped, in UTC. |

## Permissible limits

Limits are those published alongside the readings. A single published figure is
read as an upper bound.

| Parameter | Unit | Limit |
| --- | --- | --- |
| `ammonical_nitrogen` | mg/l | ≤ 5 |
| `bod` | mg/l | ≤ 10 |
| `cod` | mg/l | ≤ 50 |
| `color` | hu | none published |
| `dissolved_oxygen` | mg/l | none published |
| `inlet_flow` | mg/l | none published |
| `outlet_flow` | mg/l | none published |
| `ph` | pH | 6.5 – 9.0 |
| `temperature` | °C | 24 – 27 |
| `total_nitrogen` | mg/l | ≤ 10 |
| `total_phosphorus` | mg/l | 0.5 – 0.9 |
| `tss` | mg/l | ≤ 20 |

BWSSB publishes `mg/l` as the unit for both flow parameters; the readings are
flow rates, so treat that unit as a portal artefact.

## Normalization and ordering

Station names use the form `Place STP/TTP (capacity MLD)`. The explicit mapping
from published labels to normalized names is kept in `parse.py`; unknown
labels receive whitespace cleanup only. Parameter names are lowercased and
underscore-separated. Values are parsed as numbers, and the portal's `-`
placeholder for a missing reading becomes null. Readings without a usable
timestamp are dropped.

A reading is identified by station, timestamp and parameter. When the portal
republishes one, the value from the most recent scrape is kept, so re-running
the pipeline never duplicates a row. Rows are sorted by timestamp in reverse
chronological order, then case-insensitively by station and (in the long
dataset) by parameter. Columns follow the order shown above.
