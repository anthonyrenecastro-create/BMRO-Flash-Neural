#!/usr/bin/env python3
"""Independent window measurements for Flash Extreme front-end modes.

This script does not read datasets/enwik9 and does not start Apex90 while the
full-corpus Phase 1 process is alive. Formal Apex90 comparisons stay queued.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from preprocess.pipeline import MODES, describe  # noqa: E402

WINDOWS = {
    "200m": Path("/tmp/apex90_tests/coverage_200m.bin"),
    "500m": Path("/tmp/apex90_tests/coverage_500m.bin"),
    "900m": Path("/tmp/apex90_tests/coverage_900m.bin"),
}
# Immutable window archives from the Phase 1 test suite. Not recomputed here.
BASELINE_APEX90 = {
    "200m": 2967844,
    "500m": 1549963,
    "900m": 2765873,
}


def corpus_running() -> bool:
    proc = Path("/proc")
    if not proc.is_dir():
        return False
    for entry in proc.iterdir():
        if not entry.name.isdigit():
            continue
        try:
            cmd = (entry / "cmdline").read_bytes().replace(b"\x00", b" ")
        except OSError:
            continue
        if b"apex90-v2-test" in cmd and b"enwik9" in cmd and b"compress" in cmd:
            return True
    return False


def main() -> int:
    running = corpus_running()
    rows = []
    for name, path in WINDOWS.items():
        if not path.is_file():
            print(f"missing window {path}", file=sys.stderr)
            return 1
        raw = path.read_bytes()
        for mode in MODES:
            row = describe(raw, mode)
            row["window"] = name
            row["baseline_apex90_bytes"] = BASELINE_APEX90[name]
            row["apex90_recompressed"] = False
            rows.append(row)
            print(
                f"{name} {mode}: container {row['container_bytes']} "
                f"exact={row['exact']} sha256={row['sha256'][:12]}"
            )
    report = {
        "phase1_corpus_running": running,
        "apex90_window_recompression": (
            "deferred while Phase 1 corpus process is running"
            if running
            else "not run by this transform-only measurement"
        ),
        "note": "container_bytes includes dictionary or structural framing, not Apex90 coding",
        "rows": rows,
    }
    out = Path(__file__).with_name("window_transform_results.json")
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    os.nice(10)
    raise SystemExit(main())
