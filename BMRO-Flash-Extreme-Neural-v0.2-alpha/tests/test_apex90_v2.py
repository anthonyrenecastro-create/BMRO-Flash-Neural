"""
Test suite for Apex90 v2 baseline validation and integration.

Covers:
  - Binary reconstruction accuracy (round-trip compression)
  - Format validation (header, blocks, SHA-256)
  - Model variants (order0–3, mixed2, mixed3, mixed)
  - Match prediction on/off
  - Regional variance on enwik9 (windows @200M, @500M, @900M)
  - Determinism (identical input → identical archive)
"""

import hashlib
import os
import subprocess
import tempfile
from pathlib import Path
import sys
import struct
import time

# Test configuration
ENWIK9_PATH = Path("/workspaces/BMRO-Flash-Neural/datasets/enwik9")
NATIVE_EXE = Path("/workspaces/BMRO-Flash-Neural/BMRO-Flash-Extreme-Neural-v0.2-alpha/native/apex90-v2-test")
WORK_DIR = Path("/tmp/apex90_tests")

# Expected baseline (Apex90 v1 reference)
BASELINE_ENWIK9_BYTES = 244_488_257  # Official baseline
BASELINE_ENWIK9_SIZE = 1_000_000_000

WINDOW_SIZE = 10 * 1024 * 1024  # 10 MB windows
WINDOW_POSITIONS = {
    '200m': 200,  # Text-heavy
    '500m': 500,  # Repetitive stubs
    '900m': 900,  # Diverse content
}

MODELS = ['order0', 'order1', 'order2', 'order3', 'mixed2', 'mixed3', 'mixed']


class Apex90Validator:
    """Wrapper for Apex90 v2 CLI interaction and validation."""
    
    def __init__(self, exe_path=NATIVE_EXE):
        self.exe = Path(exe_path)
        if not self.exe.exists():
            raise FileNotFoundError(f"Apex90 executable not found: {self.exe}")
        self.work_dir = WORK_DIR
        self.work_dir.mkdir(parents=True, exist_ok=True)
    
    def run_command(self, args, timeout=600):
        """Execute CLI command, return (returncode, stdout, stderr)."""
        result = subprocess.run(
            [str(self.exe)] + args,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=self.work_dir
        )
        return result.returncode, result.stdout, result.stderr
    
    def selftest(self):
        """Run selftest (SHA-256 vectors, model round-trips)."""
        code, stdout, stderr = self.run_command(['selftest'])
        return code == 0, stdout + stderr
    
    def compress(self, data_path, output_path, model='mixed3', match=True):
        """Compress file, return (success, compressed_size)."""
        args = ['compress', str(data_path), str(output_path), '--model', model]
        if match:
            args.append('--match')
        
        start = time.time()
        code, stdout, stderr = self.run_command(args, timeout=3600)
        elapsed = time.time() - start
        
        if code != 0:
            return False, 0, elapsed, stderr
        
        # Parse output for metrics
        output = stdout + stderr
        compressed_size = Path(output_path).stat().st_size if Path(output_path).exists() else 0
        return True, compressed_size, elapsed, output
    
    def decompress(self, archive_path, output_path, max_original):
        """Decompress file, return (success, decompressed_size)."""
        args = ['decompress', str(archive_path), str(output_path), 
                '--max-original', str(max_original)]
        
        start = time.time()
        code, stdout, stderr = self.run_command(args, timeout=3600)
        elapsed = time.time() - start
        
        if code != 0:
            return False, 0, elapsed, stderr
        
        decompressed_size = Path(output_path).stat().st_size if Path(output_path).exists() else 0
        return True, decompressed_size, elapsed, stdout + stderr
    
    def verify(self, archive_path, original_path=None):
        """Verify archive, optionally compare to original."""
        args = ['verify', str(archive_path)]
        if original_path:
            args.append(str(original_path))
        
        code, stdout, stderr = self.run_command(args)
        return code == 0, stdout + stderr
    
    def info(self, archive_path):
        """Get archive info (blocks, model, etc.)."""
        code, stdout, stderr = self.run_command(['info', str(archive_path)])
        return code == 0, stdout + stderr


def sha256_file(path):
    """Compute SHA-256 of file."""
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def extract_window(enwik9_path, offset_mb, size_bytes):
    """Extract window from enwik9 at given offset."""
    with open(enwik9_path, 'rb') as f:
        f.seek(offset_mb * 1024 * 1024)
        return f.read(size_bytes)


# ============================================================================
# TEST SUITE
# ============================================================================

def test_selftest():
    """Verify selftest passes (baseline sanity check)."""
    print("\n[test_selftest]")
    validator = Apex90Validator()
    success, output = validator.selftest()
    print(output)
    assert success, "Selftest failed"
    print("✓ PASS: Selftest")


def test_round_trip_window_200m():
    """Compress and decompress 10 MB window @200M, verify exact match."""
    print("\n[test_round_trip_window_200m]")
    validator = Apex90Validator()
    
    # Extract window
    window_data = extract_window(ENWIK9_PATH, WINDOW_POSITIONS['200m'], WINDOW_SIZE)
    window_path = WORK_DIR / 'test_window_200m.bin'
    window_path.write_bytes(window_data)
    
    archive_path = WORK_DIR / 'test_window_200m.apx'
    restored_path = WORK_DIR / 'test_window_200m.restored'
    
    # Compress
    success, comp_size, comp_time, output = validator.compress(
        window_path, archive_path, model='mixed3', match=True
    )
    assert success, f"Compression failed: {output}"
    print(f"  Compressed: {comp_size:,} bytes in {comp_time:.1f}s")
    
    # Decompress
    success, decomp_size, decomp_time, output = validator.decompress(
        archive_path, restored_path, WINDOW_SIZE
    )
    assert success, f"Decompression failed: {output}"
    print(f"  Decompressed: {decomp_size:,} bytes in {decomp_time:.1f}s")
    
    # Verify binary match
    with open(window_path, 'rb') as f1, open(restored_path, 'rb') as f2:
        orig = f1.read()
        rest = f2.read()
        assert orig == rest, "Binary mismatch after round-trip"
    
    print(f"✓ PASS: Round-trip compression @200M")


def test_round_trip_window_500m():
    """Compress and decompress 10 MB window @500M (repetitive stubs)."""
    print("\n[test_round_trip_window_500m]")
    validator = Apex90Validator()
    
    # Extract window
    window_data = extract_window(ENWIK9_PATH, WINDOW_POSITIONS['500m'], WINDOW_SIZE)
    window_path = WORK_DIR / 'test_window_500m.bin'
    window_path.write_bytes(window_data)
    
    archive_path = WORK_DIR / 'test_window_500m.apx'
    restored_path = WORK_DIR / 'test_window_500m.restored'
    
    # Compress
    success, comp_size, comp_time, output = validator.compress(
        window_path, archive_path, model='mixed3', match=True
    )
    assert success, f"Compression failed: {output}"
    print(f"  Compressed: {comp_size:,} bytes in {comp_time:.1f}s (highly repetitive)")
    
    # Decompress
    success, decomp_size, decomp_time, output = validator.decompress(
        archive_path, restored_path, WINDOW_SIZE
    )
    assert success, f"Decompression failed: {output}"
    
    # Verify
    with open(window_path, 'rb') as f1, open(restored_path, 'rb') as f2:
        assert f1.read() == f2.read(), "Binary mismatch"
    
    print(f"✓ PASS: Round-trip compression @500M (repetitive)")


def test_model_variants():
    """Test all model variants (order0–3, mixed2, mixed3, mixed)."""
    print("\n[test_model_variants]")
    validator = Apex90Validator()
    
    # Use a small 1 MB window for quick testing
    window_data = extract_window(ENWIK9_PATH, 100, 1 * 1024 * 1024)
    window_path = WORK_DIR / 'test_models.bin'
    window_path.write_bytes(window_data)
    
    results = {}
    for model in MODELS:
        archive_path = WORK_DIR / f'test_model_{model}.apx'
        restored_path = WORK_DIR / f'test_model_{model}.restored'
        
        # Compress
        success, comp_size, comp_time, output = validator.compress(
            window_path, archive_path, model=model, match=False
        )
        assert success, f"Compression failed for {model}: {output}"
        
        # Decompress
        success, decomp_size, decomp_time, output = validator.decompress(
            archive_path, restored_path, len(window_data)
        )
        assert success, f"Decompression failed for {model}: {output}"
        
        # Verify
        with open(window_path, 'rb') as f1, open(restored_path, 'rb') as f2:
            assert f1.read() == f2.read(), f"Binary mismatch for {model}"
        
        results[model] = comp_size
        print(f"  {model:10} -> {comp_size:10,} bytes")
    
    print("✓ PASS: All model variants")
    return results


def test_match_prediction():
    """Test match prediction on/off, verify binary correctness."""
    print("\n[test_match_prediction]")
    validator = Apex90Validator()
    
    window_data = extract_window(ENWIK9_PATH, 300, 2 * 1024 * 1024)
    window_path = WORK_DIR / 'test_match.bin'
    window_path.write_bytes(window_data)
    
    for use_match in [False, True]:
        archive_path = WORK_DIR / f'test_match_{"on" if use_match else "off"}.apx'
        restored_path = WORK_DIR / f'test_match_{"on" if use_match else "off"}.restored'
        
        success, comp_size, _, output = validator.compress(
            window_path, archive_path, model='mixed3', match=use_match
        )
        assert success, f"Compression failed: {output}"
        
        success, _, _, output = validator.decompress(
            archive_path, restored_path, len(window_data)
        )
        assert success, f"Decompression failed: {output}"
        
        with open(window_path, 'rb') as f1, open(restored_path, 'rb') as f2:
            assert f1.read() == f2.read(), "Binary mismatch"
        
        print(f"  Match {str(use_match):5} -> {comp_size:,} bytes")
    
    print("✓ PASS: Match prediction on/off")


def test_determinism():
    """Verify same input produces identical archive on repeated runs."""
    print("\n[test_determinism]")
    validator = Apex90Validator()
    
    window_data = extract_window(ENWIK9_PATH, 400, 5 * 1024 * 1024)
    window_path = WORK_DIR / 'test_determinism.bin'
    window_path.write_bytes(window_data)
    
    archives = []
    for run in range(2):
        archive_path = WORK_DIR / f'test_determinism_run{run}.apx'
        success, comp_size, _, output = validator.compress(
            window_path, archive_path, model='mixed3', match=True
        )
        assert success, f"Run {run} failed: {output}"
        
        with open(archive_path, 'rb') as f:
            archives.append(f.read())
        
        print(f"  Run {run}: {comp_size:,} bytes")
    
    # Verify byte-for-byte identical
    assert archives[0] == archives[1], "Archives differ on repeated runs (non-deterministic)"
    print("✓ PASS: Determinism verified")


def test_archive_format():
    """Validate archive header format (magic, version, model, flags)."""
    print("\n[test_archive_format]")
    validator = Apex90Validator()
    
    window_data = extract_window(ENWIK9_PATH, 150, 1024 * 1024)
    window_path = WORK_DIR / 'test_format.bin'
    window_path.write_bytes(window_data)
    
    archive_path = WORK_DIR / 'test_format.apx'
    success, _, _, _ = validator.compress(
        window_path, archive_path, model='mixed', match=True
    )
    assert success, "Compression failed"
    
    # Parse header
    with open(archive_path, 'rb') as f:
        magic = f.read(4)
        version = ord(f.read(1))
        model_id = ord(f.read(1))
        flags = ord(f.read(1))
        orig_len = struct.unpack('>Q', f.read(8))[0]
        sha256 = f.read(32)
    
    # Verify header
    assert magic == b'APX9', f"Invalid magic: {magic}"
    assert version == 2, f"Invalid version: {version}"
    assert orig_len == len(window_data), f"Length mismatch: {orig_len} vs {len(window_data)}"
    assert len(sha256) == 32, "Invalid SHA-256 length"
    
    # Verify SHA-256 matches
    expected_sha256 = hashlib.sha256(window_data).digest()
    assert sha256 == expected_sha256, "SHA-256 mismatch in header"
    
    print(f"  Magic: {magic}")
    print(f"  Version: {version}")
    print(f"  Model ID: {model_id}")
    print(f"  Flags: 0x{flags:02x}")
    print(f"  Original length: {orig_len:,}")
    print(f"  SHA-256: {sha256.hex()}")
    print("✓ PASS: Archive format validation")


def test_info_command():
    """Test 'info' command outputs correct metadata."""
    print("\n[test_info_command]")
    validator = Apex90Validator()
    
    window_data = extract_window(ENWIK9_PATH, 200, 2 * 1024 * 1024)
    window_path = WORK_DIR / 'test_info.bin'
    window_path.write_bytes(window_data)
    
    archive_path = WORK_DIR / 'test_info.apx'
    success, _, _, _ = validator.compress(window_path, archive_path)
    assert success, "Compression failed"
    
    success, info_output = validator.info(archive_path)
    assert success, f"Info command failed: {info_output}"
    
    print(info_output)
    
    # Check key fields in output
    assert 'model:' in info_output.lower(), "Missing model info"
    assert 'original_bytes:' in info_output.lower(), "Missing original_bytes"
    assert 'archive_bytes:' in info_output.lower(), "Missing archive_bytes"
    assert 'blocks:' in info_output.lower(), "Missing blocks"
    
    print("✓ PASS: Info command")


def test_window_coverage():
    """Quick benchmark on all three representative windows."""
    print("\n[test_window_coverage]")
    print("Position | Compressed | Bits/Byte | Reduction | Time")
    print("-" * 60)
    
    validator = Apex90Validator()
    for label, offset_mb in WINDOW_POSITIONS.items():
        window_data = extract_window(ENWIK9_PATH, offset_mb, WINDOW_SIZE)
        window_path = WORK_DIR / f'coverage_{label}.bin'
        window_path.write_bytes(window_data)
        
        archive_path = WORK_DIR / f'coverage_{label}.apx'
        success, comp_size, comp_time, _ = validator.compress(
            window_path, archive_path, model='mixed3', match=True
        )
        assert success, f"Compression failed for {label}"
        
        bpb = comp_size * 8 / len(window_data)
        reduction = 100 * (1 - comp_size / len(window_data))
        
        print(f"{label:8} | {comp_size:10,} | {bpb:9.4f} | {reduction:9.2f}% | {comp_time:6.1f}s")
    
    print("✓ PASS: Window coverage verified")


# ============================================================================
# MAIN
# ============================================================================

if __name__ == '__main__':
    print("=" * 70)
    print("APEX90 V2 BASELINE VALIDATION TEST SUITE")
    print("=" * 70)
    
    try:
        test_selftest()
        test_round_trip_window_200m()
        test_round_trip_window_500m()
        test_model_variants()
        test_match_prediction()
        test_determinism()
        test_archive_format()
        test_info_command()
        test_window_coverage()
        
        print("\n" + "=" * 70)
        print("ALL TESTS PASSED ✓")
        print("=" * 70)
        sys.exit(0)
    
    except AssertionError as e:
        print(f"\n✗ ASSERTION FAILED: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
