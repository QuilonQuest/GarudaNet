//! Evidence probe for the GarudaNet article (revision 2).
//!
//! Links the `garudanet` backend crate by path and writes raw timing samples
//! (nanoseconds) and exact wire sizes as JSON on stdout. Statistics are
//! computed afterwards by `paper/scripts/make_evidence.py`, so no summary
//! number is produced here. Build with `cargo run --release`.

use std::collections::{BTreeMap, BTreeSet};
use std::time::Instant;

use garudanet::{
    NodeId, Seed,
    aggregation::{MaskingNode, RecoveryShares, Submission, unmask},
    crypto::hash,
    demo::run_gateway_demo_with_readings,
    join::{DeviceRole, JoinParameters},
    pqc::{
        MlDsa44Identity, MlDsa65Identity, MlDsa65Verifier, MlKem512Decapsulator,
        ml_kem_512_encapsulate,
    },
    pqc_join::{SensorJoin, gateway_accept_request, issue_ml_dsa_certificate},
    protocol::{Aggregator, AttestationSigner, AttestationVerifier},
    research::{CoapDatagram, CompactEnvelope, ProtectedObject},
    shamir::{reconstruct, split},
};
use serde_json::{Value, json};

/// Cheap keyed-hash signer so that dropout-recovery timings exclude ML-DSA.
struct HashSigner;
impl AttestationSigner for HashSigner {
    fn sign(&self, message: &[u8]) -> Vec<u8> {
        hash(&[b"probe-signer", message]).to_vec()
    }
}

fn time<T>(reps: usize, mut f: impl FnMut() -> T) -> Vec<u64> {
    let mut out = Vec::with_capacity(reps);
    for _ in 0..reps {
        let s = Instant::now();
        let v = f();
        out.push(s.elapsed().as_nanos() as u64);
        std::hint::black_box(v);
    }
    out
}

fn complete_graph(n: usize) -> (Vec<NodeId>, Vec<Seed>, Vec<MaskingNode>, BTreeMap<(NodeId, NodeId), Seed>) {
    let ids: Vec<NodeId> = (1..=n as NodeId).collect();
    let seeds: Vec<Seed> = ids.iter().map(|id| [*id as u8; 32]).collect();
    let mut nodes: Vec<MaskingNode> = ids
        .iter()
        .enumerate()
        .map(|(i, id)| MaskingNode { id: *id, self_seed: seeds[i], pairwise: BTreeMap::new() })
        .collect();
    let mut edges = BTreeMap::new();
    for l in 0..n {
        for r in (l + 1)..n {
            let seed = [((l * 31 + r * 17 + 1) & 0xff) as u8; 32];
            nodes[l].pairwise.insert(ids[r], seed);
            nodes[r].pairwise.insert(ids[l], seed);
            edges.insert((ids[l], ids[r]), seed);
        }
    }
    (ids, seeds, nodes, edges)
}

fn main() {
    let mut samples: BTreeMap<String, Value> = BTreeMap::new();

    // ---------------- join: exact wire sizes ----------------
    let pa = MlDsa65Identity::generate();
    let pa_v = MlDsa65Verifier::from_signing_key(&pa);
    let gw = MlDsa65Identity::generate();
    let gw_cert = issue_ml_dsa_certificate(100, DeviceRole::Gateway, 0, 10_000, &gw, &pa);
    let sensor = MlDsa44Identity::generate();
    let s_cert = issue_ml_dsa_certificate(1, DeviceRole::Sensor, 0, 10_000, &sensor, &pa);
    let params = JoinParameters { cluster: Default::default(), suite_id: 0x01 };
    let revoked = BTreeSet::new();
    let (sj, m1) = SensorJoin::begin(s_cert.clone(), 1, [7; 32]).unwrap();
    let (gp, m2) = gateway_accept_request(&m1, 1, &revoked, &pa_v, &gw_cert, &gw, params.clone()).unwrap();
    let (sp, m3) = sj.handle_response(&m2, 1, &revoked, &pa_v, &sensor).unwrap();
    let erased_before_m4 = sp.ephemeral_kem_key_erased();
    let (ge, m4) = gp.handle_confirmation(&m3).unwrap();
    let _k = sp.handle_roster_ack(&m4).unwrap();

    // aborted join erases the ephemeral key
    let (aborted, _m1) = SensorJoin::begin(s_cert.clone(), 1, [8; 32]).unwrap();
    let abort_ok = aborted.abort().is_ok();
    // single-use decapsulation key
    let mut once = MlKem512Decapsulator::generate();
    let once_pk = once.public_key_bytes().unwrap();
    let (once_ct, _) = ml_kem_512_encapsulate(&once_pk).unwrap();
    let first = once.decapsulate_and_erase(&once_ct).is_ok();
    let second_rejected = once.decapsulate_and_erase(&once_ct).is_err();
    let pk_after_erase_rejected = once.public_key_bytes().is_err();

    let msg = [0x5a_u8; 128];
    let sig44 = sensor.sign(&msg);
    let sig65 = gw.sign(&msg);
    let env4 = CompactEnvelope { profile_version: 1, kind: 9, node: 1, epoch: 7, sequence: 42,
        payload: [21u32, 55, 19, 48].iter().flat_map(|v| v.to_le_bytes()).collect() };
    let cbor = env4.encode_canonical();
    let coap = CoapDatagram { message_id: 7, token: [1, 2, 3, 4], object: cbor.clone() }.encode();
    let key = [0x11u8; 16];
    let prot = ProtectedObject::seal(&env4, &key).unwrap();
    let sizes = json!({
        "m1": m1.len(), "m2": m2.len(), "m3": m3.len(), "m4": m4.len(),
        "join_total": m1.len() + m2.len() + m3.len() + m4.len(),
        "sensor_cert": s_cert.encode().unwrap().len(),
        "gateway_cert": gw_cert.encode().unwrap().len(),
        "kem_ct": ge.evidence.kem_ciphertext_bytes,
        "kem_pk": once_pk.len(),
        "mldsa44_pk": sensor.public_key_bytes().len(), "mldsa44_sig": sig44.len(),
        "mldsa65_pk": gw.public_key_bytes().len(), "mldsa65_sig": sig65.len(),
        "cbor_d4": cbor.len(), "coap_d4": coap.len(),
        "protected_d4": prot.ciphertext.len() + 6,
        "json_d4": serde_json::to_vec(&env4).unwrap().len(),
    });
    let lifecycle = json!({
        "ephemeral_key_erased_before_m4": erased_before_m4,
        "aborted_join_erases_key": abort_ok,
        "first_decapsulation_ok": first,
        "second_decapsulation_rejected": second_rejected,
        "public_key_after_erase_rejected": pk_after_erase_rejected,
    });

    // ---------------- primitive timings ----------------
    let reps = 1000;
    samples.insert("ml_kem_512_keygen".into(), json!(time(reps, MlKem512Decapsulator::generate)));
    let dec = MlKem512Decapsulator::generate();
    let pk = dec.public_key_bytes().unwrap();
    samples.insert("ml_kem_512_encaps".into(), json!(time(reps, || ml_kem_512_encapsulate(&pk).unwrap())));
    // decapsulate-and-erase is single use: key generation and encapsulation happen outside the timer
    let mut t = Vec::with_capacity(reps);
    for _ in 0..reps {
        let mut d = MlKem512Decapsulator::generate();
        let dpk = d.public_key_bytes().unwrap();
        let (ct, _) = ml_kem_512_encapsulate(&dpk).unwrap();
        let s = Instant::now();
        let ss = d.decapsulate_and_erase(&ct).unwrap();
        t.push(s.elapsed().as_nanos() as u64);
        std::hint::black_box(ss);
        assert!(d.is_erased());
    }
    samples.insert("ml_kem_512_decaps_and_erase".into(), json!(t));
    // Signing uses rejection sampling: vary the message so the timing averages over
    // the number of rejection iterations rather than fixing one path for one key.
    let mut ctr = 0u64;
    let mut next_msg = move || { ctr += 1; let mut m = [0x5a_u8; 128]; m[..8].copy_from_slice(&ctr.to_le_bytes()); m };
    samples.insert("ml_dsa_44_sign".into(), json!(time(reps, || sensor.sign(&next_msg()))));
    let ver44 = sensor.verifier();
    samples.insert("ml_dsa_44_verify".into(), json!(time(reps, || assert!(ver44.verify(&msg, &sig44)))));
    samples.insert("ml_dsa_65_sign".into(), json!(time(reps, || gw.sign(&next_msg()))));
    let ver65 = gw.verifier();
    samples.insert("ml_dsa_65_verify".into(), json!(time(reps, || assert!(ver65.verify(&msg, &sig65)))));
    samples.insert("ascon_protected_seal".into(), json!(time(reps, || ProtectedObject::seal(&env4, &key).unwrap())));
    samples.insert("full_join_m1_m4".into(), json!(time(300, || {
        let (sj, m1) = SensorJoin::begin(s_cert.clone(), 1, [7; 32]).unwrap();
        let (gp, m2) = gateway_accept_request(&m1, 1, &revoked, &pa_v, &gw_cert, &gw, params.clone()).unwrap();
        let (sp, m3) = sj.handle_response(&m2, 1, &revoked, &pa_v, &sensor).unwrap();
        let (_ge, m4) = gp.handle_confirmation(&m3).unwrap();
        sp.handle_roster_ack(&m4).unwrap()
    })));

    // ---------------- Shamir at the normative profile ----------------
    let secret: Seed = [0x42; 32];
    let random = vec![0x33u8; 21 * 32];
    samples.insert("shamir_split_t22_n32".into(), json!(time(reps, || split(&secret, 22, 32, &random).unwrap())));
    let shares = split(&secret, 22, 32, &random).unwrap();
    assert_eq!(reconstruct(&shares[..22], 22).unwrap(), secret);
    samples.insert("shamir_reconstruct_t22".into(), json!(time(reps, || reconstruct(&shares[..22], 22).unwrap())));

    // ---------------- masking round, complete graph, d = 4 ----------------
    let mut mask = BTreeMap::new();
    for n in [5usize, 8, 16, 24, 32, 48, 64] {
        let (ids, seeds, nodes, _edges) = complete_graph(n);
        let readings: Vec<Vec<u32>> = (0..n).map(|i| vec![i as u32 + 1, 2, 3, 4]).collect();
        let expected = vec![(n * (n + 1) / 2) as u32, (n * 2) as u32, (n * 3) as u32, (n * 4) as u32];
        let self_seeds: BTreeMap<NodeId, Seed> = ids.iter().copied().zip(seeds.iter().copied()).collect();
        let mut exact = true;
        let t = time(200, || {
            let subs: Vec<Submission> = nodes.iter().zip(&readings).map(|(nd, r)| nd.mask(7, r)).collect();
            let agg = unmask(7, &subs, 4, &self_seeds, &BTreeMap::new()).unwrap();
            exact &= agg == expected;
        });
        mask.insert(n.to_string(), json!({"edges": n * (n - 1) / 2, "seed_bytes": n * (n - 1) / 2 * 32, "exact": exact, "ns": t}));
    }

    // ---------------- dropout recovery at n = 32, t = 22, d = 4 ----------------
    let mut dropout = BTreeMap::new();
    let (n, th) = (32usize, 22usize);
    let (ids, seeds, nodes, edges) = complete_graph(n);
    let readings: Vec<Vec<u32>> = (0..n).map(|i| vec![i as u32 + 1, 2, 3, 4]).collect();
    let rnd = vec![0x71u8; (th - 1) * 32];
    for d in [0usize, 2, 5, 10] {
        let survivors: Vec<NodeId> = ids[..n - d].to_vec();
        let dropped: Vec<NodeId> = ids[n - d..].to_vec();
        let subs: Vec<Submission> = survivors.iter().map(|id| nodes[(*id - 1) as usize].mask(9, &readings[(*id - 1) as usize])).collect();
        let mut rec = RecoveryShares::default();
        for id in &survivors {
            let sh = split(&seeds[(*id - 1) as usize], th as u8, n as u8, &rnd).unwrap();
            rec.survivor_self.insert(*id, sh[..th].to_vec());
        }
        for s in &survivors {
            for dd in &dropped {
                let e = edges[&(*s.min(dd), *s.max(dd))];
                let sh = split(&e, th as u8, n as u8, &rnd).unwrap();
                rec.dropout_pairwise.insert((*s, *dd), sh[..th].to_vec());
            }
        }
        let share_count = (rec.survivor_self.len() + rec.dropout_pairwise.len()) * th;
        let expected: Vec<u32> = (0..4).map(|k| survivors.iter().map(|id| readings[(*id - 1) as usize][k]).sum()).collect();
        let reps_d = 100;
        let mut t = Vec::with_capacity(reps_d);
        let mut exact = true;
        for r in 0..reps_d {
            let mut agg = Aggregator::new(ids.clone(), th, 4, [0; 32]).unwrap();
            agg.advertise(9 + r as u32).unwrap();
            // submissions are bound to epoch 9; re-mask for the advertised epoch
            let epoch = 9 + r as u32;
            let subs_e: Vec<Submission> = if r == 0 { subs.clone() } else {
                survivors.iter().map(|id| nodes[(*id - 1) as usize].mask(epoch, &readings[(*id - 1) as usize])).collect()
            };
            for s in &subs_e { agg.submit(s.clone()).unwrap(); }
            agg.freeze_roster(&HashSigner).unwrap();
            let shares = rec.clone();
            let s = Instant::now();
            let (att, _acc) = agg.finalize_from_shares(shares, &HashSigner).unwrap();
            t.push(s.elapsed().as_nanos() as u64);
            exact &= att.aggregate == expected;
        }
        dropout.insert(d.to_string(), json!({
            "survivors": survivors.len(), "edges_recovered": survivors.len() * d,
            "shares": share_count, "share_bytes": share_count * 33, "exact": exact, "ns": t }));
    }

    // ---------------- full post-quantum transaction ----------------
    let mut txn = BTreeMap::new();
    for n in [2usize, 5, 8, 16, 32, 48, 63] {
        let readings: Vec<Vec<u32>> = (0..n).map(|i| vec![20 + i as u32, 50 + i as u32]).collect();
        let exp0: u32 = readings.iter().map(|r| r[0]).sum();
        let mut ok = true;
        let mut frame = 0usize;
        let t = time(30, || {
            let r = run_gateway_demo_with_readings(readings.clone()).unwrap();
            ok &= r.aggregate[0] == exp0 && r.witness_count == n && r.tamper_rejected && r.replay_rejected;
            frame = r.encrypted_frame_bytes[0];
        });
        txn.insert(n.to_string(), json!({"correct": ok, "frame_bytes_d2": frame, "ns": t}));
    }

    let out = json!({
        "probe_version": 2,
        "sizes": sizes,
        "ephemeral_key_lifecycle": lifecycle,
        "samples_ns": samples,
        "mask_round_d4": mask,
        "dropout_recovery_n32_t22_d4": dropout,
        "transaction": txn,
    });
    println!("{}", serde_json::to_string(&out).unwrap());
}
