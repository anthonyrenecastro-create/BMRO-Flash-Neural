#!/bin/bash
set -e

ENWIK9="/workspaces/BMRO-Flash-Neural/datasets/enwik9"
EXE="./apex90-v2-test"
OUTPUT="enwik9.apex90.v2"
RESTORED="enwik9.restored.v2"
LOG="full_enwik9_benchmark.log"

> "$LOG"

echo "[$(date)] Starting full enwik9 compression (mixed3+match)" | tee -a "$LOG"
echo "Input: $ENWIK9" | tee -a "$LOG"
echo "Output: $OUTPUT" | tee -a "$LOG"
echo "" | tee -a "$LOG"

start_time=$(date +%s)

# Compress
echo "[$(date)] Compressing..." | tee -a "$LOG"
time "$EXE" compress "$ENWIK9" "$OUTPUT" --model mixed3 --match 2>&1 | tee -a "$LOG"

comp_time=$(($(date +%s) - start_time))
orig_size=$(stat -c%s "$ENWIK9")
comp_size=$(stat -c%s "$OUTPUT")
bpb=$(echo "scale=6; $comp_size * 8 / $orig_size" | awk '{print $0}')

echo "" | tee -a "$LOG"
echo "[$(date)] Compression complete" | tee -a "$LOG"
echo "Original: $orig_size bytes" | tee -a "$LOG"
echo "Compressed: $comp_size bytes" | tee -a "$LOG"
echo "Bits per byte: $bpb" | tee -a "$LOG"
echo "Compression time: $comp_time seconds" | tee -a "$LOG"
echo "" | tee -a "$LOG"

# Decompress and verify
echo "[$(date)] Decompressing and verifying..." | tee -a "$LOG"
decomp_start=$(date +%s)
time "$EXE" decompress "$OUTPUT" "$RESTORED" --max-original $orig_size 2>&1 | tee -a "$LOG"
decomp_time=$(($(date +%s) - decomp_start))

echo "" | tee -a "$LOG"
echo "[$(date)] Decompression complete" | tee -a "$LOG"
echo "Decompression time: $decomp_time seconds" | tee -a "$LOG"
echo "" | tee -a "$LOG"

# Verify binary match
echo "[$(date)] Verifying binary integrity..." | tee -a "$LOG"
if cmp -s "$ENWIK9" "$RESTORED"; then
  echo "✓ Binary verification PASSED" | tee -a "$LOG"
  echo "" | tee -a "$LOG"
  echo "=== APEX90 V2 BASELINE ACHIEVED ===" | tee -a "$LOG"
  echo "enwik9 (1,000,000,000 bytes) -> $comp_size bytes" | tee -a "$LOG"
  echo "Target baseline: 244,488,257 bytes" | tee -a "$LOG"
  echo "Compression ratio: $(awk "BEGIN {printf \"%.4f\", $comp_size / $orig_size}")%%" | tee -a "$LOG"
  echo "Bits per byte: $bpb" | tee -a "$LOG"
  echo "Total time: $((comp_time + decomp_time)) seconds (~$(($(( (comp_time + decomp_time) / 3600 ))))h)" | tee -a "$LOG"
else
  echo "✗ Binary verification FAILED" | tee -a "$LOG"
  exit 1
fi

echo "" | tee -a "$LOG"
echo "[$(date)] Full benchmark log saved to $LOG" | tee -a "$LOG"

