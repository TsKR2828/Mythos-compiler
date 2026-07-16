"""One factual JSON ingest log for every non-dry-run invocation."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path
from typing import Any

from mythos.jsonutil import atomic_write_json, local_timestamp


def write_ingest_log(log_dir: Path, event: dict[str, Any]) -> Path:
    timestamp = local_timestamp()
    log_dir.mkdir(parents=True, exist_ok=True)
    while True:
        path = log_dir / f"ingest_{timestamp.strftime('%Y%m%d_%H%M%S')}.json"
        if not path.exists():
            break
        timestamp += timedelta(seconds=1)
    atomic_write_json(path, event)
    return path

