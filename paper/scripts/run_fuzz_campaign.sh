#!/usr/bin/env bash
# Fuzz campaign over the ten GarudaNet cargo-fuzz targets.
#
#   run_fuzz_campaign.sh <GarudaNet checkout> <work dir> [seconds per job] [jobs per target] [targets at a time]
#
# The checkout is never modified: it is cloned into <work dir>/src and the
# clone is fuzzed as committed, with the lockfile the fuzz crate ships.
# Requires a nightly cargo and cargo-fuzz on PATH (the sanitizer and coverage
# flags are nightly-only). Each target runs <jobs> libFuzzer processes that share
# one corpus, under AddressSanitizer with debug assertions (the cargo-fuzz
# defaults). By default all ten targets run concurrently. With <targets at a
# time> they run in consecutive batches of that many, each process with the
# same time budget, so that the processes do not outnumber the cores: twenty
# sanitizer processes on a twelve-core host twice stalled for minutes and
# stopped some of them at the per-execution timeout.
#
# Outputs in <work dir>/out: versions.txt, per-job libFuzzer logs, corpus and
# artifact listings, and llvm-cov exports of the final corpora. Run
# paper/scripts/fuzz_summary.py on that directory to produce the archived summary.
set -euo pipefail

CHECKOUT=$(cd "$1" && pwd)
WORK=$(mkdir -p "$2" && cd "$2" && pwd)
SECONDS_PER_JOB=${3:-3600}
JOBS=${4:-2}
AT_A_TIME=${5:-0}
HERE=$(cd "$(dirname "$0")" && pwd)
DATA="$HERE/../data/fuzz"
TARGETS="fuzz_frame_open fuzz_join_decode fuzz_fragment_reassembly fuzz_journal_recover fuzz_gateway_verify fuzz_secagg_decode fuzz_core_join fuzz_core_secagg fuzz_link fuzz_core_mask_keys"
TRIPLE=$(rustc -vV | sed -n 's/^host: //p')
OUT="$WORK/out"
export CARGO_NET_OFFLINE=${CARGO_NET_OFFLINE:-true}

max_len() {  # the object decoders must be able to see a whole M2 (9,374 bytes)
  case "$1" in fuzz_join_decode|fuzz_core_join|fuzz_secagg_decode) echo 12288 ;; *) echo 4096 ;; esac
}

rm -rf "$WORK/src" "$OUT" "$WORK/seeds" "$WORK/seedgen" "$WORK/tmp"
mkdir -p "$OUT" "$WORK/tmp"
export TMPDIR="$WORK/tmp"

# ---- 1. pristine clone, fuzzed as committed ----
git clone -q "$CHECKOUT" "$WORK/src"
COMMIT=$(git -C "$WORK/src" rev-parse HEAD)
test -f "$WORK/src/fuzz/Cargo.lock" || { echo "fuzz/Cargo.lock is missing from the checkout" >&2; exit 2; }
{
  echo "implementation_commit: $COMMIT"
  echo "fuzz_lock_sha256: $(shasum -a 256 "$WORK/src/fuzz/Cargo.lock" | cut -d' ' -f1)"
  echo "rustc: $(rustc --version)"
  echo "cargo: $(cargo --version)"
  echo "cargo_fuzz: $(cargo fuzz --version)"
  echo "host_triple: $TRIPLE"
  echo "seconds_per_job: $SECONDS_PER_JOB"
  echo "jobs_per_target: $JOBS"
  echo "targets_at_a_time: $([ "$AT_A_TIME" -gt 0 ] && echo "$AT_A_TIME" || echo all)"
  echo "sanitizer: address; debug_assertions: on"
  echo "started_utc: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
} > "$OUT/versions.txt"

# ---- 2. seeds: one well-formed input per accepting path ----
mkdir -p "$WORK/seedgen/src"
cp "$DATA/seedgen/main.rs" "$WORK/seedgen/src/main.rs"
cp "$WORK/src/Cargo.lock" "$WORK/seedgen/Cargo.lock"
cat > "$WORK/seedgen/Cargo.toml" <<TOML
[package]
name = "garudanet-fuzz-seedgen"
version = "0.1.0"
edition = "2024"

[dependencies]
garudanet = { path = "$WORK/src/backend" }

[workspace]
TOML
(cd "$WORK/seedgen" && CARGO_TARGET_DIR="$WORK/target-seedgen" cargo run --release --quiet -- "$WORK/seeds")
# The implementation ships its own generator for the object-parser targets
# (secure aggregation, mask keys, the embedded join, the embedded rounds and
# the framed link). Both write into one tree.
(cd "$WORK/src" && CARGO_TARGET_DIR="$WORK/target-seedgen" cargo run --release --quiet -p garudanet \
    --example fuzz_seeds -- "$WORK/seeds" > "$OUT/seed-example.log" 2>&1)

# ---- 3. build ----
# The fuzz crate is its own workspace with its own committed lockfile, pinned
# to the versions the gateway is built with. The build must not change it.
LOCK_BEFORE=$(shasum -a 256 "$WORK/src/fuzz/Cargo.lock" | cut -d' ' -f1)
(cd "$WORK/src" && cargo fuzz build > "$OUT/build.log" 2>&1)
LOCK_AFTER=$(shasum -a 256 "$WORK/src/fuzz/Cargo.lock" | cut -d' ' -f1)
if [ "$LOCK_BEFORE" = "$LOCK_AFTER" ]; then echo "fuzz_lock_unchanged_by_build: yes"; else echo "fuzz_lock_unchanged_by_build: no"; fi >> "$OUT/versions.txt"
for crate in ml-kem ml-dsa ascon-aead libfuzzer-sys; do
  echo "dep_$crate: $(grep -A1 "name = \"$crate\"" "$WORK/src/fuzz/Cargo.lock" | tail -1 | sed 's/version = //; s/"//g')" >> "$OUT/versions.txt"
done
BIN="$WORK/src/fuzz/target/$TRIPLE/release"

# ---- 4. campaign ----
run_batch() {
  pids=""
  for t in "$@"; do
    mkdir -p "$OUT/$t/logs" "$OUT/$t/artifacts" "$WORK/corpus/$t"
    rm -rf "$WORK/corpus/$t"; cp -R "$WORK/seeds/$t" "$WORK/corpus/$t"
    ls "$WORK/seeds/$t" | wc -l | tr -d ' ' > "$OUT/$t/seed-count.txt"
    (
      cd "$OUT/$t/logs"
      set +e
      ASAN_OPTIONS=detect_odr_violation=0 "$BIN/$t" "$WORK/corpus/$t" \
        -artifact_prefix="$OUT/$t/artifacts/" \
        -max_total_time="$SECONDS_PER_JOB" -jobs="$JOBS" -workers="$JOBS" \
        -max_len="$(max_len "$t")" -timeout=25 -print_final_stats=1 \
        > driver.log 2>&1
      echo "$?" > ../exit-code.txt
    ) &
    pids="$pids $!"
  done
  for p in $pids; do wait "$p" || true; done
  echo "batch_finished_utc: $(date -u +%Y-%m-%dT%H:%M:%SZ) $*" >> "$OUT/versions.txt"
}
if [ "$AT_A_TIME" -gt 0 ]; then
  set -- $TARGETS
  while [ $# -gt 0 ]; do
    batch=""; i=0
    while [ $# -gt 0 ] && [ "$i" -lt "$AT_A_TIME" ]; do batch="$batch $1"; shift; i=$((i + 1)); done
    run_batch $batch
  done
else
  run_batch $TARGETS
fi
echo "finished_utc: $(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$OUT/versions.txt"

# ---- 5. corpus and artifact listings ----
for t in $TARGETS; do
  (cd "$WORK/corpus/$t" && find . -type f | wc -l | tr -d ' ') > "$OUT/$t/corpus-count.txt"
  (cd "$WORK/corpus/$t" && find . -type f -exec cat {} + | wc -c | tr -d ' ') > "$OUT/$t/corpus-bytes.txt"
  (cd "$WORK/corpus/$t" && find . -type f | sort | xargs shasum -a 256 | shasum -a 256 | cut -d' ' -f1) > "$OUT/$t/corpus-sha256.txt"
  (cd "$OUT/$t/artifacts" && find . -type f | sort) > "$OUT/$t/artifacts.txt"
done

# ---- 6. source coverage of the final corpora ----
LLVM_BIN="$(rustc --print sysroot)/lib/rustlib/$TRIPLE/bin"
for t in $TARGETS; do
  (cd "$WORK/src" && cargo fuzz coverage "$t" "$WORK/corpus/$t" > "$OUT/$t/coverage-build.log" 2>&1) || { echo "coverage build failed for $t" >&2; continue; }
  COVBIN="$WORK/src/target/$TRIPLE/coverage/$TRIPLE/release/$t"
  PROF="$WORK/src/fuzz/coverage/$t/coverage.profdata"
  "$LLVM_BIN/llvm-cov" export "$COVBIN" -instr-profile="$PROF" -format=text \
      -ignore-filename-regex='(\.cargo|/rustc/|fuzz_targets)' > "$OUT/$t/coverage.json" \
      || echo "coverage export failed for $t" >&2
done
echo "campaign complete: $OUT"
