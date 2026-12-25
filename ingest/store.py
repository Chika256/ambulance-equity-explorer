"""Save downloads in data/raw and record where each came from.

A file is downloaded once. Delete it to fetch it again. data/published/sources.csv records the
address, the date, the licence and a checksum.
"""

import csv
import hashlib
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

RAW = Path("data/raw")
LOG = Path("data/published/sources.csv")
FIELDS = ["file", "url", "downloaded", "licence", "sha256"]
LICENCE = "Open Government Licence v3.0"


def save(jobs: dict[str, Callable[[], tuple[str, bytes]]]) -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    known = {}
    if LOG.exists():
        with LOG.open(encoding="utf-8", newline="") as file:
            known = {row["file"]: row for row in csv.DictReader(file)}
    wanted = [name for name in jobs if not (RAW / name).exists()]
    with ThreadPoolExecutor(4) as pool:
        results = pool.map(lambda name: jobs[name](), wanted)
        for name, (url, body) in zip(wanted, results, strict=True):
            (RAW / name).write_bytes(body)
            known[name] = {
                "file": name,
                "url": url,
                "downloaded": date.today().isoformat(),
                "licence": LICENCE,
                "sha256": hashlib.sha256(body).hexdigest(),
            }
            print(f"{name}: {len(body):,} bytes")
    with LOG.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(known[name] for name in sorted(known))
