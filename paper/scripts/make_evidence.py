#!/usr/bin/env python3
"""Regenerate every evidence-derived number, table body and plot table of the article.

Reads the raw evidence under paper/data/ and writes paper/data/gen/:
  evidence.tex            LaTeX macros (scalars and table bodies)
  mask.dat txn.dat dropout.dat   pgfplots tables
  evidence-summary.json   the same statistics in machine-readable form

The script also asserts the exact, deterministic quantities that the prose states as
literals (sizes, state counts, lemma counts), so a change in the evidence that would
make the text wrong fails the build instead of passing silently.

    python3 scripts/make_evidence.py        (run from paper/)
"""
import glob, json, math, os, re, statistics as st, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "..", "data"); GEN = os.path.join(DATA, "gen")
os.makedirs(GEN, exist_ok=True)
rng = np.random.default_rng(20261112)
macros, summary = [], {}

def num(x, d=0):
    s = f"{x:,.{d}f}"
    return s.replace(",", "\\,")
def m(name, value):
    assert re.fullmatch(r"[A-Za-z]+", name), name
    macros.append(f"\\newcommand{{\\ev{name}}}{{{value}}}")
def stats(samples, scale):
    a = np.sort(np.asarray(samples, dtype=float)) / scale
    boot = np.median(rng.choice(a, size=(4000, a.size), replace=True), axis=1)
    return {"n": int(a.size), "median": float(np.median(a)), "p95": float(a[int(0.95 * (a.size - 1))]),
            "max": float(a[-1]), "ci_lo": float(np.percentile(boot, 2.5)), "ci_hi": float(np.percentile(boot, 97.5))}

# ------------------------------------------------------------------ tests
tests = open(os.path.join(DATA, "test-summary.txt")).read()
passed = [int(x) for x in re.findall(r"test result: ok\. (\d+) passed; 0 failed", tests)]
assert "TEST_EXIT=0" in tests and "FAILED" not in tests
total_tests = sum(passed); backend_tests, core_tests = max(passed), sorted(passed)[-2]
assert (total_tests, backend_tests, core_tests) == (61, 51, 10), (total_tests, backend_tests, core_tests)
m("TestsTotal", total_tests); m("TestsBackend", backend_tests); m("TestsCore", core_tests)

# ------------------------------------------------------------------ probe
runs = [json.load(open(p)) for p in sorted(glob.glob(os.path.join(DATA, "probe", "run-*.json")))]
assert len(runs) == 3
sizes = runs[0]["sizes"]; assert all(r["sizes"] == sizes for r in runs)
expect_sizes = {"m1": 5475, "m2": 9374, "m3": 2459, "m4": 43, "join_total": 17351, "sensor_cert": 4636,
                "gateway_cert": 5276, "kem_ct": 768, "kem_pk": 800, "mldsa44_pk": 1312, "mldsa44_sig": 2420,
                "mldsa65_pk": 1952, "mldsa65_sig": 3309, "cbor_d4": 30, "coap_d4": 39, "protected_d4": 52, "json_d4": 111}
assert sizes == expect_sizes, sizes
assert all(all(r["ephemeral_key_lifecycle"].values()) for r in runs)
summary["sizes"] = sizes
# Computed (host-modelled) baselines: the measured message structure with published parameter sizes substituted.
mldsa_bytes = sizes["mldsa44_pk"] + sizes["mldsa65_pk"] + 3 * sizes["mldsa65_sig"] + sizes["mldsa44_sig"]
kem_bytes = sizes["kem_pk"] + sizes["kem_ct"]
framing = sizes["join_total"] - mldsa_bytes - kem_bytes
classical_crypto = 2 * 32 + 4 * 64 + 2 * 32          # two Ed25519 keys, four Ed25519 signatures, two X25519 shares
classical = framing + classical_crypto
falcon = framing + kem_bytes + 2 * 897 + 4 * 666      # Falcon-512 keys and padded signatures in place of ML-DSA
by_ref = sizes["join_total"] - sizes["sensor_cert"] - sizes["gateway_cert"] + 2 * 32
assert (mldsa_bytes, kem_bytes, framing, classical, falcon, by_ref) == (15611, 1568, 172, 556, 6198, 7503)
assert sum(-(-sizes[k] // 64) for k in ("m1", "m2", "m3", "m4")) == 273
m("JoinFramingBytes", num(framing)); m("JoinClassicalCryptoBytes", num(classical_crypto)); m("JoinClassicalBytes", num(classical))
m("JoinPqFactor", num(sizes["join_total"] / classical, 0)); m("JoinFalconBytes", num(falcon)); m("JoinByRefBytes", num(by_ref))
summary["join_baselines"] = {"framing": framing, "classical": classical, "falcon512": falcon, "by_reference": by_ref}

def pooled(section_get):
    return [x for r in runs for x in section_get(r)]
def run_medians(section_get, scale):
    return [st.median(section_get(r)) / scale for r in runs]

LABELS = [("ml_kem_512_keygen", "ML-KEM-512 key generation", "KemKeygen"),
          ("ml_kem_512_encaps", "ML-KEM-512 encapsulation", "KemEncaps"),
          ("ml_kem_512_decaps_and_erase", "ML-KEM-512 decapsulate-and-erase", "KemDecaps"),
          ("ml_dsa_44_sign", "ML-DSA-44 sign", "DsaSmallSign"),
          ("ml_dsa_44_verify", "ML-DSA-44 verify", "DsaSmallVerify"),
          ("ml_dsa_65_sign", "ML-DSA-65 sign", "DsaLargeSign"),
          ("ml_dsa_65_verify", "ML-DSA-65 verify", "DsaLargeVerify"),
          ("shamir_split_t22_n32", "Shamir split, $t=22$, $n=32$, one 32-byte seed", "ShamirSplit"),
          ("shamir_reconstruct_t22", "Shamir reconstruct, $t=22$, one seed", "ShamirRecon"),
          ("ascon_protected_seal", "Ascon protected-object seal, 30-byte envelope", "AsconSeal"),
          ("full_join_m1_m4", "Complete join M1--M4, both parties", "Join")]
rows, timing = [], {}
for key, label, tag in LABELS:
    s = stats(pooled(lambda r: r["samples_ns"][key]), 1e3)
    rm = run_medians(lambda r: r["samples_ns"][key], 1e3)
    s["run_median_min"], s["run_median_max"] = min(rm), max(rm)
    timing[key] = s
    d = 2 if s["median"] < 100 else 1
    rows.append(f"{label} & {num(s['median'], d)} & {num(s['ci_lo'], d)}--{num(s['ci_hi'], d)} & {num(s['p95'], d)} & "
                f"{num(s['run_median_min'], d)}--{num(s['run_median_max'], d)} \\\\")
    m(tag + "Us", num(s["median"], d))
summary["timing_us"] = timing
m("TimingRows", "\n".join(rows))
j = timing["full_join_m1_m4"]
m("JoinMs", num(j["median"] / 1e3, 2)); m("JoinRunMinMs", num(j["run_median_min"] / 1e3, 2)); m("JoinRunMaxMs", num(j["run_median_max"] / 1e3, 2))
m("JoinPninetyfiveMs", num(j["p95"] / 1e3, 2))
m("SignRatio", num(timing["ml_dsa_65_sign"]["median"] / timing["ml_dsa_44_sign"]["median"], 1))
m("JoinInLargeSigns", num(j["median"] / timing["ml_dsa_65_sign"]["median"], 1))
m("KemVsSmallSign", num(timing["ml_dsa_44_sign"]["median"] / timing["ml_kem_512_decaps_and_erase"]["median"], 0))
m("LatticeFloorOverSeal", num(timing["ml_kem_512_keygen"]["median"] / timing["ascon_protected_seal"]["median"], 0))

# masking round
mask, rows, lines = {}, [], ["n edges median lo hi p95"]
for n in sorted(runs[0]["mask_round_d4"], key=int):
    e = runs[0]["mask_round_d4"][n]; assert all(r["mask_round_d4"][n]["exact"] for r in runs)
    s = stats(pooled(lambda r: r["mask_round_d4"][n]["ns"]), 1e3); s.update(edges=e["edges"], seed_bytes=e["seed_bytes"])
    mask[int(n)] = s
    rows.append(f"{n} & {num(e['edges'])} & {num(s['median'], 1)} & {num(s['ci_lo'], 1)}--{num(s['ci_hi'], 1)} & {num(s['p95'], 1)} & {num(e['seed_bytes'])} & yes \\\\")
    lines.append(f"{n} {e['edges']} {s['median']:.3f} {s['median'] - s['ci_lo']:.3f} {s['ci_hi'] - s['median']:.3f} {s['p95']:.3f}")
open(os.path.join(GEN, "mask.dat"), "w").write("\n".join(lines) + "\n")
m("MaskRows", "\n".join(rows))
ns = np.array([n for n in mask if n >= 16], dtype=float); ts = np.array([mask[int(n)]["median"] for n in ns])
slope, icpt = np.polyfit(np.log(ns), np.log(ts), 1)
coef = float(np.mean([mask[n]["median"] / n ** 2 for n in (32, 48, 64)]))
dev = max(abs(mask[n]["median"] / (coef * n ** 2) - 1) for n in (32, 48, 64))
summary["mask"] = {"per_n": mask, "loglog_exponent_n_ge_16": float(slope), "quadratic_coef_us": coef, "max_rel_dev_n_ge_32": dev}
m("MaskExponent", num(slope, 2)); m("MaskCoef", num(coef, 3)); m("MaskCoefDevPercent", num(100 * dev, 0))
m("MaskFiveUs", num(mask[5]["median"], 1)); m("MaskThirtyTwoUs", num(mask[32]["median"], 0)); m("MaskSixtyFourMs", num(mask[64]["median"] / 1e3, 2))
m("MaskTimeRatio", num(mask[64]["median"] / mask[5]["median"], 0)); m("MaskEdgeRatio", num(mask[64]["edges"] / mask[5]["edges"], 0))
assert mask[32]["seed_bytes"] == 15872 and mask[64]["seed_bytes"] == 64512 and mask[32]["edges"] == 496 and mask[64]["edges"] == 2016

# transaction
txn, rows, lines = {}, [], ["n median lo hi p95"]
for n in sorted(runs[0]["transaction"], key=int):
    assert all(r["transaction"][n]["correct"] for r in runs) and runs[0]["transaction"][n]["frame_bytes_d2"] == 69
    s = stats(pooled(lambda r: r["transaction"][n]["ns"]), 1e6); txn[int(n)] = s
    rows.append(f"{n} & {num(s['median'], 2)} & {num(s['ci_lo'], 2)}--{num(s['ci_hi'], 2)} & {num(s['p95'], 2)} & yes \\\\")
    lines.append(f"{n} {s['median']:.4f} {s['median'] - s['ci_lo']:.4f} {s['ci_hi'] - s['median']:.4f} {s['p95']:.4f}")
open(os.path.join(GEN, "txn.dat"), "w").write("\n".join(lines) + "\n")
m("TxnRows", "\n".join(rows))
xs = np.array(sorted(txn), dtype=float); ys = np.array([txn[int(x)]["median"] for x in xs])
a, b = np.polyfit(xs, ys, 1); r2 = 1 - float(np.sum((ys - (a * xs + b)) ** 2) / np.sum((ys - ys.mean()) ** 2))
summary["transaction"] = {"per_n": txn, "slope_ms_per_sensor": float(a), "intercept_ms": float(b), "r2": r2}
m("TxnSlopeMs", num(a, 2)); m("TxnInterceptMs", num(b, 1)); m("TxnRsq", num(r2, 3)); m("TxnSixtyThreeMs", num(txn[63]["median"], 0))
m("TxnFiveMs", num(txn[5]["median"], 1)); m("TxnTwoMs", num(txn[2]["median"], 1))
m("TxnSlopePlot", f"{a:.4f}"); m("TxnInterceptPlot", f"{b:.4f}"); m("MaskCoefPlot", f"{coef:.5f}")

# dropout recovery
drop, rows, lines = {}, [], ["d seeds shares kbytes median lo hi"]
for d in sorted(runs[0]["dropout_recovery_n32_t22_d4"], key=int):
    e = runs[0]["dropout_recovery_n32_t22_d4"][d]; assert all(r["dropout_recovery_n32_t22_d4"][d]["exact"] for r in runs)
    s = stats(pooled(lambda r: r["dropout_recovery_n32_t22_d4"][d]["ns"]), 1e6)
    seeds = e["survivors"] + e["edges_recovered"]
    s.update(survivors=e["survivors"], seeds=seeds, shares=e["shares"], share_bytes=e["share_bytes"]); drop[int(d)] = s
    rows.append(f"{d} & {e['survivors']} & {num(seeds)} & {num(e['shares'])} & {num(e['share_bytes'])} & {num(s['median'], 2)} & {num(s['ci_lo'], 2)}--{num(s['ci_hi'], 2)} & yes \\\\")
    lines.append(f"{d} {seeds} {e['shares']} {e['share_bytes'] / 1000:.3f} {s['median']:.4f} {s['median'] - s['ci_lo']:.4f} {s['ci_hi'] - s['median']:.4f}")
open(os.path.join(GEN, "dropout.dat"), "w").write("\n".join(lines) + "\n")
m("DropRows", "\n".join(rows))
sx = np.array([drop[d]["seeds"] for d in sorted(drop)], dtype=float); sy = np.array([drop[d]["median"] * 1e3 for d in sorted(drop)])
ps, pi = np.polyfit(sx, sy, 1)
summary["dropout"] = {"per_d": drop, "us_per_reconstructed_seed": float(ps), "intercept_us": float(pi)}
assert drop[10]["shares"] == 5324 and drop[10]["share_bytes"] == 175692 and drop[10]["seeds"] == 242 and drop[0]["shares"] == 704
m("DropZeroMs", num(drop[0]["median"], 2)); m("DropTenMs", num(drop[10]["median"], 2)); m("DropPerSeedUs", num(ps, 1))
m("DropRatio", num(drop[10]["median"] / drop[0]["median"], 1))
assert drop[0]["share_bytes"] == 23232; m("DropShareBytesZero", num(drop[0]["share_bytes"]))
m("DropSlopePlot", f"{ps / 1e3:.6f}"); m("DropInterceptPlot", f"{pi / 1e3:.6f}")

# ------------------------------------------------------------------ benchmark binary, ten process runs
bench = json.load(open(os.path.join(DATA, "bench", "bench-runs.json"))); assert len(bench) == 10
assert all(all(c["passed"] for c in r["security_cases"]) and len(r["security_cases"]) == 10 for r in bench)
assert all(all(s["aggregate_correct"] for s in r["scale"]) for r in bench)
assert all(r["wire"] == {"json_bytes": 111, "canonical_cbor_bytes": 30, "coap_bytes": 39, "protected_object_bytes": 52, "reduction_bps": 7297} for r in bench)
ap = bench[0]["adaptive_policy"]
assert ap == {"suite": 1, "rekey_epochs": 4, "batch_size": 8, "fragment_bytes": 48, "redundancy": 3, "retransmission_budget": 4, "threshold": 17, "estimated_energy_units": 360} and bench[0]["fixed_policy_energy_units"] == 420
assert [p["modeled_delivery_bps"] for p in bench[0]["packet_loss"]] == [10000, 10000, 9999, 9976]
assert all(r["physical"]["cortex_m4_cycles"] is None and r["physical"]["energy_microjoules"] is None for r in bench)
tx = sorted(r["crypto_transaction_ms"] for r in bench)
m("BenchTxnMin", tx[0]); m("BenchTxnMax", tx[-1]); m("BenchTxnMed", num(st.median(tx), 1))
brows, bscale = [], {}
for i, n in enumerate([5, 16, 32, 64]):
    med = sorted(r["scale"][i]["median_ns"] / 1e3 for r in bench); p95 = sorted(r["scale"][i]["p95_ns"] / 1e3 for r in bench)
    bscale[n] = {"median_of_medians": st.median(med), "min": med[0], "max": med[-1], "median_p95": st.median(p95)}
    brows.append(f"{n} & {num(st.median(med), 1)} & {num(med[0], 1)}--{num(med[-1], 1)} & {num(st.median(p95), 1)} \\\\")
summary["bench_scale_us"] = bscale; summary["bench_five_witness_ms"] = tx
m("BenchScaleRows", "\n".join(brows))
m("BenchThirtyTwoMin", num(bscale[32]["min"], 0)); m("BenchThirtyTwoMax", num(bscale[32]["max"], 0))

# ------------------------------------------------------------------ Tamarin
LEMMA_TEXT = {
 ("Main", "honest_join_is_executable"): "An honest M1--M4 run reaches gateway commit and then sensor commit on one transcript and key pair",
 ("Main", "downgrade_rejection_is_executable"): "A PA-signed M1 proposing another suite reaches an explicit rejection",
 ("Main", "gateway_authenticates_sensor"): "Gateway commit implies an earlier sensor M3 on the same transcript and keys, unless the sensor or PA signing key was revealed before the commit",
 ("Main", "sensor_authenticates_gateway"): "Sensor commit implies an earlier gateway commit on the same transcript and keys, unless the gateway or PA signing key or the ephemeral KEM key was revealed before",
 ("Main", "gateway_commit_is_injective"): "At most one gateway commit per transcript and key pair",
 ("Main", "sensor_commit_is_injective"): "At most one sensor commit per transcript and key pair",
 ("Main", "accepted_suite_is_normative"): "Every suite the gateway accepts is the normative one",
 ("Main", "ephemeral_key_erased_before_m3"): "The transition that emits M3 records erasure of the ephemeral KEM key",
 ("Main", "no_ephemeral_key_reveal_during_m3_m4"): "Any reveal of the ephemeral KEM key precedes M3",
 ("Main", "sensor_session_keys_are_secret"): "After sensor commit the adversary knows neither link key, unless the gateway or PA key was revealed before the commit or the ephemeral key was revealed",
 ("Main", "gateway_session_keys_are_secret"): "The same at gateway commit, with the sensor signing key in place of the gateway key",
 ("Adv", "honest_join_is_executable"): "An honest run exists in the policy model",
 ("Adv", "gateway_replay_rejection_is_executable"): "A replayed, already consumed M3 reaches an explicit rejection after gateway commit",
 ("Adv", "sensor_replay_rejection_is_executable"): "A replayed, already consumed M4 reaches an explicit rejection after sensor commit",
 ("Adv", "request_downgrade_rejection_is_executable"): "An M1 with a tampered suite reaches rejection at the gateway",
 ("Adv", "response_downgrade_rejection_is_executable"): "An M2 with a tampered suite reaches rejection at the sensor",
 ("Adv", "sensor_revocation_rejection_is_executable"): "After revocation, an M1 under the revoked sensor certificate reaches rejection",
 ("Adv", "gateway_revocation_rejection_is_executable"): "After revocation, an M2 under the revoked gateway certificate reaches rejection",
 ("Adv", "gateway_accepts_only_normative_suite"): "Every suite the gateway accepts is the normative one",
 ("Adv", "sensor_accepts_only_normative_suite"): "Every suite the sensor accepts is the normative one",
 ("Adv", "gateway_commit_is_injective"): "At most one gateway commit per transcript and key pair",
 ("Adv", "sensor_commit_is_injective"): "At most one sensor commit per transcript and key pair",
 ("Adv", "revoked_sensor_cannot_be_accepted_after_revocation"): "Every gateway acceptance of the sensor credential precedes its revocation",
 ("Adv", "revoked_gateway_cannot_be_accepted_after_revocation"): "Every sensor acceptance of the gateway credential precedes its revocation",
 ("Rekey", "post_compromise_rekey_is_executable"): "Both old link keys are revealed, then sensor and gateway commit the rekey",
 ("Rekey", "sensor_authenticates_rekeyed_gateway"): "Sensor rekey commit implies an earlier matching gateway R2, unless the gateway signing key was revealed before",
 ("Rekey", "gateway_authenticates_rekeyed_sensor"): "Gateway rekey commit implies an earlier matching sensor commit, unless the sensor signing key was revealed before",
 ("Rekey", "gateway_rekey_commit_is_injective"): "At most one gateway rekey commit per rekey transcript",
 ("Rekey", "rekey_ephemeral_key_erased_before_commit"): "The sensor's rekey commit records erasure of the rekey ephemeral key",
 ("Rekey", "no_rekey_ephemeral_reveal_after_sensor_commit"): "Any reveal of the rekey ephemeral key precedes the sensor commit",
 ("Rekey", "rekey_changes_directional_keys"): "The new uplink and downlink keys differ from the old ones",
 ("Rekey", "sensor_post_compromise_rekey_keys_are_secret"): "With both old keys revealed before the commit, the adversary knows neither new key, unless a signing key was revealed before the commit or the rekey ephemeral key was revealed",
 ("Rekey", "gateway_post_compromise_rekey_keys_are_secret"): "The same at gateway commit",
}
THEORIES = [("tamarin-summary.txt", "Main", 11), ("tamarin-adversarial-summary.txt", "Adv", 13), ("tamarin-rekey-summary.txt", "Rekey", 9)]
tam, total_lemmas, total_time = {}, 0, 0.0
for fname, tag, expected in THEORIES:
    text = open(os.path.join(DATA, "formal", fname)).read()
    lem = re.findall(r"^\s*(\w+) \((all-traces|exists-trace)\): (verified) \((\d+) steps\)", text, re.M)
    assert len(lem) == expected and "falsified" not in text and "incomplete" not in text, (fname, len(lem))
    secs = float(re.search(r"processing time: ([\d.]+)s", text).group(1))
    tam[tag] = {"lemmas": [{"name": n, "kind": k, "steps": int(s)} for n, k, _, s in lem], "seconds": secs}
    for n, _, _, _ in lem:
        assert (tag, n) in LEMMA_TEXT, (tag, n)
    rows = [f"\\emph{{{n.replace('_', chr(92) + '_' + chr(92) + 'allowbreak ')}}} & {LEMMA_TEXT[(tag, n)]} & {'E' if k == 'exists-trace' else 'A'} & {s} \\\\" for n, k, _, s in lem]
    m(f"Lemma{tag}Rows", "\n".join(rows)); m(f"Tamarin{tag}Seconds", num(secs, 1)); m(f"Tamarin{tag}Count", expected)
    total_lemmas += expected; total_time += secs
assert total_lemmas == 33
m("TamarinLemmas", total_lemmas); m("TamarinSeconds", num(total_time, 1))
m("TamarinExists", sum(1 for t in tam.values() for l in t["lemmas"] if l["kind"] == "exists-trace"))
m("TamarinAll", sum(1 for t in tam.values() for l in t["lemmas"] if l["kind"] == "all-traces"))
m("TamarinMaxSteps", max(l["steps"] for t in tam.values() for l in t["lemmas"]))
summary["tamarin"] = tam

# ------------------------------------------------------------------ TLC and Apalache
PROFILES = [("lifecycle-3", "LThree", "Lifecycle, 3 nodes, $t=2$", "rekey, A/B recovery, counters, update, crashes", "15 invariants, 4 liveness", (47134, 14474, 32)),
            ("replay-3", "RThree", "Replay, 3 nodes", "loss, duplication, reordering, replay", "15 invariants", (4308085, 704392, 19)),
            ("lifecycle-5", "LFive", "Lifecycle, 5 nodes, $t=3$", "larger roster and threshold interleavings", "15 invariants", (811336, 187491, 38))]
tlc, rows = {}, []
for fname, tag, label, focus, props, expect in PROFILES:
    log = open(os.path.join(DATA, "tla", fname + ".log")).read()
    assert "Model checking completed. No error has been found." in log
    g, d = map(int, re.search(r"(\d+) states generated, (\d+) distinct states found, 0 states left", log).groups())
    depth = int(re.search(r"depth of the complete state graph search is (\d+)", log).group(1))
    secs = int(re.search(r"Finished in (\d+)s", log).group(1))
    assert (g, d, depth) == expect, (fname, g, d, depth)
    tlc[fname] = {"generated": g, "distinct": d, "depth": depth, "seconds": secs}
    rows.append(f"{label} & {focus} & {props} & {num(g)} & {num(d)} & {depth} & {secs} \\\\")
    m(f"Tlc{tag}Distinct", num(d)); m(f"Tlc{tag}Generated", num(g)); m(f"Tlc{tag}Depth", depth)
m("TlcRows", "\n".join(rows)); summary["tlc"] = tlc
apal = {}
for p in sorted(glob.glob(os.path.join(DATA, "tla", "apalache-length*.log"))):
    log = open(p).read(); L = int(re.search(r"length(\d+)", os.path.basename(p)).group(1))
    if f"Checker reports no error up to computation length {L}" in log and "EXITCODE: OK" in log:
        apal[L] = float(re.search(r"Total time: ([\d.]+) sec", log).group(1))
assert apal, "no hash-bound Apalache run found"
Lmax = max(apal); summary["apalache"] = {"runs_seconds": apal, "max_length": Lmax}
arch = open(os.path.join(DATA, "tla", "archived-apalache-length10.log")).read()
assert "Checker reports no error up to computation length 10" in arch
def duration(sec):
    if sec < 120: return f"\\SI{{{sec:.0f}}}{{\\second}}"
    if sec < 7200: return f"\\SI{{{sec / 60:.0f}}}{{\\minute}}"
    return f"\\SI{{{sec / 3600:.1f}}}{{\\hour}}"
assert Lmax == 10, "the text says 'ten steps' in the limitations and conclusion; update it if the bound changes"
m("ApalacheLength", Lmax); m("ApalacheTime", duration(apal[Lmax]))
m("ApalacheArchivedHours", num(float(re.search(r"Total time: ([\d.]+) sec", arch).group(1)) / 3600, 1))

# ------------------------------------------------------------------ mutation analysis
mut = json.load(open(os.path.join(DATA, "mutation", "mutation-results.json")))
rows, killed, total, survivors = [], 0, 0, []
for r in mut["tla"]:
    if r["id"].startswith("baseline"):
        assert r["clean"]; continue
    if r["id"] in ("S0", "S13"):
        continue
    total += 1
    if r["violated_invariant"]:
        verdict = f"invariant \\emph{{{r['violated_invariant']}}}"; killed += 1
    elif r["temporal_violation"]:
        verdict = "liveness: " + ", ".join(f"\\emph{{{p}}}" for p in r["violated_liveness"]); killed += 1
    else:
        verdict = "\\textbf{not detected}"; survivors.append(r["id"])
    prof = "replay" if "Replay" in r["profile"] else "lifecycle"
    rows.append(f"{r['id']} & {r['description']} & {prof} & {verdict} \\\\")
for r in mut["tamarin"]:
    total += 1
    ok = all(v.startswith("falsified") for v in r["lemmas"].values()); killed += ok
    if not ok: survivors.append(r["id"])
    verdict = "falsified: " + ", ".join(f"\\emph{{{k.replace('_', chr(92) + '_' + chr(92) + 'allowbreak ')}}}" for k in r["lemmas"])
    rows.append(f"{r['id']} & {r['description']} & {r['theory'].replace('garudanet', 'join').replace('join_adversarial', 'adversarial').replace('join_rekey', 'rekey').replace('.spthy', '')} & {verdict} \\\\")
s0 = [r for r in mut["tla"] if r["id"] == "S0"][0]; s13 = [r for r in mut["tla"] if r["id"] == "S13"][0]
assert (total, killed, survivors) == (21, 20, ["L13"]) and s0["clean"] and s13["violated_invariant"] == "NoBootBelowEpochCounter"
m("MutationRows", "\n".join(rows)); m("MutantsTotal", total); m("MutantsKilled", killed)
m("StrengthenedDistinct", num(s0["distinct_states"]))
summary["mutation"] = {"total": total, "killed": killed, "survivors": survivors, "strengthened_distinct_states": s0["distinct_states"]}

falsified = {(r["theory"], k) for r in mut["tamarin"] for k, v in r["lemmas"].items() if v.startswith("falsified")}
assert len(falsified) == 9
summary["mutation"]["universal_lemmas_falsified_by_a_mutant"] = len(falsified)

# ---------------- fuzz campaign ----------------
fz = json.load(open(os.path.join(DATA, "fuzz", "fuzz-summary.json")))
FUZZ = [("fuzz_frame_open", "Frame open"), ("fuzz_join_decode", "Join and configuration decode"),
        ("fuzz_fragment_reassembly", "Fragment reassembly"), ("fuzz_journal_recover", "Journal recovery"),
        ("fuzz_gateway_verify", "Gateway policy")]
assert fz["versions"]["implementation_commit"].startswith("6efa496") and int(fz["versions"]["seconds_per_job"]) >= 3600
rows, execs, cpu, plateau, regcov = [], 0, 0, [], []
for key, label in FUZZ:
    t = fz["targets"][key]
    # the gate: every job ran to its time budget and exited cleanly, nothing was written to the artifact directory
    assert t["artifacts"] == [] and t["crash_markers"] == 0 and t["driver_exit_code"] == 0, key
    assert len(t["jobs"]) == int(fz["versions"]["jobs_per_target"]) and all(c == 0 for c in t["job_exit_codes"]), key
    assert all(j["seconds"] >= int(fz["versions"]["seconds_per_job"]) for j in t["jobs"]), key
    c = t["coverage"]; rc = 100 * c["regions_hit_in_reached_functions"] / c["regions_in_reached_functions"]
    execs += t["executions"]; cpu += t["cpu_seconds"]; plateau.append(t["plateau_fraction"]); regcov.append(rc)
    rows.append(f"{label} & {t['seed_inputs']} & {num(t['executions'] / 1e6, 1)} & {num(t['exec_per_s'])} & {t['edges']} & {num(t['corpus_inputs'])} & "
                f"{c['library_functions_reached']} & {num(rc, 0)} & {num(100 * t['plateau_fraction'], 1)} & 0 \\\\")
m("FuzzRows", "\n".join(rows)); m("FuzzExecsTotal", num(execs))
m("FuzzExecsWords", f"{execs / 1e9:.1f} billion" if execs >= 1e9 else f"{execs / 1e6:.0f} million")
m("FuzzCpuHours", num(cpu / 3600, 0)); m("FuzzSecondsPerJob", int(fz["versions"]["seconds_per_job"])); m("FuzzJobs", fz["versions"]["jobs_per_target"])
deep = execs - fz["targets"]["fuzz_gateway_verify"]["executions"]
m("FuzzExecsDeepWords", f"{deep / 1e6:.0f} million"); m("FuzzExecsShallowWords", f"{(execs - deep) / 1e9:.1f} billion")
m("FuzzPlateauMinPercent", num(100 * min(plateau), 0)); m("FuzzRegionCovMin", num(min(regcov), 0)); m("FuzzRegionCovMax", num(max(regcov), 0))
summary["fuzz"] = {"executions": execs, "cpu_seconds": cpu, "targets": {k: {x: fz["targets"][k][x] for x in ("executions", "edges", "corpus_inputs", "plateau_fraction")} for k, _ in FUZZ}}

# ---------------- claim ledger totals ----------------
WORDS = {33: "thirty-three", 23: "twenty-three", 10: "ten"}
ledger = re.findall(r"^G(\d+) & .*? & (Pass|Fail)[^&]*& [^&]*\\\\$", open(os.path.join(HERE, "..", "sections", "07-results.tex")).read(), re.M)
assert [int(g) for g, _ in ledger] == list(range(1, 34)), ledger
n_pass = sum(1 for _, st in ledger if st == "Pass"); n_fail = len(ledger) - n_pass
main_tex = open(os.path.join(HERE, "..", "main.tex")).read()
for macro, value in (("GatesTotal", len(ledger)), ("GatesPass", n_pass), ("GatesFail", n_fail)):
    assert f"\\newcommand{{\\{macro}}}{{{WORDS[value]}}}" in main_tex, (macro, value)
summary["ledger"] = {"gates": len(ledger), "pass": n_pass, "fail": n_fail}

open(os.path.join(GEN, "evidence.tex"), "w").write("% Generated by scripts/make_evidence.py -- do not edit by hand.\n" + "\n".join(macros) + "\n")
json.dump(summary, open(os.path.join(GEN, "evidence-summary.json"), "w"), indent=1, default=float)
print(f"wrote {len(macros)} macros; Apalache hash-bound length {Lmax}")
