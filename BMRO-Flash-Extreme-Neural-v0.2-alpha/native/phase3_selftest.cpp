// Standalone Phase 3 mixer check. Do not link this into apex90-v2-test.
#include "phase3_continuous.hpp"

#include <cstdio>
#include <cstdlib>

int main() {
  phase3::AdaptiveMixer enc, dec;
  const std::array<uint32_t, 4> symbol{{8, 4, 2, 1}};
  const std::array<uint32_t, 4> total{{10, 10, 10, 10}};
  enc.Observe(symbol, total);
  dec.Observe(symbol, total);
  if (enc.weights() != dec.weights() || enc.seen() != 1) return 1;
  uint32_t sum = 0;
  for (uint32_t w : enc.weights()) sum += w;
  if (sum != phase3::kWeightScale) return 2;
  auto snap = enc.Checkpoint();
  phase3::AdaptiveMixer restored;
  restored.Restore(snap);
  if (restored.weights() != enc.weights() || restored.seen() != enc.seen()) return 3;
  std::puts("phase3 selftest: OK");
  return 0;
}
