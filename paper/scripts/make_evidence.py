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
total_tests = sum(passed)
nonzero = [x for x in passed if x]
# cargo prints the backend library first, then its five integration suites in alphabetical order (the ACVP
# known answers, the Ascon reference vectors, the core join, core key establishment, the core aggregation
# rounds), then the core
assert nonzero == [166, 12, 3, 19, 10, 13, 63] and total_tests == 286, passed
backend_tests, acvp_tests, ascon_tests, join_tests, keys_tests, rounds_tests, core_tests = nonzero
interop_tests = join_tests + keys_tests + rounds_tests
for name in ("core_objects_are_byte_identical_to_the_host_objects", "normative_profile_runs_in_the_fixed_buffers",
             "an_equivocating_gateway_gets_no_release_for_a_second_roster", "a_restarted_gateway_cannot_work_in_an_epoch_it_already_used",
             "host_and_core_links_agree_under_loss_reordering_replay_and_tampering", "the_epoch_is_committed_to_storage_before_the_deal",
             # revision 6: key establishment in the core, staged roots, dealer attribution
             "core_and_host_sensors_establish_roots_and_aggregate_on_them", "a_cluster_of_core_sensors_establishes_and_aggregates",
             "host_sensors_reject_a_tampered_core_bundle_and_the_core_a_tampered_confirmation",
             "establishment_fits_fixed_memory_at_the_normative_profile",
             "mask_keys::tests::roots_are_invisible_to_aggregation_until_every_pair_is_confirmed",
             "mask_keys::tests::a_reset_mid_establishment_leaves_no_usable_root",
             "mask_keys::tests::a_fault_while_completing_the_bundle_is_fatal_and_abort_recovers",
             "mask_keys::tests::a_state_machine_acts_only_on_its_own_attempt",
             "mask_keys::tests::finish_exposes_all_roots_or_none",
             "a_dealer_that_seals_garbage_is_named_and_can_be_quarantined", "a_holder_that_reports_too_many_dealers_is_set_aside",
             "a_masked_input_with_an_invalid_complaint_is_not_recorded", "complaints_below_the_collusion_bound_do_not_name_a_dealer",
             "a_forged_share_delivery_is_skipped_and_the_epoch_still_completes",
             # revision 8: the aggregator's reconstruction plan
             "shamir::tests::a_plan_reconstructs_what_verified_reconstruction_does", "shamir::tests::a_plan_refuses_a_wrong_share_in_any_position",
             "shamir::tests::a_plan_refuses_an_inconsistent_dealing", "shamir::tests::a_plan_refuses_its_own_abscissae_in_another_order",
             "shamir::tests::a_plan_returns_the_committed_secret_and_does_not_vouch_for_each_share",
             "protocol::tests::an_inconsistent_dealing_fails_the_epoch_at_finalization",
             "protocol::tests::dealers_with_different_holder_sets_reconstruct_exactly",
             "protocol::tests::the_normative_profile_reconstructs_exactly_with_surplus_and_without",
             "aggregation::tests::a_released_share_at_an_abscissa_without_a_commitment_is_rejected",
             "protocol::tests::forged_share_is_rejected_attributed_and_survivable",
             # revision 9: hash-based certificates and committed generation keys
             "merkle::tests::the_tree_is_built_from_these_labels", "merkle::tests::an_interior_node_does_not_pass_for_a_leaf",
             "merkle::tests::a_changed_certificate_or_proof_is_refused", "merkle::tests::a_batch_is_not_issued_over_a_commitment_nobody_accepts",
             "merkle::tests::several_anchors_accept_the_certificates_of_their_batches",
             "mask_keys::tests::a_committed_sensor_cannot_advertise_a_signed_key",
             "mask_keys::tests::a_retired_generation_key_cannot_be_rebuilt",
             "mask_keys::tests::a_bundle_of_an_abandoned_attempt_is_refused_by_a_committed_sensor",
             "mask_keys::tests::finish_is_bound_to_the_chain_and_to_one_establishment",
             "mask_keys::tests::a_complete_establishment_finishes_only_the_way_it_began",
             "mask_keys::tests::a_chain_resumes_from_its_current_seed_and_its_leaves",
             "mask_keys::tests::a_committed_sensor_refuses_a_bundle_of_an_earlier_attempt",
             "mask_keys::tests::finish_retires_a_committed_key_between_erasing_it_and_committing_the_roots",
             "core_sensor_joins_the_host_gateway_under_a_merkle_anchor", "the_core_judges_a_committed_certificate_as_the_host_does",
             "the_core_accepts_a_signed_anchor_as_the_host_does", "a_sensor_of_a_later_batch_joins_under_a_signed_anchor",
             "core_and_host_sensors_with_committed_keys_establish_and_aggregate",
             "committed_and_signing_sensors_establish_together_on_core_and_host",
             "the_core_accepts_a_committed_key_for_its_sensor_and_generation_only",
             # revision 10: a batch laid out by cluster
             "merkle::tests::a_clustered_batch_gives_each_cluster_its_own_anchor",
             "merkle::tests::a_clustered_batch_is_laid_out_by_position",
             "mask_keys::tests::a_cluster_given_whole_needs_no_proofs",
             "mask_keys::tests::a_cluster_given_whole_must_be_given_exactly",
             "mask_keys::tests::sensors_that_hold_certificates_in_different_forms_agree",
             "a_core_sensor_joins_under_the_anchor_of_its_cluster",
             "the_core_computes_a_cluster_root_as_the_host_does",
             "merkle::tests::clusters_may_reuse_identifiers_and_their_anchors_tell_them_apart",
             "the_core_judges_a_cluster_given_whole_as_the_host_does"):
    assert f"{name} ... ok" in tests, name
no_pqc = int(re.search(r"NO_PQC_PASSED=(\d+)", tests).group(1)); assert no_pqc == 121
m("TestsTotal", total_tests); m("TestsBackend", backend_tests); m("TestsInterop", interop_tests); m("TestsCore", core_tests)
m("TestsInteropJoin", join_tests); m("TestsInteropRounds", rounds_tests); m("TestsInteropKeys", keys_tests)
m("TestsKat", acvp_tests + ascon_tests)
m("TestsNoPqc", no_pqc)

# ------------------------------------------------------------------ known-answer vectors
# The ACVP suite prints one tally line per algorithm and mode and asserts every count itself; a skipped case is
# never counted as passed. The Ascon reference suite asserts its three vector counts in its source.
kat = open(os.path.join(DATA, "kat-summary.txt")).read()
tally = re.findall(r"^(?:test \w+ \.\.\. )?acvp-kat \| ([\w-]+) \| [\w-]+ \| [^|]+ \| cases (\d+) \| run (\d+) \| passed (\d+) \| failed (\d+) \| skipped (\d+) \|", kat, re.M)
katsum = {}
for alg, cases, run, ok, failed, skipped in tally:
    fam = "ML-DSA" if alg.startswith("ML-DSA") else ("Ascon" if alg.startswith("Ascon") else alg)
    x = katsum.setdefault(fam, {"cases": 0, "run": 0, "passed": 0, "skipped": 0})
    assert int(failed) == 0 and int(run) == int(ok) and int(cases) == int(run) + int(skipped)
    x["cases"] += int(cases); x["run"] += int(run); x["passed"] += int(ok); x["skipped"] += int(skipped)
kat_cases, kat_run = sum(x["cases"] for x in katsum.values()), sum(x["run"] for x in katsum.values())
assert (kat_cases, kat_run, katsum["ML-KEM-512"]["run"], katsum["ML-DSA"]["run"], katsum["Ascon"]["run"]) == (915, 481, 145, 320, 16), katsum
assert katsum["ML-KEM-512"]["skipped"] == 0 and katsum["ML-DSA"]["skipped"] == 90 and katsum["Ascon"]["skipped"] == 344
ASCON_REFERENCE = {"ascon_aead128_reference_vectors": 1089, "ascon_hash256_reference_vectors": 1025, "ascon_xof128_reference_vectors": 1025}
assert all(f"test {name} ... ok" in kat for name in ASCON_REFERENCE) and "FAILED" not in kat
assert kat.count("test result: ok. 12 passed; 0 failed") == 1 and kat.count("test result: ok. 3 passed; 0 failed") == 1
m("KatCases", num(kat_cases)); m("KatRun", num(kat_run)); m("KatPassed", num(kat_run)); m("KatSkipped", num(kat_cases - kat_run))
m("KatMlKem", katsum["ML-KEM-512"]["run"]); m("KatMlDsa", katsum["ML-DSA"]["run"]); m("KatMlDsaSkipped", katsum["ML-DSA"]["skipped"])
m("KatAsconAcvp", katsum["Ascon"]["run"]); m("KatAsconAcvpCases", katsum["Ascon"]["cases"])
m("KatAsconReference", num(sum(ASCON_REFERENCE.values())))
summary["known_answer"] = {"acvp": katsum, "ascon_reference": ASCON_REFERENCE}

# ------------------------------------------------------------------ source size
loc = dict(line.split() for line in open(os.path.join(DATA, "loc.txt")) if not line.startswith("#"))
for key, tag in (("backend_src", "Backend"), ("backend_tests_examples", "Tests"), ("core", "Core"), ("security_model", "Model"),
                 ("security_tla", "Tla"), ("fuzz_targets", "Fuzz"), ("security_docs", "SecurityDocs"), ("frontend_src", "Frontend"),
                 ("scripts", "Scripts")):
    m("Lines" + tag, num(int(loc[key])))
summary["lines"] = {k: int(v) for k, v in loc.items()}

# ------------------------------------------------------------------ probe
runs = [json.load(open(p)) for p in sorted(glob.glob(os.path.join(DATA, "probe", "run-*.json")))]
assert len(runs) == 3
sizes = runs[0]["sizes"]; assert all(r["sizes"] == sizes for r in runs)
expect_sizes = {"m1": 5475, "m2": 9374, "m3": 2459, "m4": 43, "join_total": 17351, "sensor_cert": 4636,
                "gateway_cert": 5276, "kem_ct": 768, "kem_pk": 800, "mldsa44_pk": 1312, "mldsa44_sig": 2420,
                "mldsa65_pk": 1952, "mldsa65_sig": 3309, "cbor_d4": 30, "coap_d4": 39, "protected_d4": 52, "json_d4": 111}
assert sizes == expect_sizes, sizes
assert all(all(r["ephemeral_key_lifecycle"].values()) for r in runs)
assert all(r["probe_version"] == 3 for r in runs)
core = runs[0]["core"]; assert all(r["core"] == core for r in runs)
assert all(core[k] for k in ("host_m1_fits", "host_m2_fits", "host_m3_fits", "host_m4_fits"))
assert (core["max_join_request_bytes"], core["max_join_response_bytes"], core["max_join_confirmation_bytes"],
        core["join_roster_ack_bytes"], core["max_join_fragments"], core["max_certificate_bytes"]) == (5512, 9374, 2459, 43, 147, 5276)
# the largest M1 the core writes grew by the 37 bytes of an optional key commitment (revision 9); M1 itself, with a signed
# certificate and no commitment, is still 5,475 bytes (expect_sizes above)
core_static = core["join_object_buffer_bytes"] + core["sensor_join_state_bytes"] + core["max_join_confirmation_bytes"]
assert core_static < 16 * 1024
m("CoreJoinBufferBytes", num(core["join_object_buffer_bytes"])); m("CoreJoinStateBytes", num(core["sensor_join_state_bytes"]))
m("CoreJoinStaticBytes", num(core_static))
summary["sizes"] = sizes; summary["core"] = core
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
          ("shamir_reconstruct_verified_t22", "Verified reconstruct, $t=22$, one seed", "ShamirVerified"),
          ("secagg_deal_n32_t22", "Share deal, one sensor, $n=32$, $t=22$", "Deal"),
          ("secagg_receive_31_shares", "Open and check 31 share pairs, one sensor", "Receive"),
          ("secagg_mask_n32_d4", "Mask one reading, $n=32$, $d=4$", "MaskOne"),
          ("secagg_echo_n32", "Echo a roster to 31 survivors", "Echo"),
          ("secagg_release_n32", "Verify 31 echoes and release", "Release"),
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
    s = stats(pooled(lambda r: r["mask_round_d4"][n]["ns"]), 1e3); s.update(edges=e["edges"], seed_bytes=e["roots_per_sensor_bytes"])
    mask[int(n)] = s
    rows.append(f"{n} & {num(e['edges'])} & {num(s['median'], 1)} & {num(s['ci_lo'], 1)}--{num(s['ci_hi'], 1)} & {num(s['p95'], 1)} & {num(e['roots_per_sensor_bytes'])} & yes \\\\")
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
assert mask[32]["seed_bytes"] == 992 and mask[64]["seed_bytes"] == 2016 and mask[32]["edges"] == 496 and mask[64]["edges"] == 2016

# pairwise mask-key establishment
setup, rows = {}, []
ADVERT, CONFIRM, CERT = 3229, 41, 4636
for n_s in sorted(runs[0]["mask_key_setup"], key=int):
    n = int(n_s); e = runs[0]["mask_key_setup"][n_s]
    bundle = lambda i: 2430 + 770 * (n - i)                    # sender i < n
    delivery = lambda i: 3200 + 34 * (n - i)                   # from sender i to any higher j
    # the measured totals must equal the object-size model, in every process
    for r in runs:
        x = r["mask_key_setup"][n_s]
        assert x["pairs"] == n * (n - 1) // 2 and x["adverts"] == ADVERT * n and x["confirm_bytes"] == CONFIRM
        assert x["bundles"] == sum(bundle(i) for i in range(1, n)), n
        assert x["deliveries"] == sum((n - i) * delivery(i) for i in range(1, n)), n
        assert x["confirmations"] == CONFIRM * x["pairs"] and x["peer_certificate_bytes"] == CERT
    sent = {i: ADVERT + (bundle(i) if i < n else 0) + CONFIRM * (i - 1) for i in range(1, n + 1)}
    recv = {j: ADVERT * (n - 1) + sum(delivery(i) for i in range(1, j)) + CONFIRM * (n - j) for j in range(1, n + 1)}
    assert sum(sent.values()) == e["adverts"] + e["bundles"] + e["confirmations"]
    assert sum(recv.values()) == e["adverts"] * (n - 1) + e["deliveries"] + e["confirmations"]
    s = stats(pooled(lambda r: r["mask_key_setup"][n_s]["ns"]), 1e6)
    s.update(pairs=e["pairs"], mean_sent=sum(sent.values()) / n, max_sent=max(sent.values()),
             mean_recv=sum(recv.values()) / n, max_recv=max(recv.values()),
             # on the air: everything sensors send, each advertisement relayed once as a broadcast,
             # and the unicast deliveries and confirmations
             air_bytes=sum(sent.values()) + e["adverts"] + e["deliveries"] + e["confirmations"],
             advert_share=ADVERT * (n - 1) / (sum(recv.values()) / n))
    setup[n] = s
    rows.append(f"{n} & {num(e['pairs'])} & {num(s['median'], 1)} & {num(s['mean_sent'])} & {num(s['max_sent'])} & {num(s['mean_recv'])} & {num(s['max_recv'])} \\\\")
m("SetupRows", "\n".join(rows)); summary["mask_key_setup"] = setup
s32 = setup[32]; assert s32["pairs"] == 496 and s32["max_sent"] == 3229 + 2430 + 770 * 31
m("SetupMsThirtyTwo", num(s32["median"], 0)); m("SetupUpMeanThirtyTwo", num(s32["mean_sent"])); m("SetupDownMeanThirtyTwo", num(s32["mean_recv"]))
m("SetupUpMaxThirtyTwo", num(s32["max_sent"])); m("SetupDownMaxThirtyTwo", num(s32["max_recv"]))
m("SetupAdvertSharePercent", num(100 * s32["advert_share"], 0)); m("SetupCertBytesThirtyTwo", num(CERT * 31))
m("SetupClusterMegabytes", num(s32["air_bytes"] / 1e6, 1)); m("SetupAirSeconds", num(s32["air_bytes"] * 8 / 250e3, 0))
m("SetupPerEpochBytes", num((s32["mean_sent"] + s32["mean_recv"]) / 1024, 0))

# per-epoch object sizes
ep, rows = {}, []
ROSTER_SIGNED = 26 + 2 + sizes["mldsa65_sig"]          # roster, length prefix, ML-DSA-65 signature
ADVERT_CTX, INPUT, FRAGMENT, OVERHEAD = 10, 49, 64, 12 + 5 + 16
frames = lambda size: -(-size // FRAGMENT)
framed = lambda size: size + frames(size) * OVERHEAD
for n_s in sorted(runs[0]["epoch_sizes"], key=int):
    n = int(n_s); e = runs[0]["epoch_sizes"][n_s]; assert all(r["epoch_sizes"][n_s] == e for r in runs)
    assert e["deal"] == 77 + 66 * n + 114 * (n - 1) and e["delivery_each"] == 156 and e["echo_each"] == 20 and e["release"] == 45 + 35 * n and e["roster"] == 26
    assert e["threshold"] == 2 * n // 3 + 1 and e["collusion_bound"] == 2 * e["threshold"] - n - 1
    # the share-delivery object: an 8-byte participant bitmap, then one delivery per other participant
    shares_in, echoes = 8 + (n - 1) * e["delivery_each"], (n - 1) * e["echo_each"]
    e = dict(e, shares_in=shares_in, echoes=echoes, sent=e["deal"] + echoes + e["release"], received=ADVERT_CTX + shares_in + ROSTER_SIGNED + echoes)
    # on the framed link: 64-byte fragments, 33 bytes of frame header, fragment header and tag each
    up, down = [e["deal"], INPUT, echoes, e["release"]], [ADVERT_CTX, shares_in, ROSTER_SIGNED, echoes]
    e.update(up_frames=sum(map(frames, up)), up_air=sum(map(framed, up)), down_frames=sum(map(frames, down)), down_air=sum(map(framed, down)),
             up_objects=sum(up), down_objects=sum(down))
    ep[n] = e
    rows.append(f"{n} & {e['threshold']} & {e['collusion_bound']} & {num(e['deal'])} & {num(shares_in)} & {num(echoes)} & {num(e['release'])} & {num(e['sent'])} & {num(e['received'])} \\\\")
m("EpochRows", "\n".join(rows)); summary["epoch_sizes"] = ep
m("FramedRows", "\n".join(f"{n} & {num(e['up_frames'])} & {num(e['up_objects'])} & {num(e['up_air'])} & {num(e['down_frames'])} & {num(e['down_objects'])} & {num(e['down_air'])} \\\\"
                          for n, e in sorted(ep.items())))
e32 = ep[32]; FRAME = framed(INPUT)
assert (e32["deal"], e32["shares_in"], e32["echoes"], e32["release"], e32["sent"], e32["threshold"], e32["collusion_bound"]) == (5723, 4844, 620, 1165, 7508, 22, 11)
assert (FRAME, ROSTER_SIGNED, e32["received"]) == (82, 3337, 8811)
assert (e32["up_frames"], e32["up_air"], e32["down_frames"], e32["down_air"]) == (120, 11517, 140, 13431)
m("EpochUpFrames", e32["up_frames"]); m("EpochUpAirBytes", num(e32["up_air"])); m("EpochDownFrames", e32["down_frames"]); m("EpochDownAirBytes", num(e32["down_air"]))
m("EpochUpObjectBytes", num(e32["up_objects"])); m("FramingOverheadPercent", num(100 * (e32["up_air"] / e32["up_objects"] - 1), 0))
m("EpochUpEightAirBytes", num(ep[8]["up_air"])); m("EpochDownEightAirBytes", num(ep[8]["down_air"]))
m("SignedRosterBytes", num(ROSTER_SIGNED)); m("MaskedInputBytes", INPUT); m("AdvertBytes", ADVERT_CTX);
m("DealFrames", frames(e32["deal"])); m("DeliveryFrames", frames(e32["shares_in"])); m("RosterFrames", frames(ROSTER_SIGNED)); m("EchoFrames", frames(e32["echoes"])); m("ReleaseFrames", frames(e32["release"]))
assert (frames(e32["deal"]), frames(e32["shares_in"]), frames(ROSTER_SIGNED), frames(e32["echoes"]), frames(e32["release"])) == (90, 76, 53, 10, 19)
m("ReadingFrameBytes", FRAME); m("FrameOverheadBytes", OVERHEAD); m("MaxFrameBytes", OVERHEAD + FRAGMENT)
m("DealBytes", num(e32["deal"])); m("DeliveryBytes", num(e32["shares_in"])); m("EchoBytes", num(e32["echoes"])); m("ReleaseBytes", num(e32["release"]))
m("EpochUpBytes", num(e32["sent"])); m("EpochDownBytes", num(e32["received"])); m("EpochUpEightBytes", num(ep[8]["sent"]))
m("EpochUpRatio", num(e32["sent"] / FRAME, 0))
m("EpochUpFragments", sum(-(-e32[k] // 64) for k in ("deal", "echoes", "release")))
m("DealCommitPercent", num(100 * 64 * 32 / e32["deal"], 0)); m("DealSealedPercent", num(100 * 82 * 31 / e32["deal"], 0)); m("DealHintPercent", num(100 * 32 * 31 / e32["deal"], 0))
air = 32 * (e32["up_air"] + e32["down_air"])   # every object framed on each sensor's link, in both directions
m("EpochAirBytes", num(air)); m("EpochAirSeconds", num(air * 8 / 250e3, 1)); m("EpochAirPercent", num(100 * air * 8 / 250e3 / 300, 1))
open(os.path.join(GEN, "epochcost.dat"), "w").write("object bytes\n" + "\n".join(f"{k} {v}" for k, v in [
    ("reading", FRAME), ("release", e32["release"]), ("echoes-out", e32["echoes"]), ("deal", e32["deal"]),
    ("roster", ROSTER_SIGNED), ("echoes-in", e32["echoes"]), ("shares-in", e32["shares_in"])]) + "\n")

# transaction: joins, key establishment, three epochs, rekey
txn, rows, lines = {}, [], ["n median lo hi p95"]
for n in sorted(runs[0]["transaction"], key=int):
    e = runs[0]["transaction"][n]
    assert all(r["transaction"][n]["correct"] for r in runs) and e["frame_bytes_d2"] == 74
    assert e["pairwise_roots"] == int(n) * (int(n) - 1) // 2 and e["epochs"] == (1 if int(n) == 2 else 3)
    s = stats(pooled(lambda r: r["transaction"][n]["ns"]), 1e6); s["runs"] = s["n"]; txn[int(n)] = s
    rows.append(f"{n} & {s['n']} & {e['epochs']} & {num(s['median'], 1)} & {num(s['ci_lo'], 1)}--{num(s['ci_hi'], 1)} & {num(s['p95'], 1)} & yes \\\\")
    lines.append(f"{n} {s['median']:.4f} {s['median'] - s['ci_lo']:.4f} {s['ci_hi'] - s['median']:.4f} {s['p95']:.4f}")
open(os.path.join(GEN, "txn.dat"), "w").write("\n".join(lines) + "\n")
m("TxnRows", "\n".join(rows))
xs = np.array([n for n in sorted(txn) if n >= 16], dtype=float); ys = np.array([txn[int(x)]["median"] for x in xs])
texp, _ = np.polyfit(np.log(xs), np.log(ys), 1)
summary["transaction"] = {"per_n": txn, "loglog_exponent_n_ge_16": float(texp)}
m("TxnExponent", num(texp, 1)); m("TxnSixtyThreeMs", num(txn[63]["median"], 0)); m("TxnThirtyTwoMs", num(txn[32]["median"], 0))
m("TxnFiveMs", num(txn[5]["median"], 1)); m("TxnTwoMs", num(txn[2]["median"], 1)); m("MaskCoefPlot", f"{coef:.5f}")

# one aggregation epoch at n = 32, t = 22, with dropouts
drop, rows, lines = {}, [], ["d verify vlo vhi finalize flo fhi"]
for d in sorted(runs[0]["epoch_n32_t22_d4"], key=int):
    e = runs[0]["epoch_n32_t22_d4"][d]; assert all(r["epoch_n32_t22_d4"][d]["exact"] for r in runs)
    dd = int(d); surv = 32 - dd
    assert (e["survivors"], e["secrets_reconstructed"], e["pair_seeds_derived"], e["shares"], e["release_bytes"]) == (surv, 32, surv * dd, surv * 32, surv * 1165), e
    v = stats(pooled(lambda r: r["epoch_n32_t22_d4"][d]["verify_ns"]), 1e6); f = stats(pooled(lambda r: r["epoch_n32_t22_d4"][d]["finalize_ns"]), 1e6)
    drop[dd] = {"verify": v, "finalize": f, "survivors": surv, "shares": e["shares"]}
    rows.append(f"{d} & {surv} & 32 & {num(surv * dd)} & {num(e['shares'])} & {num(v['median'], 2)} & {num(f['median'], 2)} & {num(f['ci_lo'], 2)}--{num(f['ci_hi'], 2)} & yes \\\\")
    lines.append(f"{d} {v['median']:.4f} {v['median'] - v['ci_lo']:.4f} {v['ci_hi'] - v['median']:.4f} {f['median']:.4f} {f['median'] - f['ci_lo']:.4f} {f['ci_hi'] - f['median']:.4f}")
open(os.path.join(GEN, "dropout.dat"), "w").write("\n".join(lines) + "\n")
m("DropRows", "\n".join(rows)); summary["epoch_n32"] = drop
assert drop[0]["shares"] == 1024 and drop[10]["shares"] == 704 and v["n"] == 90
m("VerifyZeroMs", num(drop[0]["verify"]["median"], 2)); m("VerifyTenMs", num(drop[10]["verify"]["median"], 2))
m("FinalizeZeroMs", num(drop[0]["finalize"]["median"], 2)); m("FinalizeTenMs", num(drop[10]["finalize"]["median"], 2))
m("EpochAggregatorMaxMs", num(max(x["verify"]["median"] + x["finalize"]["median"] for x in drop.values()), 1))
# What the aggregator took before its reconstruction was changed (revision 7's evidence, archived for this statement).
prev = json.load(open(os.path.join(DATA, "previous", "revision7-aggregator.json")))
pf0, pv0 = prev["probe_n32_t22"]["0"]["finalize_ms"], prev["probe_n32_t22"]["0"]["verify_ms"]
m("PrevFinalizeZeroMs", num(pf0, 1)); m("PrevVerifyZeroMs", num(pv0, 2)); m("PrevFinalizeTenMs", num(prev["probe_n32_t22"]["10"]["finalize_ms"], 2))
m("FinalizeSpeedup", num(pf0 / drop[0]["finalize"]["median"], 0)); m("VerifySpeedup", num(pv0 / drop[0]["verify"]["median"], 1))
m("FinalizeZeroUs", num(1e3 * drop[0]["finalize"]["median"], 0)); m("FinalizeTenUs", num(1e3 * drop[10]["finalize"]["median"], 0))
m("InterpolationsBefore", num(32 * (1 + 10)))
# what the text says: finalisation now grows with the dropouts, and every row is under a millisecond in all
assert all(drop[a]["finalize"]["median"] < drop[b]["finalize"]["median"] for a, b in ((0, 2), (2, 5), (5, 10)))
assert all(x["verify"]["median"] + x["finalize"]["median"] < 1.0 for x in drop.values())
assert pf0 / drop[0]["finalize"]["median"] > 30 and 1.5 < pv0 / drop[0]["verify"]["median"] < 2.0

# ------------------------------------------------------------------ benchmark binary, ten process runs
bench = json.load(open(os.path.join(DATA, "bench", "bench-runs.json"))); assert len(bench) == 10
assert all(all(c["passed"] for c in r["security_cases"]) and len(r["security_cases"]) == 17 for r in bench)
assert [c["id"] for c in bench[0]["security_cases"]][-7:] == ["forged_share", "roster_equivocation", "epoch_scoped_recovery",
                                                              "framed_objects", "object_origin", "embedded_core_rounds", "faulty_dealer"]
# the framed-link figures the implementation reports must equal the size model above, in every process
for r in bench:
    for row in r["scale"]:
        e = ep[row["members"]]
        assert (row["epoch_uplink_frames"], row["epoch_uplink_air_bytes"], row["epoch_downlink_frames"], row["epoch_downlink_air_bytes"]) == \
               (e["up_frames"], e["up_air"], e["down_frames"], e["down_air"]), row["members"]
    assert r["core_memory"] == bench[0]["core_memory"]
cm = {x["members"]: x for x in bench[0]["core_memory"]}
assert sorted(cm) == [16, 32, 64] and all(x["total_bytes"] == x["driver_bytes"] + x["root_table_bytes"] + x["reply_buffer_bytes"] + x["radio_frame_bytes"] for x in cm.values())
assert cm[32]["reply_buffer_bytes"] == e32["deal"] and cm[32]["total_bytes"] < 16 * 1024
m("CoreMemRows", "\n".join(f"{n} & {num(x['driver_bytes'])} & {num(x['root_table_bytes'])} & {num(x['reply_buffer_bytes'])} & {num(x['radio_frame_bytes'])} & {num(x['total_bytes'])} \\\\"
                           for n, x in sorted(cm.items())))
m("CoreRoundsDriverBytes", num(cm[32]["driver_bytes"])); m("CoreRoundsRootBytes", num(cm[32]["root_table_bytes"]))
m("CoreRoundsStaticBytes", num(cm[32]["total_bytes"])); m("CoreRoundsStaticSixtyFourBytes", num(cm[64]["total_bytes"]))
m("BenchCases", len(bench[0]["security_cases"]))
# key establishment in the core: the state machine, the bundle of the sensor that encapsulates to every peer,
# the largest delivery at that roster size and one advertisement
for n, x in cm.items():
    assert x["key_setup_bundle_bytes"] == 2430 + 770 * (n - 1) and x["key_setup_delivery_bytes"] == 3200 + 34 * (n - 1)
    assert x["key_setup_advert_bytes"] == ADVERT
    assert x["key_setup_total_bytes"] == x["key_setup_state_bytes"] + x["key_setup_bundle_bytes"] + x["key_setup_delivery_bytes"] + x["key_setup_advert_bytes"]
assert (cm[32]["key_setup_bundle_bytes"], cm[32]["key_setup_total_bytes"]) == (26300, 37031) and cm[32]["key_setup_state_bytes"] < 3300
m("KeySetupMemRows", "\n".join(f"{n} & {num(x['key_setup_state_bytes'])} & {num(x['key_setup_bundle_bytes'])} & {num(x['key_setup_delivery_bytes'])} & {num(x['key_setup_advert_bytes'])} & {num(x['key_setup_total_bytes'])} \\\\"
                               for n, x in sorted(cm.items())))
m("CoreMemMainRows", "\n".join(f"{n} & {num(x['total_bytes'])} & {num(x['key_setup_state_bytes'])} & {num(x['key_setup_total_bytes'])} & {num(core_static)} \\\\"
                               for n, x in sorted(cm.items())))
m("KeySetupStateBytes", num(cm[32]["key_setup_state_bytes"])); m("KeySetupBundleBytes", num(cm[32]["key_setup_bundle_bytes"]))
m("KeySetupTotalBytes", num(cm[32]["key_setup_total_bytes"])); m("KeySetupTotalKilobytes", num(cm[32]["key_setup_total_bytes"] / 1000, 0))
summary["core_rounds_memory"] = cm
assert all(r["scale"][2]["share_deal_bytes"] == 5723 and r["scale"][2]["collusion_bound"] == 11 for r in bench)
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
PROFILES = [("lifecycle-3", "LThree", "Lifecycle, 3 nodes, $t=2$", "rekey, A/B recovery, counters, update, crashes", "16 invariants, 4 liveness", (50912, 16184, 33)),
            ("replay-3", "RThree", "Replay, 3 nodes", "loss, duplication, reordering, replay", "16 invariants", (4308085, 704392, 19)),
            ("lifecycle-5", "LFive", "Lifecycle, 5 nodes, $t=3$", "larger roster and threshold interleavings", "16 invariants", (867257, 207996, 39))]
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
def duration(sec):
    if sec < 120: return f"\\SI{{{sec:.0f}}}{{\\second}}"
    if sec < 7200: return f"\\SI{{{sec / 60:.0f}}}{{\\minute}}"
    return f"\\SI{{{sec / 3600:.1f}}}{{\\hour}}"
assert Lmax == 10, "the text says 'ten steps' in the limitations and conclusion; update it if the bound changes"
m("ApalacheLength", Lmax); m("ApalacheTime", duration(apal[Lmax]))

# ------------------------------------------------------------------ mutation analysis
mut = json.load(open(os.path.join(DATA, "mutation", "mutation-results.json")))
rows, killed, total, survivors, by = [], 0, 0, [], {"invariant": 0, "liveness": 0, "lemma": 0}
for r in mut["tla"]:
    if r["id"].startswith("baseline"):
        assert r["clean"]; continue
    total += 1
    if r["violated_invariant"]:
        verdict = f"invariant \\emph{{{r['violated_invariant']}}}"; killed += 1; by["invariant"] += 1
    elif r["temporal_violation"]:
        verdict = "liveness: " + ", ".join(f"\\emph{{{p}}}" for p in r["violated_liveness"]); killed += 1; by["liveness"] += 1
    else:
        verdict = "\\textbf{not detected}"; survivors.append(r["id"])
    prof = "replay" if "Replay" in r["profile"] else "lifecycle"
    rows.append(f"{r['id']} & {r['description']} & {prof} & {verdict} \\\\")
for r in mut["tamarin"]:
    total += 1
    ok = all(v.startswith("falsified") for v in r["lemmas"].values()); killed += ok; by["lemma"] += ok
    if not ok: survivors.append(r["id"])
    verdict = "falsified: " + ", ".join(f"\\emph{{{k.replace('_', chr(92) + '_' + chr(92) + 'allowbreak ')}}}" for k in r["lemmas"])
    rows.append(f"{r['id']} & {r['description']} & {r['theory'].replace('garudanet', 'join').replace('join_adversarial', 'adversarial').replace('join_rekey', 'rekey').replace('.spthy', '')} & {verdict} \\\\")
# every seeded fault is rejected, L13 by the invariant that was added for it, and thirteen faults hit thirteen
# different invariants
assert (total, killed, survivors) == (21, 21, []) and by == {"invariant": 13, "liveness": 2, "lemma": 6}, (total, killed, survivors, by)
l13 = [r for r in mut["tla"] if r["id"] == "L13"][0]; assert l13["violated_invariant"] == "NoBootBelowEpochCounter"
assert len({r["violated_invariant"] for r in mut["tla"] if r.get("violated_invariant")}) == 13
m("MutationRows", "\n".join(rows)); m("MutantsTotal", total); m("MutantsKilled", killed)
m("MutantsByInvariant", "thirteen"); m("MutantsByLiveness", "two"); m("MutantsByLemma", "six")
summary["mutation"] = {"total": total, "killed": killed, "survivors": survivors, "by": by}

falsified = {(r["theory"], k) for r in mut["tamarin"] for k, v in r["lemmas"].items() if v.startswith("falsified")}
assert len(falsified) == 9
summary["mutation"]["universal_lemmas_falsified_by_a_mutant"] = len(falsified)

# ---------------- aggregation release-rule model (TLC) ----------------
SECAGG = [  # profile, n, t, c, rule switched off, expectation
    ("safe_n3_t2_c0", 3, 2, 0, "none", None), ("safe_n4_t3_c0", 4, 3, 0, "none", None), ("safe_n4_t3_c1", 4, 3, 1, "none", None),
    ("safe_n5_t4_c2", 5, 4, 2, "none", None), ("safe_n5_t3_c0", 5, 3, 0, "none", None), ("safe_n6_t4_c1", 6, 4, 1, "none", None),
    ("reach_self_seed", 4, 3, 1, "none (reachability)", "NoSelfSeedRecovered"),
    ("reach_recovery_seed", 4, 3, 0, "none (reachability)", "NoRecoverySeedRecovered"),
    ("mutant_no_echo_quorum", 5, 3, 0, "echo quorum", "NoExposure"),
    ("mutant_echo_twice", 3, 2, 0, "one echo per epoch", "NeverBoth"),
    ("mutant_threshold_too_low", 4, 2, 0, "bound: $2t=n+c$", "NeverBoth"),
    ("mutant_threshold_too_low_colluding", 3, 2, 1, "bound: $2t=n+c$", "NeverBoth"),
    ("mutant_dropouts_release", 3, 2, 0, "survivors only", "NoExposure"),
    ("mutant_participants_unchecked", 3, 2, 0, "participant-set check", "NoExposure")]
SA = os.path.join(DATA, "tla", "secagg")
model_sha = open(os.path.join(SA, "secagg-model-sha256.txt")).read().split()[0]; assert len(model_sha) == 64
rows, secagg = [], {}
for prof, n, t, c, rule, expect in SECAGG:
    log = open(os.path.join(SA, f"secagg-{prof}.log")).read()
    cfg = open(os.path.join(SA, f"GarudaNetSecAgg_{prof}.cfg")).read()
    nodes_line = re.search(r"Nodes = \{([^}]*)\}", cfg).group(1); corrupt_line = re.search(r"Corrupt = \{([^}]*)\}", cfg).group(1)
    assert f"T = {t}" in cfg and len(nodes_line.split(",")) == n and len([x for x in corrupt_line.split(",") if x.strip()]) == c, prof
    assert len(open(os.path.join(SA, f"secagg-{prof}-config-sha256.txt")).read().split()[0]) == 64
    assert (2 * t > n + c) == (not prof.startswith("mutant_threshold")), prof
    g, d = map(int, re.findall(r"(\d+) states generated, (\d+) distinct states found", log)[-1])
    tm = re.search(r"Finished in (?:(\d+)min )?(\d+)s", log); secs = int(tm.group(1) or 0) * 60 + int(tm.group(2))
    if expect is None:
        assert "Model checking completed. No error has been found." in log, prof
        outcome = "no error"
    else:
        assert f"Invariant {expect} is violated" in log and "No error has been found" not in log, prof
        outcome = f"\\emph{{{expect}}} violated"
    secagg[prof] = {"generated": g, "distinct": d, "seconds": secs, "outcome": outcome}
    rows.append(f"{prof.replace('_', ' ')} & {n} & {t} & {c} & {rule} & {outcome} & {num(g)} & {num(d)} \\\\")
m("SecaggRows", "\n".join(rows)); summary["secagg_model"] = {"model_sha256": model_sha, "profiles": secagg}
assert secagg["safe_n6_t4_c1"]["distinct"] == 12310031 and secagg["safe_n5_t3_c0"]["distinct"] == 1571550
m("SecaggMaxDistinct", num(secagg["safe_n6_t4_c1"]["distinct"])); m("SecaggAttackDistinct", num(secagg["mutant_no_echo_quorum"]["distinct"]))

# ---------------- fuzz campaign ----------------
fz = json.load(open(os.path.join(DATA, "fuzz", "fuzz-summary.json")))
FUZZ = [("fuzz_frame_open", "Frame open"), ("fuzz_join_decode", "Join and configuration decode"),
        ("fuzz_fragment_reassembly", "Fragment reassembly"), ("fuzz_journal_recover", "Journal recovery"),
        ("fuzz_gateway_verify", "Gateway policy"), ("fuzz_secagg_decode", "Aggregation and mask-key decoders"),
        ("fuzz_core_join", "Core join parsers and reassembly"),
        ("fuzz_core_secagg", "Core aggregation rounds against the host sensor"),
        ("fuzz_link", "Framed link, host and core receivers"),
        ("fuzz_core_mask_keys", "Core key establishment against host sensors")]
COMMIT = "1e5830c"
m("Commit", COMMIT)
# The fuzz campaign was run at an earlier commit and has not been repeated. The later commits add the baseline
# crate and change the aggregator's reconstruction (backend/src/shamir.rs, aggregation.rs, protocol.rs).
FUZZ_COMMIT = "a2a192f"
m("FuzzCommit", FUZZ_COMMIT)
assert fz["versions"]["implementation_commit"].startswith(FUZZ_COMMIT) and int(fz["versions"]["seconds_per_job"]) >= 3600
assert fz["versions"]["fuzz_lock_unchanged_by_build"] == "yes" and len(fz["targets"]) == len(FUZZ) == 10
# The gate. It passes only if every process ran to its time budget and exited cleanly and no artefact other than a
# slow-unit report was written. Two things are asserted whatever the outcome, because the text states them: no
# crash, sanitizer, out-of-memory or leak artefact exists, and every stall report (slow unit or timeout) names an
# input that re-executes three times in under a second. The outcome itself is computed and written to the ledger.
LIBFUZZER_TIMEOUT_EXIT = 70 << 8
rows, execs, cpu, plateau, regcov, slow_units, timeouts, stopped, processes = [], 0, 0, {}, [], [], [], 0, 0
for key, label in FUZZ:
    t = fz["targets"][key]
    assert all(a.lstrip("./").startswith(("slow-unit-", "timeout-")) for a in t["artifacts"]), key
    assert len(t["slow_units"]) + len(t["timeouts"]) == len(t["artifacts"]), key
    for kind, bucket in ((t["slow_units"], slow_units), (t["timeouts"], timeouts)):
        for report in kind:
            assert len(report["reexecution_ms"]) == 3 and all(x is not None and x < 1000 for x in report["reexecution_ms"]), report
            bucket.append((key, report))
    # the only error lines in any log are those of a timeout: one ERROR and one SUMMARY line per stopped process
    assert t["crash_markers"] == 2 * len(t["timeouts"]), key
    assert len(t["jobs"]) == int(fz["versions"]["jobs_per_target"]) and all(c in (0, LIBFUZZER_TIMEOUT_EXIT) for c in t["job_exit_codes"]), key
    assert sum(1 for c in t["job_exit_codes"] if c) == len(t["timeouts"]) == len(t["jobs"]) - t["jobs_completed"], key
    assert all(j["seconds"] >= int(fz["versions"]["seconds_per_job"]) for j in t["jobs"] if j["completed"]), key
    stopped += len(t["jobs"]) - t["jobs_completed"]; processes += len(t["jobs"])
    c = t["coverage"]; rc = 100 * c["regions_hit_in_reached_functions"] / c["regions_in_reached_functions"]
    execs += t["executions"]; cpu += t["cpu_seconds"]; plateau[key] = t["plateau_fraction"]; regcov.append(rc)
    stalls = len(t["slow_units"]) + len(t["timeouts"])
    rows.append(f"{label} & {t['seed_inputs']} & {num(t['executions'] / 1e6, 1)} & {num(t['exec_per_s'])} & {t['edges']} & {num(t['corpus_inputs'])} & "
                f"{c['library_functions_reached']} & {num(rc, 0)} & {num(100 * t['plateau_fraction'], 1)} & 0 & {stalls} \\\\")
fuzz_gate = stopped == 0 and not timeouts
m("FuzzRows", "\n".join(rows)); m("FuzzExecsTotal", num(execs))
m("FuzzExecsWords", f"{execs / 1e9:.1f} billion" if execs >= 1e9 else f"{execs / 1e6:.0f} million")
m("FuzzCpuHours", num(cpu / 3600, 1)); m("FuzzSecondsPerJob", int(fz["versions"]["seconds_per_job"])); m("FuzzJobs", fz["versions"]["jobs_per_target"])
deep = execs - fz["targets"]["fuzz_gateway_verify"]["executions"]
m("FuzzExecsDeepWords", f"{deep / 1e6:.0f} million"); m("FuzzExecsShallowWords", f"{(execs - deep) / 1e9:.1f} billion")
m("FuzzPlateauMinPercent", num(100 * min(plateau.values()), 0)); m("FuzzRegionCovMin", num(min(regcov), 0)); m("FuzzRegionCovMax", num(max(regcov), 0))
WORDS_SMALL = {0: "none", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine",
               10: "ten", 15: "fifteen", 17: "seventeen", 18: "eighteen", 19: "nineteen", 20: "twenty"}
m("FuzzPlateauHighCount", WORDS_SMALL[sum(1 for x in plateau.values() if x > 0.95)])
m("FuzzPlateauRoundsPercent", num(100 * plateau["fuzz_core_secagg"], 0)); m("FuzzPlateauLinkPercent", num(100 * plateau["fuzz_link"], 0))
m("FuzzRoundsExecsMillions", num(fz["targets"]["fuzz_core_secagg"]["executions"] / 1e6, 1)); m("FuzzLinkExecsMillions", num(fz["targets"]["fuzz_link"]["executions"] / 1e6, 1))
m("FuzzProcesses", WORDS_SMALL[processes]); m("FuzzProcessesCompleted", WORDS_SMALL[processes - stopped]); m("FuzzProcessesStopped", WORDS_SMALL[stopped])
m("FuzzTimeouts", WORDS_SMALL[len(timeouts)]); m("FuzzSlowUnits", WORDS_SMALL[len(slow_units)])
m("FuzzStallTargets", WORDS_SMALL[len({k for k, _ in slow_units + timeouts})])
m("FuzzStallReexecMaxMs", max([max(r["reexecution_ms"]) for _, r in slow_units + timeouts], default=0))
m("FuzzStallSecondsMax", max(j["timeout_seconds"] or 0 for t in fz["targets"].values() for j in t["jobs"]))
m("FuzzGate", "Pass" if fuzz_gate else "Fail")
m("FuzzKeysExecsThousands", num(fz["targets"]["fuzz_core_mask_keys"]["executions"] / 1e3, 0))
m("FuzzPlateauKeysPercent", num(100 * plateau["fuzz_core_mask_keys"], 0))
m("FuzzTargets", WORDS_SMALL[len(FUZZ)])
# What the text says about this campaign, asserted so that the two cannot disagree. The campaign ran all ten
# targets at once. It found no crash and no failed assertion, and it fails the gate: three processes stopped at
# a timeout when the host stalled for some five minutes.
assert processes == 20 and fz["versions"].get("targets_at_a_time", "all") == "all"
assert not fuzz_gate and (stopped, len(timeouts), len(slow_units)) == (3, 3, 6)
assert {k for k, _ in timeouts} == {"fuzz_core_join", "fuzz_link"} and {k for k, _ in slow_units} == {"fuzz_core_join", "fuzz_link", "fuzz_secagg_decode"}
assert fz["targets"]["fuzz_core_join"]["jobs_completed"] == 0 and fz["targets"]["fuzz_link"]["jobs_completed"] == 1
for key in ("fuzz_core_secagg", "fuzz_core_mask_keys"):
    assert fz["targets"][key]["jobs_completed"] == 2 and not fz["targets"][key]["artifacts"], key
assert min(plateau, key=plateau.get) == "fuzz_secagg_decode"
m("FuzzSentence", f"The fuzz campaign, run at commit \\code{{{FUZZ_COMMIT}}}, ran {execs / 1e9:.1f} billion executions in {cpu / 3600:.0f} processor-hours and found no crash, "
                  f"no sanitizer report and no failed assertion. It fails its gate all the same: forty minutes into the hour the host stalled, "
                  f"{WORDS_SMALL[stopped]} of the twenty processes exceeded the limit of 25 seconds for one execution and stopped, and the gate "
                  f"admits no timeout. Every reported input re-executes in at most {max(max(r['reexecution_ms']) for _, r in slow_units + timeouts)}\\,ms.")
assert os.path.exists(os.path.join(DATA, "fuzz", "corpus-additions.txt"))
summary["fuzz"] = {"gate": fuzz_gate, "executions": execs, "cpu_seconds": cpu, "processes": processes, "processes_stopped": stopped,
                   "timeouts": len(timeouts), "slow_units": len(slow_units),
                   "targets": {k: {x: fz["targets"][k][x] for x in ("executions", "edges", "corpus_inputs", "plateau_fraction", "jobs_completed")} for k, _ in FUZZ}}

# ---------------- classical baseline ----------------
# A separate crate of the implementation, added at BASELINE_COMMIT, measures GarudaNet and its classical
# counterparts alternately in one process: the join and pairwise key establishment with X25519 and Ed25519,
# and the secure aggregation protocol of Bonawitz et al. The commit changes no file of the implementation.
BASELINE_COMMIT = "f2f9025"
m("BaselineCommit", BASELINE_COMMIT)
assert BASELINE_COMMIT in open(os.path.join(DATA, "environment.txt")).read()
bl = [json.load(open(p)) for p in sorted(glob.glob(os.path.join(DATA, "baseline", "run-*.json")))]
assert len(bl) == 3 and all(r["baseline_version"] == 3 and r["dimensions"] == 4 and r["frame_overhead_bytes"] == OVERHEAD for r in bl)
def sizes_only(o):
    return {k: (sizes_only(v) if isinstance(v, dict) else v) for k, v in o.items() if k != "ns" and not k.endswith("_ns")}
assert sizes_only(bl[0]) == sizes_only(bl[1]) == sizes_only(bl[2]), "every size and count is the same in the three runs"
b0 = bl[0]
bl_tests = open(os.path.join(DATA, "baseline", "test-summary.txt")).read()
assert "TEST_EXIT=0" in bl_tests and "FAILED" not in bl_tests
bl_passed = [int(x) for x in re.findall(r"test result: ok\. (\d+) passed; 0 failed", bl_tests) if int(x)]
assert bl_passed == [29, 2], bl_passed
for name in ("join::tests::the_four_messages_have_the_computed_size", "secagg::tests::the_normative_profile_survives_ten_dropouts",
             "secagg::tests::a_wrong_share_yields_a_wrong_sum_without_an_error", "secagg::tests::a_signature_over_another_survivor_set_is_refused",
             "suite::tests::x25519_matches_rfc_7748", "garudanet_rounds_run_on_classically_agreed_roots"):
    assert f"{name} ... ok" in bl_tests, name
m("BlTests", sum(bl_passed))
bl_lines = int(dict(line.split() for line in open(os.path.join(DATA, "baseline", "loc.txt")))["baseline_lines"]); assert bl_lines == 4546
m("BlLines", num(bl_lines))
def bstat(get, scale):
    s = stats([x for r in bl for x in get(r)], scale)
    rm = [st.median(get(r)) / scale for r in bl]
    s["run_median_min"], s["run_median_max"] = min(rm), max(rm)
    return s
baseline = {}

# primitives, in the one process
BL_PRIMS = [("x25519_keygen", "X25519 key generation"), ("x25519_agree", "X25519 shared secret"),
            ("ed25519_sign", "Ed25519 sign"), ("ed25519_verify", "Ed25519 verify"),
            ("ed25519_verify_batch_31", "Ed25519 verify, batch of 31"),
            ("ml_kem_512_keygen", "ML-KEM-512 key generation"), ("ml_kem_512_encaps", "ML-KEM-512 encapsulation"),
            ("ml_kem_512_decaps_and_erase", "ML-KEM-512 decapsulate-and-erase"),
            ("ml_dsa_44_sign", "ML-DSA-44 sign"), ("ml_dsa_44_verify", "ML-DSA-44 verify"),
            ("ml_dsa_65_sign", "ML-DSA-65 sign"), ("ml_dsa_65_verify", "ML-DSA-65 verify")]
MC_PRIMS = ("merkle_certificate_verify", "committed_key_verify", "committed_path_from_leaves", "committed_keys_generate")
assert set(b0["primitive_ns"]) == {k for k, _ in BL_PRIMS} | set(MC_PRIMS)
bprim, rows = {}, []
for key, label in BL_PRIMS:
    s = bprim[key] = bstat(lambda r: r["primitive_ns"][key], 1e3)
    d = 2 if s["median"] < 100 else 1
    rows.append(f"{label} & {num(s['median'], d)} & {num(s['ci_lo'], d)}--{num(s['ci_hi'], d)} & {num(s['run_median_min'], d)}--{num(s['run_median_max'], d)} \\\\")
    if key == "ed25519_verify_batch_31":
        rows.append("\\midrule")
m("BlPrimitiveRows", "\n".join(rows)); baseline["primitive_us"] = bprim
m("BlDhUs", num(bprim["x25519_agree"]["median"], 1)); m("BlEdVerifyUs", num(bprim["ed25519_verify"]["median"], 1))
m("BlBatchSpeedup", num(31 * bprim["ed25519_verify"]["median"] / bprim["ed25519_verify_batch_31"]["median"], 1))
# the same primitives measured by the probe at a2a192f agree with this process to within a tenth
for key in ("ml_kem_512_keygen", "ml_kem_512_encaps", "ml_kem_512_decaps_and_erase", "ml_dsa_44_verify", "ml_dsa_65_verify"):
    assert abs(bprim[key]["median"] / timing[key]["median"] - 1) < 0.10, (key, bprim[key]["median"], timing[key]["median"])

# join: the classical join of the same structure, now measured
bj = b0["join"]
assert bj["garudanet"]["messages"] == [sizes[k] for k in ("m1", "m2", "m3", "m4")] and bj["garudanet"]["total_bytes"] == sizes["join_total"]
assert bj["classical"]["messages"] == [182, 228, 103, 43] and bj["classical"]["total_bytes"] == classical == 556, "the measured classical join is the computed one"
assert (bj["classical"]["sensor_certificate_bytes"], bj["classical"]["gateway_certificate_bytes"]) == (111, 111)
jc, jp = bstat(lambda r: r["join"]["classical"]["ns"], 1e6), bstat(lambda r: r["join"]["garudanet"]["ns"], 1e6)
m("BlJoinClassicalMs", num(jc["median"], 2)); m("BlJoinPqMs", num(jp["median"], 2)); m("BlJoinTimeRatio", num(jp["median"] / jc["median"], 1))
m("BlJoinPqCiMs", f"{num(jp['ci_lo'], 2)}--{num(jp['ci_hi'], 2)}"); m("BlJoinClassicalCiMs", f"{num(jc['ci_lo'], 2)}--{num(jc['ci_hi'], 2)}")
m("BlJoinPqPninetyfiveMs", num(jp["p95"], 2))
baseline["join"] = {"classical_bytes": bj["classical"]["total_bytes"], "garudanet_bytes": bj["garudanet"]["total_bytes"], "classical_ms": jc, "garudanet_ms": jp}

# pairwise key establishment
bsetup, rows = {}, []
for n in (8, 16, 32):
    ks = b0["key_setup"][str(n)]; g, c = ks["garudanet"], ks["classical"]; pr = runs[0]["mask_key_setup"][str(n)]
    assert ks["pairs"] == n * (n - 1) // 2
    assert (g["adverts"], g["bundles"], g["deliveries"], g["confirmations"]) == (pr["adverts"], pr["bundles"], pr["deliveries"], pr["confirmations"]), "as the probe measured it"
    assert g["uplink_bytes"] == pr["adverts"] + pr["bundles"] + pr["confirmations"] and g["downlink_bytes"] == pr["adverts"] * (n - 1) + pr["deliveries"] + pr["confirmations"]
    # classical: a 107-byte signed X25519 key per sensor and a 41-byte confirmation per pair, nothing else
    assert (c["adverts"], c["confirmations"]) == (107 * n, 41 * ks["pairs"])
    assert c["uplink_bytes"] == c["adverts"] + c["confirmations"] and c["downlink_bytes"] == c["adverts"] * (n - 1) + c["confirmations"]
    tc, tg = bstat(lambda r: r["key_setup"][str(n)]["classical"]["ns"], 1e6), bstat(lambda r: r["key_setup"][str(n)]["garudanet"]["ns"], 1e6)
    e = bsetup[n] = {"classical_sent": c["uplink_bytes"] / n, "garudanet_sent": g["uplink_bytes"] / n, "classical_recv": c["downlink_bytes"] / n,
                     "garudanet_recv": g["downlink_bytes"] / n, "classical_ms": tc, "garudanet_ms": tg}
    rows.append(f"{n} & {num(e['classical_sent'])} & {num(e['garudanet_sent'])} & {num(e['garudanet_sent'] / e['classical_sent'], 0)} & "
                f"{num(e['classical_recv'])} & {num(e['garudanet_recv'])} & {num(e['garudanet_recv'] / e['classical_recv'], 0)} & "
                f"{num(tc['median'], 1)} & {num(tg['median'], 1)} & {num(tg['median'] / tc['median'], 1)} \\\\")
m("BlSetupRows", "\n".join(rows)); baseline["key_setup"] = bsetup
e = bsetup[32]
assert abs(e["garudanet_sent"] - setup[32]["mean_sent"]) < 1e-9 and abs(e["garudanet_recv"] - setup[32]["mean_recv"]) < 1e-9
m("BlSetupUpClassical", num(e["classical_sent"])); m("BlSetupDownClassical", num(e["classical_recv"]))
m("BlSetupUpRatio", num(e["garudanet_sent"] / e["classical_sent"], 0)); m("BlSetupDownRatio", num(e["garudanet_recv"] / e["classical_recv"], 0))
m("BlSetupClassicalMs", num(e["classical_ms"]["median"], 0)); m("BlSetupPqMs", num(e["garudanet_ms"]["median"], 0))
m("BlSetupTimeRatio", num(e["garudanet_ms"]["median"] / e["classical_ms"]["median"], 1))
m("BlSetupConfirmPercent", num(100 * 41 * 496 / b0["key_setup"]["32"]["classical"]["uplink_bytes"], 0))
REKEY = 1024
m("BlAmortUp", num(e["garudanet_sent"] / REKEY, 0)); m("BlAmortDown", num(e["garudanet_recv"] / REKEY, 0))

# ---------------- hash-based certificates and committed generation keys ----------------
# Added at MERKLE_COMMIT: the join and key establishment exist in two forms, with the PA's ML-DSA-65 signatures and
# signed generation keys (the form of every earlier revision, measured above) and with certificates certified in a
# Merkle batch and generation keys committed in the certificate. The baseline program measures both in one process.
MERKLE_COMMIT = COMMIT
m("MerkleCommit", MERKLE_COMMIT)
mc = {}
H_BATCH, H_KEYS, DIGEST, PA_SIG, DSA44_SIG, COMMITMENT, NONCE = 10, 8, 32, 3309, 2420, 37, 16
jm, jg = bj["garudanet_merkle"], bj["garudanet"]
assert (jm["anchor_height"], jm["key_commitment_bytes"]) == (H_BATCH, COMMITMENT)
PROOF = 2 + DIGEST * H_BATCH
assert PROOF == 322
# each certificate loses a signature and gains a proof; the sensor's also gains the commitment; M3 and M4 are unchanged
assert jm["sensor_certificate_bytes"] == jg["sensor_certificate_bytes"] - PA_SIG + PROOF + COMMITMENT == 1686
assert jm["gateway_certificate_bytes"] == jg["gateway_certificate_bytes"] - PA_SIG + PROOF == 2289
assert jm["messages"] == [jg["messages"][0] - PA_SIG + PROOF + COMMITMENT, jg["messages"][1] - PA_SIG + PROOF, jg["messages"][2], jg["messages"][3]]
assert jm["total_bytes"] == sum(jm["messages"]) == jg["total_bytes"] - 2 * (PA_SIG - PROOF) + COMMITMENT == 11414
m("McBatchHeight", H_BATCH); m("McBatchDevices", num(1 << H_BATCH)); m("McProofBytes", PROOF); m("McAuthSigBytes", num(PA_SIG))
m("McAnchorBytes", 1 + DIGEST); m("McAuthKeyBytes", num(1952)); m("McCommitmentBytes", COMMITMENT)
m("McJoinBytes", num(jm["total_bytes"])); m("McJoinSignedBytes", num(jg["total_bytes"]))
m("McJoinSavedBytes", num(jg["total_bytes"] - jm["total_bytes"])); m("McJoinSavedPercent", num(100 * (1 - jm["total_bytes"] / jg["total_bytes"]), 0))
m("McJoinMOne", num(jm["messages"][0])); m("McJoinMTwo", num(jm["messages"][1])); m("McJoinSignedMOne", num(jg["messages"][0])); m("McJoinSignedMTwo", num(jg["messages"][1]))
m("McSensorCertBytes", num(jm["sensor_certificate_bytes"])); m("McSensorCertSignedBytes", num(jg["sensor_certificate_bytes"]))
m("McGatewayCertBytes", num(jm["gateway_certificate_bytes"])); m("McGatewayCertSignedBytes", num(jg["gateway_certificate_bytes"]))
m("McCertSavedPercent", num(100 * (1 - jm["sensor_certificate_bytes"] / jg["sensor_certificate_bytes"]), 0))
m("McJoinClassicalRatio", num(jm["total_bytes"] / bj["classical"]["total_bytes"], 0)); m("McJoinSignedClassicalRatio", num(jg["total_bytes"] / bj["classical"]["total_bytes"], 0))
jmt = bstat(lambda r: r["join"]["garudanet_merkle"]["ns"], 1e6)
m("McJoinMs", num(jmt["median"], 2)); m("McJoinCiMs", f"{num(jmt['ci_lo'], 2)}--{num(jmt['ci_hi'], 2)}")
m("McJoinTimeSavedPercent", num(100 * (1 - jmt["median"] / jp["median"]), 0))
# the join is faster, by less than a fifth: two ML-DSA-65 verifications go and every signature stays
assert 0.80 < jmt["median"] / jp["median"] < 1.0, jmt["median"] / jp["median"]
assert all(st.median(r["join"]["garudanet_merkle"]["ns"]) < st.median(r["join"]["garudanet"]["ns"]) for r in bl), "in every run"
mc["join"] = {"signed_bytes": jg["total_bytes"], "merkle_bytes": jm["total_bytes"], "signed_ms": jp, "merkle_ms": jmt}

# key establishment with committed generation keys
# what stands in place of the signature: the value drawn for the attempt and the path
PATH = NONCE + DIGEST * H_KEYS
assert PATH == 272
m("McKeyHeight", H_KEYS); m("McGenerations", num(1 << H_KEYS)); m("McPathBytes", PATH); m("McNonceBytes", NONCE); m("McAdvertSigBytes", num(DSA44_SIG))
m("McAdvertBytes", num(809 + PATH)); m("McAdvertSignedBytes", num(809 + DSA44_SIG)); m("McLeafStorageBytes", num(DIGEST << H_KEYS))
mcs, rows = {}, []
for n in (8, 16, 32):
    ks = b0["key_setup"][str(n)]; g, c, k = ks["garudanet"], ks["classical"], ks["garudanet_committed"]
    assert (k["anchor_height"], k["key_tree_height"]) == (H_BATCH, H_KEYS)
    # an advertisement loses a 2,420-byte signature and gains 272 bytes, a drawn value and a path; nothing else changes on the wire
    assert k["adverts"] == g["adverts"] - n * (DSA44_SIG - PATH) == n * (809 + PATH)
    assert (k["bundles"], k["deliveries"], k["confirmations"]) == (g["bundles"], g["deliveries"], g["confirmations"])
    assert k["uplink_bytes"] == g["uplink_bytes"] - n * (DSA44_SIG - PATH) and k["downlink_bytes"] == g["downlink_bytes"] - n * (n - 1) * (DSA44_SIG - PATH)
    assert g["certificate_bytes"] == n * 4636 and k["certificate_bytes"] == n * 1686
    tk, tg = bstat(lambda r: r["key_setup"][str(n)]["garudanet_committed"]["ns"], 1e6), bsetup[n]["garudanet_ms"]
    dk = bstat(lambda r: r["key_setup"][str(n)]["garudanet_committed"]["directory_verify_ns"], 1e6)
    dg = bstat(lambda r: r["key_setup"][str(n)]["garudanet"]["directory_verify_ns"], 1e6)
    e = mcs[n] = {"signed_sent": g["uplink_bytes"] / n, "committed_sent": k["uplink_bytes"] / n, "signed_recv": g["downlink_bytes"] / n,
                  "committed_recv": k["downlink_bytes"] / n, "signed_ms": tg, "committed_ms": tk, "classical_recv": c["downlink_bytes"] / n,
                  "classical_sent": c["uplink_bytes"] / n, "signed_directory_ms": dg, "committed_directory_ms": dk,
                  "signed_certificates": g["certificate_bytes"], "committed_certificates": k["certificate_bytes"]}
    pct = lambda new, old: num(100 * (1 - new / old), 0)
    rows.append(f"{n} & {num(e['signed_sent'])} & {num(e['committed_sent'])} & {pct(e['committed_sent'], e['signed_sent'])} & "
                f"{num(e['signed_recv'])} & {num(e['committed_recv'])} & {pct(e['committed_recv'], e['signed_recv'])} & "
                f"{num(tg['median'], 1)} & {num(tk['median'], 1)} & {pct(tk['median'], tg['median'])} \\\\")
    # at every size the committed form is faster, in every run
    assert all(st.median(r["key_setup"][str(n)]["garudanet_committed"]["ns"]) < st.median(r["key_setup"][str(n)]["garudanet"]["ns"]) for r in bl)
    assert all(st.median(r["key_setup"][str(n)]["garudanet_committed"]["directory_verify_ns"]) < st.median(r["key_setup"][str(n)]["garudanet"]["directory_verify_ns"]) for r in bl)
m("McSetupRows", "\n".join(rows)); mc["key_setup"] = mcs
e = mcs[32]
pctv = lambda new, old: 100 * (1 - new / old)
m("McSetupSent", num(e["committed_sent"])); m("McSetupSentSigned", num(e["signed_sent"])); m("McSetupSentSavedPercent", num(pctv(e["committed_sent"], e["signed_sent"]), 0))
m("McSetupRecv", num(e["committed_recv"])); m("McSetupRecvSigned", num(e["signed_recv"])); m("McSetupRecvSavedPercent", num(pctv(e["committed_recv"], e["signed_recv"]), 0))
m("McSetupMs", num(e["committed_ms"]["median"], 0)); m("McSetupSignedMs", num(e["signed_ms"]["median"], 0))
m("McSetupTimeSavedPercent", num(pctv(e["committed_ms"]["median"], e["signed_ms"]["median"]), 0))
m("McSetupSentClassicalRatio", num(e["committed_sent"] / e["classical_sent"], 0)); m("McSetupRecvClassicalRatio", num(e["committed_recv"] / e["classical_recv"], 0))
m("McSetupTimeClassicalRatio", num(e["committed_ms"]["median"] / bsetup[32]["classical_ms"]["median"], 1))
# statements the text makes about key establishment at 32 sensors
assert 10 < pctv(e["committed_sent"], e["signed_sent"]) < 14 and 40 < pctv(e["committed_recv"], e["signed_recv"]) < 44
assert 30 < pctv(e["committed_ms"]["median"], e["signed_ms"]["median"]) < 60, pctv(e["committed_ms"]["median"], e["signed_ms"]["median"])
# signatures a roster of n makes and verifies: an advertisement each and a bundle from all but the highest sensor;
# every sensor verifies every other advertisement and the bundle of every lower one
N = 32
m("McSignBefore", 2 * N - 1); m("McSignAfter", N - 1); m("McVerifyBefore", num(N * (N - 1) + N * (N - 1) // 2)); m("McVerifyAfter", num(N * (N - 1) // 2))
m("McPathChecks", num(N * (N - 1)))
# the certificates of the cluster and what it costs a device to check them
m("McDirBytes", num(e["committed_certificates"])); m("McDirSignedBytes", num(e["signed_certificates"]))
m("McDirSavedPercent", num(pctv(e["committed_certificates"], e["signed_certificates"]), 0))
m("McDirMs", num(e["committed_directory_ms"]["median"], 2)); m("McDirSignedMs", num(e["signed_directory_ms"]["median"], 2))
m("McDirSpeedup", num(e["signed_directory_ms"]["median"] / e["committed_directory_ms"]["median"], 1))
# the checks themselves
mp = {k: bstat(lambda r: r["primitive_ns"][k], 1e3) for k in MC_PRIMS}
m("McPathFromLeavesUs", num(mp["committed_path_from_leaves"]["median"], 0))
m("McPathHashes", (1 << H_KEYS) - 1)
m("McCertVerifyUs", num(mp["merkle_certificate_verify"]["median"], 1)); m("McKeyVerifyUs", num(mp["committed_key_verify"]["median"], 1))
m("McDsaSixFiveVerifyUs", num(bprim["ml_dsa_65_verify"]["median"], 1)); m("McDsaFourFourVerifyUs", num(bprim["ml_dsa_44_verify"]["median"], 1))
m("McCertVerifyRatio", num(bprim["ml_dsa_65_verify"]["median"] / mp["merkle_certificate_verify"]["median"], 1))
m("McKeyVerifyRatio", num(bprim["ml_dsa_44_verify"]["median"] / mp["committed_key_verify"]["median"], 1))
m("McKeysGenerateMs", num(mp["committed_keys_generate"]["median"] / 1e3, 1))
# on this host a hash check is faster than the verification it replaces, by a small factor and not by orders of magnitude
assert 2 < bprim["ml_dsa_65_verify"]["median"] / mp["merkle_certificate_verify"]["median"] < 8
assert 2 < bprim["ml_dsa_44_verify"]["median"] / mp["committed_key_verify"]["median"] < 8
mc["primitive_us"] = mp
# the symbolic theory of the join under an anchor, run at MERKLE_COMMIT
text = open(os.path.join(DATA, "formal", "tamarin-merkle-summary.txt")).read()
lem = re.findall(r"^\s*(\w+) \((all-traces|exists-trace)\): (verified) \((\d+) steps\)", text, re.M)
assert len(lem) == 11 and "falsified" not in text and "incomplete" not in text
assert {n for n, _, _, _ in lem} >= {"only_devices_of_the_batch_are_accepted", "accepted_commitment_is_the_certified_one", "a_device_of_the_batch_joins_as_itself",
                                     "gateway_authenticates_sensor", "sensor_authenticates_gateway", "sensor_session_keys_are_secret", "gateway_session_keys_are_secret"}
assert "All wellformedness checks were successful" in open(os.path.join(DATA, "formal", "tamarin-merkle-proof.txt")).read()
MERKLE_LEMMA_TEXT = {
 "honest_join_is_executable": "An honest M1--M4 run under the anchor reaches gateway commit and then sensor commit on one transcript and key pair",
 "a_device_of_the_batch_joins_as_itself": "The sensor whose signing key the adversary holds, and whose certificate is a leaf of the batch, completes a join as itself",
 "only_devices_of_the_batch_are_accepted": "Every sensor identity for which the gateway commits is one of the two sensors certified in the batch",
 "accepted_commitment_is_the_certified_one": "The key commitment the gateway reads from the honest sensor's certificate is the one certified at setup",
 "gateway_authenticates_sensor": "Gateway commit for the honest sensor implies an earlier sensor M3 on the same transcript and keys, unless that sensor's signing key was revealed before; no exception for the PA",
 "sensor_authenticates_gateway": "Sensor commit implies an earlier gateway commit on the same transcript and keys, unless the gateway signing key or the ephemeral KEM key was revealed before; no exception for the PA",
 "gateway_commit_is_injective": "At most one gateway commit per transcript and key pair",
 "sensor_commit_is_injective": "At most one sensor commit per transcript and key pair",
 "ephemeral_key_erased_before_m3": "The transition that emits M3 records erasure of the ephemeral KEM key",
 "sensor_session_keys_are_secret": "After sensor commit the adversary knows neither link key, unless the gateway key was revealed before the commit or the ephemeral key was revealed",
 "gateway_session_keys_are_secret": "The same at gateway commit for the honest sensor, with the sensor signing key in place of the gateway key",
}
assert {n for n, _, _, _ in lem} == set(MERKLE_LEMMA_TEXT)
m("LemmaMerkleRows", "\n".join(f"\\emph{{{n.replace('_', chr(92) + '_' + chr(92) + 'allowbreak ')}}} & {MERKLE_LEMMA_TEXT[n]} & {'E' if k == 'exists-trace' else 'A'} & {s} \\\\" for n, k, _, s in lem))
m("TamarinTotalLemmas", total_lemmas + len(lem)); m("TamarinJoinLemmas", total_lemmas - 9)
assert total_lemmas - 9 == 11 + 13
m("McTamarinLemmas", len(lem)); m("McTamarinSeconds", num(float(re.search(r"processing time: ([\d.]+)s", text).group(1)), 0))
mut = open(os.path.join(DATA, "formal", "tamarin-merkle-mutants.txt")).read()
assert mut.count("falsified") == 5
m("McTamarinMutantLemmas", 5)
# the summary table of the article: signed, hash-based, saving in percent, classical
def mrow(label, signed, hashed, classical, d=0):
    return f"{label} & {num(signed, d)} & {num(hashed, d)} & \\SI{{{num(pctv(hashed, signed), 0)}}}{{\\percent}} & {classical} \\\\"
cb = bsetup[32]
mrows = ["\\multicolumn{5}{@{}l}{\\emph{Join}} \\\\",
         mrow("Four messages, bytes", jg["total_bytes"], jm["total_bytes"], num(bj["classical"]["total_bytes"])),
         mrow("Sensor certificate, bytes", jg["sensor_certificate_bytes"], jm["sensor_certificate_bytes"], num(bj["classical"]["sensor_certificate_bytes"])),
         mrow("Both sides, ms", jp["median"], jmt["median"], num(jc["median"], 2), 2),
         "\\midrule", "\\multicolumn{5}{@{}l}{\\emph{Pairwise key establishment, per generation}} \\\\",
         mrow("Sent by a sensor, bytes", e["signed_sent"], e["committed_sent"], num(cb["classical_sent"])),
         mrow("Received by a sensor, bytes", e["signed_recv"], e["committed_recv"], num(cb["classical_recv"])),
         mrow("Whole roster, ms", e["signed_ms"]["median"], e["committed_ms"]["median"], num(cb["classical_ms"]["median"], 0)),
         "\\midrule", "\\multicolumn{5}{@{}l}{\\emph{Certificates of the cluster}} \\\\",
         mrow("32 sensor certificates, bytes", e["signed_certificates"], e["committed_certificates"], num(32 * bj["classical"]["sensor_certificate_bytes"])),
         mrow("Checking them, ms", e["signed_directory_ms"]["median"], e["committed_directory_ms"]["median"], "--", 2)]
m("McSummaryRows", "\n".join(mrows))
assert 33 <= pctv(jm["total_bytes"], jg["total_bytes"]) <= 35, "a third of the join"
# a later commit closes what a second review of the corrections found; it changes no encoded object and no
# measurement was repeated at it. Its test log is archived apart.
HARDENING_COMMIT = "1787b41"
ht = open(os.path.join(DATA, "hardening", "test-summary.txt")).read()
hp = [int(x) for x in re.findall(r"test result: ok\. (\d+) passed; 0 failed", ht) if int(x)]
assert "TEST_EXIT=0" in ht and "FAILED" not in ht and "CLIPPY_EXIT=0" in ht and "FMT_EXIT=0" in ht
assert hp == [168, 12, 3, 19, 10, 13, 65] and "NO_PQC_PASSED=122" in ht, hp
for name in ("mask_keys::tests::a_stale_establishment_cannot_use_its_key", "mask_keys::tests::finish_is_bound_to_the_chain_and_to_one_establishment",
             "join::tests::the_transcript_frames_the_evidence_of_each_certificate",
             "mask_keys::tests::a_store_out_of_step_with_the_certificate_does_not_begin",
             "mask_keys::tests::the_defaults_of_a_key_store_refuse_committed_keys"):
    assert f"{name} ... ok" in ht, name
assert HARDENING_COMMIT in open(os.path.join(DATA, "environment.txt")).read()
m("HardeningCommit", HARDENING_COMMIT); m("HardeningTests", sum(hp))
summary["hash_based"] = mc

# ---------------- a batch laid out by cluster ----------------
# `garudanet-baseline --cluster`, three process runs at COMMIT: the join under the cluster's anchor against the join
# under the batch's, and the certificates of a 32-sensor cluster in four forms.
cl = [json.load(open(p)) for p in sorted(glob.glob(os.path.join(DATA, "cluster", "run-*.json")))]
assert len(cl) == 3 and all(r["cluster_report_version"] == 2 and (r["anchor_height"], r["cluster_height"]) == (H_BATCH, 6) for r in cl)
assert sizes_only(cl[0]) == sizes_only(cl[1]) == sizes_only(cl[2]), "every size is the same in the three runs"
c0 = cl[0]; H_CLUSTER = 6
CL_PROOF = 2 + DIGEST * H_CLUSTER
assert CL_PROOF == 194
cj, bjn = c0["join"]["cluster_anchor"], c0["join"]["batch_anchor"]
# under the batch's anchor this is the join measured above; under the cluster's, each certificate's proof is four siblings shorter
assert bjn["messages"] == jm["messages"] and bjn["total_bytes"] == jm["total_bytes"]
assert cj["messages"] == [bjn["messages"][0] - (PROOF - CL_PROOF), bjn["messages"][1] - (PROOF - CL_PROOF), bjn["messages"][2], bjn["messages"][3]]
assert cj["total_bytes"] == jm["total_bytes"] - 2 * (PROOF - CL_PROOF) == 11158
assert (cj["sensor_certificate_bytes"], cj["gateway_certificate_bytes"]) == (1686 - 128, 2289 - 128)
def cstat(get, scale):
    s = stats([x for r in cl for x in get(r)], scale)
    s["run_medians"] = [st.median(get(r)) / scale for r in cl]
    return s
cjt, cbt = cstat(lambda r: r["join"]["cluster_anchor"]["ns"], 1e6), cstat(lambda r: r["join"]["batch_anchor"]["ns"], 1e6)
# the join is no faster: four node hashes fewer on each side beside five ML-DSA operations
assert abs(cjt["median"] / cbt["median"] - 1) < 0.05, cjt["median"] / cbt["median"]
m("ClHeight", H_CLUSTER); m("ClDevices", 1 << H_CLUSTER); m("ClProofBytes", CL_PROOF)
m("ClJoinBytes", num(cj["total_bytes"])); m("ClJoinSavedBytes", jm["total_bytes"] - cj["total_bytes"])
m("ClJoinSavedPercent", num(pctv(cj["total_bytes"], jm["total_bytes"]), 0))
m("ClJoinMs", num(cjt["median"], 2)); m("ClJoinBatchMs", num(cbt["median"], 2))
cd = c0["directory"]; assert cd["members"] == 32
SENSOR_BODY = 15 + 1312 + COMMITMENT   # a sensor certificate with a commitment and no evidence
assert cd["signed"]["bytes"] == 32 * (SENSOR_BODY + PA_SIG) and cd["whole_proofs"]["bytes"] == 32 * (SENSOR_BODY + PROOF) == e["committed_certificates"]
assert cd["cluster_proofs"]["bytes"] == 32 * (SENSOR_BODY + CL_PROOF) and cd["given_whole"]["bytes"] == 32 * SENSOR_BODY + DIGEST == 43680
ct = {k: cstat(lambda r: r["directory"][k]["verify_ns"], 1e6) for k in ("signed", "whole_proofs", "cluster_proofs", "given_whole")}
# in every run each form is checked faster than the one before it
for i in range(3):
    order = [ct[k]["run_medians"][i] for k in ("signed", "whole_proofs", "cluster_proofs", "given_whole")]
    assert order[0] > order[1] > order[2] > order[3], order
m("ClDirSignedBytes", num(cd["signed"]["bytes"])); m("ClDirWholeBytes", num(cd["whole_proofs"]["bytes"]))
m("ClDirClusterBytes", num(cd["cluster_proofs"]["bytes"])); m("ClDirGivenBytes", num(cd["given_whole"]["bytes"]))
m("ClDirGivenSavedPercent", num(pctv(cd["given_whole"]["bytes"], cd["whole_proofs"]["bytes"]), 0))
m("ClDirGivenSignedSavedPercent", num(pctv(cd["given_whole"]["bytes"], cd["signed"]["bytes"]), 0))
m("ClDirSignedMs", num(ct["signed"]["median"], 2)); m("ClDirWholeMs", num(ct["whole_proofs"]["median"], 2))
m("ClDirClusterMs", num(ct["cluster_proofs"]["median"], 2)); m("ClDirGivenMs", num(ct["given_whole"]["median"], 2))
m("ClDirRows", "\n".join(f"{label} & {num(cd[k]['bytes'])} & {num(ct[k]['median'], 2)} \\\\" for k, label in (
    ("signed", "ML-DSA-65 signatures of the PA"), ("whole_proofs", "Proofs under the batch's anchor"),
    ("cluster_proofs", "Proofs under the cluster's anchor"), ("given_whole", "Cluster given whole, no proofs"))))
# the parameter table of the article: every size is one the script has asserted above against an encoded object
assert sizes["sensor_cert"] == 15 + 1312 + PA_SIG and sizes["join_total"] == jg["total_bytes"]
assert b0["key_setup"]["32"]["garudanet"]["adverts"] == 32 * (809 + DSA44_SIG) and 809 == 2 + 5 + 800 + 2
prow = lambda group, label, value: f"{group} & {label} & {value} \\\\"
m("ParamRows", "\n".join([
    prow("Cluster", "sensors $n$, threshold $t$, dimensions $d$", f"32, {e32['threshold']}, 4"),
    prow("", "epoch; rekey interval", "\\SI{300}{\\second}; \\num{1024} epochs"),
    prow("", "colluding sensors tolerated, $c<2t-n$", f"up to {e32['collusion_bound']}"),
    "\\midrule",
    prow("ML-KEM-512", "encapsulation key; ciphertext", "800; 768"),
    prow("ML-DSA-44 (sensor)", "verifying key; signature", f"{num(1312)}; {num(DSA44_SIG)}"),
    prow("ML-DSA-65 (PA, gateway)", "verifying key; signature", f"{num(1952)}; {num(PA_SIG)}"),
    prow("Ascon", "digest; AEAD tag; link key", "32; 16; 16"),
    "\\midrule",
    prow("Certificate batch", f"height $h$; devices; anchor", f"{H_BATCH}; {num(1 << H_BATCH)}; {1 + DIGEST}"),
    prow("", "proof under the batch's anchor", str(PROOF)),
    prow("Cluster subtree", "height $\\ell$; devices; proof under its anchor", f"{H_CLUSTER}; {1 << H_CLUSTER}; {CL_PROOF}"),
    prow("Committed keys", "height $m$; generations; commitment", f"{H_KEYS}; {1 << H_KEYS}; {COMMITMENT}"),
    prow("", "drawn value and path in an advertisement", f"{NONCE} + {DIGEST * H_KEYS}"),
    "\\midrule",
    prow("Sensor certificate", "signed; with proof and commitment", f"{num(jg['sensor_certificate_bytes'])}; {num(jm['sensor_certificate_bytes'])}"),
    prow("Join, four messages (objects)", "signed; proofs; cluster proofs", f"{num(jg['total_bytes'])}; {num(jm['total_bytes'])}; {num(cj['total_bytes'])}"),
    prow("Advertisement", "signed key; committed key", f"{num(809 + DSA44_SIG)}; {num(809 + PATH)}"),
    prow("Epoch, per sensor (on the air)", "sent; frames", f"{num(e32['up_air'])}; {e32['up_frames']}"),
]))
summary["cluster_layout"] = {"join_bytes": cj["total_bytes"], "join_ms": cjt, "join_batch_ms": cbt,
                             "directory_bytes": {k: cd[k]["bytes"] for k in ct}, "directory_ms": ct}

# an aggregation epoch
bepoch, rows, srows, steps_rows = {}, [], [], []
for n in (8, 16, 32):
    t = 2 * n // 3 + 1; dmax = n - t
    for d in (0, dmax):
        c = b0["epoch"][f"n{n}_d{d}"]
        assert (c["members"], c["threshold"], c["dropouts"], c["epochs"], c["collusion_bound"]) == (n, t, d, 30, 2 * t - n - 1)
        assert all(r["epoch"][f"n{n}_d{d}"][side]["exact"] for r in bl for side in ("garudanet", "classical")), "every sum in every run is exact"
        for side in ("garudanet", "classical"):
            x = c[side]; survivors = n - d
            assert all(len(r["epoch"][f"n{n}_d{d}"][side]["survivor_total_ns"]) == 30 * survivors and len(r["epoch"][f"n{n}_d{d}"][side]["server_total_ns"]) == 30 for r in bl)
            for way in ("uplink", "downlink"):
                assert x[way]["frames"] == sum(map(frames, x[way]["objects"])) and x[way]["air_bytes"] == sum(map(framed, x[way]["objects"]))
            assert (x["sensor_link"]["frames_sealed"], x["sensor_link"]["frames_opened"]) == (x["uplink"]["frames"], x["downlink"]["frames"])
            key = (n, d, side)
            bepoch[key] = {"up": x["uplink"], "down": x["downlink"],
                           "sensor_us": bstat(lambda r: r["epoch"][f"n{n}_d{d}"][side]["survivor_total_ns"], 1e3),
                           "link_us": bstat(lambda r: r["epoch"][f"n{n}_d{d}"][side]["sensor_link"]["ns"], 1e3),
                           "server_ms": bstat(lambda r: r["epoch"][f"n{n}_d{d}"][side]["server_total_ns"], 1e6),
                           "steps_us": {k: bstat(lambda r: r["epoch"][f"n{n}_d{d}"][side]["step_ns"][k], 1e3) for k in x["step_ns"]}}
    g, c = bepoch[(n, 0, "garudanet")], bepoch[(n, 0, "classical")]
    # GarudaNet's objects are those of the article's per-epoch table, which is computed from the probe
    assert g["up"]["objects"] == [ep[n]["deal"], INPUT, ep[n]["echoes"], ep[n]["release"]] and g["down"]["objects"] == [ADVERT_CTX, ep[n]["shares_in"], ROSTER_SIGNED, ep[n]["echoes"]]
    assert (g["up"]["frames"], g["up"]["air_bytes"], g["down"]["frames"], g["down"]["air_bytes"]) == (ep[n]["up_frames"], ep[n]["up_air"], ep[n]["down_frames"], ep[n]["down_air"])
    # the classical objects: signed keys; n-1 encrypted share pairs; masked input; signature; n shares up,
    # and n-1 signed key pairs; n-1 encrypted share pairs; the survivor set; n-1 signatures down
    assert c["up"]["objects"] == [135, 8 + 82 * (n - 1), 7 + 16, 71, 8 + 34 * n] and c["down"]["objects"] == [6 + 130 * (n - 1), 6 + 82 * (n - 1), 13, 6 + 66 * (n - 1)]
    rows.append(f"{n} & {t} & {c['up']['frames']} & {num(c['up']['air_bytes'])} & {g['up']['frames']} & {num(g['up']['air_bytes'])} & {num(g['up']['air_bytes'] / c['up']['air_bytes'], 2)} & "
                f"{c['down']['frames']} & {num(c['down']['air_bytes'])} & {g['down']['frames']} & {num(g['down']['air_bytes'])} & {num(g['down']['air_bytes'] / c['down']['air_bytes'], 2)} \\\\")
    for d in (0, dmax):
        g, c = bepoch[(n, d, "garudanet")], bepoch[(n, d, "classical")]
        srows.append(f"{n} & {d} & {num(c['sensor_us']['median'])} & {num(g['sensor_us']['median'])} & {num(c['sensor_us']['median'] / g['sensor_us']['median'], 1)} & "
                     f"{num(c['link_us']['median'])} & {num(g['link_us']['median'])} & "
                     f"{num((c['sensor_us']['median'] + c['link_us']['median']) / (g['sensor_us']['median'] + g['link_us']['median']), 1)} & "
                     f"{num(c['server_ms']['median'], 2)} & {num(g['server_ms']['median'], 2)} \\\\")
m("BlEpochRows", "\n".join(rows)); m("BlComputeRows", "\n".join(srows))
STEP_LABELS = {"classical": [("advertise", "Generate and sign two key pairs"), ("share_keys", "Verify 31 signed keys, share, 31 key agreements, encrypt"),
                             ("mask", "31 key agreements, mask"), ("sign_survivors", "Sign the survivor set"),
                             ("unmask", "Verify 31 signatures, decrypt 31 share pairs")],
               "garudanet": [("deal", "Share deal"), ("receive_and_mask", "Open and check 31 share pairs, mask"),
                             ("verify_roster_and_echo", "Verify the roster signature, echo to 31 survivors"), ("release", "Verify 31 echoes, release")]}
for side, title in (("classical", "Classical"), ("garudanet", "\\gn{}")):
    x = bepoch[(32, 0, side)]
    assert set(x["steps_us"]) == {k for k, _ in STEP_LABELS[side]}
    for i, (k, label) in enumerate(STEP_LABELS[side]):
        s = x["steps_us"][k]
        steps_rows.append(f"{title if i == 0 else ''} & {label} & {num(s['median'], 1)} & {num(s['ci_lo'], 1)}--{num(s['ci_hi'], 1)} \\\\")
    steps_rows.append(f" & \\emph{{Whole epoch, one sensor}} & {num(x['sensor_us']['median'], 1)} & {num(x['sensor_us']['ci_lo'], 1)}--{num(x['sensor_us']['ci_hi'], 1)} \\\\")
    if side == "classical":
        steps_rows.append("\\midrule")
m("BlStepRows", "\n".join(steps_rows))
g, c = bepoch[(32, 0, "garudanet")], bepoch[(32, 0, "classical")]
gd, cd = bepoch[(32, 10, "garudanet")], bepoch[(32, 10, "classical")]
assert (c["up"]["frames"], c["up"]["air_bytes"], c["down"]["frames"], c["down"]["air_bytes"]) == (64, 5987, 138, 13203)
m("BlUpFrames", c["up"]["frames"]); m("BlUpAir", num(c["up"]["air_bytes"])); m("BlDownFrames", c["down"]["frames"]); m("BlDownAir", num(c["down"]["air_bytes"]))
m("BlUpRatio", num(g["up"]["air_bytes"] / c["up"]["air_bytes"], 1)); m("BlDownRatio", num(g["down"]["air_bytes"] / c["down"]["air_bytes"], 2))
m("BlDownRatioEight", num(bepoch[(8, 0, "garudanet")]["down"]["air_bytes"] / bepoch[(8, 0, "classical")]["down"]["air_bytes"], 1)); m("BlUpRatioEight", num(bepoch[(8, 0, "garudanet")]["up"]["air_bytes"] / bepoch[(8, 0, "classical")]["up"]["air_bytes"], 1))
m("BlUpObjects", num(c["up"]["object_bytes"])); m("BlDownObjects", num(c["down"]["object_bytes"]))
ratio = lambda n, d=0: bepoch[(n, d, "classical")]["sensor_us"]["median"] / bepoch[(n, d, "garudanet")]["sensor_us"]["median"]
ratio_link = lambda n, d=0: ((bepoch[(n, d, "classical")]["sensor_us"]["median"] + bepoch[(n, d, "classical")]["link_us"]["median"]) /
                             (bepoch[(n, d, "garudanet")]["sensor_us"]["median"] + bepoch[(n, d, "garudanet")]["link_us"]["median"]))
m("BlSensorClassicalMs", num(c["sensor_us"]["median"] / 1e3, 2)); m("BlSensorPqMs", num(g["sensor_us"]["median"] / 1e3, 2)); m("BlSensorRatio", num(ratio(32), 1))
m("BlLinkClassicalUs", num(c["link_us"]["median"])); m("BlLinkPqUs", num(g["link_us"]["median"])); m("BlSensorLinkRatio", num(ratio_link(32), 1))
m("BlSensorLinkClassicalMs", num((c["sensor_us"]["median"] + c["link_us"]["median"]) / 1e3, 2)); m("BlSensorLinkPqMs", num((g["sensor_us"]["median"] + g["link_us"]["median"]) / 1e3, 2))
all_ratios = [ratio(n, d) for n in (8, 16, 32) for d in (0, n - (2 * n // 3 + 1))]
all_link = [ratio_link(n, d) for n in (8, 16, 32) for d in (0, n - (2 * n // 3 + 1))]
m("BlSensorRatioMin", num(min(all_ratios), 1)); m("BlSensorRatioMax", num(max(all_ratios), 1))
m("BlSensorLinkRatioMin", num(min(all_link), 1)); m("BlSensorLinkRatioMax", num(max(all_link), 1))
m("BlGatewayClassicalMs", num(c["server_ms"]["median"], 1)); m("BlGatewayPqMs", num(g["server_ms"]["median"], 1))
m("BlGatewayDropClassicalMs", num(cd["server_ms"]["median"], 1)); m("BlGatewayDropPqMs", num(gd["server_ms"]["median"], 1))
# what no implementation of the classical protocol avoids: 2(n-1) key agreements per sensor per epoch
dh_floor = 2 * 31 * bprim["x25519_agree"]["median"]
m("BlDhFloorMs", num(dh_floor / 1e3, 2)); m("BlDhCount", 2 * 31); m("BlVerifyCount", 2 * 31)
m("BlGatewayDhCount", num(10 * 22))
# What the text says about the comparison, asserted so that the two cannot disagree.
for n in (8, 16, 32):
    gg, cc = bepoch[(n, 0, "garudanet")], bepoch[(n, 0, "classical")]
    assert gg["up"]["air_bytes"] > 1.5 * cc["up"]["air_bytes"] and gg["down"]["air_bytes"] > cc["down"]["air_bytes"], "GarudaNet sends and receives more"
assert 0.98 < g["down"]["air_bytes"] / c["down"]["air_bytes"] < 1.05, "received bytes are about equal at 32 sensors"
assert min(all_link) > 3 and max(all_ratios) < 5, "a sensor computes between three and five times less"
assert dh_floor > 2 * g["sensor_us"]["median"], "the key agreements alone exceed twice GarudaNet's whole epoch"
assert 1.2 < g["server_ms"]["median"] / c["server_ms"]["median"] < 2 and gd["server_ms"]["median"] < 0.5 * cd["server_ms"]["median"]
pg = prev["baseline_program_gateway_ms"]
m("BlPrevGatewayPqMs", num(pg["n32_d0"], 1)); m("BlPrevGatewayDropPqMs", num(pg["n32_d10"], 1)); m("BlPrevGatewayRatio", num(pg["n32_d0"] / c["server_ms"]["median"], 0))
m("BlGatewayRatio", num(g["server_ms"]["median"] / c["server_ms"]["median"], 1)); m("BlGatewayDropRatio", num(cd["server_ms"]["median"] / gd["server_ms"]["median"], 1))
m("BlGatewaySpeedup", num(pg["n32_d0"] / g["server_ms"]["median"], 1))
assert pg["n32_d0"] / g["server_ms"]["median"] > 5
assert jp["median"] > 5 * jc["median"] and bsetup[32]["garudanet_ms"]["median"] > 4 * bsetup[32]["classical_ms"]["median"]
# the article's summary table, at the normative profile; the ratio is GarudaNet over classical throughout
e = bsetup[32]
def srow(label, cl, gn, ratio, d=1):
    return f"{label} & {cl} & {gn} & {num(ratio, d)} \\\\"
m("BlSummaryOnceRows", "\n".join([
    srow("Join, four messages (bytes)", num(bj["classical"]["total_bytes"]), num(bj["garudanet"]["total_bytes"]), bj["garudanet"]["total_bytes"] / bj["classical"]["total_bytes"], 0),
    srow("Join, both parties (ms)", num(jc["median"], 2), num(jp["median"], 2), jp["median"] / jc["median"]),
    srow("Key establishment, sent per sensor (bytes, mean)", num(e["classical_sent"]), num(e["garudanet_sent"]), e["garudanet_sent"] / e["classical_sent"], 0),
    srow("Key establishment, received per sensor (bytes, mean)", num(e["classical_recv"]), num(e["garudanet_recv"]), e["garudanet_recv"] / e["classical_recv"], 0),
    srow("Key establishment, whole roster (ms)", num(e["classical_ms"]["median"], 0), num(e["garudanet_ms"]["median"], 0), e["garudanet_ms"]["median"] / e["classical_ms"]["median"])]))
m("BlSummaryEpochRows", "\n".join([
    srow("Sent by a sensor, on air (bytes; frames)", f"{num(c['up']['air_bytes'])}; {c['up']['frames']}", f"{num(g['up']['air_bytes'])}; {g['up']['frames']}", g["up"]["air_bytes"] / c["up"]["air_bytes"], 2),
    srow("Received by a sensor, on air (bytes; frames)", f"{num(c['down']['air_bytes'])}; {c['down']['frames']}", f"{num(g['down']['air_bytes'])}; {g['down']['frames']}", g["down"]["air_bytes"] / c["down"]["air_bytes"], 2),
    f"Public-key operations of a sensor & {2 * 31} key agreements, {2 * 31} verifications, 2 signatures, 2 key generations & 1 verification & \\\\",
    srow("Computation of a sensor (ms)", num(c["sensor_us"]["median"] / 1e3, 2), num(g["sensor_us"]["median"] / 1e3, 2), g["sensor_us"]["median"] / c["sensor_us"]["median"], 2),
    srow("\\quad with the link's sealing and opening (ms)", num((c["sensor_us"]["median"] + c["link_us"]["median"]) / 1e3, 2), num((g["sensor_us"]["median"] + g["link_us"]["median"]) / 1e3, 2), 1 / ratio_link(32), 2),
    srow("Computation of the gateway, all present (ms)", num(c["server_ms"]["median"], 1), num(g["server_ms"]["median"], 1), g["server_ms"]["median"] / c["server_ms"]["median"], 1),
    srow("Computation of the gateway, ten dropouts (ms)", num(cd["server_ms"]["median"], 1), num(gd["server_ms"]["median"], 1), gd["server_ms"]["median"] / cd["server_ms"]["median"], 2)]))
baseline["epoch"] = {f"n{n}_d{d}_{side}": v for (n, d, side), v in bepoch.items()}
summary["baseline"] = baseline

# ---------------- claim ledger totals ----------------
WORDS = {43: "forty-three", 39: "thirty-nine", 38: "thirty-eight", 4: "four", 5: "five"}
ledger = re.findall(r"^G(\d+) & .*? & (Pass|Fail)[^&]*& [^&]*\\\\$", open(os.path.join(HERE, "..", "sections", "07-results.tex")).read(), re.M)
assert [int(g) for g, _ in ledger] == list(range(1, 44)), ledger
n_pass = sum(1 for _, st in ledger if st == "Pass"); n_fail = len(ledger) - n_pass
assert dict(ledger)["25"] == ("Pass" if fuzz_gate else "Fail"), "the ledger row of the fuzz gate must state the computed outcome"
failing = sorted(int(g) for g, st in ledger if st == "Fail")
assert failing == ([24, 26, 27, 28] if fuzz_gate else [24, 25, 26, 27, 28]), failing
preamble = open(os.path.join(HERE, "..", "preamble.tex")).read()
for macro, value in (("GatesTotal", len(ledger)), ("GatesPass", n_pass), ("GatesFail", n_fail)):
    assert f"\\newcommand{{\\{macro}}}{{{WORDS[value]}}}" in preamble, (macro, value)
summary["ledger"] = {"gates": len(ledger), "pass": n_pass, "fail": n_fail, "failing": failing}
# the implementation commit quoted in the text is the macro \evCommit; the evidence record must name the same commit
env = open(os.path.join(DATA, "environment.txt")).read()
assert COMMIT in env
for f in glob.glob(os.path.join(HERE, "..", "sections", "*.tex")) + glob.glob(os.path.join(HERE, "..", "article", "*.tex")):
    assert "95f61c1" not in open(f).read() and "45debc7" not in open(f).read(), f

open(os.path.join(GEN, "evidence.tex"), "w").write("% Generated by scripts/make_evidence.py -- do not edit by hand.\n" + "\n".join(macros) + "\n")
json.dump(summary, open(os.path.join(GEN, "evidence-summary.json"), "w"), indent=1, default=float)
print(f"wrote {len(macros)} macros; Apalache hash-bound length {Lmax}")
