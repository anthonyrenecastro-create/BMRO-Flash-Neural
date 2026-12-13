# BMRO Flash Extreme — Apex90 Full Engine Integration Plan
**Objective:** Merge Apex90's enhanced statistical engine with Flash Extreme to achieve substantially better lossless compression on enwik9, targeting the Hutter Prize.

---

## 1. Status Quo (Baseline)

**Current Apex90 (v1 / BRMO v0.1):**
- enwik9 1,000,000,000 bytes → **244,488,257 bytes** (75.5512% reduction)
- Configuration: `mixed3` with match prediction enabled
- C++17, single-file, deterministic, exact lossless
- Format v2: 47-byte header + blocks with range coding
- Predictors: PPM-style orders 0–3, context mixing, word-prefix, partial-byte, match prediction

**Current Flash Extreme Neural (BRFN1):**
- Hybrid 17,206-byte model (trained on enwik8 @90M)
- Structural XML decomposition with per-stream codec selection
- Dictionary transformations (reversible)
- Results: ~15–16 KB loss per 10 MB against mixed3+match baseline (net negative after model accounting)

**Benchmarking status:**
- Pasted Apex90 is a **newer full implementation** (v2 candidate)
- Existing apex90_native.cpp has limited functionality
- Need to validate pasted version performs ≥ baseline

---

## 2. Integration Architecture

### 2.1 Phase 1: Establish Apex90 v2 Baseline
- **Goal:** Replace apex90_native.cpp with pasted full implementation
- **Validation:** 
  - Reproduce 244,488,257-byte enwik9 result independently
  - Verify byte-for-byte decompression accuracy
  - Confirm determinism across runs
  - Benchmark on representative enwik9 windows (100MB, 500MB, 900MB regions)

### 2.2 Phase 2: Integrate Flash Extreme Capabilities Upstream
- **Dictionary transformations** (structural/codec.py → preprocessing)
  - Apply before Apex90 compression
  - Track transformation state separately
  - Validate reversibility
- **Structural decomposition** (structural/codec.py)
  - Optional XML route decomposition
  - Per-stream codec selection
  - Integration point: before Apex90 encoding
- **Stream-specific predictors**
  - Extend Apex90's adaptive modeling
  - Per-stream context initialization
  - Match history preservation across streams

### 2.3 Phase 3: Continuous Statistical Learning
- **Cross-block predictor state preservation**
  - Investigate removal of block-boundary state resets
  - Match history continuity
  - Context scaling / rescaling without loss
  - Validation: identical encode/decode behavior
- **Adaptive context weighting**
  - Variable interpolation weights per context
  - Cost-aware context selection
  - Measure impact independently

### 2.4 Phase 4: Optional Neural Enhancement
- **Three-mode operation:**
  1. `statistical` — Pure Apex90, no neural
  2. `neural` — Apex90 + neural prediction
  3. `adaptive` — Neural only if measured gain > total overhead
- **Implementation:**
  - Extend apex90_native.cpp with optional neural weights embedding
  - Gate mechanism: cost-aware gating (literal bits vs token bits)
  - Validation: verify neural gain > 17KB model cost
- **Training:**
  - Larger model (if justified)
  - Longer training window
  - Measured on representative enwik9 chunks

### 2.5 Phase 5: Performance & Benchmarking
- Comprehensive suite:
  - Compression ratio (bits per byte)
  - Compression time (CPU seconds)
  - Decompression time (CPU seconds)
  - Peak memory usage (MB)
  - Executable size (bytes)
  - Model overhead if applicable
  - SHA-256 verification
- Test scales: 10 MB, 100 MB, 500 MB, full enwik9

---

## 3. File Modifications & Additions

| File | Action | Purpose |
|------|--------|---------|
| `native/apex90_native.cpp` | **Replace** | Implement full Apex90 v2 from pasted code |
| `native/resource_guard.hpp` | **Verify** | Ensure compatibility with Apex90 v2 |
| `native/hybrid_attention.hpp` | **Extend** | Optional neural enhancement module |
| `native/apex90_config.hpp` | **Create** | Configuration for prediction modes & parameters |
| `native/compression_modes.hpp` | **Create** | Statistical, neural, adaptive mode definitions |
| `flash_neural/__main__.py` | **Extend** | Add Apex90 v2 mode selection & benchmarking |
| `structural/codec.py` | **Integrate** | Stream-aware preprocessing integration |
| `structural/hybrid_archive.py` | **Extend** | Support Apex90 v2 with optional structure |
| `tests/test_apex90_v2.py` | **Create** | Baseline validation & regression tests |
| `tests/test_integration.py` | **Create** | Integration sanity checks |
| `docs/APEX90_V2_SPEC.md` | **Create** | Format specification & changes |
| `docs/INTEGRATION_RESULTS.md` | **Create** | Benchmarking results & analysis |
| `docs/OPTIMIZATION_LOG.md` | **Create** | Algorithmic changes & impact |

---

## 4. Implementation Order

### Step 1: Baseline Validation (Phase 1)
1. Copy pasted Apex90 implementation → `native/apex90_v2_full.cpp` (temporary)
2. Build & test on 10 MB enwik9 window
3. Verify output format & decompression correctness
4. Benchmark compression ratio on representative windows
5. If matches or exceeds 244MB baseline → proceed
6. If regression → debug and document findings

### Step 2: Integrate into Native Build (Phase 1)
1. Review existing `native/apex90_native.cpp` for critical functionality
2. Merge compatible code (I/O, model definitions, CLI)
3. Create unified `native/apex90_native.cpp` with Apex90 v2 engine
4. Update build configuration (CMake/gcc flags)
5. Validate against existing test suite

### Step 3: Flash Extreme Preprocessing (Phase 2)
1. Create reversible preprocessing pipeline
2. Integrate `structural/codec.py` split/join as optional stage
3. Add dictionary transformation layer (optional)
4. Update `flash_neural/__main__.py` to orchestrate pipeline
5. Benchmark: Apex90 v2 (baseline) vs Apex90 v2 + preprocessing

### Step 4: Continuous Learning & State Preservation (Phase 3)
1. Modify Apex90 predictor to skip per-block context reset
2. Extend match history across block boundaries
3. Validate identical encode/decode on boundaries
4. Test on 100 MB+ windows to measure context warmth benefit
5. Benchmark impact independently

### Step 5: Adaptive Context Weighting (Phase 3)
1. Extend context mixing with adaptive weights
2. Implement cost-based weight adjustment
3. Measure impact on representative windows
4. Document performance trade-offs

### Step 6: Neural Enhancement (Phase 4)
1. Decide: proceed only if statistical improvements are exhausted
2. Extend apex90_native.cpp with optional neural weights
3. Implement three-mode operation (statistical, neural, adaptive)
4. Measure gate mechanism effectiveness
5. Train if justified; validate cost/benefit

### Step 7: Comprehensive Benchmarking (Phase 5)
1. Run full benchmark suite on windows: 10 MB, 100 MB, 500 MB, full enwik9
2. Compare all configurations against 244 MB baseline
3. Document results with timings, memory, executable size
4. Analyze regional variance & cold-start effects

---

## 5. Validation Criteria

### Format & Correctness
- [ ] Exact byte-for-byte decompression on all test data
- [ ] SHA-256 verification passing (original content hash)
- [ ] Deterministic: identical input → identical archive on repeated runs
- [ ] No trailing bytes or format violations

### Performance
- [ ] enwik9 compression ≥ 244,488,257 bytes baseline
- [ ] No mandatory GPU or external model in statistical mode
- [ ] Compression time < 12 hours for full enwik9 (Hutter Prize limit)
- [ ] Peak RAM < 2 GB for 1 GB input

### Integration
- [ ] Existing test suite passes (apex90_native + flash_neural)
- [ ] New tests for each modification added
- [ ] Reversibility verified for all preprocessing stages
- [ ] State transitions identical encode/decode

### Benchmarking
- [ ] Results documented with:
  - Compressed size (bytes)
  - Bits per byte
  - Compression time (seconds)
  - Decompression time (seconds)
  - Peak memory (MB)
  - Executable size (bytes)
  - Model overhead (if applicable)

---

## 6. Optimization Candidates (Investigated Independently)

Each modification **only retained if measured improvement is demonstrated:**

| Optimization | Expected Impact | Validation Method |
|---|---|---|
| Higher-order contexts (order 4–5) | +0–2% compression | 10 MB windows, compare vs baseline |
| Adaptive context weighting | +0–1% compression | Measure on representative regions |
| Longer match windows (2^21–22) | +0–3% compression | Benchmark vs current 2^20 |
| Improved match parsing | +0–2% compression | Test on repetitive sections |
| Structural XML prediction | +1–5% compression | enwik9 @200M (XML-heavy) vs @500M |
| Dictionary optimization | +0–2% compression | Measure on Wikipedia text sections |
| Cross-block learning | +2–5% compression | 100 MB+ windows, measure context warmth |
| Stream-specific predictors | +0–3% compression | Per-stream benchmark |

---

## 7. Build & Test Commands

```bash
# Build Apex90 v2
cd native
g++ -O2 -std=c++17 -march=native apex90_native.cpp -o apex90-native

# Baseline validation (10 MB window)
cd ../tests
python3 -m pytest test_apex90_v2.py::test_baseline_10mb -v

# Full enwik9 compression (time ~6 hours on typical CPU)
time ./native/apex90-native compress enwik9 enwik9.apex90 --model mixed3 --match

# Verify decompression
./native/apex90-native decompress enwik9.apex90 enwik9.restored
sha256sum enwik9 enwik9.restored

# Comprehensive benchmarks
python3 hybrid/benchmark.py --config apex90-v2 --windows 10,100,500,1000
```

---

## 8. Success Metrics

| Metric | Target | Current | Status |
|--------|--------|---------|--------|
| enwik9 compression (MB) | ≥ 244 MB | 244 MB (Apex90 v1) | Baseline |
| Bits per byte | ≤ 1.95 bpb | ~1.955 bpb | Baseline |
| Compression time | < 12 hours | ~6 hours (reported) | ✓ OK |
| Peak RAM | < 2 GB | ~512 MB (est.) | ✓ OK |
| Decompression exact | 100% | 100% | Required |
| Improvement over baseline | +1–5% | 0% | In progress |

---

## 9. Deliverables

By project completion:
1. ✓ **apex90_native.cpp** — Full Apex90 v2 engine with optional enhancements
2. ✓ **apex90_config.hpp** — Configuration & mode selection
3. ✓ **compression_modes.hpp** — Statistical/neural/adaptive implementations
4. ✓ **Test suite** — Baseline, integration, regression
5. ✓ **Benchmark results** — Full enwik9 + windows, all configurations
6. ✓ **Documentation** — Specification, optimization log, integration notes
7. ✓ **Windows build scripts** — Batch / CMake for Windows toolchain
8. ✓ **Reproducible baseline** — Original Apex90 v1 configuration preserved

---

## References

- Pasted Apex90 v2: 1,081 lines, full implementation, format v2
- Existing Apex90 v1: limited version, proven 244 MB baseline
- Flash Extreme: structural decomposition + dictionary transforms
- Hutter Prize: 12-hour time limit, byte-for-byte verification, no external data

---

**Start date:** 2026-12-13  
**Status:** Plan created, Phase 1 initialization  
**Next:** Copy pasted code → build → validate baseline
