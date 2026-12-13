#!/usr/bin/env python3
"""Reversibility tests for the Flash Extreme front-end. Does not invoke Apex90."""
import hashlib
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from preprocess.pipeline import MODES, decode, encode  # noqa: E402

WINDOWS = {
    "200m": Path("/tmp/apex90_tests/coverage_200m.bin"),
    "500m": Path("/tmp/apex90_tests/coverage_500m.bin"),
    "900m": Path("/tmp/apex90_tests/coverage_900m.bin"),
}


def _xml() -> bytes:
    lines = []
    for i in range(50):
        lines.append(f"<page>\n<title>Sample Title {i % 7}</title>\n".encode())
        lines.append(f"  <id>{1000 + i}</id>\n".encode())
        lines.append(f"  <revision>\n    <parentid>{1000 + i - (i > 0)}</parentid>\n".encode())
        lines.append(b"    <contributor><username>Editor</username></contributor>\n")
        lines.append(b"    <timestamp>2020-01-01T00:00:00Z</timestamp>\n")
        lines.append(b"    <text>The reversible dictionary word appears repeatedly.</text>\n")
        lines.append(b"  </revision>\n</page>\n")
    return b"".join(lines)


class PreprocessTests(unittest.TestCase):
    def test_synthetic_all_modes(self):
        raw = _xml()
        for mode in MODES:
            blob = encode(raw, mode)
            self.assertEqual(blob[:4], b"FXP1")
            self.assertEqual(encode(raw, mode), blob)
            restored = decode(blob)
            self.assertEqual(restored, raw)
            self.assertEqual(hashlib.sha256(restored).digest(), hashlib.sha256(raw).digest())

    def test_dictionary_escape(self):
        raw = b"word word word \xff literal text\n"
        restored = decode(encode(raw, "dictionary"))
        self.assertEqual(restored, raw)

    def test_windows_if_present(self):
        missing = [p for p in WINDOWS.values() if not p.is_file()]
        if missing:
            self.skipTest("extracted windows are not on this machine")
        for name, path in WINDOWS.items():
            raw = path.read_bytes()
            for mode in MODES:
                with self.subTest(window=name, mode=mode):
                    blob = encode(raw, mode)
                    restored = decode(blob)
                    self.assertEqual(restored, raw)
                    self.assertEqual(
                        hashlib.sha256(restored).hexdigest(),
                        hashlib.sha256(raw).hexdigest(),
                    )


if __name__ == "__main__":
    unittest.main(verbosity=2)
