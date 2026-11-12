#!/usr/bin/env python3
"""Mutation analysis of the GarudaNet formal models.

Each mutant removes or weakens exactly one guard of the TLA+ specification or one
check of a Tamarin theory. The script confirms that the unmodified models verify
and that every mutant is rejected by a named property. Nothing in the source
repository is modified: mutants are written to a scratch directory.

    python3 mutation_analysis.py <GarudaNet checkout> <scratch dir> <output json>

Requires java + .tools/tla/tla2tools-1.7.2.jar in the checkout and tamarin-prover.
"""
import difflib, json, os, re, subprocess, sys, time

REPO, SCRATCH, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
TLA = os.path.join(REPO, "security/tla/GarudaNetLifecycle.tla")
JAR = os.path.join(REPO, ".tools/tla/tla2tools-1.7.2.jar")
INVARIANTS = ["TypeOK", "NoReplayAcceptance", "AuthenticatedBeforeReplayCommit", "AtMostOneActiveGeneration",
              "CounterNeverDecreases", "NoBootBelowFirmwareFloor", "NoBootBelowConfigurationFloor",
              "FirmwareFloorNeverDecreases", "ConfigurationFloorNeverDecreases", "RecoveredStateMatchesJournalHead",
              "CommittedGenerationHasErasedPredecessor", "NoAggregateBelowThreshold",
              "RevokedNodeNeverEntersNewRoster", "ReplayWindowConsistent", "AuthorizedCompleteUpdateOnly",
              "DisruptionSafeUpdate"]

LIVENESS = ["EpochEventuallySettles", "ValidRekeyEventuallyCommits", "RecoveryEventuallyCompletes",
            "AuthorizedUpdateEventuallyInstalls"]

def cfg(profile):
    """Per-conjunct invariant list so TLC names the violated invariant."""
    base = open(os.path.join(REPO, f"security/tla/{profile}.cfg")).read()
    return base.replace("INVARIANTS\n  Safety", "INVARIANTS\n  " + "\n  ".join(INVARIANTS))

# (id, profile, description, [(old, new), ...])
TLA_MUTANTS = [
 ("L1", "GarudaNetReplay_3", "Replay commit without prior authentication",
  [('     /\\ id \\in replay.authenticated\n     /\\ id[2] = protocol.epoch', '     /\\ id[2] = protocol.epoch')]),
 ("L2", "GarudaNetReplay_3", "Replay commit without the once-only guards",
  [('     /\\ id \\notin replay.accepted\n     /\\ sequence \\notin replay.bitmap[node]\n     /\\ replay.acceptCount[id] = 0\n', '')]),
 ("L3", "GarudaNetReplay_3", "Replay ceiling not advanced on commit",
  [('                     !.bitmap[node] = @ \\cup {sequence},\n                     !.ceiling[node] = IF sequence > @ THEN sequence ELSE @]',
    '                     !.bitmap[node] = @ \\cup {sequence}]')]),
 ("L4", "GarudaNetLifecycle_3", "Rekey slot written below the response threshold",
  [('     /\\ Cardinality(protocol.responses) >= Threshold\n     /\\ persistence.journalHead < MaxJournal\n     /\\ protocol\' = [protocol EXCEPT !.phase = "SlotWritten"]',
    '     /\\ persistence.journalHead < MaxJournal\n     /\\ protocol\' = [protocol EXCEPT !.phase = "SlotWritten"]')]),
 ("L5", "GarudaNetLifecycle_3", "Rekey commit without erasing the old generation",
  [('     /\\ protocol.phase = "OldKeysErased"\n     /\\ record.status = "KeysErased"',
    '     /\\ protocol.phase \\in {"CounterAdvanced", "OldKeysErased"}\n     /\\ record.status \\in {"RekeyPrepared", "KeysErased"}')]),
 ("L6", "GarudaNetLifecycle_3", "Pending generation equal to the active generation",
  [('!.pendingGeneration = protocol.activeGeneration + 1,', '!.pendingGeneration = protocol.activeGeneration,')]),
 ("L7", "GarudaNetLifecycle_3", "Revocation does not clear the pending roster",
  [('                                   !.pendingRoster = @ \\ {node},\n', '')]),
 ("L8", "GarudaNetLifecycle_3", "Rekey commit does not advance the journal head",
  [('                          !.activeSlot = target,\n                          !.journalHead = record.journal]\n     /\\ UNCHANGED <<update, network>>',
    '                          !.activeSlot = target]\n     /\\ UNCHANGED <<update, network>>')]),
 ("L9", "GarudaNetLifecycle_3", "Update slot written from an incomplete image",
  [('     /\\ update.manifestAuthorized\n     /\\ update.imageComplete\n     /\\ persistence.journalHead < MaxJournal', '     /\\ update.manifestAuthorized\n     /\\ persistence.journalHead < MaxJournal')]),
 ("L10", "GarudaNetLifecycle_3", "Old image overwritten when the update slot is written",
  [('     /\\ update\' = [update EXCEPT !.phase = "ImageWritten"]', '     /\\ update\' = [update EXCEPT !.phase = "ImageWritten", !.oldImageBootable = FALSE]')]),
 ("L11", "GarudaNetLifecycle_3", "Version floors raised while the old image keeps running",
  [('     /\\ protocol\' = [protocol EXCEPT !.operational = FALSE,\n                                      !.resumePhase = protocol.phase]\n     /\\ persistence\' = [persistence EXCEPT\n                          !.slots[target].status = "UpdateReady"]',
    '     /\\ protocol\' = [protocol EXCEPT !.resumePhase = protocol.phase]\n     /\\ persistence\' = [persistence EXCEPT\n                          !.slots[target].status = "UpdateReady"]')]),
 ("L12", "GarudaNetLifecycle_3", "Firmware downgrade may be staged",
  [('  /\\ firmware >= update.bootFirmware\n', '')]),
 ("L13", "GarudaNetLifecycle_3", "Boot from the old slot below the hardware epoch counter",
  [('     /\\ active.status = "Active"\n     /\\ active.epoch = persistence.hwCounter\n', '     /\\ active.status = "Active"\n')]),
 ("L14", "GarudaNetLifecycle_3", "No strong fairness on recovery steps",
  [('        /\\ SF_vars(RecoveryStep)\n', '')]),
 ("L15", "GarudaNetLifecycle_3", "Crash after counter advance fails closed (no roll-forward)",
  [('     /\\ protocol.resumePhase \\in {"CounterAdvanced", "OldKeysErased"}', '     /\\ protocol.resumePhase \\in {"OldKeysErased"}')]),
]

def run_tlc(tag, text, profile, props=None, extra_invariants=()):
    d = os.path.join(SCRATCH, "tla", tag); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "GarudaNetLifecycle.tla"), "w").write(text)
    c = cfg(profile)
    if extra_invariants:
        c = c.replace("INVARIANTS\n", "INVARIANTS\n  " + "\n  ".join(extra_invariants) + "\n")
    if props is not None:
        head, _, tail = c.partition("PROPERTIES\n")
        rest = tail.split("\n\n", 1)[1] if "\n\n" in tail else ""
        c = head + "PROPERTIES\n  " + "\n  ".join(props) + "\n\n" + rest
    open(os.path.join(d, "m.cfg"), "w").write(c)
    t0 = time.time()
    p = subprocess.run(["java", "-XX:+UseParallelGC", "-cp", JAR, "tlc2.TLC", "-workers", "auto", "-metadir",
                        os.path.join(d, "states"), "-config", "m.cfg", "GarudaNetLifecycle.tla"],
                       cwd=d, capture_output=True, text=True, timeout=1800)
    log = p.stdout + p.stderr
    open(os.path.join(d, "tlc.log"), "w").write(log)
    inv = re.findall(r"Invariant (\w+) is violated", log)
    temporal = "Temporal properties were violated" in log
    clean = "Model checking completed. No error has been found." in log
    m = re.search(r"(\d+) states generated, (\d+) distinct states found", log)
    violated_props = []
    if temporal and props is None:
        for prop in LIVENESS:
            sub = run_tlc(tag + "-" + prop, text, profile, props=[prop])
            if sub["temporal_violation"]:
                violated_props.append(prop)
    return {"clean": clean, "violated_invariant": inv[0] if inv else None, "temporal_violation": temporal,
            "violated_liveness": violated_props,
            "states_generated": int(m.group(1)) if m else None, "distinct_states": int(m.group(2)) if m else None,
            "seconds": round(time.time() - t0, 1)}

def mutate(src, edits, tag):
    out = src
    for old, new in edits:
        assert out.count(old) == 1, f"{tag}: pattern must match exactly once (found {out.count(old)})"
        out = out.replace(old, new)
    return out

def diff(a, b, name):
    return "".join(difflib.unified_diff(a.splitlines(True), b.splitlines(True), f"a/{name}", f"b/{name}", n=1))

results = {"tla": [], "tamarin": []}
src = open(TLA).read()
for profile in ("GarudaNetLifecycle_3", "GarudaNetReplay_3"):
    r = run_tlc(f"baseline-{profile}", src, profile)
    results["tla"].append({"id": f"baseline:{profile}", "profile": profile, "description": "unmodified model", **r})
    print("baseline", profile, r, flush=True)
diffs = []
for mid, profile, desc, edits in TLA_MUTANTS:
    mutant = mutate(src, edits, mid)
    r = run_tlc(mid, mutant, profile)
    results["tla"].append({"id": mid, "profile": profile, "description": desc, **r})
    diffs.append(f"### {mid}: {desc} ({profile})\n" + diff(src, mutant, "GarudaNetLifecycle.tla"))
    print(mid, desc, r, flush=True)

# ---------------- proposed strengthening: make the booted epoch observable ----------------
STRENGTHEN = [
 ("  \\*          activeSlot: Str, journalHead: Int, hwCounter: Int,\n  \\*          counterHistory: Set(Int) };",
  "  \\*          activeSlot: Str, journalHead: Int, hwCounter: Int,\n  \\*          counterHistory: Set(Int), bootEpoch: Int, bootFloor: Int };"),
 ("  /\\ persistence.counterHistory \\subseteq Epochs\n",
  "  /\\ persistence.counterHistory \\subseteq Epochs\n  /\\ persistence.bootEpoch \\in Epochs\n  /\\ persistence.bootFloor \\in Epochs\n"),
 ("                     hwCounter |-> 0, counterHistory |-> {0}]",
  "                     hwCounter |-> 0, counterHistory |-> {0},\n                     bootEpoch |-> 0, bootFloor |-> 0]"),
 ("     /\\ update' = [update EXCEPT !.bootFirmware = active.firmware,\n                                    !.bootConfig = active.config]\n     /\\ UNCHANGED <<replay, persistence, network>>",
  "     /\\ update' = [update EXCEPT !.bootFirmware = active.firmware,\n                                    !.bootConfig = active.config]\n     /\\ persistence' = [persistence EXCEPT !.bootEpoch = active.epoch,\n                                             !.bootFloor = persistence.hwCounter]\n     /\\ UNCHANGED <<replay, network>>"),
 ("                         protocol.erasedGenerations]\n     /\\ UNCHANGED <<replay, persistence, update, network>>\n\nJoinActions",
  "                         protocol.erasedGenerations]\n     /\\ persistence' = [persistence EXCEPT !.bootEpoch = target.epoch,\n                                             !.bootFloor = persistence.hwCounter]\n     /\\ UNCHANGED <<replay, update, network>>\n\nJoinActions"),
 ("DisruptionSafeUpdate == update.oldImageBootable \\/ update.phase = \"Installed\"\n",
  "DisruptionSafeUpdate == update.oldImageBootable \\/ update.phase = \"Installed\"\n\nNoBootBelowEpochCounter == persistence.bootEpoch >= persistence.bootFloor\n"),
]
strong = mutate(src, STRENGTHEN, "S")
r = run_tlc("S-baseline", strong, "GarudaNetLifecycle_3", extra_invariants=["NoBootBelowEpochCounter"])
results["tla"].append({"id": "S0", "profile": "GarudaNetLifecycle_3", "description": "strengthened model (boot epoch observable), unmodified guards", **r})
print("S0", r, flush=True)
l13 = [m for m in TLA_MUTANTS if m[0] == "L13"][0]
r = run_tlc("S-L13", mutate(strong, l13[3], "S-L13"), "GarudaNetLifecycle_3", extra_invariants=["NoBootBelowEpochCounter"])
results["tla"].append({"id": "S13", "profile": "GarudaNetLifecycle_3", "description": "strengthened model with mutant L13", **r})
print("S13", r, flush=True)
diffs.append("### S: proposed strengthening (boot epoch observable and NoBootBelowEpochCounter)\n" + diff(src, strong, "GarudaNetLifecycle.tla"))

# ---------------- Tamarin ----------------
TAM = {"main": "security/model/garudanet.spthy", "adv": "security/model/garudanet_adversarial.spthy",
       "rekey": "security/model/garudanet_rekey.spthy"}
TAM_MUTANTS = [
 ("T1", "main", "Sensor does not verify the gateway transcript signature",
  [('      Eq(verify(gateway_transcript_sig, transcript, gateway_pk), true),\n      EphemeralKeyErased(sensor_nonce),', '      EphemeralKeyErased(sensor_nonce),')],
  ["sensor_authenticates_gateway", "sensor_session_keys_are_secret"]),
 ("T2", "main", "Gateway does not verify the sensor confirmation signature",
  [('  --[ Eq(verify(sensor_confirmation_sig, confirmation, sensor_pk), true),\n      Eq(sdec(encrypted_finished, uplink_key),', '  --[ Eq(sdec(encrypted_finished, uplink_key),')],
  ["gateway_authenticates_sensor", "gateway_session_keys_are_secret"]),
 ("T3", "main", "Gateway accepts any proposed suite",
  [("    m1 = <'M1', sensor_cert, sensor_cert_sig, ephemeral_pk,\n          sensor_nonce, 'suite-0001'>\n    parameters = <'parameters', 'cluster-1', 'threshold-22',\n                  'dimensions-4', 'suite-0001'>\n    kem_ciphertext = aenc(~shared_secret, ephemeral_pk)",
    "    m1 = <'M1', sensor_cert, sensor_cert_sig, ephemeral_pk,\n          sensor_nonce, proposed_suite>\n    parameters = <'parameters', 'cluster-1', 'threshold-22',\n                  'dimensions-4', 'suite-0001'>\n    kem_ciphertext = aenc(~shared_secret, ephemeral_pk)"),
   ("      GatewayAcceptedSuite(sensor_nonce, 'suite-0001'),\n      GatewaySentM2(sensor_nonce, transcript, uplink_key, downlink_key) ]->",
    "      GatewayAcceptedSuite(sensor_nonce, proposed_suite),\n      GatewaySentM2(sensor_nonce, transcript, uplink_key, downlink_key) ]->")],
  ["accepted_suite_is_normative"]),
 ("T4", "main", "Erasure is not modelled as final (restriction removed)",
  [('restriction NoRevealAfterErasure:\n  "All sensor_nonce #erased #revealed.\n     EphemeralKeyErased(sensor_nonce)@erased\n   & EphemeralKeyReveal(sensor_nonce)@revealed\n   ==> #revealed < #erased"\n', '')],
  ["no_ephemeral_key_reveal_during_m3_m4"]),
 ("T5", "adv", "Revocation does not consume the sensor admission",
  [('rule RevokeSensorCredential:\n  [ SensorAdmission(sensor_cert) ]\n  --[ SensorCredentialRevoked(\'sensor-01\') ]->\n  [ !SensorRevoked(sensor_cert) ]',
    'rule RevokeSensorCredential:\n  [ SensorAdmission(sensor_cert) ]\n  --[ SensorCredentialRevoked(\'sensor-01\') ]->\n  [ !SensorRevoked(sensor_cert), SensorAdmission(sensor_cert) ]')],
  ["revoked_sensor_cannot_be_accepted_after_revocation"]),
 ("T6", "rekey", "Sensor does not verify the gateway rekey signature",
  [('  --[ Eq(verify(gateway_rekey_sig, rekey_transcript,\n                pk(gateway_sk)), true),\n      Eq(sdec(encrypted_gateway_finished, new_downlink),',
    '  --[ Eq(sdec(encrypted_gateway_finished, new_downlink),')],
  ["sensor_authenticates_rekeyed_gateway", "sensor_post_compromise_rekey_keys_are_secret"]),
]
tdiffs = []
for mid, theory, desc, edits, lemmas in TAM_MUTANTS:
    base = open(os.path.join(REPO, TAM[theory])).read()
    mutant = mutate(base, edits, mid)
    d = os.path.join(SCRATCH, "tamarin", mid); os.makedirs(d, exist_ok=True)
    path = os.path.join(d, os.path.basename(TAM[theory])); open(path, "w").write(mutant)
    t0 = time.time()
    cmd = ["tamarin-prover"] + [f"--prove={l}" for l in lemmas] + [path]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=1500)
        log = p.stdout
    except subprocess.TimeoutExpired as e:
        log = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
        log += "\nTIMEOUT"
    open(os.path.join(d, "tamarin.log"), "w").write(log)
    status = {}
    for l in lemmas:
        m = re.search(rf"^\s*{l} \((?:all-traces|exists-trace)\): (.*)$", log, re.M)
        status[l] = m.group(1).strip() if m else "no result"
    r = {"id": mid, "theory": os.path.basename(TAM[theory]), "description": desc, "lemmas": status,
         "seconds": round(time.time() - t0, 1)}
    results["tamarin"].append(r)
    tdiffs.append(f"### {mid}: {desc} ({os.path.basename(TAM[theory])})\n" + diff(base, mutant, os.path.basename(TAM[theory])))
    print(mid, desc, status, r["seconds"], flush=True)

json.dump(results, open(OUT, "w"), indent=2)
open(os.path.join(os.path.dirname(OUT), "mutants.diff"), "w").write("\n".join(diffs + tdiffs))
print("wrote", OUT)
