// native/compression_modes.hpp — Apex90 v2 compression mode implementations
//
// Implements the three primary compression modes:
//   1. Statistical — Pure Apex90 v2
//   2. Preprocessed — Apex90 v2 + Flash Extreme transformations
//   3. Neural — Apex90 v2 + optional neural prediction
//   4. Adaptive — Neural only if cost-benefit justified
//   5. Full — All features (preprocessing + neural + cross-block learning)

#pragma once
#include "apex90_config.hpp"
#include <vector>
#include <cstdint>
#include <string>
#include <memory>

namespace {

// ============================================================================
// Mode 1: Statistical (Pure Apex90 v2)
// ============================================================================
// No preprocessing, no neural, no cross-block learning.
// Baseline for Hutter Prize competition.

class StatisticalCompressor {
 public:
  StatisticalCompressor() = default;
  
  // Compress raw data with pure Apex90 v2
  // Returns compressed archive with 47-byte header + blocks
  std::vector<uint8_t> Compress(
    const uint8_t* data, 
    size_t length,
    const CompressionConfig& config
  );
  
  // Decompress archive, verify SHA-256
  std::vector<uint8_t> Decompress(
    const uint8_t* archive, 
    size_t length,
    uint64_t max_original
  );
  
  // Collect metrics from last compression
  CompressionMetrics GetMetrics() const { return metrics_; }
  
 private:
  CompressionMetrics metrics_;
};

// ============================================================================
// Mode 2: Preprocessed (Apex90 v2 + Flash Extreme)
// ============================================================================
// Applies Flash Extreme dictionary transformations and XML structure
// decomposition before Apex90 compression. Benefits:
//   - Dictionary transforms reduce repetition
//   - Structural decomposition allows per-stream codec selection
//   - Numeric ID delta encoding compresses ID sequences
//
// Format:
//   [Version header] [Preprocessing metadata]
//   [Stream 0: apex90 of transformed data]
//   [Stream 1: apex90 of dictionary]
//   [Stream 2: apex90 of structure tokens]
//   ...

class PreprocessedCompressor {
 public:
  // Initialize with optional preprocessing config
  explicit PreprocessedCompressor(bool split_xml = true, 
                                   bool use_dict = true)
    : split_xml_(split_xml), use_dict_(use_dict) {}
  
  // Apply preprocessing, then compress with Apex90
  std::vector<uint8_t> Compress(
    const uint8_t* data, 
    size_t length,
    const CompressionConfig& config
  );
  
  // Decompress, reverse preprocessing
  std::vector<uint8_t> Decompress(
    const uint8_t* archive, 
    size_t length,
    uint64_t max_original
  );
  
  CompressionMetrics GetMetrics() const { return metrics_; }
  
 private:
  // Preprocessing stages
  std::vector<uint8_t> ApplyDictionaryTransform(
    const uint8_t* data, size_t length
  );
  
  std::vector<uint8_t> ApplySplitXmlRoutes(
    const uint8_t* data, size_t length
  );
  
  std::vector<uint8_t> ApplyDeltaEncoding(
    const uint8_t* data, size_t length
  );
  
  // Reverse transformations
  std::vector<uint8_t> UndoDictionaryTransform(
    const uint8_t* data, size_t length
  );
  
  std::vector<uint8_t> UndoSplitXmlRoutes(
    const uint8_t* data, size_t length
  );
  
  std::vector<uint8_t> UndoDeltaEncoding(
    const uint8_t* data, size_t length
  );
  
  bool split_xml_;
  bool use_dict_;
  CompressionMetrics metrics_;
};

// ============================================================================
// Mode 3: Neural (Apex90 v2 + Optional Neural Prediction)
// ============================================================================
// Embeds optional trained neural model weights. Neural prediction is
// gated by cost: only applied to symbols where estimated savings
// (literal bits vs token bits) justify the overhead.
//
// Archive format extends Apex90 v2:
//   [Standard Apex90 header]
//   [32-byte SHA-256 of neural weights]
//   [Neural weights: TinyAttention::Bytes] (embedded, counted in archive size)
//   [Apex90 blocks with neural gating]

class NeuralCompressor {
 public:
  // Load pre-trained weights (e.g., from hybrid/train.py output)
  bool LoadWeights(const uint8_t* weights, size_t length);
  bool LoadWeightsFromFile(const std::string& path);
  
  // Compress with optional neural prediction
  // If weights loaded and use_neural=true, embeds model in archive
  std::vector<uint8_t> Compress(
    const uint8_t* data, 
    size_t length,
    const CompressionConfig& config
  );
  
  std::vector<uint8_t> Decompress(
    const uint8_t* archive, 
    size_t length,
    uint64_t max_original
  );
  
  CompressionMetrics GetMetrics() const { return metrics_; }
  bool HasWeights() const { return !weights_.empty(); }
  size_t WeightBytes() const { return weights_.size(); }
  
  // Measure neural effectiveness on a sample
  // Returns (neural_overhead_bytes, neural_gain_bytes, net_benefit_bytes)
  struct NeuralBenefit {
    uint32_t model_overhead = 0;
    uint32_t compression_gain = 0;
    int32_t net_benefit = 0;  // Negative if not cost-effective
    
    bool is_beneficial() const { return net_benefit > 0; }
  };
  
  NeuralBenefit MeasureBenefit(
    const uint8_t* sample, 
    size_t length,
    const CompressionConfig& config
  );
  
 private:
  std::vector<uint8_t> weights_;
  CompressionMetrics metrics_;
};

// ============================================================================
// Mode 4: Adaptive (Neural only if beneficial)
// ============================================================================
// Wraps NeuralCompressor with cost-benefit gating:
//   1. Measure neural compression gain on a sample
//   2. Calculate cost: model overhead (always embedded)
//   3. If (gain > cost) on sample, use neural; else fallback to statistical
//
// Goal: Avoid negative ROI from embedded model bytes.

class AdaptiveCompressor {
 public:
  explicit AdaptiveCompressor(const std::string& weights_path = "")
    : neural_compressor_(), weights_path_(weights_path) {
    if (!weights_path.empty()) {
      neural_compressor_.LoadWeightsFromFile(weights_path);
    }
  }
  
  // Compress with automatic neural gating
  std::vector<uint8_t> Compress(
    const uint8_t* data, 
    size_t length,
    const CompressionConfig& config
  );
  
  std::vector<uint8_t> Decompress(
    const uint8_t* archive, 
    size_t length,
    uint64_t max_original
  );
  
  CompressionMetrics GetMetrics() const { return metrics_; }
  
 private:
  NeuralCompressor neural_compressor_;
  StatisticalCompressor statistical_compressor_;
  std::string weights_path_;
  CompressionMetrics metrics_;
};

// ============================================================================
// Mode 5: Full (All Features)
// ============================================================================
// Combines preprocessing + neural + cross-block learning.
// Most aggressive compression; requires most overhead.
// Use for best-effort compression when time permits.

class FullCompressor {
 public:
  explicit FullCompressor(const std::string& weights_path = "")
    : preprocessed_compressor_(true, true),
      neural_compressor_(),
      preserve_state_(false),
      weights_path_(weights_path) {
    if (!weights_path.empty()) {
      neural_compressor_.LoadWeightsFromFile(weights_path);
    }
  }
  
  // Compress with all features enabled
  std::vector<uint8_t> Compress(
    const uint8_t* data, 
    size_t length,
    const CompressionConfig& config
  );
  
  std::vector<uint8_t> Decompress(
    const uint8_t* archive, 
    size_t length,
    uint64_t max_original
  );
  
  CompressionMetrics GetMetrics() const { return metrics_; }
  
 private:
  PreprocessedCompressor preprocessed_compressor_;
  NeuralCompressor neural_compressor_;
  bool preserve_state_;  // Cross-block state preservation
  std::string weights_path_;
  CompressionMetrics metrics_;
};

// ============================================================================
// Factory: Create compressor for a given mode
// ============================================================================

class CompressionFactory {
 public:
  static std::unique_ptr<StatisticalCompressor> CreateStatistical() {
    return std::make_unique<StatisticalCompressor>();
  }
  
  static std::unique_ptr<PreprocessedCompressor> CreatePreprocessed(
    bool split_xml = true, bool use_dict = true
  ) {
    return std::make_unique<PreprocessedCompressor>(split_xml, use_dict);
  }
  
  static std::unique_ptr<NeuralCompressor> CreateNeural(
    const std::string& weights_path = ""
  ) {
    auto compressor = std::make_unique<NeuralCompressor>();
    if (!weights_path.empty()) {
      compressor->LoadWeightsFromFile(weights_path);
    }
    return compressor;
  }
  
  static std::unique_ptr<AdaptiveCompressor> CreateAdaptive(
    const std::string& weights_path = ""
  ) {
    return std::make_unique<AdaptiveCompressor>(weights_path);
  }
  
  static std::unique_ptr<FullCompressor> CreateFull(
    const std::string& weights_path = ""
  ) {
    return std::make_unique<FullCompressor>(weights_path);
  }
  
  // Create compressor from config
  static std::unique_ptr<void> Create(const CompressionConfig& config);
};

}  // namespace
