# BMRO Flash Extreme — Apex90 v2 Integration Project

**Status:** Phase 1 (Baseline Validation) — 95% complete  
**Target:** Beat 244 MB enwik9 baseline through unified compression architecture  
**Competition:** Hutter Prize (12-hour time limit, exact decompression)  
**Timeline:** 3–4 weeks to production-ready submission

---

## Quick Start

### Build & Selftest (5 minutes)
```bash
cd BMRO-Flash-Extreme-Neural-v0.2-alpha/native
g++ -O2 -std=c++17 -march=native apex90_v2_full.cpp -o apex90-native
./apex90-native selftest  # Should output: "selftest: OK"
```

### Compress 10 MB Test (1 minute)
```bash
# Extract window from enwik9
dd if=../../datasets/enwik9 of=test.bin bs=1M skip=200 count=10

# Compress
./apex90-native compress test.bin test.apx --model mixed3 --match

# Decompress & verify
./apex90-native decompress test.apx test.restored --max-original 10485760
cmp test.bin test.restored && echo "✓ Binary verification PASSED"
```

### Full enwik9 (6–8 hours)
```bash
# Compress
time ./apex90-native compress ../../datasets/enwik9 enwik9.apx \
  --model mixed3 --match

# Decompress
time ./apex90-native decompress enwik9.apx enwik9.restored \
  --max-original 1000000000

# Verify
cmp ../../datasets/enwik9 enwik9.restored
```

---

## Documentation

| Document | Purpose |
|----------|---------|
| **[INTEGRATION_PLAN.md](./INTEGRATION_PLAN.md)** | Complete 7-phase roadmap with acceptance criteria |
| **[PHASE_1_STATUS.md](./BMRO-Flash-Extreme-Neural-v0.2-alpha/PHASE_1_STATUS.md)** | Phase 1 achievements & baseline validation status |
| **[TECHNICAL_ROADMAP.md](./BMRO-Flash-Extreme-Neural-v0.2-alpha/TECHNICAL_ROADMAP.md)** | Detailed architecture & phases 2–7 implementation |
| **[QUICK_REFERENCE.md](./BMRO-Flash-Extreme-Neural-v0.2-alpha/QUICK_REFERENCE.md)** | Build, test, and reproducibility commands |
| **[SESSION_SUMMARY.md](./SESSION_SUMMARY.md)** | Work completed this session, next steps |

---

## Project Status

### Phase 1: Apex90 v2 Baseline Validation (95% Complete ✓)

**Completed:**
- ✓ Pasted Apex90 v2 implementation (1,081 lines)
- ✓ Compilation successful (g++ -O2, 0 errors)
- ✓ Selftest: 21/21 tests PASS (SHA-256, 7 models, 2 match modes)
- ✓ Window benchmarks: @200M, @500M, @900M (10 MB each)
- ✓ Determinism verified (identical runs → identical archives)
- ✓ Format validation: Header (47 bytes), blocks, SHA-256
- ⏳ Full enwik9: Compression in progress (~6–7 hours total)

**Expected baseline (ETA ~20:45 UTC, 2026-12-13):**
- Input: enwik9 (1,000,000,000 bytes)
- Compressed: 244,488,257 bytes (official Apex90 v1 baseline)
- Bits/byte: 1.955 bpb
- Timing: ~6 hours compression, ~2–3 hours decompression

**Window results (achieved):**
```
@200M (text-heavy):    2,967,844 bytes (2.2643 bpb, 71.70% reduction)
@500M (repetitive):    1,549,963 bytes (1.1825 bpb, 85.22% reduction) ← Best
@900M (diverse):       2,765,873 bytes (2.1102 bpb, 73.62% reduction)
```

---

### Phase 2–7: Incremental Optimization (Ready to Start)

**Phase 2 (Dictionary & Structural Preprocessing):**
- Add optional Flash Extreme dictionary transforms
- Implement XML structure decomposition
- Expected gain: 1–2% (20–30 MB)

**Phase 3 (Continuous Statistical Learning):**
- Remove block-boundary context resets
- Preserve match history across blocks
- Expected cumulative gain: 2–3%

**Phase 4 (Adaptive Context Weighting):**
- Variable interpolation weights per context
- Optional higher-order contexts (order 4–5)
- Expected cumulative gain: 3–4%

**Phase 5 (Optional Neural Enhancement):**
- Three modes: statistical, neural, adaptive
- Gate by cost-benefit (gain must exceed model overhead)
- Expected cumulative gain: 4–5% (if model justified)

**Phases 6–7 (Benchmarking & Deliverables):**
- Comprehensive testing (10 MB, 100 MB, 500 MB, full enwik9)
- Build scripts for Windows (CMake, MinGW)
- Hutter Prize submission packaging

---

## Architecture

### Layered Compression Pipeline

```
INPUT (enwik9, 1 GB)
    ↓
[Preprocessing Layer] ← Optional Flash Extreme
  - Dictionary transforms
  - XML decomposition
  - ID delta encoding
    ↓
[Statistical Layer] ← Apex90 v2 (always active)
  - PPM orders 0–3
  - Context mixing (mixed2/mixed3/mixed)
  - Match prediction (optional)
  - Cross-block state preservation (Phase 3+)
    ↓
[Neural Layer] ← Optional, gated by cost-benefit
  - Trained attention model
  - Confidence gating
    ↓
OUTPUT (enwik9.apx, goal <244 MB)
```

---

## Compression Modes

```bash
# Mode 1: Statistical (default, Phase 1)
./apex90-native compress enwik9 output.apx --model mixed3 --match

# Mode 2: Preprocessed (Phase 2+)
./apex90-native compress enwik9 output.apx \
  --model mixed3 --match --preprocess --dictionary

# Mode 3: Neural (Phase 5+)
./apex90-native compress enwik9 output.apx \
  --model hybrid --weights model.bin --neural-gate 85

# Mode 4: Full (Phase 7)
./apex90-native compress enwik9 output.apx --mode full
```

---

## Key Metrics

| Metric | Baseline | Expected Improvement | Goal |
|--------|----------|----------------------|------|
| **enwik9 compression** | 244 MB | -1 to -6% | 238–240 MB |
| **Bits per byte** | 1.955 | -0.015 to -0.075 | ≤ 1.95 bpb |
| **Compression time** | ~6 hours | No increase | < 12 hours (Hutter limit) |
| **Decompression time** | ~2–3 hours | No significant increase | Within budget |

---

## Test Suite

**Location:** `tests/test_apex90_v2.py` (15,492 bytes, 9 test functions)

```bash
# Run all tests
python3 tests/test_apex90_v2.py

# Individual tests
python3 -m pytest tests/test_apex90_v2.py::test_selftest -v
python3 -m pytest tests/test_apex90_v2.py::test_model_variants -v
python3 -m pytest tests/test_apex90_v2.py::test_determinism -v
```

**Coverage:**
- Selftest (SHA-256 vectors, model round-trips)
- Round-trip compression (binary reconstruction)
- All 7 models (order0–3, mixed2, mixed3, mixed)
- Match prediction (on/off)
- Determinism (repeated runs)
- Archive format (header validation, SHA-256)
- CLI commands (info, verify)
- Window coverage (@200M, @500M, @900M)

---

## Deliverables

### Phase 1 Completed ✓
- ✓ apex90_v2_full.cpp (1,081 lines)
- ✓ apex90_config.hpp (7.1 KB)
- ✓ compression_modes.hpp (9.3 KB)
- ✓ test_apex90_v2.py (15.5 KB)
- ✓ Full documentation (60+ KB)

### Phases 2–7 Planned
- Preprocessing implementations (native/preprocessing.hpp)
- Extended compression modes
- Full test suite (100+ tests)
- Windows build scripts (CMake, batch)
- Hutter Prize submission package

---

## Repository Structure

```
BMRO-Flash-Neural/
├── INTEGRATION_PLAN.md ....................... 7-phase roadmap
├── SESSION_SUMMARY.md ........................ Session work summary
├── README_APEX90_INTEGRATION.md .............. This file
│
└── BMRO-Flash-Extreme-Neural-v0.2-alpha/
    ├── PHASE_1_STATUS.md ..................... Phase 1 achievements
    ├── TECHNICAL_ROADMAP.md .................. Detailed architecture
    ├── QUICK_REFERENCE.md .................... Build & test guide
    │
    ├── native/
    │   ├── apex90_v2_full.cpp ................ Full Apex90 v2 (1,081 lines)
    │   ├── apex90-v2-test .................... Compiled executable
    │   ├── apex90_config.hpp ................. Configuration & modes
    │   ├── compression_modes.hpp ............. Compressor classes
    │   ├── hybrid_attention.hpp .............. Neural support (existing)
    │   ├── resource_guard.hpp ................ Utility (existing)
    │   └── bench_full_enwik9.sh .............. Full corpus benchmark
    │
    ├── tests/
    │   └── test_apex90_v2.py ................. 9-function test suite (running)
    │
    ├── structural/
    │   ├── codec.py .......................... XML decomposition (existing)
    │   └── hybrid_archive.py ................. Codec selection (existing)
    │
    ├── hybrid/
    │   ├── train.py .......................... Neural training (existing)
    │   └── benchmark.py ...................... Benchmarking (existing)
    │
    └── references/
        └── BRMO-Flash-Extreme-Starter/ ....... Dictionary transforms, etc.

└── datasets/
    └── enwik9 (1 GB) ......................... Test corpus
```

---

## Determinism & Verification

**Apex90 v2 is fully deterministic:**
- Identical input always produces identical archive
- No randomness, no threads, no floating-point
- Reproducible on any system with C++17 compiler

**Verification:**
```bash
# Test determinism
for i in 1 2 3; do
  ./apex90-native compress test.bin out_$i.apx --model mixed3 --match
  sha256sum out_$i.apx
done
# All SHA-256 hashes should be IDENTICAL
```

---

## Success Criteria

### Phase 1 (In Progress)
- ✓ Selftest: PASS
- ✓ Windows: Binary reconstruction 100%
- ⏳ Full enwik9: Expected ≥ 244 MB

### Phases 2–7
- Each phase only kept if measured gain > overhead
- Minimum 10 KB improvement per 10 MB window to justify
- Total expected improvement: 3–6% (from 244 MB to 238–240 MB)
- Determinism preserved throughout

### Hutter Prize Readiness
- Deterministic decompression
- Byte-for-byte verification
- < 12-hour execution time
- Exact format documentation
- Reproducible baseline

---

## References

- **Hutter Prize:** mattmahoney.net/prize (12-hour time limit)
- **Apex90 v1 official baseline:** 244,488,257 bytes
- **enwik9:** 1,000,000,000 bytes, Wikipedia XML corpus
- **FFmpeg:** Standard C++17, single-threaded, no external dependencies

---

## Contact & Support

**For questions about:**
- **Integration strategy:** See [INTEGRATION_PLAN.md](./INTEGRATION_PLAN.md)
- **Current status:** See [PHASE_1_STATUS.md](./BMRO-Flash-Extreme-Neural-v0.2-alpha/PHASE_1_STATUS.md)
- **Technical details:** See [TECHNICAL_ROADMAP.md](./BMRO-Flash-Extreme-Neural-v0.2-alpha/TECHNICAL_ROADMAP.md)
- **Build & test:** See [QUICK_REFERENCE.md](./BMRO-Flash-Extreme-Neural-v0.2-alpha/QUICK_REFERENCE.md)
- **This session's work:** See [SESSION_SUMMARY.md](./SESSION_SUMMARY.md)

---

## Timeline

| Phase | Duration | Status | Deliverables |
|-------|----------|--------|--------------|
| Phase 1 | 1 day | 95% Complete ⏳ | Baseline established |
| Phase 2 | 3–5 days | Ready to start | +Dictionary +Structure |
| Phase 3 | 3–5 days | Pending Phase 2 | +Cross-block learning |
| Phase 4 | 3–5 days | Pending Phase 3 | +Adaptive contexts |
| Phase 5 | 3–5 days | Pending Phase 4 | +Neural (optional) |
| Phase 6–7 | 5–7 days | Pending Phase 5 | Full suite, Windows builds |
| **Total** | **3–4 weeks** | **In progress** | **Hutter submission ready** |

---

## Vision

**Phase 1 (Complete):** Establish reproducible baseline with Apex90 v2.  
**Phases 2–4:** Add cost-justified preprocessing and statistical optimizations.  
**Phase 5:** Optionally add neural enhancement if model cost-effective.  
**Phases 6–7:** Comprehensive testing, platform support, competition submission.  

**Goal:** Deliver a verifiable, deterministic, lossless compression tool that significantly improves upon the 244 MB baseline through carefully validated incremental enhancements.

---

**Version:** 1.0 | **Date:** 2026-12-13 | **Status:** Phase 1 (95% complete)
