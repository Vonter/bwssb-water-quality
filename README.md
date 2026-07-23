# bwssb-water-quality

Tidy dataset of treated sewage water quality readings published by the
[Bangalore Water Supply and Sewerage Board](https://tpro.telsys.in/tpportal/bwssb)
on its Real Time Continuous Water Quality Monitoring portal.

Each reading is a measurement taken at a BWSSB sewage or tertiary treatment
plant, covering 28 stations and 12 parameters.

View the raw dataset
[here](https://hyparam.github.io/demos/hyparquet/?key=https%3A%2F%2Fraw.githubusercontent.com%2FVonter%2Fbwssb-water-quality%2Fmain%2Fdata%2Fbwssb-water-quality.parquet).

## Data

The dataset is published in two versions, each as
[Parquet](https://raw.githubusercontent.com/Vonter/bwssb-water-quality/main/data/bwssb-water-quality.parquet)
and a
[zipped CSV](https://raw.githubusercontent.com/Vonter/bwssb-water-quality/main/data/bwssb-water-quality.csv.zip):

* `data/bwssb-water-quality` - wide: one row per station and timestamp, one
  column per parameter. Use this for analysis and plotting ([Parquet](https://raw.githubusercontent.com/Vonter/bwssb-water-quality/main/data/bwssb-water-quality.parquet) or [Zipped CSV](https://raw.githubusercontent.com/Vonter/bwssb-water-quality/main/data/bwssb-water-quality.csv.zip))
* `data/bwssb-water-quality-long` - long: one row per station, timestamp and
  parameter, carrying each parameter's unit and permissible limits ([Parquet](https://raw.githubusercontent.com/Vonter/bwssb-water-quality/main/data/bwssb-water-quality-long.parquet) or [Zipped CSV](https://raw.githubusercontent.com/Vonter/bwssb-water-quality/main/data/bwssb-water-quality-long.csv.zip))

See [DATA.md](DATA.md) for the schema and data dictionary.

## Generate

Install [uv](https://docs.astral.sh/uv/), then run:

```sh
uv sync
uv run fetch.py
uv run parse.py
```

`fetch.py` archives one timestamped HTML snapshot of the portal under `raw/`.
`parse.py` parses every snapshot, merges the readings into the published rows,
normalizes station names, and rewrites both dataset shapes under `data/` in
reverse chronological order.

The portal only exposes each station's latest readings, so history comes from
running `fetch.py` on a schedule. `parse.py` is idempotent and can be re-run at
any time.

## License

This bwssb-water-quality dataset is made available under the
[Open Database License](https://opendatacommons.org/licenses/odbl/1-0/).

Some individual contents of the database are under copyright by the Bangalore
Water Supply and Sewerage Board.

You are free:

* **To share**: To copy, distribute and use the database.
* **To create**: To produce works from the database.
* **To adapt**: To modify, transform and build upon the database.

As long as you:

* **Attribute**: You must attribute any public use of the database, or works produced from the database, in the manner specified in the ODbL. For any use or redistribution of the database, or works produced from it, you must make clear to others the license of the database and keep intact any notices on the original database.
* **Share-Alike**: If you publicly use any adapted version of this database, or works produced from an adapted database, you must also offer that adapted database under the ODbL.
* **Keep open**: If you redistribute the database, or an adapted version of it, then you may use technological measures that restrict the work (such as DRM) as long as you also redistribute a version without such measures.

## Source

The data comes from the
[Real Time Continuous Water Quality Monitoring](https://tpro.telsys.in/tpportal/bwssb)
portal operated by the Bangalore Water Supply and Sewerage Board.

## AI declaration

Code and documentation in this repository were written with AI assistance.
