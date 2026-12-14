# BMRO Flash Neural weights — import package for Camila/Muse

Prepared 2026-12-13 for import into **BRMO-EVIE-Atlantean-Hybrid**.
Source repo: `anthonyrenecastro-create/BMRO-Flash-Neural` @ `fb59b2a`,
training pipeline `hybrid/train.py` from the v0.2-alpha ZIP, unmodified.
No statistical compression algorithms were modified; no BlackBox components.

## Files

| File | What it is | SHA-256 |
|---|---|---|
| `bmro-flash-neural-best.bht` | Best validated weights (50,000 steps) | `0bf6777aba9aa1cf005f1d25fbcf77759f36d9c334951649191cec9d7de51eb7` |
| `bmro-flash-neural-best.json` | Its training manifest | — |
| `bmro-flash-neural-original-2000.bht` | Original production weights, preserved read-only (2,000 steps; bit-identical reproduction of the documented original) | `fb68a1bbfe6685de910b10e089717ae7444aac7d756e98d2e20f0f068c3ec9a8` |
| `bmro-flash-neural-original-2000.json` | Its training manifest | — |
| `checkpoints/steps-{5000,10000,25000,50000}.bht/.json` | All additional-training checkpoints | see table below |
| `checkpoints/original-2000.bht/.json` | Copy of the original | `fb68a1bb…` (above) |

## BHT1 format (17,206 bytes total)

| Offset | Size | Content |
|---|---|---|
| 0 | 4 | Magic `BHT1` |
| 4 | 1 | Stride byte (4 in all files here) |
| 5 | 1 | Gate byte (85 = 85% confidence gate; 0 disables neural coding) |
| 6 | 17,200 | INT8 weights, row-major, scale 1/32 (float value = int8 / 32), range clamped ±127 |

Tensor order and shapes (concatenated in this order, 17,200 params total):

| Tensor | Shape | Params | Byte offset in file |
|---|---|---|---|
| `q` | 257×16 | 4,112 | 6 |
| `k` | 257×16 | 4,112 | 4,118 |
| `v` | 257×16 | 4,112 | 8,230 |
| `f1` | 16×16 | 256 | 12,342 |
| `f2` | 16×16 | 256 | 12,598 |
| `o` | 256×16 | 4,096 | 12,854 |
| `b` | 256 | 256 | 16,950 |

Architecture: 8-byte causal context (token IDs 0–255 plus a 257th row),
single-head attention over the 8 positions (query from last byte,
attention scale ln2/4), residual + 16-wide ReLU FFN (`f1`/`f2`),
output projection `o` + bias `b`, logits scaled by ln2. Training used
approximate quantization-aware training at the same 1/32 grid.

## Parse in Python

```python
import numpy as np
blob = open('bmro-flash-neural-best.bht','rb').read()
assert blob[:4] == b'BHT1' and len(blob) == 17206
stride, gate = blob[4], blob[5]
w = np.frombuffer(blob[6:], dtype=np.int8).astype(np.float32) / 32.0
shapes = [('q',(257,16)),('k',(257,16)),('v',(257,16)),
          ('f1',(16,16)),('f2',(16,16)),('o',(256,16)),('b',(256,))]
tensors, i = {}, 0
for name, shape in shapes:
    n = int(np.prod(shape)); tensors[name] = w[i:i+n].reshape(shape); i += n
assert i == 17200
```

## Load in the native compressor

```
apex90-native compress <input> <output.apx> --model flash-neural --match --weights bmro-flash-neural-best.bht
```

The archive embeds the full 17,206-byte model; the compressor prints
`neural_coded_calls` proving active neural participation (360,285 on the
2 MiB held-out sample; 1,657,756 on the 10 MB held-out window).

## Training provenance

- Corpus: enwik8 (100,000,000 bytes, MD5 `a1fa5ffddb56f4953e226637dabbb36a`),
  the 100M prefix of enwik9.
- Training partition: first 90,000,000 bytes only,
  SHA-256 `f8978bd9ca51fbea387d5145d310652ab39904bcbc8ab2647932c8c2e0539e64`
  (matches the documented original corpus exactly).
- Held-out partition: bytes [90M, 100M), SHA-256
  `10c136c4dc9db600c9c8e640271ea9d9628348c90e40309927ea1bbd481dcfe1`;
  selection sample = first 2 MiB of held-out, SHA-256
  `3c9666a43a36cc2897c036d03bff66f7c8445e23e1e734af1eedefc88beefcdd`.
- All runs: batch 256, stride 4, gate 85, seed 20261212, AdamW lr 0.008,
  CPU-only PyTorch (`torch.set_num_threads(1)`; the pipeline has no CUDA
  path, so no GPU was used — none exists on the training VM either).
  Same seed ⇒ each longer run extends the same sample sequence.
- The original 2,000-step run reproduced the documented production
  weights **bit-identically** (SHA-256 `fb68a1bb…`).

## Held-out results (identical samples, flash-neural + match, round-trip SHA-256 verified for every archive)

Selection sample: 2,097,152 bytes. Archive includes the embedded
17,206-byte model for every checkpoint.

| Checkpoint | Steps | Weights SHA-256 | Archive bytes | bpb | Archive − model | neural_coded_calls |
|---|---|---|---|---|---|---|
| original | 2,000 | `fb68a1bbfe6685de…` | 633,329 | 2.4160 | 616,123 | 360,285 |
| steps-5000 | 5,000 | `f278ad9b232ddd58…` | 633,271 | 2.4157 | 616,065 | 360,285 |
| steps-10000 | 10,000 | `d90679b7dc009903…` | 633,217 | 2.4155 | 616,011 | 360,285 |
| steps-25000 | 25,000 | `0f8d0a1b925cbbf0…` | 633,161 | 2.4153 | 615,955 | 360,285 |
| **steps-50000 (best)** | **50,000** | **`0bf6777aba9aa1cf…`** | **633,133** | **2.4152** | **615,927** | **360,285** |
| steps-50000 gate=0 ablation | 50,000 | `b677a7cca6186626…` | 634,153 | 2.4191 | 616,947 | 0 |

Final comparison, full 10,000,000-byte held-out window:

| Weights | Archive bytes | bpb | Archive − model | neural_coded_calls |
|---|---|---|---|---|
| original (2,000) | 2,820,398 | 2.2563 | 2,803,192 | 1,657,756 |
| **best (50,000)** | **2,820,000** | **2.2560** | **2,802,794** | **1,657,756** |

## Honest verdict

Additional training **helped, but only slightly**: improvement was
monotonic with steps (2k→50k), saving **196 bytes** vs the original on
the 2 MiB selection sample and **398 bytes** on the full 10 MB held-out
window (~0.014% of archive size). The 50,000-step checkpoint is the best
validated and is exported as `bmro-flash-neural-best.bht`.

Net of model bytes, the neural path is still **negative at these sample
sizes**: the gate=0 ablation shows active neural coding saves only
1,020 bytes gross on 2 MiB, against the 17,206-byte embedded model —
i.e. the archive is ~16,186 bytes larger than the same statistical
coding with no model charged. The model cost only amortizes over much
larger inputs, and at the measured gross saving rate (~0.5 KB per 2 MiB
on this window) break-even would need on the order of 70 MB of similar
data. Import the best weights for the hybrid work, but do not claim a
net compression win from them at small scale.
