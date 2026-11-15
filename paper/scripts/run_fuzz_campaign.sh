#!/usr/bin/env bash
# Fuzz campaign over the five GarudaNet cargo-fuzz targets.
#
#   run_fuzz_campaign.sh <GarudaNet checkout> <work dir> [seconds per job] [jobs per target]
#
# The checkout is never modified: it is cloned into <work dir>/src and the
# harness repairs in paper/data/fuzz/harness-fix.patch are applied to the clone.
# Requires a nightly cargo and cargo-fuzz on PATH (the sanitizer and coverage
# flags are nightly-only). All five targets run concurrently, each with
# <jobs> libFuzzer processes that share one corpus, under AddressSanitizer with
# debug assertions (the cargo-fuzz defaults).
#
# Outputs in <work dir>/out: versions.txt, per-job libFuzzer logs, corpus and
# artifact listings, and llvm-cov exports of the final corpora. Run
# paper/scripts/fuzz_summary.py on that directory to produce the archived summary.
set -euo pipefail

CHECKOUT=$(cd "$1" && pwd)
WORK=$(mkdir -p "$2" && cd "$2" && pwd)
SECONDS_PER_JOB=${3:-3600}
JOBS=${4:-2}
HERE=$(cd "$(dirname "$0")" && pwd)
DATA="$HERE/../data/fuzz"
TARGETS="fuzz_frame_open fuzz_join_decode fuzz_fragment_reassembly fuzz_journal_recover fuzz_gateway_verify"
TRIPLE=$(rustc -vV | sed -n 's/^host: //p')
OUT="$WORK/out"
export CARGO_NET_OFFLINE=${CARGO_NET_OFFLINE:-true}

max_len() {  # the join decoder must be able to see a whole M2 (9,374 bytes)
  case "$1" in fuzz_join_decode) echo 12288 ;; *) echo 4096 ;; esac
}

rm -rf "$WORK/src" "$OUT" "$WORK/seeds" "$WORK/seedgen" "$WORK/tmp"
mkdir -p "$OUT" "$WORK/tmp"
export TMPDIR="$WORK/tmp"

# ---- 1. pristine clone plus harness repairs ----
git clone -q "$CHECKOUT" "$WORK/src"
COMMIT=$(git -C "$WORK/src" rev-parse HEAD)
git -C "$WORK/src" apply "$DATA/harness-fix.patch"
{
  echo "implementation_commit: $COMMIT"
  echo "harness_patch_sha256: $(shasum -a 256 "$DATA/harness-fix.patch" | cut -d' ' -f1)"
  echo "rustc: $(rustc --version)"
  echo "cargo: $(cargo --version)"
  echo "cargo_fuzz: $(cargo fuzz --version)"
  echo "host_triple: $TRIPLE"
  echo "seconds_per_job: $SECONDS_PER_JOB"
  echo "jobs_per_target: $JOBS"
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

# ---- 3. build ----
# The fuzz crate is its own workspace and ships no lockfile, so an unpinned
# build would resolve newer dependencies than the gateway is built with. Seed
# its lockfile from the workspace lockfile; cargo only adds the fuzzing crates.
cp "$WORK/src/Cargo.lock" "$WORK/src/fuzz/Cargo.lock"
(cd "$WORK/src" && cargo fuzz build > "$OUT/build.log" 2>&1)
for crate in ml-kem ml-dsa ascon-aead libfuzzer-sys; do
  echo "dep_$crate: $(grep -A1 "name = \"$crate\"" "$WORK/src/fuzz/Cargo.lock" | tail -1 | sed 's/version = //; s/"//g')" >> "$OUT/versions.txt"
done
BIN="$WORK/src/fuzz/target/$TRIPLE/release"

# ---- 4. campaign: all targets concurrently ----
pids=""
for t in $TARGETS; do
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
