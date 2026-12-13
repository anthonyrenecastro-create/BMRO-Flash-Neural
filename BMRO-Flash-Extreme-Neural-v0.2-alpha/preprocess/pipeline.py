"""Versioned Flash Extreme dictionary and structural front-end.

Apex90 remains the statistical coder. These transforms run upstream of it and
are reversed before any claim of reconstruction. This module never calls
Apex90 and never wraps an already compressed Apex90 archive.

Container (little-endian), magic ``FXP1``, version 1:
  mode u8, reserved u8, original_len u64, sha256[32], payload.
Mode 1 stores one dictionary-encoded payload.
Modes 2 and 3 store the eight structural streams in fixed name order.
Mode 3 applies the dictionary only to streams that Flash Extreme classifies
as textual. Stream 7 (iddelta) is consumed by join when the route byte is 6;
it is not itself a route value.
"""
from __future__ import annotations

import hashlib
import struct
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "references" / "BRMO-Flash-Extreme-Starter"))
sys.path.insert(0, str(ROOT))

from brmo_extreme import transform  # noqa: E402
from structural.codec import NAMES, join, split  # noqa: E402

MAGIC = b"FXP1"
VERSION = 1
MODES = {
    "dictionary": 1,
    "structural": 2,
    "structural-dictionary": 3,
}
MODE_NAME = {v: k for k, v in MODES.items()}
HEADER = struct.Struct("<4sBBBBQ32s")  # magic, ver, mode, reserved, nparts, length, sha
PART = struct.Struct("<BII")  # transform id, raw length, stored length


def sha256(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


def _dictionary(raw: bytes) -> tuple[int, bytes]:
    encoded = transform.encode(raw)
    if transform.decode(encoded, len(raw)) != raw:
        raise RuntimeError("dictionary transform is not reversible")
    return 1, encoded


def _streams(raw: bytes, per_stream_dict: bool) -> list[tuple[str, int, bytes, int]]:
    with tempfile.TemporaryDirectory(prefix="fxp-") as tmp:
        d = Path(tmp)
        src = d / "input"
        src.write_bytes(raw)
        split(src, d)
        parts = []
        for name in NAMES:
            blob = (d / name).read_bytes()
            kind, stored = (0, blob)
            if per_stream_dict and blob and transform.looks_textual(blob):
                kind, stored = _dictionary(blob)
            parts.append((name, kind, stored, len(blob)))
    return parts


def _payload(raw: bytes, mode: int) -> tuple[int, bytes]:
    if mode == 1:
        kind, stored = _dictionary(raw)
        return 1, PART.pack(kind, len(raw), len(stored)) + stored
    parts = _streams(raw, per_stream_dict=(mode == 3))
    out = bytearray()
    for name, kind, stored, raw_len in parts:
        nb = name.encode("ascii")
        out += bytes([len(nb)]) + nb + PART.pack(kind, raw_len, len(stored)) + stored
    return len(parts), bytes(out)


def encode(raw: bytes, mode: str) -> bytes:
    if mode not in MODES:
        raise ValueError(f"unknown mode {mode}")
    mid = MODES[mode]
    nparts, payload = _payload(raw, mid)
    header = HEADER.pack(MAGIC, VERSION, mid, 0, nparts, len(raw), sha256(raw))
    return header + payload


def _take(data: bytes, pos: int, n: int) -> tuple[bytes, int]:
    end = pos + n
    if n < 0 or end > len(data):
        raise ValueError("truncated FXP1 container")
    return data[pos:end], end


def _decode_stored(kind: int, stored: bytes, raw_len: int) -> bytes:
    if kind == 0:
        if len(stored) != raw_len:
            raise ValueError("raw stream length mismatch")
        return stored
    if kind == 1:
        return transform.decode(stored, raw_len)
    raise ValueError("unknown stream transform")


def decode(data: bytes) -> bytes:
    if len(data) < HEADER.size:
        raise ValueError("truncated FXP1 header")
    magic, version, mode, _reserved, nparts, length, digest = HEADER.unpack_from(data)
    if magic != MAGIC or version != VERSION or mode not in MODE_NAME:
        raise ValueError("not an FXP1 v1 container")
    if length > 1_000_000_000:
        raise ValueError("declared length exceeds enwik9 bound")
    pos = HEADER.size
    if mode == 1:
        if nparts != 1:
            raise ValueError("dictionary container must have one part")
        head, pos = _take(data, pos, PART.size)
        kind, raw_len, stored_len = PART.unpack(head)
        stored, pos = _take(data, pos, stored_len)
        if raw_len != length:
            raise ValueError("dictionary length mismatch")
        raw = _decode_stored(kind, stored, raw_len)
    else:
        if nparts != len(NAMES):
            raise ValueError("structural container has the wrong stream count")
        with tempfile.TemporaryDirectory(prefix="fxp-") as tmp:
            d = Path(tmp)
            for expected in NAMES:
                if pos >= len(data):
                    raise ValueError("truncated stream name")
                nlen = data[pos]
                pos += 1
                name, pos = _take(data, pos, nlen)
                if name.decode("ascii") != expected:
                    raise ValueError("stream order mismatch")
                head, pos = _take(data, pos, PART.size)
                kind, raw_len, stored_len = PART.unpack(head)
                stored, pos = _take(data, pos, stored_len)
                (d / expected).write_bytes(_decode_stored(kind, stored, raw_len))
            out = d / "restored"
            join(d, out, length, digest.hex())
            raw = out.read_bytes()
    if pos != len(data):
        raise ValueError("trailing container bytes")
    if len(raw) != length or sha256(raw) != digest:
        raise ValueError("SHA-256 or size mismatch")
    return raw


def describe(raw: bytes, mode: str) -> dict:
    """Transform sizes only. Not an Apex90 compression result."""
    blob = encode(raw, mode)
    restored = decode(blob)
    return {
        "mode": mode,
        "original_bytes": len(raw),
        "container_bytes": len(blob),
        "sha256": sha256(raw).hex(),
        "restored_sha256": sha256(restored).hex(),
        "exact": restored == raw,
        "deterministic": encode(raw, mode) == blob,
    }
