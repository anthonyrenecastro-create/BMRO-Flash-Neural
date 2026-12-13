// Phase 3 infrastructure. Not included by apex90_v2_full.cpp and not linked
// into the baseline executable. Commit fdf7fdf remains the statistical reference.
//
// Apex90 already keeps predictor counts across its internal blocks inside one
// process. The portfolio limitation is restarting that process at outer block
// boundaries. Continuous learning therefore means one encode call and one
// decode call over the same byte stream. Any later snapshot must be written
// and read with the same version, after the same prefix, on both sides.
#pragma once

#include <array>
#include <cstdint>
#include <stdexcept>

namespace phase3 {

constexpr uint32_t kStateVersion = 1;
constexpr int kOrders = 4;
constexpr uint32_t kWeightScale = 32768;

struct StateCheckpoint {
  uint32_t version = kStateVersion;
  uint64_t bytes_seen = 0;
  std::array<uint32_t, kOrders> weight{{8192, 8192, 8192, 8192}};
};

// Integer mixer. Weights are Q15 and always sum to 32768. The update uses
// only integer symbol/total counts, so encode and decode stay identical.
class AdaptiveMixer {
 public:
  AdaptiveMixer() { Reset(); }

  void Reset() {
    weight_.fill(kWeightScale / kOrders);
    seen_ = 0;
  }

  void Observe(const std::array<uint32_t, kOrders>& symbol,
               const std::array<uint32_t, kOrders>& total) {
    std::array<uint64_t, kOrders> score{};
    uint64_t sum = 0;
    for (int i = 0; i < kOrders; ++i) {
      if (symbol[i] > total[i] || total[i] == 0)
        throw std::invalid_argument("invalid mixer counts");
      // Higher residual count is a worse context. Add one to keep every
      // order represented; no floating-point and no division by zero.
      const uint64_t miss = static_cast<uint64_t>(total[i] - symbol[i]) + 1;
      score[i] = (static_cast<uint64_t>(weight_[i]) << 16) / miss;
      sum += score[i];
    }
    if (sum == 0) throw std::logic_error("mixer score underflow");
    uint32_t assigned = 0;
    for (int i = 0; i < kOrders - 1; ++i) {
      weight_[i] = static_cast<uint32_t>((score[i] * kWeightScale) / sum);
      assigned += weight_[i];
    }
    weight_[kOrders - 1] = kWeightScale - assigned;
    ++seen_;
  }

  const std::array<uint32_t, kOrders>& weights() const { return weight_; }
  uint64_t seen() const { return seen_; }

  StateCheckpoint Checkpoint() const {
    StateCheckpoint out;
    out.bytes_seen = seen_;
    out.weight = weight_;
    return out;
  }

  void Restore(const StateCheckpoint& in) {
    if (in.version != kStateVersion)
      throw std::invalid_argument("state version mismatch");
    uint32_t sum = 0;
    for (uint32_t w : in.weight) sum += w;
    if (sum != kWeightScale)
      throw std::invalid_argument("weights must sum to 32768");
    weight_ = in.weight;
    seen_ = in.bytes_seen;
  }

 private:
  std::array<uint32_t, kOrders> weight_{};
  uint64_t seen_ = 0;
};

}  // namespace phase3
