#!/usr/bin/env python3
"""Generate or byte-check the R2 ATU rules and baseline report."""

from __future__ import annotations

import argparse
import json
from typing import Sequence

from mythos.morphology.baseline import build_atu_baseline


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    result = build_atu_baseline(check=args.check)
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
