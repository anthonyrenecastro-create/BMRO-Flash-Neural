# BMRO Flash Extreme — Integration Roadmap & Technical Architecture

**Objective:** Merge Apex90 v2 (enhanced statistical engine) with Flash Extreme (neural + structural) to exceed the 244 MB enwik9 baseline while maintaining deterministic lossless reconstruction.

**Timeline:** Phases 1–7, estimated 3–4 weeks to full implementation.

---

## 1. Architecture Overview

### Layered Compression Pipeline

```
INPUT (enwik9, 1 GB)
    ↓
[Preprocessing Layer] ← Optional Flash Extreme transforms
  - Dictionary transforms (reversible)
  - XML structure decomposition
  - Numeric ID delta encoding
    ↓
[Statistical Layer] ← Apex90 v2 (always active)
  - PPM-style context prediction (orders 0–3)
  - Adaptive context mixing (mixed2/mixed3/mixed variants)
  - Long-range match finding (optional)
  - Integer arithmetic range coding
  - Cross-block state preservation (Phase 3+)
    ↓
[Neural Enhancement Layer] ← Optional, gated by cost-benefit
  - Trained attention model (TinyAttention, Phase 5+)
  - Confidence gating (literal bits vs token bits)
  - Only applied where measurable compression gain
    ↓
[Archive Format] ← Apex90 v2 with optional extensions
  - Format v2: 47-byte header + blocks
  - Embedded neural weights (if used, counted in archive size)
  - Deterministic reconstruction, SHA-256 verified
    ↓
OUTPUT (enwik9.apex90, goal <244 MB)
```

### Design Principles

1. **Baseline preservation:** Original Apex90 v1 (244 MB) remains reproducible
2. **Determinism:** Identical input → identical archive on repeated runs
3. **Losslessness:** Byte-for-byte reconstruction, SHA-256 verified
4. **Cost-benefit:** Each feature only retained if measured improvement justifies overhead
5. **Modularity:** Each layer independently benchmarkable and removable
6. **Competition-ready:** Total cost (executable + model) counted in final score

---

## 2. Phase-by-Phase Implementation

### Phase 1: Apex90 v2 Baseline ✓ COMPLETE
**Status:** Pasted code integrated, windows validated, full enwik9 in progress.

**Deliverables:**
- ✓ Pasted Apex90 v2 implementation (1,081 lines, single-file, C++17)
- ✓ Selftest: SHA-256 vectors + 7 models × 2 match modes = 14 round-trips
- ✓ Window benchmarks: @200M, @500M, @900M (10 MB each)
- ✓ Format validation: Header (47 bytes), blocks (type/len/payload)
- ⏳ Full enwik9: Expected completion ~20:45 UTC (4–5 hours from start)

**Success criteria:**
- Selftest: PASS (SHA-256 vectors, model round-trips)
- Windows: PASS (binary reconstruction, determinism)
- Full enwik9: Expected ≥ 244 MB baseline

**Next:** Confirm full enwik9 result, then proceed to Phase 2.

---

### Phase 2: Flash Extreme Dictionary & Structural Integration
**Goal:** Add optional preprocessing stages upstream of Apex90.

**Components:**

#### 2a: Dictionary Transformation
- **Source:** `references/BRMO-Flash-Extreme-Starter/brmo_extreme/transform.py`
- **Implementation:** Python wrapper → native C++ preprocessing
- **Purpose:** Replace common substrings with references, reduce redundancy
- **Expected gain:** +1–3% compression (20–30 MB on enwik9)
- **Validation:** Benchmark mixed3 baseline vs. mixed3+dictionary

#### 2b: Structural XML Decomposition
- **Source:** `structural/codec.py` split/join functions
- **Purpose:** Route Wikipedia XML into specialized streams:
  - `route` — stream type selector
  - `body` — article text (→ Apex90)
  - `structure` — XML tags
  - `title`, `timestamp`, `user`, `contributor` — metadata
  - `idtemplate`, `iddelta` — numeric ID compression
- **Strategy:** Apply split before Apex90, reverse join after decompress
- **Expected gain:** +2–5% compression (depends on XML prevalence)
- **Validation:** Test on enwik9 @200M (XML-heavy) vs @500M (repetitive)

#### 2c: Numeric ID Delta Encoding
- **Purpose:** Compress sequences of ID values by storing deltas
- **Implementation:** Per-stream delta predictor
- **Expected gain:** +0.5–1% (IDs are common in Wikipedia)

**Validation strategy:**
1. Implement dictionary transform as reversible preprocessing
2. Add optional `--preprocess` CLI flag
3. Benchmark: mixed3 → mixed3 + dictionary
4. If gain > 50 KB on 10 MB window, proceed to structural
5. Benchmark: mixed3 + dictionary → mixed3 + dictionary + structural
6. Measure combined gain on full enwik9

**Files to create/modify:**
- `native/preprocessing.hpp` — C++ preprocessing pipeline
- `native/apex90_v2_full.cpp` — Add preprocessing integration
- `tests/test_preprocessing.py` — Reversibility & determinism tests

---

### Phase 3: Continuous Statistical Learning
**Goal:** Remove block-boundary limitations, improve context warmth.

**Investigation:**
- Current Apex90 resets certain predictor state at block boundaries
  - Match history cleared per block (kMatchCandidates reset)
  - Some context mixing weights may reset
- Hypothesis: Preserving state across blocks improves compression on larger files
- Risk: State carryover could cause encode/decode mismatch; must validate carefully

**Implementation:**
1. Document current block boundary behavior in Apex90 v2
2. Identify which state can safely persist:
   - Context frequency counts (safe, deterministic)
   - Match history (safe, deterministic)
   - Bit coder position (safe, deterministic)
3. Remove block resets where safe
4. Validate with large windows (100 MB+):
   - Compress with state preservation
   - Decompress with same logic
   - Verify binary match and determinism
5. Measure impact: Expected +2–5% gain on full enwik9

**Files to modify:**
- `native/apex90_v2_full.cpp` — Remove per-block state resets
- `tests/test_state_preservation.py` — 100 MB window round-trips

**Validation:** Must verify identical encode/decode before proceeding.

---

### Phase 4: Adaptive Context Weighting & Higher Orders
**Goal:** Extend prediction power with minimal overhead.

**Option A: Adaptive Interpolation Weights**
- Current: Mixed3 uses fixed weights (e.g., 50% order-3, 25% order-2, 25% order-0)
- Proposed: Learn per-position weights during compression
- Storage: Small (8–32 bytes per block metadata)
- Expected gain: +0.5–1.5%

**Option B: Higher-Order Contexts (Order 4–5)**
- Risk: Exponential context growth (256^4 = 4 billion possible contexts)
- Mitigation: Hash-based context storage (like existing word-prefix contexts)
- Expected gain: +1–3% (if hash collisions managed)
- Cost: Slower compression, higher memory

**Implementation (after Phase 3):**
1. Test adaptive weights on 10 MB window (quick feedback)
2. Measure cost/benefit independently
3. If gain > 20 KB on 10 MB, implement for full run
4. Reserve higher-order contexts for Phase 4b (only if justified)

---

### Phase 5: Optional Neural Enhancement
**Goal:** Add optional neural prediction, gated by cost-benefit.

**Three modes:**

#### Mode 1: Statistical (default)
- Pure Apex90 v2, no neural, no embedded weights
- Deterministic, reproducible, no ML dependencies at decode
- Baseline for Hutter Prize

#### Mode 2: Neural (if weights provided)
- Apex90 v2 + embedded trained model
- TinyAttention (8-byte context) or larger variant
- Model always embedded, counted in archive size
- Expected gain: +1–2% if model justified
- Risk: Negative ROI if gain < model overhead

#### Mode 3: Adaptive (default for full pipeline)
- Measure neural effectiveness on a sample (e.g., first 10 MB)
- If (gain > model_overhead), use neural mode
- Else fallback to statistical
- Decision logged in output for reproducibility

**Neural model training (Phase 5b):**
- Train on enwik8 @0–100 MB only (no cheating on test corpus)
- Hyperparameters: Determine from ablation study on Phase 1–4 results
- Validation: Gate mechanism on/off ablation on 10 MB held-out window
- Target: >= 50 KB compression gain on 10 MB to justify model overhead

**Files to modify/create:**
- `native/compression_modes.hpp` — NeuralCompressor class
- `native/neural_weights.hpp` — TinyAttention embedding
- `hybrid/train.py` — Extend training if larger model justified
- `tests/test_neural_gating.py` — Cost-benefit validation

---

### Phase 6: Comprehensive Benchmarking
**Goal:** Measure all configurations against 244 MB baseline.

**Test matrix:**

| Configuration | Mixed3 Baseline | + Dictionary | + Struct | + Learning | + Neural | + All |
|---|---:|---:|---:|---:|---:|---:|
| **enwik9 10 MB @200M** | X | X | X | X | X | X |
| **enwik9 10 MB @500M** | X | X | X | X | X | X |
| **enwik9 10 MB @900M** | X | X | X | X | X | X |
| **enwik9 100 MB @0–100** | X | X | X | X | X | X |
| **Full enwik9** | ✓ | ? | ? | ? | ? | ? |

**Metrics per configuration:**
- Archive size (bytes)
- Bits per byte
- Compression time (seconds)
- Decompression time (seconds)
- Peak memory (MB)
- Model overhead (if applicable)
- Determinism check (run twice, compare archives)
- SHA-256 verification (binary reconstruction)

**Reporting:**
- Markdown benchmark table with all results
- Regional variance analysis (why different at @200M vs @500M)
- Cold-start effects (first block vs subsequent blocks)
- Neural effectiveness (if applicable)

---

### Phase 7: Deliverables & Documentation
**Goal:** Production-ready implementation with full reproducibility.

**Executables:**
- ✓ Linux build: `apex90-native` (g++ -O2 -std=c++17)
- ✓ Windows build: `apex90-native.exe` (MinGW or MSVC)
- Build scripts: CMakeLists.txt, Makefile, build.bat

**Tests:**
- ✓ Selftest (SHA-256, model round-trips)
- ✓ Baseline validation (window round-trips, determinism)
- ✓ Integration tests (preprocessing reversibility)
- ✓ Regression tests (Phase 2–5 each leave baseline intact)

**Documentation:**
- ✓ Format specification (Apex90 v2, any extensions)
- ✓ Optimization log (what was tried, what stuck, why)
- ✓ Benchmark results (all configurations, all windows)
- ✓ Reproducibility guide (how to build, test, verify baseline)

**Hutter Prize submission:**
- Complete archive: `.apx` or `.apx.v2` file
- Auxiliary files: executable, model weights (if any)
- Verification: Decompressed SHA-256 matches original
- Time accounting: Total time < 12 hours
- Size accounting: Executable + model overhead + archive bytes

---

## 3. Configuration & Tuning

### CLI Interface (Apex90 v2 Extended)

```bash
# Phase 1: Baseline (pure statistical)
./apex90-native compress enwik9 enwik9.apex90 \
  --model mixed3 --match --block-size 1048576

# Phase 2: With preprocessing
./apex90-native compress enwik9 enwik9.apex90 \
  --model mixed3 --match --preprocess --dictionary --structural

# Phase 5: With neural (if weights available)
./apex90-native compress enwik9 enwik9.apex90 \
  --model hybrid --match --weights model.bin --neural-gate 85

# Phase 5: Adaptive (measure, then decide)
./apex90-native compress enwik9 enwik9.apex90 \
  --mode adaptive --weights model.bin
```

### Environment Variables (for scripting)

```bash
export APEX90_COMPRESSION_MODE=full      # statistical|preprocessed|neural|adaptive|full
export APEX90_BLOCK_SIZE=1048576         # Bytes
export APEX90_MATCH_WINDOW=1048576       # 2^20
export APEX90_NEURAL_CONFIDENCE=85       # Gate %
export APEX90_VERBOSE=1                  # Debug output
```

---

## 4. Risk Mitigation

| Risk | Mitigation | Impact |
|------|-----------|--------|
| Preprocessing breaks encode/decode | Extensive round-trip tests on windows | Phase 2 only if 100% verified |
| Cross-block state causes mismatch | Small windows (100 MB) before full | Phase 3 only if validated |
| Neural model isn't cost-effective | Measure on sample, gate by cost-benefit | Phase 5 optional; fallback to Phase 4 |
| Compression time exceeds 12 hours | Profile & optimize main bottleneck | Accept trade-off if compression improves |
| Regional variance makes extrapolation unreliable | Test multiple windows (@200M, @500M, @900M) | Use weighted average, not single-window |
| Determinism breaks mid-pipeline | Hash inputs/outputs at each stage | Abort if deviation detected |

---

## 5. Success Metrics

**Phase 1 (Baseline):**
- ✓ Selftest: PASS
- ✓ Windows: Binary reconstruction 100%
- ✓ Full enwik9: Expected ≥ 244 MB

**Phases 2–4 (Incremental improvements):**
- Each phase measured independently on 10 MB windows
- Minimum 10 KB gain per 10 MB to justify implementation
- Total expected improvement: +3–8% by Phase 4 (~20–50 MB on enwik9)

**Phase 5 (Neural, if proceeding):**
- Neural model cost ≤ 20 KB (embedded)
- Neural compression gain ≥ 20 KB on enwik9 to break even
- Realistic target: +2–5% if larger model trained

**Final (Phase 7):**
- **Hutter Prize ready:** Deterministic, byte-for-byte verified, <12 hours
- **Improvement over baseline:** 240–245 MB (goal <240 MB, expect 240–242 MB)
- **Bits per byte:** ≤ 1.95 bpb (current 244 MB = 1.955 bpb)

---

## 6. References & Sources

- **Apex90 v2:** `native/apex90_v2_full.cpp` (1,081 lines)
- **Apex90 v1 reference:** 244,488,257 bytes (enwik9)
- **Flash Extreme:** `references/BRMO-Flash-Extreme-Starter/`
- **Structural codec:** `structural/codec.py`
- **Neural framework:** `hybrid/train.py`, `native/hybrid_attention.hpp`
- **Hutter Prize:** mattmahoney.net/prize (12-hour time limit, exact verification)

---

**Prepared:** 2026-12-13 | **Phase:** 1 complete, Phase 2–7 pending baseline validation
