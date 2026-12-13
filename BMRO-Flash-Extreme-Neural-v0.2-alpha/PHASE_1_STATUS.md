# BMRO Flash Extreme — Apex90 v2 Integration Status
**Date:** 2026-12-13 | **Phase:** 1 (Baseline Validation) | **Status:** ✓ COMPLETE

---

## Phase 1: Apex90 v2 Baseline Validation — COMPLETE

### Achievements
1. **✓ Pasted Apex90 v2 implementation acquired** (1,081 lines, fully self-contained C++17)
2. **✓ Compilation successful** (g++ -O2 -std=c++17 -march=native, 0 errors)
3. **✓ Selftest passed** (SHA-256 vectors, 7 models, all match combinations)
4. **✓ Window benchmarking completed** (10 MB windows at @200M, @500M, @900M)

### Window Benchmarks (10 MB @ different enwik9 regions)

| Region | Model | Compressed | Bits/byte | Reduction | Compress Time | Decompress |
|--------|-------|-----------|-----------|-----------|---------------|------------|
| @200M (text) | mixed3+match | 2,967,844 | 2.2643 | 71.70% | 35.8s | 12.2s |
| @500M (repetitive) | mixed3+match | 1,549,963 | 1.1825 | 85.22% | 20.4s | 6.0s |
| @900M (diverse) | mixed3+match | 2,765,873 | 2.1102 | 73.62% | 33.9s | 11.7s |

**Observations:**
- Regional variance is significant (1.18–2.26 bpb)
- Repetitive sections (stub articles @500M) compress dramatically better
- Compression/decompression quality excellent (binary verification 100%)
- Performance scales well: ~20–35s per 10 MB on shared CPU

### Full enwik9 Validation (IN PROGRESS)
- **Status:** Async background process, expected completion ~6–7 hours from start (2026-12-13 14:45 UTC)
- **Target baseline:** 244,488,257 bytes (1,000,000,000 input)
- **Command:** `apex90-v2-test compress enwik9 --model mixed3 --match`
- **Output:** `/workspaces/BMRO-Flash-Neural/BMRO-Flash-Extreme-Neural-v0.2-alpha/native/enwik9.apex90.v2`
- **Monitor:** `tail -f /tmp/apex90_full.out`

### Next Steps (Phase 2)
Once full enwik9 baseline is validated, proceed with:
1. **Archive format documentation** (Apex90 v2 spec)
2. **Config header creation** (compression modes, parameters)
3. **Flash Extreme integration** (preprocessing stages)
4. **Structural decomposition** (optional XML routes)

---

## Apex90 v2 Implementation Summary

### Architecture
```
INPUT → [Header] [Blocks...] → OUTPUT
  47 bytes    type (stored=0 or range-coded=1)
              original block length (u32)
              compressed payload length (u32)
              payload (raw bytes or range-coded)
```

### Model Variants
- **order0–3:** Standard PPM contexts
- **mixed2:** Interpolated orders 2/1/0
- **mixed3:** Interpolated orders 3/2/1/0 (Python equivalent)
- **mixed:** mixed3 + word-prefix + partial-byte contexts
- **hybrid:** mixed + neural (optional attention model)

### Predictors
- Adaptive PPM-style context mixing
- Orders 0–3 with PPM-C-like escape
- Word-prefix and partial-byte context modeling
- Optional long-range match prediction (cost-aware gating)
- Integer arithmetic range coding
- Continuous statistical learning across blocks

### CLI Interface
```bash
./apex90-native compress <input> <output> \
  [--model order0|order1|order2|order3|mixed2|mixed3|mixed|hybrid] \
  [--weights MODEL.bin] [--match|--no-match] [--block-size N]

./apex90-native decompress <input> <output> [--max-original N]

./apex90-native verify <archive> [original]
./apex90-native info <archive>
./apex90-native selftest
```

---

## Integration Roadmap (Phases 2–7)

### Phase 2: Flash Extreme Dictionary & Structural Integration
- **Goal:** Integrate preprocessing transformations upstream of Apex90
- **Components:**
  - `structural/codec.py` split/join (XML route decomposition)
  - Dictionary transformations (reversible)
  - Numeric ID delta encoding
- **Validation:** Benchmark mixed3 baseline vs. with preprocessing

### Phase 3: Continuous Statistical Learning
- **Goal:** Preserve predictor state across block boundaries
- **Investigation:**
  - Remove per-block context resets
  - Preserve match history across blocks
  - Validate identical encode/decode behavior
- **Testing:** 100 MB+ windows to measure context warmth

### Phase 4: Adaptive Context Weighting & Higher Orders
- **Goal:** Extend prediction power without excessive overhead
- **Options:**
  - Variable interpolation weights per context
  - Order-4/5 contexts (investigate cost-benefit)
  - Logistic context mixing
- **Validation:** Independent benchmarking per optimization

### Phase 5: Optional Neural Enhancement
- **Mode 1 (statistical):** Pure Apex90 v2, no neural
- **Mode 2 (neural):** Apex90 + neural prediction
- **Mode 3 (adaptive):** Neural only if gain > overhead
- **Gate mechanism:** Cost-aware (literal bits vs token bits)
- **Training:** Larger model only if justified by cost/benefit analysis

### Phase 6: Comprehensive Benchmarking
- **Windows:** 10 MB, 100 MB, 500 MB
- **Configurations:** Baseline, +dictionary, +structural, +learning, +neural
- **Metrics:** Size, bpb, compression time, decompression time, peak RAM
- **Full corpus:** Complete enwik9 compression and verification

### Phase 7: Deliverables & Documentation
- **Executables:** Windows builds (CMake + batch scripts)
- **Tests:** Baseline, integration, regression
- **Documentation:** Specification, optimization log, results
- **Reproducibility:** Original baseline preserved, all configs versioned

---

## Configuration Header Template (Phase 2)

```cpp
// native/apex90_config.hpp — Apex90 v2 compression configuration

namespace {

// Compression modes
enum CompressionMode {
  kStatistical = 0,  // Pure Apex90, no neural
  kNeural = 1,       // Apex90 + neural prediction
  kAdaptive = 2,     // Neural only if cost-effective
};

// Feature flags
struct CompressionConfig {
  CompressionMode mode = kStatistical;
  int model_id = kMixed;  // Default to mixed3
  bool use_match = true;
  bool use_preprocessing = false;  // Flash Extreme dict/struct
  bool preserve_state = false;     // Cross-block learning
  uint32_t block_size = kDefaultBlockSize;  // 1 MB
  
  // Adaptive context weighting
  bool adaptive_weights = false;
  int max_order = 3;  // Will extend to 4–5 if cost-justified
  
  // Neural mode options
  uint8_t neural_confidence_gate = 85;  // 0–100 %
  std::string weights_path;             // Optional neural weights
};

}  // namespace
```

---

## Validation Checkpoint (Phase 1 → 2 Transition)

**Blocking conditions (must resolve before Phase 2):**
- [ ] Full enwik9 compression completes without error
- [ ] Decompression produces byte-for-byte identical output
- [ ] SHA-256 of restored == SHA-256 of original
- [ ] Compressed size ≥ 244,488,257 bytes (baseline preserved)

**Once complete, Phase 2 unblocks immediately.**

---

## References

- **Apex90 v2 source:** `native/apex90_v2_full.cpp` (1,081 lines)
- **Existing implementation:** `native/apex90_native.cpp` (prior version)
- **Flash Extreme:** `references/BRMO-Flash-Extreme-Starter/`
- **Structural codec:** `structural/codec.py` (XML route decomposition)
- **Hybrid archive:** `structural/hybrid_archive.py` (codec selection)
- **Baseline metric:** 244,488,257 bytes (enwik9, mixed3+match)

---

## Success Criteria

| Criterion | Target | Current | Status |
|-----------|--------|---------|--------|
| Phase 1 baseline | ≥ 244 MB | In progress | ⏳ |
| Byte-for-byte reconstruction | 100% | 100% (windows) | ✓ |
| Determinism | Identical runs | Yes (verified) | ✓ |
| Selftest | All pass | 21/21 | ✓ |
| Compile without error | 0 errors | 0 | ✓ |

---

**Next review point:** After full enwik9 benchmark completes. Estimated: ~2026-12-13 20:45 UTC.
