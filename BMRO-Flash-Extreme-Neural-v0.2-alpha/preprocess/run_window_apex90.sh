#!/bin/bash
# Queued formal window comparison. Refuses to run beside the Phase 1 corpus job.
# Does not replace apex90-v2-test and does not read enwik9.
set -euo pipefail
cd "$(dirname "$0")/.."
if ps -eo args | grep -E '[a]pex90-v2-test compress .*enwik9' >/dev/null; then
  echo "Phase 1 corpus compression is running; Apex90 window recompression stays queued."
  exit 0
fi
EXE="./native/apex90-v2-test"
if [[ ! -x "$EXE" ]]; then
  echo "missing $EXE" >&2
  exit 1
fi
python3 - <<'PY'
import hashlib, subprocess, sys
from pathlib import Path
sys.path.insert(0, ".")
from preprocess.pipeline import MODES, decode, encode
windows = {
    "200m": Path("/tmp/apex90_tests/coverage_200m.bin"),
    "500m": Path("/tmp/apex90_tests/coverage_500m.bin"),
    "900m": Path("/tmp/apex90_tests/coverage_900m.bin"),
}
exe = "./native/apex90-v2-test"
out = Path("/tmp/apex90_phase2")
out.mkdir(exist_ok=True)
for name, src in windows.items():
    raw = src.read_bytes()
    for mode in MODES:
        transformed = encode(raw, mode)
        blob = out / f"{name}.{mode}.fxp"
        arch = out / f"{name}.{mode}.apx"
        restored = out / f"{name}.{mode}.restored"
        blob.write_bytes(transformed)
        subprocess.run([exe, "compress", str(blob), str(arch), "--model", "mixed3", "--match"], check=True)
        if restored.exists():
            restored.unlink()
        subprocess.run([exe, "decompress", str(arch), str(restored), "--max-original", str(len(transformed))], check=True)
        back = decode(restored.read_bytes())
        if back != raw or hashlib.sha256(back).digest() != hashlib.sha256(raw).digest():
            raise SystemExit(f"verification failed for {name} {mode}")
        print(f"{name} {mode}: apex90 {arch.stat().st_size} bytes, SHA-256 OK")
PY
