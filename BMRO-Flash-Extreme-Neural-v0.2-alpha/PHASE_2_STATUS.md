# Phase 2 development status

Branch: `phase2-flash-preprocess`  
Baseline preserved: `fdf7fdf` on `main` (do not amend or rebase it).

Phase 1 full-corpus validation is still the blocking input for **formal**
comparative claims. It is not a blocker for this development work.

## What landed

- Dictionary transform is the existing Flash Extreme substitution, unchanged.
- Structural split/join is the existing XML route, title, timestamp, user,
  id-template, and id-delta split, unchanged.
- Both are packaged in a versioned `FXP1` container and reversed before
  reconstruction. Apex90 is not applied inside this container.
- Modes are independent: `dictionary`, `structural`, and
  `structural-dictionary`.
- Phase 3 mixer and checkpoint types live in
  [phase3_continuous.hpp](native/phase3_continuous.hpp). They are not compiled
  into `apex90-v2-test`.

## Independent window checks

Existing 10,485,760-byte extracts only. The corpus file was not reread.
Every mode restored the original bytes and SHA-256. Container size is the
reversible front-end, not an Apex90 archive.

| Window | Dictionary | Structural | Structural + dictionary | Phase 1 Apex90 archive |
| --- | ---: | ---: | ---: | ---: |
| @200M | 8,715,315 | 10,591,058 | 8,817,451 | 2,967,844 |
| @500M | 8,636,388 | 10,568,932 | 8,641,609 | 1,549,963 |
| @900M | 8,872,659 | 10,595,231 | 8,962,107 | 2,765,873 |

Structural framing is larger than the raw window because it adds a route
stream. That is not a compression result. Dictionary substitution shrinks the
byte stream before statistical coding; whether Apex90 then beats the Phase 1
window archives is still unmeasured.

## What is deliberately not claimed

Apex90 recompression of those windows is queued in
[run_window_apex90.sh](preprocess/run_window_apex90.sh) and refuses to start
while `apex90-v2-test compress ... enwik9` is running. No improvement over
244,488,257 bytes is claimed.
