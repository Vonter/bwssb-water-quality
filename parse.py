#!/usr/bin/env python3
"""Build the BWSSB water quality datasets from archived HTML snapshots.

Parses every snapshot under `raw/`, merges the readings into the previously
published rows, and writes both dataset shapes under `data/` as Parquet and
zipped CSV:

    bwssb-water-quality       wide: one row per station and timestamp
    bwssb-water-quality-long  long: one row per station, timestamp, parameter

Merging is idempotent: a reading re-published unchanged collapses onto the
existing row, and a corrected reading replaces it with the latest scrape.
"""

import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import polars as pl
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent
RAW_DIR = ROOT / "raw"
DATA_DIR = ROOT / "data"
WIDE_NAME = "bwssb-water-quality"
LONG_NAME = "bwssb-water-quality-long"

# Published label -> canonical station name. Unknown future labels are preserved
# after basic whitespace cleanup.
STATION_NAMES = {
    "1.5 MLD Lalbagh TTP": "Lalbagh TTP (1.5 MLD)",
    "10 MLD STP HULIMAVU": "Hulimavu STP (10 MLD)",
    "150MLD STP K&C valley": "K&C Valley STP (150 MLD)",
    "20Mld KR Puram STP New": "KR Puram New STP (20 MLD)",
    "2MLD Ulsoor STP": "Ulsoor STP (2 MLD)",
    "35MLD Agaram STP": "Agaram STP (35 MLD)",
    "4 MLD Madiwala STP": "Madiwala STP (4 MLD)",
    "40MLD Doddabele STP": "Doddabele STP (40 MLD)",
    "40MLD OLD Rajacanal STP": "Rajacanal Old STP (40 MLD)",
    "4MLD Cubbon Park TTP": "Cubbon Park TTP (4 MLD)",
    "60 MLD V.Valley TTP": "V. Valley TTP (60 MLD)",
    "BELLANDUR 90 MLD": "Bellandur STP (90 MLD)",
    "CHIKKABANAVARA 5 MLD": "Chikkabanavara STP (5 MLD)",
    "Chikka Bagur 5 MLD STP": "Chikka Bagur STP (5 MLD)",
    "DODDABELE 20 MLD": "Doddabele STP (20 MLD)",
    "HORAMAVU 20 MLD": "Horamavu STP (20 MLD)",
    "Hennur 1MLD TTP": "Hennur TTP (1 MLD)",
    "K AND C VALLEY 60 MLD": "K&C Valley STP (60 MLD)",
    "KADABEESANAHALLI 50 MLD": "Kadabeesanahalli STP (50 MLD)",
    "KADUGODI 6 MLD STP": "Kadugodi STP (6 MLD)",
    "KR Puram STP 20 MLD": "KR Puram STP (20 MLD)",
    "Mailasandra STP 75 MLD": "Mailasandra STP (75 MLD)",
    "NAGASANDRA 20 MLD": "Nagasandra STP (20 MLD)",
    "NAGASANDRA OLD 20 MLD": "Nagasandra Old STP (20 MLD)",
    "RAJACANAL 40 MLD": "Rajacanal STP (40 MLD)",
    "STP Sarakki 5 MLD": "Sarakki STP (5 MLD)",
    "YELLAMALAPACHETTY 15 MLD": "Yellamalapachetty STP (15 MLD)",
    "Yelahanka 10MLD TTP": "Yelahanka TTP (10 MLD)",
}

# A reading is identified by these columns; the freshest scrape of one wins.
KEYS = ["station", "timestamp", "parameter"]
LONG_COLUMNS = [*KEYS, "value", "unit", "limit_min", "limit_max", "scraped_at"]
SNAPSHOT_STAMP = re.compile(r"(\d{8}T\d{6})Z")


def slug(text):
    """Lowercase, underscore-separated identifier: `Total Nitrogen` -> `total_nitrogen`."""
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def tidy(text):
    """Collapse whitespace and separators in a published label."""
    return re.sub(r"\s+", " ", text.replace("_", " ")).strip()


def station_name(text):
    """Return the canonical name for a published station label."""
    cleaned = tidy(text)
    return STATION_NAMES.get(cleaned, cleaned)


def limits(text):
    """Split a published limit into (min, max).

    A range (`24-27`, `0.5 to 0.9`) gives both bounds; a bare number (`10`) is
    an upper bound; anything else gives no bounds.
    """
    bounds = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", text or "")]
    if len(bounds) >= 2:
        return bounds[0], bounds[1]
    return None, (bounds[0] if bounds else None)


def parse_table(table, scraped_at):
    """Read one portal table into long-format records.

    Table layout, one column per station:

        thead row 1  (blank)      station name  ...
        thead row 2  "Parameters" timestamp     ...  "Limit"  "Unit"
        tbody rows   parameter    value         ...  limit    unit
    """
    head = table.select("thead tr")
    if len(head) < 2:
        return []

    cells = lambda row, tag: [c.get_text(strip=True) for c in row.find_all(tag)]
    names = cells(head[0], "th")[1:]
    times = cells(head[1], "th")[1 : 1 + len(names)]
    stations = [(station_name(n), t) for n, t in zip(names, times) if n]
    if not stations:
        return []

    records = []
    for row in table.select("tbody tr"):
        values = cells(row, "td")
        if len(values) < len(names) + 1:
            continue
        parameter, readings = values[0], values[1 : 1 + len(names)]
        trailing = values[1 + len(names) :] + ["", ""]
        limit_min, limit_max = limits(trailing[0])
        records += [
            {
                "station": station,
                "timestamp": timestamp,
                "parameter": slug(parameter),
                "value": reading,
                "unit": trailing[1] or None,
                "limit_min": limit_min,
                "limit_max": limit_max,
                "scraped_at": scraped_at,
            }
            for (station, timestamp), reading in zip(stations, readings)
        ]
    return records


def parse_snapshot(path):
    """Parse one archived HTML snapshot, timestamped from its filename."""
    stamp = SNAPSHOT_STAMP.search(path.name)
    scraped_at = (
        datetime.strptime(stamp.group(1), "%Y%m%dT%H%M%S").replace(tzinfo=timezone.utc)
        if stamp
        else datetime.fromtimestamp(path.stat().st_mtime, timezone.utc)
    )
    soup = BeautifulSoup(path.read_text(encoding="utf-8"), "lxml")
    return [r for t in soup.find_all("table") for r in parse_table(t, scraped_at)]


def to_long(records):
    """Cast parsed records to the long-format schema; `-` becomes a null value."""
    return pl.DataFrame(records, schema_overrides={"value": pl.String}).select(
        pl.col("station"),
        pl.col("timestamp").str.to_datetime("%Y-%m-%d %H:%M:%S", strict=False),
        pl.col("parameter"),
        pl.col("value").cast(pl.Float64, strict=False),
        pl.col("unit"),
        pl.col("limit_min").cast(pl.Float64),
        pl.col("limit_max").cast(pl.Float64),
        pl.col("scraped_at").dt.cast_time_unit("us"),
    )


def merge(*frames):
    """Combine long-format frames, keeping the freshest scrape of each reading."""
    return (
        pl.concat([f for f in frames if not f.is_empty()], how="vertical")
        .with_columns(pl.col("station").replace(STATION_NAMES))
        .sort("scraped_at")
        .unique(subset=KEYS, keep="last", maintain_order=True)
        .drop_nulls("timestamp")
        .sort(
            ["timestamp", pl.col("station").str.to_lowercase(), "parameter"],
            descending=[True, False, False],
        )
    )


def to_wide(long):
    """Pivot to one row per station and timestamp, one column per parameter."""
    wide = long.pivot(
        on="parameter", index=["station", "timestamp"], values="value", aggregate_function="last"
    )
    parameters = sorted(c for c in wide.columns if c not in ("station", "timestamp"))
    return wide.select("station", "timestamp", *parameters).sort(
        ["timestamp", pl.col("station").str.to_lowercase()],
        descending=[True, False],
    )


def write(df, name):
    """Write `df` to data/<name>.parquet and data/<name>.csv.zip."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    df.write_parquet(DATA_DIR / f"{name}.parquet")
    with zipfile.ZipFile(
        DATA_DIR / f"{name}.csv.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=9
    ) as archive:
        archive.writestr(f"{name}.csv", df.write_csv())
    print(f"{name}: {df.height:,} rows x {df.width} columns")


def main():
    published = DATA_DIR / f"{LONG_NAME}.parquet"
    frames = [pl.read_parquet(published)] if published.exists() else []
    frames += [
        to_long(records)
        for path in sorted(RAW_DIR.glob("*.html"))
        if (records := parse_snapshot(path))
    ]
    if not frames:
        raise SystemExit("No data: run fetch.py first.")

    long = merge(*frames).select(LONG_COLUMNS)
    write(to_wide(long), WIDE_NAME)
    write(long, LONG_NAME)


if __name__ == "__main__":
    main()
