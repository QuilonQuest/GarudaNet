use std::collections::BTreeSet;
use std::time::Instant;
use garudanet::{
    join::{DeviceRole, JoinParameters},
    pqc::{MlDsa44Identity, MlDsa65Identity, MlDsa65Verifier, MlKem512Decapsulator, ml_kem_512_encapsulate},
    pqc_join::{SensorJoin, gateway_accept_request, issue_ml_dsa_certificate},
    protocol::{AttestationSigner, AttestationVerifier},
    demo::run_gateway_demo_with_readings,
    research::{CompactEnvelope, ProtectedObject, CoapDatagram},
};

fn stats(mut v: Vec<u128>) -> (u128, u128, u128) {
    v.sort_unstable();
    let n = v.len();
    (v[(n - 1) / 2], v[(n - 1) * 95 / 100], v[n - 1])
}

fn main() {
    // --- Join object sizes (exact wire bytes) ---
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
    let (ge, m4) = gp.handle_confirmation(&m3).unwrap();
    let _k = sp.handle_roster_ack(&m4).unwrap();
    println!("JOIN m1={} m2={} m3={} m4={} total={} sensor_cert={} gateway_cert={} kem_ct={}",
        m1.len(), m2.len(), m3.len(), m4.len(), m1.len()+m2.len()+m3.len()+m4.len(),
        s_cert.encode().unwrap().len(), gw_cert.encode().unwrap().len(), ge.evidence.kem_ciphertext_bytes);

    // --- Host primitive timings (microseconds), 200 iterations ---
    let iters = 200;
    let mut t = Vec::new();
    for _ in 0..iters { let s = Instant::now(); let _ = MlKem512Decapsulator::generate(); t.push(s.elapsed().as_nanos()); }
    println!("TIMING ml_kem_512_keygen_ns med/p95/max = {:?}", stats(t));
    let dec = MlKem512Decapsulator::generate(); let pk = dec.public_key_bytes();
    let mut t = Vec::new();
    for _ in 0..iters { let s = Instant::now(); let _ = ml_kem_512_encapsulate(&pk).unwrap(); t.push(s.elapsed().as_nanos()); }
    println!("TIMING ml_kem_512_encaps_ns med/p95/max = {:?}", stats(t));
    let (ct, _) = ml_kem_512_encapsulate(&pk).unwrap();
    let mut t = Vec::new();
    for _ in 0..iters { let s = Instant::now(); let _ = dec.decapsulate(&ct).unwrap(); t.push(s.elapsed().as_nanos()); }
    println!("TIMING ml_kem_512_decaps_ns med/p95/max = {:?}", stats(t));
    let msg = [0x5a_u8; 128];
    let mut t = Vec::new();
    for _ in 0..iters { let s = Instant::now(); let _ = sensor.sign(&msg); t.push(s.elapsed().as_nanos()); }
    println!("TIMING ml_dsa_44_sign_ns med/p95/max = {:?}", stats(t));
    let sig = sensor.sign(&msg); let ver = sensor.verifier();
    let mut t = Vec::new();
    for _ in 0..iters { let s = Instant::now(); assert!(ver.verify(&msg, &sig)); t.push(s.elapsed().as_nanos()); }
    println!("TIMING ml_dsa_44_verify_ns med/p95/max = {:?}  sig_bytes={}", stats(t), sig.len());
    let mut t = Vec::new();
    for _ in 0..iters { let s = Instant::now(); let _ = gw.sign(&msg); t.push(s.elapsed().as_nanos()); }
    println!("TIMING ml_dsa_65_sign_ns med/p95/max = {:?}", stats(t));
    let sig65 = gw.sign(&msg); let ver65 = gw.verifier();
    let mut t = Vec::new();
    for _ in 0..iters { let s = Instant::now(); assert!(ver65.verify(&msg, &sig65)); t.push(s.elapsed().as_nanos()); }
    println!("TIMING ml_dsa_65_verify_ns med/p95/max = {:?}  sig_bytes={}", stats(t), sig65.len());
    let mut t = Vec::new();
    for _ in 0..iters {
        let s = Instant::now();
        let (sj, m1) = SensorJoin::begin(s_cert.clone(), 1, [7; 32]).unwrap();
        let (gp, m2) = gateway_accept_request(&m1, 1, &revoked, &pa_v, &gw_cert, &gw, params.clone()).unwrap();
        let (sp, m3) = sj.handle_response(&m2, 1, &revoked, &pa_v, &sensor).unwrap();
        let (_ge, m4) = gp.handle_confirmation(&m3).unwrap();
        let _k = sp.handle_roster_ack(&m4).unwrap();
        t.push(s.elapsed().as_nanos());
    }
    println!("TIMING full_join_m1_m4_ns med/p95/max = {:?}", stats(t));
    let key = [0x11u8; 16];
    let env = CompactEnvelope { profile_version: 1, kind: 9, node: 1, epoch: 7, sequence: 42, payload: vec![0u8; 16] };
    let mut t = Vec::new();
    for _ in 0..iters { let s = Instant::now(); let _ = ProtectedObject::seal(&env, &key).unwrap(); t.push(s.elapsed().as_nanos()); }
    println!("TIMING ascon_protected_object_seal_ns med/p95/max = {:?}", stats(t));
    let coap = CoapDatagram { message_id: 7, token: [1,2,3,4], object: env.encode_canonical() }.encode();
    println!("WIRE cbor={} coap={} json={}", env.encode_canonical().len(), coap.len(), serde_json::to_vec(&env).unwrap().len());

    // --- Full transaction time vs number of sensors (real PQ joins, Ascon frames, witnesses, rekey) ---
    for n in [2usize, 5, 8, 16, 32, 48, 63] {
        let readings: Vec<Vec<u32>> = (0..n).map(|i| vec![20 + i as u32, 50 + i as u32]).collect();
        let reps = if n >= 32 { 5 } else { 10 };
        let mut t = Vec::new();
        let mut frame = 0; let mut sum_ok = true;
        for _ in 0..reps {
            let s = Instant::now();
            let r = run_gateway_demo_with_readings(readings.clone()).unwrap();
            t.push(s.elapsed().as_nanos());
            frame = r.encrypted_frame_bytes[0];
            let exp0: u32 = readings.iter().map(|r| r[0]).sum();
            sum_ok &= r.aggregate[0] == exp0 && r.witness_count == n;
        }
        let (med, p95, max) = stats(t);
        println!("TXN n={} med_ms={:.2} p95_ms={:.2} max_ms={:.2} frame_bytes={} correct={}", n, med as f64/1e6, p95 as f64/1e6, max as f64/1e6, frame, sum_ok);
    }
}
