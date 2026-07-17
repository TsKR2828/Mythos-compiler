#!/usr/bin/env python3
"""Build or byte-check the licensed AFT golden fixtures."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

from mythos.morphology.golden import build_golden_corpus


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--check", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    result = build_golden_corpus(args.source, args.output_dir, check=args.check)
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
