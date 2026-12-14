# Full enwik9 Benchmark — Apex90 v2 (2026-12-13)

Independent full-corpus validation run of the Phase 1 baseline, executed on
Google Colab (standard CPU runtime, 2 cores, 12.67 GB RAM) under the Axiom
Zeta Innovations account.

## Result

| Metric | Value |
|---|---|
| Input | enwik9, 1,000,000,000 bytes (verified exact size) |
| Compressed | **244,488,257 bytes** |
| Bits per byte | 1.9559 |
| Model | mixed3 + match (`neural_coded_calls=0`, pure context-mixing path) |
| Compress time | 4,017 s (~67 min) |
| Decompress time | 1,340 s (~22 min) |
| Archive SHA-256 | 159b85351e5f76e60cbe32e04c677847a9ecba3adc79addab6f4c6c7aa3744bc |
| Verification | Decompressed output SHA-256 verified; `cmp` identical to input — BINARY VERIFICATION PASSED |
| Target baseline | 244,488,257 bytes — **delta +0** (baseline reproduced exactly) |

Combined compress + decompress ≈ 1.49 hours, well inside the Hutter Prize
12-hour envelope.

## Cross-validation

The 10 MB sanity window at offset 200M compressed to 2,967,844 bytes in
41.6 s and round-trip verified — byte-identical size to the Phase 1 window
benchmark at @200M, confirming the Colab build behaves identically to the
earlier run.

## Build note

The repository tree was missing `resource_guard.hpp` and
`hybrid_attention.hpp`, which `apex90_v2_full.cpp` includes; the headers
existed only inside `BMRO-Flash-Extreme-Neural-v0.2-alpha.zip`. They are now
committed alongside the source. Verified: `g++ -O3 -std=c++17 -march=native
apex90_v2_full.cpp` builds clean and `selftest` passes (SHA-256 vectors,
7 models x match on/off). The benchmark binary itself was built from the
ZIP's `apex90_native.cpp` with the same headers.

## Interpretation

Phase 1's goal was baseline validation: the shipped mixed3+match
configuration reproduces the 244,488,257-byte baseline exactly rather than
beating it. Moving below the baseline is the work of the later phases
(hybrid/neural integration), which this run did not exercise
(`neural_coded_calls=0`).
