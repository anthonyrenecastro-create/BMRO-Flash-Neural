# BMRO Flash Neural — Additional Training Evidence (2026-12-13)

Authorized by Zebulon 2026-12-13: extract the alpha ZIP and execute the
existing `hybrid/train.py` pipeline for the 17,200-parameter predictor.
The accepted full-enwik9 statistical baseline was **not** repeated.
No statistical compression algorithms were modified, no BlackBox
components reintroduced, nothing committed or pushed.

## Environment

- VM: AMD EPYC 9D25, 4 vCPUs visible, no GPU.
- Python 3.12.3, PyTorch 2.15.0+cpu (CPU wheel index, venv in stage dir).
- `hybrid/train.py` is CPU-only by construction (`torch.set_num_threads(1)`,
  no CUDA calls), so GPU acceleration is not supported by the existing
  pipeline and none was used. Architecture and pipeline unmodified.
- Native binary built unmodified via `native/build.sh` (g++ -O2 -std=c++17);
  `selftest: OK`. CLI confirmed: `--model flash-neural --match --weights`,
  prints `neural_coded_calls` / `neural_trial_calls`.

## Corpus provenance

- enwik8 downloaded from mattmahoney.net (the 100M prefix of enwik9;
  full enwik9 deliberately not downloaded).
- enwik8: 100,000,000 bytes, MD5 `a1fa5ffddb56f4953e226637dabbb36a` ✓
  (canonical), SHA-256
  `2b49720ec4d78c3c9fabaee6e4179a5e997302b3a70029f30f2d582218c024a8`.
- Training partition (first 90,000,000 bytes): SHA-256
  `f8978bd9ca51fbea387d5145d310652ab39904bcbc8ab2647932c8c2e0539e64` —
  exactly the documented original training corpus.
- Held-out partition (bytes [90M, 100M), 10,000,000 bytes): SHA-256
  `10c136c4dc9db600c9c8e640271ea9d9628348c90e40309927ea1bbd481dcfe1`.
- Selection sample (held-out[0:2,097,152)): SHA-256
  `3c9666a43a36cc2897c036d03bff66f7c8445e23e1e734af1eedefc88beefcdd`.

## Training runs

All runs: `hybrid/train.py data/train-90m.bin <out> --steps N`, defaults
otherwise (batch 256, stride 4, gate 85, seed 20261212). Same seed ⇒ each
longer run extends the same sample sequence from the same init. Full
stdout in `runs/*.log`; manifests in `runs/*.json`.

| Run | Steps | Wall time | Final training bpb* | Weights SHA-256 |
|---|---|---|---|---|
| original-2000 | 2,000 | ~15.5 s | 3.5978 | `fb68a1bbfe6685de910b10e089717ae7444aac7d756e98d2e20f0f068c3ec9a8` |
| steps-5000 | 5,000 | ~22 s | 3.7418 | `f278ad9b232ddd58d81e4e5a2893995cb29999d93c70ede3ec3f3cf7eefa3b8b` |
| steps-10000 | 10,000 | ~32 s | 3.3201 | `d90679b7dc0099033340461eda856f90186fd32d00be34b90ab63a552355fad2` |
| steps-25000 | 25,000 | ~72 s | 3.7497 | `0f8d0a1b925cbbf018bd2fd1daf68695192747a1329b9f15e4a7ea192e6eee05` |
| steps-50000 | 50,000 | ~140 s | 3.6470 | `0bf6777aba9aa1cf005f1d25fbcf77759f36d9c334951649191cec9d7de51eb7` |

\* Final-step batch loss only (single batch of 256); noisy, not a
validation metric — checkpoint selection below used held-out coding.

**Original reproduction: exact match.** The 2,000-step rerun produced
SHA-256 `fb68a1bb…`, bit-identical to the documented production weights
in `BENCHMARK_2026-12-12.md`. Preserved read-only
(`runs/original-2000.bht`, `exports-for-camila/bmro-flash-neural-original-2000.bht`).

Deviation note: per-run elapsed times for the 5k–50k loop are derived
from sequential file timestamps (total loop 266.5 s); the `bc`-based
timer in that loop failed, so individual times are approximate (±1 s).
No other deviations. All steps ran in full; nothing was cut.

## Checkpoint selection (identical 2 MiB held-out sample)

`--model flash-neural --match --weights <ckpt>`; every archive
decompressed and verified byte-identical (`cmp` + SHA-256
`3c9666a4…`). Archives embed the 17,206-byte model.

| Checkpoint | Archive bytes | bpb | Archive − model | Compress time | neural_coded_calls |
|---|---|---|---|---|---|
| original-2000 | 633,329 | 2.4160 | 616,123 | 17.2 s | 360,285 |
| steps-5000 | 633,271 | 2.4157 | 616,065 | 17.5 s | 360,285 |
| steps-10000 | 633,217 | 2.4155 | 616,011 | 17.2 s | 360,285 |
| steps-25000 | 633,161 | 2.4153 | 615,955 | 17.1 s | 360,285 |
| **steps-50000** | **633,133** | **2.4152** | **615,927** | 16.7 s | 360,285 |
| steps-50000 gate=0 ablation† | 634,153 | 2.4191 | 616,947 | 11.2 s | 0 |

† Ablation copy of the best checkpoint with only header byte 5 (gate)
edited 85→0, SHA-256
`b677a7cca61866260d6dff99f1a636f95d1e7eb4c83e0d74d99c1cacf73a2fb7`,
kept at `eval/steps-50000-gate0.bht`. Round-trip verified.

Improvement was monotonic in steps; **50,000 steps won**, by 196 bytes
over the original on this sample. Validation decided — no longer run was
worse, so no early stop was triggered.

## Final comparison (full 10,000,000-byte held-out window)

Held-out window comparison only — not a full enwik9 run. Both archives
round-trip verified (`cmp` + SHA-256 `10c136c4…`).

| Weights | Archive bytes | bpb | Archive − model | Compress time | neural_coded_calls |
|---|---|---|---|---|---|
| original (2,000) | 2,820,398 | 2.2563 | 2,803,192 | 82.5 s | 1,657,756 |
| **best (50,000)** | **2,820,000** | **2.2560** | **2,802,794** | 82.3 s | 1,657,756 |

Best beats original by **398 bytes** (~0.014%) on identical held-out data,
with identical neural participation counts.

## Honest verdict and limitations

- Additional training helped monotonically but marginally: 25× the steps
  bought 196 bytes / 2 MiB and 398 bytes / 10 MB held-out.
- Net of the embedded 17,206-byte model, neural coding remains negative
  at these scales: gross neural saving vs the gate=0 ablation is only
  1,020 bytes on 2 MiB, so the archive is ~16,186 bytes larger than the
  same statistical coding with no model charged. Break-even at the
  measured gross rate needs on the order of 70 MB of similar data.
- Held-out data is enwik8 [90M,100M) — genuinely held out from training,
  but it is a prefix region of enwik9; results must not be presented as
  held-out enwik9 performance.
- Training loss figures are single-batch QAT approximations; only the
  native held-out coding numbers above are decisive.
- One seed, one hyperparameter set (the documented defaults); no tuning
  (lr, stride, gate, batch) was attempted, per the preserve-architecture
  directive.

## Export

`exports-for-camila/` (for Camila/Muse import into
BRMO-EVIE-Atlantean-Hybrid): `bmro-flash-neural-best.bht` (50k,
`0bf6777a…`) + manifest, `bmro-flash-neural-original-2000.bht`
(`fb68a1bb…`, read-only) + manifest, all checkpoints under
`checkpoints/`, and `README_IMPORT.md` (BHT1 layout, tensor shapes,
Python parsing, native loading, results, verdict).
