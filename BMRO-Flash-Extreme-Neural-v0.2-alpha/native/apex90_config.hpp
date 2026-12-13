// native/apex90_config.hpp — Apex90 v2 compression configuration & tuning
//
// Defines compression modes, feature flags, and parameters for the unified
// Apex90 v2 engine with optional Flash Extreme preprocessing and neural enhancement.
//
// Three selectable compression modes:
//   kStatistical — Pure Apex90 v2, no neural, no preprocessing. Baseline.
//   kPreprocessed — Apex90 v2 + Flash Extreme dictionary/structural preprocessing.
//   kNeural — Apex90 v2 + optional neural prediction (hybrid mode).
//   kAdaptive — Neural only if measured compression gain exceeds model overhead.

#pragma once
#include <cstdint>
#include <string>
#include <memory>

namespace {

// Compression modes: selectable at CLI or via API
enum CompressionMode : uint8_t {
  kStatistical = 0,       // Baseline Apex90 v2 (default)
  kPreprocessed = 1,      // Apex90 v2 + Flash Extreme preprocessing
  kNeural = 2,            // Apex90 v2 + neural prediction
  kAdaptive = 3,          // Neural only if cost-effective
  kFull = 4,              // All features: preprocessing + neural + learning
};

// Feature flags for independent control
struct CompressionFeatures {
  bool use_preprocessing = false;      // Flash Extreme dict/struct decomposition
  bool preserve_cross_block_state = false;  // Continuous statistical learning
  bool use_adaptive_weights = false;   // Variable context interpolation weights
  bool allow_higher_orders = false;    // Order 4–5 contexts (if justified)
  bool use_match_prediction = true;    // Long-range match finding
  bool use_neural = false;             // Neural prediction (if weights provided)
};

// Model selection within Apex90 v2
enum ModelVariant : uint8_t {
  kOrder0 = 0,
  kOrder1 = 1,
  kOrder2 = 2,
  kMixed2 = 3,      // Interpolated orders 2/1/0
  kOrder3 = 4,
  kMixed3 = 5,      // Interpolated orders 3/2/1/0 (Python equivalent)
  kMixed = 6,       // mixed3 + word-prefix + partial-byte contexts
  kHybrid = 7,      // mixed + neural (if neural weights provided)
};

// Main compression configuration
struct CompressionConfig {
  // Compression mode
  CompressionMode mode = kStatistical;

  // Model selection
  ModelVariant model = kMixed;  // Default to 'mixed' (all features)
  bool use_match = true;         // Enable match prediction

  // Block sizing
  uint32_t block_size = 1024 * 1024;  // 1 MB (default)
  uint32_t max_original = 1024ull * 1024 * 1024;  // 1 GB cap (Hutter Prize)

  // Preprocessing options (Phase 2+)
  bool split_xml_routes = false;        // Structural decomposition
  bool apply_dictionary_transform = false;  // Dictionary preprocessing
  bool delta_encode_ids = false;         // Numeric ID compression

  // Statistical learning options (Phase 3+)
  bool preserve_state_across_blocks = false;  // No context reset at boundaries
  uint32_t match_history_size = (1u << 20);   // 1 MB match window (2^20)

  // Adaptive context options (Phase 4+)
  bool adaptive_interpolation_weights = false;  // Variable mixing
  int max_context_order = 3;  // 0–3 by default; extend if cost-justified
  bool enable_logistic_mixing = false;    // Experimental: logistic vs linear

  // Neural options (Phase 5+)
  bool use_neural_prediction = false;
  std::string neural_weights_path;         // Path to trained model
  uint8_t neural_confidence_gate = 85;     // 0–100; gate threshold %
  bool neural_only_if_beneficial = false;  // kAdaptive mode: measure cost/benefit

  // Output & diagnostic
  bool verbose = false;
  bool write_benchmark_metrics = false;    // Log compression performance
  std::string metrics_output_path;
};

// Utility to map mode to features
inline CompressionFeatures ModeToFeatures(CompressionMode mode) {
  CompressionFeatures f;
  switch (mode) {
    case kStatistical:
      // All defaults (false)
      break;
    case kPreprocessed:
      f.use_preprocessing = true;
      f.preserve_cross_block_state = true;  // Improves preprocessing benefit
      break;
    case kNeural:
      f.use_neural = true;
      f.preserve_cross_block_state = true;
      f.use_adaptive_weights = true;
      break;
    case kAdaptive:
      f.use_neural = true;  // But gated by cost-benefit
      f.preserve_cross_block_state = true;
      f.use_adaptive_weights = true;
      break;
    case kFull:
      f.use_preprocessing = true;
      f.preserve_cross_block_state = true;
      f.use_adaptive_weights = true;
      f.allow_higher_orders = true;
      f.use_match_prediction = true;
      f.use_neural = true;
      break;
  }
  return f;
}

// Benchmarking results structure
struct CompressionMetrics {
  uint64_t original_bytes = 0;
  uint64_t compressed_bytes = 0;
  uint64_t header_bytes = 0;
  uint64_t model_bytes = 0;         // Neural model overhead (if applicable)
  
  double bits_per_byte() const {
    return compressed_bytes > 0 ? (8.0 * compressed_bytes / original_bytes) : 0.0;
  }
  
  double compression_ratio() const {
    return original_bytes > 0 ? (100.0 * compressed_bytes / original_bytes) : 0.0;
  }
  
  double reduction_percent() const {
    return 100.0 - compression_ratio();
  }
  
  // Timing (in seconds)
  double compression_time = 0.0;
  double decompression_time = 0.0;
  double total_time() const { return compression_time + decompression_time; }
  
  // Memory (in MB)
  uint64_t peak_memory_mb = 0;
  
  // Neural metrics (if applicable)
  uint32_t neural_coded_calls = 0;     // Symbols where neural was used
  uint32_t neural_trial_calls = 0;     // Total neural predictions attempted
  
  double neural_effectiveness() const {
    return neural_trial_calls > 0 
      ? (100.0 * neural_coded_calls / neural_trial_calls) 
      : 0.0;
  }
};

// Archive header structure (Apex90 v2 format v2)
struct ArchiveHeader {
  static constexpr size_t SIZE = 47;  // bytes
  
  char magic[4] = {'A', 'P', 'X', '9'};
  uint8_t version = 2;
  uint8_t model_id = kMixed;
  uint8_t flags = 0x01;  // kFlagMatch = 1 (match prediction enabled)
  uint64_t original_length = 0;
  uint8_t sha256[32] = {};  // SHA-256 of original data
  
  uint8_t flag_match() const { return flags & 0x01; }
};

// Block header structure
struct BlockHeader {
  static constexpr size_t SIZE = 9;  // bytes
  
  uint8_t type = 0;        // 0 = stored, 1 = range-coded
  uint32_t original_len = 0;  // Original block length
  uint32_t payload_len = 0;   // Compressed payload length
};

// Constants matching Apex90 v2 implementation
namespace constants {
  constexpr int kEscape = 256;
  constexpr uint32_t kMaxTotalFreq = 1u << 15;      // 32,768
  constexpr uint32_t kRescaleAt = 1u << 14;         // 16,384
  constexpr int kMatchMin = 4;                       // Min match length
  constexpr int kMatchMax = 258;                     // Max match length
  constexpr int kMatchWindow = 1 << 20;              // 1 MB match window
  constexpr int kMatchCandidates = 32;               // Candidates to check
  constexpr uint32_t kDefaultBlockSize = 1024 * 1024;  // 1 MB blocks
  constexpr uint32_t kMaxBlockOriginal = 64u * 1024 * 1024;  // 64 MB max block
  constexpr uint64_t kDefaultMaxOriginal = 1024ull * 1024 * 1024;  // 1 GB cap
}

}  // namespace
