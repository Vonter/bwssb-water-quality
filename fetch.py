#!/usr/bin/env python3
"""Fetch the BWSSB water quality portal and archive the response.

Every run writes one timestamped HTML snapshot under `raw/`, so repeated runs
accumulate history without read-modify-write races. Run `parse.py` afterwards
to turn the snapshots into datasets.
"""

from datetime import datetime, timezone
from pathlib import Path

import requests

URL = "https://tpro.telsys.in/tpportal/bwssb"
RAW_DIR = Path(__file__).resolve().parent / "raw"
TIMEOUT = 60
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36"


def fetch(url=URL):
    response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT)
    response.raise_for_status()
    return response.text


def archive(html, fetched_at=None):
    """Write `html` to raw/bwssb_<timestamp>.html and return the path."""
    fetched_at = fetched_at or datetime.now(timezone.utc)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = RAW_DIR / f"bwssb_{fetched_at.strftime('%Y%m%dT%H%M%SZ')}.html"
    path.write_text(html, encoding="utf-8")
    return path


def main():
    path = archive(fetch())
    print(f"{path.relative_to(path.parents[1])}: {path.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
