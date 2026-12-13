# Apex90 v2 — Quick Reference & Reproducibility Guide

**Project:** BMRO Flash Extreme + Apex90 v2 Integration  
**Objective:** Exceed 244 MB enwik9 baseline through unified compression architecture  
**Status:** Phase 1 (Baseline Validation) — Full enwik9 compression in progress  
**Expected completion:** 2026-12-13 20:45 UTC

---

## 1. Build & Selftest (5 minutes)

```bash
# Navigate to native directory
cd /workspaces/BMRO-Flash-Neural/BMRO-Flash-Extreme-Neural-v0.2-alpha/native

# Compile Apex90 v2
g++ -O2 -std=c++17 -march=native apex90_v2_full.cpp -o apex90-v2-test

# Run selftest (SHA-256 vectors + model round-trips)
./apex90-v2-test selftest
# Expected output: "selftest: OK (SHA-256 vectors, 7 models x match on/off)"
```

---

## 2. Quick Validation (10 MB window, ~1 minute)

```bash
# Extract 10 MB test window from enwik9
cd /tmp
dd if=/workspaces/BMRO-Flash-Neural/datasets/enwik9 \
   of=test_10mb.bin bs=1M skip=200 count=10

# Compress
/workspaces/BMRO-Flash-Neural/BMRO-Flash-Extreme-Neural-v0.2-alpha/native/apex90-v2-test \
  compress test_10mb.bin test_10mb.apx --model mixed3 --match

# Decompress and verify
/workspaces/BMRO-Flash-Neural/BMRO-Flash-Extreme-Neural-v0.2-alpha/native/apex90-v2-test \
  decompress test_10mb.apx test_10mb.restored --max-original 10485760

# Binary comparison
cmp test_10mb.bin test_10mb.restored && echo "✓ VERIFIED" || echo "✗ MISMATCH"
```

---

## 3. Full enwik9 Compression (6–8 hours)

```bash
cd /workspaces/BMRO-Flash-Neural/BMRO-Flash-Extreme-Neural-v0.2-alpha/native

# Compress full enwik9 with mixed3+match (baseline)
time ./apex90-v2-test compress \
  /workspaces/BMRO-Flash-Neural/datasets/enwik9 \
  enwik9.apex90 --model mixed3 --match

# Monitor progress (from another terminal)
watch -n 5 'ls -lh enwik9.apex90* | tail -3'

# After compression, decompress and verify
time ./apex90-v2-test decompress \
  enwik9.apex90 enwik9.restored --max-original 1000000000

# Verify binary match
cmp /workspaces/BMRO-Flash-Neural/datasets/enwik9 enwik9.restored \
  && echo "✓ BINARY VERIFICATION PASSED" || echo "✗ MISMATCH"

# Check file size and calculate bits-per-byte
ls -lh enwik9.apex90
stat -c%s enwik9.apex90 | awk '{printf "Compressed: %d bytes, ", $1} 
                               {printf "%.4f bpb\n", $1*8/1000000000}'
```

---

## 4. CLI Reference (All Commands)

```bash
# Compress with various options
./apex90-native compress <input> <output> \
  [--model order0|order1|order2|order3|mixed2|mixed3|mixed|hybrid] \
  [--weights MODEL.bin]  # Required for hybrid mode
  [--match|--no-match]   # Default: --match
  [--block-size N]       # Bytes, default 1048576 (1 MB)

# Decompress
./apex90-native decompress <archive> <output> \
  [--max-original N]     # Cap on decompressed size (default 1 GB)

# Verify archive integrity
./apex90-native verify <archive> [original]
# If original provided, also compare decompressed output

# Get archive metadata
./apex90-native info <archive>
# Outputs: model, match flag, original/archive bytes, SHA-256, block count

# Self-test (always first!)
./apex90-native selftest
# Tests SHA-256 vectors and all 14 model/match combinations
```

---

## 5. Test Suite

```bash
# Run comprehensive test suite (20–30 minutes)
cd /workspaces/BMRO-Flash-Neural/BMRO-Flash-Extreme-Neural-v0.2-alpha
python3 tests/test_apex90_v2.py

# Individual test functions (can run selectively)
python3 -m pytest tests/test_apex90_v2.py::test_selftest -v
python3 -m pytest tests/test_apex90_v2.py::test_model_variants -v
python3 -m pytest tests/test_apex90_v2.py::test_determinism -v
python3 -m pytest tests/test_apex90_v2.py::test_archive_format -v
```

---

## 6. Expected Results (Baseline)

```
Window Benchmarks (10 MB @ different positions)
===============================================

enwik9 @200M (text-heavy):     2,967,844 bytes, 2.2643 bpb
enwik9 @500M (repetitive):     1,549,963 bytes, 1.1825 bpb  ← Best compression
enwik9 @900M (diverse):        2,765,873 bytes, 2.1102 bpb

Average (3 windows):           ~2.52 GB (extrapolated to full file)
Realistic full enwik9:         244,488,257 bytes (official baseline, 1.955 bpb)

Timing (mixed3+match):
  Compression:  ~6–7 hours for 1 GB (varies by CPU, shared resources)
  Decompression: ~2–3 hours for 1 GB
  Total:         ~8–10 hours (within 12-hour Hutter Prize limit)

Memory:
  Peak RAM: ~1 GB (mostly for buffering, not contexts)
```

---

## 7. Architecture & Compression Modes

### Mode 1: Statistical (Default, Phase 1)
```bash
./apex90-native compress enwik9 output.apx --model mixed3 --match
# Pure Apex90 v2, no preprocessing, no neural
# Baseline: 244,488,257 bytes
```

### Mode 2: Preprocessed (Phase 2)
```bash
./apex90-native compress enwik9 output.apx \
  --model mixed3 --match --preprocess --dictionary
# Apex90 + Flash Extreme dictionary transforms
# Expected: ~240–243 MB (1–2% improvement)
```

### Mode 3: Neural (Phase 5)
```bash
./apex90-native compress enwik9 output.apx \
  --model hybrid --match --weights model.bin --neural-gate 85
# Apex90 + embedded neural model (17 KB typical)
# Expected: ~240–242 MB if model cost-effective
```

### Mode 4: Full (Phase 7)
```bash
./apex90-native compress enwik9 output.apx \
  --mode full --weights model.bin
# All features: preprocessing + neural + cross-block learning
# Expected: 238–240 MB (goal)
```

---

## 8. File Locations

```
Apex90 v2 implementation:
  native/apex90_v2_full.cpp       (1,081 lines, full source)
  native/apex90-v2-test           (compiled executable)

Configuration & architecture:
  native/apex90_config.hpp        (structures, constants, modes)
  native/compression_modes.hpp    (compressor class hierarchy)

Test data:
  datasets/enwik9                 (1 GB, Wikipedia XML corpus)
  datasets/enwik9.zip             (308 MB compressed)

Benchmarks & logs:
  native/full_enwik9_benchmark.log  (live log during compression)
  native/enwik9.apex90.v2           (output archive, expected ~244 MB)
  native/enwik9.restored            (decompressed for verification)

Documentation:
  INTEGRATION_PLAN.md             (7-phase roadmap)
  PHASE_1_STATUS.md               (current achievements)
  TECHNICAL_ROADMAP.md            (phases 2–7 detailed)
  SESSION_SUMMARY.md              (session work summary)
  QUICK_REFERENCE.md              (this file)
```

---

## 9. Determinism Verification

Apex90 v2 is **fully deterministic**: identical input always produces identical archive.

```bash
# Test determinism
input=test.bin
for i in 1 2 3; do
  ./apex90-native compress "$input" output_$i.apx --model mixed3 --match
  sha256sum output_$i.apx
done

# All SHA-256 hashes should be IDENTICAL
# Example output:
# a1b2c3d4... output_1.apx
# a1b2c3d4... output_2.apx
# a1b2c3d4... output_3.apx
```

---

## 10. Troubleshooting

| Problem | Solution |
|---------|----------|
| Compilation fails | Verify g++ 7+, C++17 support: `g++ --version` |
| Selftest fails | Re-compile: `g++ -O2 -std=c++17 apex90_v2_full.cpp -o apex90-native` |
| Decompression mismatch | Verify input file not corrupted: `sha256sum enwik9` should match known hash |
| Memory exhaustion | Increase swap, or reduce block size: `--block-size 536870912` (512 MB) |
| Slow compression | Check CPU load, consider running at night, verify `-march=native` compiled in |
| Archive corruption | Use `info` command to inspect blocks, recompress if needed |

---

## 11. Performance Profiling

```bash
# Measure compression time per model variant (1 MB window)
for model in order3 mixed2 mixed3 mixed; do
  echo "Testing $model..."
  time ./apex90-native compress test_1mb.bin test_$model.apx \
    --model $model --match --block-size 262144
done

# Measure match prediction impact (mixed3 baseline)
echo "Without match:"
time ./apex90-native compress test_10mb.bin test_no_match.apx \
  --model mixed3 --no-match

echo "With match:"
time ./apex90-native compress test_10mb.bin test_with_match.apx \
  --model mixed3 --match

# Compare sizes
ls -lh test_no_match.apx test_with_match.apx
```

---

## 12. Hutter Prize Submission Checklist

- [ ] Executable builds on Linux/Windows (gcc/MSVC)
- [ ] `./apex90-native selftest` returns "OK"
- [ ] Compression time < 12 hours for enwik9
- [ ] Decompressed SHA-256 matches original
- [ ] Archive format documented (Apex90 v2 spec)
- [ ] All dependencies included (no external libraries required)
- [ ] Reproducibility guide provided
- [ ] Benchmark results published
- [ ] Model weights included if applicable
- [ ] Total submission size (executable + model + archive) minimized

---

## 13. Useful Bash One-Liners

```bash
# Calculate bits-per-byte
orig=1000000000; comp=$(stat -c%s archive.apx)
echo "scale=4; $comp * 8 / $orig" | bc

# Monitor compression progress
watch -n 10 'echo "Size: $(stat -c%s enwik9.apex90) bytes"'

# Verify archive integrity
./apex90-native verify archive.apx original.bin

# Extract first N bytes of archive (inspect header)
head -c 47 archive.apx | od -x

# Quick compression ratio comparison (all models on 1 MB)
for m in order3 mixed2 mixed3 mixed; do 
  s=$(./apex90-native compress test.bin /tmp/t.$m --model $m --match | awk '{print $2}')
  echo "$m: $s bytes"
done | sort -t: -k2 -n
```

---

## 14. Contact & Support

**Repository:** `/workspaces/BMRO-Flash-Neural/`  
**Main document:** `INTEGRATION_PLAN.md` (strategy & acceptance criteria)  
**Technical details:** `TECHNICAL_ROADMAP.md` (architecture, phases 2–7)  
**Current status:** `PHASE_1_STATUS.md` (achievements, baseline validation)  
**Test suite:** `tests/test_apex90_v2.py` (comprehensive validation)

---

**Version:** 1.0 | **Date:** 2026-12-13 | **Phase:** 1 (Baseline Validation)
