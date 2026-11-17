//! Evidence probe for the GarudaNet article (revision 4).
//!
//! Links the `garudanet` backend crate and the `garudanet-core` crate by path
//! and writes raw timing samples (nanoseconds) and exact wire sizes as JSON on
//! stdout. Statistics are computed afterwards by
//! `paper/scripts/make_evidence.py`, so no summary number is produced here.
//! Build with `cargo run --release`.

use std::collections::{BTreeMap, BTreeSet};
use std::time::Instant;

use garudanet::{
    NodeId, Seed,
    aggregation::{
        OsEntropy, PairwiseRoots, RosterEcho, SecAggNode, ShareDeal, ShareDelivery, Submission,
        SurvivorRoster, UnmaskRelease, collusion_bound, mask_reading, unmask,
    },
    crypto::{hash, os_random},
    demo::run_gateway_demo_with_readings,
    join::{DeviceRole, JoinParameters},
    mask_keys::{MaskKeyConfirm, PeerDirectory, establish_pairwise_roots},
    pqc::{
        MlDsa44Identity, MlDsa65Identity, MlDsa65Verifier, MlKem512Decapsulator,
        ml_kem_512_encapsulate,
    },
    pqc_join::{SensorJoin, gateway_accept_request, issue_ml_dsa_certificate},
    protocol::{Aggregator, AttestationSigner, AttestationVerifier},
    research::{CoapDatagram, CompactEnvelope, ProtectedObject},
    shamir::{commit, reconstruct, reconstruct_verified, split},
};
use serde_json::{Value, json};

/// Cheap keyed-hash signer so that aggregation timings exclude ML-DSA.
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

fn timed<T>(sink: &mut Vec<u64>, f: impl FnOnce() -> T) -> T {
    let s = Instant::now();
    let v = f();
    sink.push(s.elapsed().as_nanos() as u64);
    v
}

fn random_seed() -> Seed {
    let mut seed = [0u8; 32];
    os_random(&mut seed).unwrap();
    seed
}

/// Sensors with fresh random pairwise roots. The ML-KEM establishment of the
/// roots is measured separately below; the per-epoch rounds do not depend on
/// how the roots were agreed.
fn cluster(n: usize, threshold: usize) -> Vec<SecAggNode> {
    let mut edge: BTreeMap<(NodeId, NodeId), Seed> = BTreeMap::new();
    for l in 1..=n as NodeId {
        for r in (l + 1)..=n as NodeId {
            edge.insert((l, r), random_seed());
        }
    }
    (1..=n as NodeId)
        .map(|id| {
            let roots = (1..=n as NodeId)
                .filter(|p| *p != id)
                .map(|p| (p, edge[&(id.min(p), id.max(p))]))
                .collect();
            SecAggNode::new(PairwiseRoots::new(1, 1, id, roots).unwrap(), threshold).unwrap()
        })
        .collect()
}

#[derive(Default)]
struct RoundTimes {
    deal: Vec<u64>,
    receive: Vec<u64>,
    mask: Vec<u64>,
    echo: Vec<u64>,
    release: Vec<u64>,
    verify: Vec<u64>,
    finalize: Vec<u64>,
}

/// One complete aggregation epoch through the aggregator state machine, with
/// the last `dropouts` sensors losing their masked input. Per-sensor steps
/// are timed per sensor; `verify` is the aggregator's check of every released
/// share and `finalize` its reconstruction, unmasking and accumulator.
fn epoch(
    nodes: &mut [SecAggNode],
    aggregator: &mut Aggregator,
    epoch: u32,
    dropouts: usize,
    times: &mut RoundTimes,
) -> (bool, usize, usize) {
    let n = nodes.len();
    let mut rng = OsEntropy;
    aggregator.advertise(epoch).unwrap();
    for node in nodes.iter_mut() {
        let deal = timed(&mut times.deal, || node.deal(epoch, &mut rng).unwrap());
        aggregator.accept_deal(deal).unwrap();
    }
    let participants = aggregator.close_dealing().unwrap();
    let mut expected = vec![0u32; 4];
    for (index, node) in nodes.iter_mut().enumerate() {
        let deliveries = aggregator.deliveries_for(node.id()).unwrap();
        timed(&mut times.receive, || {
            for delivery in &deliveries {
                node.receive_share(delivery).unwrap();
            }
        });
        let reading = [index as u32 + 1, 2, 3, 4];
        let submission = timed(&mut times.mask, || node.mask(&participants, &reading).unwrap());
        if index < n - dropouts {
            aggregator.submit(submission).unwrap();
            for (total, value) in expected.iter_mut().zip(reading) {
                *total += value;
            }
        }
    }
    let roster = aggregator.freeze_roster(&HashSigner).unwrap().roster.clone();
    for node in nodes.iter_mut().take(n - dropouts) {
        let echoes = timed(&mut times.echo, || node.echo(&roster).unwrap());
        aggregator.relay_echoes(node.id(), &echoes).unwrap();
    }
    let mut releases = Vec::new();
    for node in nodes.iter_mut().take(n - dropouts) {
        let echoes = aggregator.echoes_for(node.id());
        releases.push(timed(&mut times.release, || node.release(&roster, &echoes).unwrap()));
    }
    let shares: usize = releases
        .iter()
        .map(|r| r.self_mask_shares.len() + r.recovery_shares.len())
        .sum();
    let release_bytes: usize = releases.iter().map(|r| r.encode().unwrap().len()).sum();
    timed(&mut times.verify, || {
        for release in releases {
            aggregator.accept_release(release).unwrap();
        }
    });
    let (attestation, _) = timed(&mut times.finalize, || aggregator.finalize(&HashSigner).unwrap());
    (attestation.aggregate == expected, shares, release_bytes)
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

    // ---------------- embedded core: fixed join buffers ----------------
    let core = json!({
        "max_join_request_bytes": garudanet_core::MAX_JOIN_REQUEST_BYTES,
        "max_join_response_bytes": garudanet_core::MAX_JOIN_RESPONSE_BYTES,
        "max_join_confirmation_bytes": garudanet_core::MAX_JOIN_CONFIRMATION_BYTES,
        "join_roster_ack_bytes": garudanet_core::JOIN_ROSTER_ACK_BYTES,
        "max_join_fragments": garudanet_core::MAX_JOIN_FRAGMENTS,
        "max_certificate_bytes": garudanet_core::MAX_CERTIFICATE_BYTES,
        "join_object_buffer_bytes": std::mem::size_of::<garudanet_core::JoinObjectBuffer>(),
        "sensor_join_state_bytes": std::mem::size_of::<garudanet_core::SensorJoin<'static>>(),
        "host_m1_fits": m1.len() <= garudanet_core::MAX_JOIN_REQUEST_BYTES,
        "host_m2_fits": m2.len() <= garudanet_core::MAX_JOIN_RESPONSE_BYTES,
        "host_m3_fits": m3.len() <= garudanet_core::MAX_JOIN_CONFIRMATION_BYTES,
        "host_m4_fits": m4.len() == garudanet_core::JOIN_ROSTER_ACK_BYTES,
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
    let secret: Seed = random_seed();
    let mut random = vec![0u8; 21 * 32];
    os_random(&mut random).unwrap();
    samples.insert("shamir_split_t22_n32".into(), json!(time(reps, || split(&secret, 22, 32, &random).unwrap())));
    let shares = split(&secret, 22, 32, &random).unwrap();
    assert_eq!(reconstruct(&shares[..22], 22).unwrap(), secret);
    samples.insert("shamir_reconstruct_t22".into(), json!(time(reps, || reconstruct(&shares[..22], 22).unwrap())));
    let commitments = commit(b"probe", &secret, &shares).unwrap();
    assert_eq!(reconstruct_verified(b"probe", &shares[..22], 22, &commitments).unwrap(), secret);
    samples.insert("shamir_reconstruct_verified_t22".into(),
        json!(time(reps, || reconstruct_verified(b"probe", &shares[..22], 22, &commitments).unwrap())));

    // ---------------- masking arithmetic, complete graph, d = 4 ----------------
    let mut mask = BTreeMap::new();
    for n in [5usize, 8, 16, 24, 32, 48, 64] {
        let ids: Vec<NodeId> = (1..=n as NodeId).collect();
        let participants: BTreeSet<NodeId> = ids.iter().copied().collect();
        let self_seeds: BTreeMap<NodeId, Seed> = ids.iter().map(|id| (*id, random_seed())).collect();
        let mut pair: Vec<BTreeMap<NodeId, Seed>> = vec![BTreeMap::new(); n];
        for l in 0..n {
            for r in (l + 1)..n {
                let seed = random_seed();
                pair[l].insert(ids[r], seed);
                pair[r].insert(ids[l], seed);
            }
        }
        let readings: Vec<Vec<u32>> = (0..n).map(|i| vec![i as u32 + 1, 2, 3, 4]).collect();
        let expected = vec![(n * (n + 1) / 2) as u32, (n * 2) as u32, (n * 3) as u32, (n * 4) as u32];
        let mut exact = true;
        let t = time(200, || {
            let subs: Vec<Submission> = ids.iter().enumerate()
                .map(|(i, id)| mask_reading(*id, 7, &readings[i], &self_seeds[id], &pair[i])).collect();
            let agg = unmask(7, &participants, &subs, 4, &self_seeds, &BTreeMap::new()).unwrap();
            exact &= agg == expected;
        });
        mask.insert(n.to_string(), json!({"edges": n * (n - 1) / 2, "roots_per_sensor_bytes": (n - 1) * 32, "exact": exact, "ns": t}));
    }

    // ---------------- pairwise mask-key establishment ----------------
    let mut setup = BTreeMap::new();
    for (n, reps_n) in [(5usize, 20usize), (8, 20), (16, 10), (32, 6), (64, 3)] {
        let authority = MlDsa65Identity::generate();
        let identities: BTreeMap<u16, MlDsa44Identity> = (1..=n as u16).map(|id| (id, MlDsa44Identity::generate())).collect();
        let certificates: Vec<_> = identities.iter()
            .map(|(id, identity)| issue_ml_dsa_certificate(*id, DeviceRole::Sensor, 0, 10_000, identity, &authority)).collect();
        let certificate_bytes = certificates[0].encode().unwrap().len();
        let directory = PeerDirectory::verified(certificates, 1, &BTreeSet::new(), &authority.verifier()).unwrap();
        let mut bytes = None;
        let mut pairs = 0;
        let t = time(reps_n, || {
            let (roots, b) = establish_pairwise_roots(1, 1, &directory, &identities).unwrap();
            pairs = roots.values().map(|r| r.peers().len()).sum::<usize>() / 2;
            bytes = Some(b);
        });
        let b = bytes.unwrap();
        setup.insert(n.to_string(), json!({
            "pairs": pairs, "adverts": b.adverts, "bundles": b.bundles, "deliveries": b.deliveries,
            "confirmations": b.confirmations, "confirm_bytes": MaskKeyConfirm::ENCODED_BYTES,
            "peer_certificate_bytes": certificate_bytes, "ns": t }));
    }

    // ---------------- per-epoch object sizes ----------------
    let mut epoch_sizes = BTreeMap::new();
    for n in [5usize, 8, 16, 24, 32, 48, 64] {
        let threshold = n * 2 / 3 + 1;
        epoch_sizes.insert(n.to_string(), json!({
            "threshold": threshold, "collusion_bound": collusion_bound(n, threshold),
            "deal": ShareDeal::encoded_len(n), "delivery_each": ShareDelivery::ENCODED_BYTES,
            "echo_each": RosterEcho::ENCODED_BYTES, "release": UnmaskRelease::encoded_len(n),
            "roster": SurvivorRoster::ENCODED_BYTES }));
    }

    // ---------------- aggregation epoch at n = 32, t = 22, d = 4 ----------------
    let (n, th) = (32usize, 22usize);
    let mut nodes = cluster(n, th);
    let mut aggregator = Aggregator::new(1, 1, 1..=n as NodeId, th, 4, [0; 32]).unwrap();
    let mut next_epoch = 0u32;
    let mut dropout = BTreeMap::new();
    let mut rounds = RoundTimes::default();
    for d in [0usize, 2, 5, 10] {
        let mut times = RoundTimes::default();
        let mut exact = true;
        let (mut shares, mut release_bytes) = (0, 0);
        for _ in 0..30 {
            next_epoch += 1;
            let (ok, s, b) = epoch(&mut nodes, &mut aggregator, next_epoch, d, &mut times);
            exact &= ok;
            shares = s;
            release_bytes = b;
        }
        let survivors = n - d;
        dropout.insert(d.to_string(), json!({
            "survivors": survivors, "secrets_reconstructed": survivors + d, "pair_seeds_derived": survivors * d,
            "shares": shares, "release_bytes": release_bytes, "exact": exact,
            "verify_ns": times.verify, "finalize_ns": times.finalize }));
        if d == 0 {
            // Per-sensor round costs are taken from the no-dropout epochs only.
            rounds = times;
        }
    }
    samples.insert("secagg_deal_n32_t22".into(), json!(rounds.deal));
    samples.insert("secagg_receive_31_shares".into(), json!(rounds.receive));
    samples.insert("secagg_mask_n32_d4".into(), json!(rounds.mask));
    samples.insert("secagg_echo_n32".into(), json!(rounds.echo));
    samples.insert("secagg_release_n32".into(), json!(rounds.release));

    // ---------------- full post-quantum transaction ----------------
    // Joins, pairwise mask-key establishment, and three epochs when the roster
    // can lose a sensor: all present, one dropout, the dropout returned.
    let mut txn = BTreeMap::new();
    for (n, reps_n) in [(2usize, 20usize), (5, 20), (8, 20), (16, 10), (32, 6), (48, 4), (63, 3)] {
        let readings: Vec<Vec<u32>> = (0..n).map(|i| vec![20 + i as u32, 50 + i as u32]).collect();
        let exp0: u32 = readings.iter().map(|r| r[0]).sum();
        let last0 = readings[n - 1][0];
        let mut ok = true;
        let (mut frame, mut deal, mut roots, mut epochs) = (0usize, 0usize, 0usize, 1usize);
        let t = time(reps_n, || {
            let r = run_gateway_demo_with_readings(readings.clone()).unwrap();
            ok &= r.aggregate[0] == exp0 && r.witness_count == n && r.tamper_rejected && r.replay_rejected
                && r.forged_share_rejected;
            if let (Some(dropped), Some(rejoined)) = (&r.dropout_epoch_aggregate, &r.rejoined_epoch_aggregate) {
                ok &= dropped[0] == exp0 - last0 && rejoined[0] == exp0;
                epochs = 3;
            }
            frame = r.encrypted_frame_bytes[0];
            deal = r.share_deal_bytes;
            roots = r.pairwise_roots;
        });
        txn.insert(n.to_string(), json!({"correct": ok, "frame_bytes_d2": frame, "share_deal_bytes": deal,
            "pairwise_roots": roots, "epochs": epochs, "ns": t}));
    }

    let out = json!({
        "probe_version": 3,
        "sizes": sizes,
        "core": core,
        "ephemeral_key_lifecycle": lifecycle,
        "samples_ns": samples,
        "mask_round_d4": mask,
        "mask_key_setup": setup,
        "epoch_sizes": epoch_sizes,
        "epoch_n32_t22_d4": dropout,
        "transaction": txn,
    });
    println!("{}", serde_json::to_string(&out).unwrap());
}
