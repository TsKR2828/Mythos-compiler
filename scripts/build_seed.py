#!/usr/bin/env python3
"""Build the checksum-registered R3 demonstration seed into a Mythos database."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from mythos.errors import MythosError
from mythos.paths import database_path, project_root
from mythos.spacetime.seed import build_seed
from mythos.storage.database import Database


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build the registered Mythos R3 seed package")
    parser.add_argument("--db", type=Path, default=None, help="initialized Mythos database")
    parser.add_argument("--input", type=Path, default=None, help="seed package root")
    return parser


def main() -> int:
    args = _parser().parse_args()
    database = Database(args.db.resolve() if args.db is not None else database_path())
    package_root = args.input.resolve() if args.input is not None else project_root() / "input"
    try:
        result = build_seed(database, package_root)
    except (MythosError, OSError, ValueError) as error:
        print(json.dumps({"status": "ERROR", "error": str(error)}, ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
