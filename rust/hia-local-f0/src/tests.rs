use super::*;
fn fixture() -> Value {
    serde_json::from_str(include_str!("../tests/session.json")).unwrap()
}
fn key(b: &Value) -> [u8; 32] {
    Sha256::digest(b["session"].to_string().as_bytes()).into()
}
#[test]
fn default_and_runtime_opt_in_are_independent() {
    let b = fixture();
    let raw = b.to_string();
    let k = key(&b);
    assert!(matches!(
        LocalF0::bind(false, &k, raw.as_bytes()),
        Err(Rejected::Disabled)
    ));
    assert_eq!(
        LocalF0::bind(true, &k, raw.as_bytes()).is_ok(),
        cfg!(feature = "trusted-local-f0")
    );
    for flag in [0, 2, u32::MAX] {
        assert_eq!(
            unsafe {
                hia_local_f0_v1(
                    flag,
                    1,
                    k.as_ptr(),
                    32,
                    raw.as_ptr(),
                    raw.len(),
                    std::ptr::null(),
                    0,
                )
            },
            0
        );
    }
}
#[test]
fn no_other_operation() {
    for v in [0, 6, 255, 256, 257, u32::MAX] {
        assert_eq!(Operation::try_from(v), Err(Rejected::Encoding));
    }
}
#[test]
fn canonical_bounded_envelopes() {
    for input in [
        b"".as_slice(),
        br#"{"a":1,"a":2}"#,
        br#"{ "a":1}"#,
        b"[]",
        b"null",
        &[0; 4097],
    ] {
        assert!(matches!(canonical(input), Err(Rejected::Encoding)));
    }
}

#[cfg(feature = "trusted-local-f0")]
mod enabled {
    use super::*;
    fn gate(b: &Value) -> LocalF0 {
        LocalF0::bind(true, &key(b), b.to_string().as_bytes()).unwrap()
    }
    fn check(g: &LocalF0, op: Operation, row: &Value) -> bool {
        g.verify(op, row.to_string().as_bytes()).is_ok()
    }
    fn lease(b: &Value) -> Value {
        json!({"id":format!("lease-{}","d".repeat(32)),"slot":b["session"]["slot"],
               "generation":"1","artifact":b["session"]["artifact"]})
    }
    fn output(b: &Value) -> Value {
        let buffers: Vec<_> = BUFFERS
            .iter()
            .enumerate()
            .map(|(i, (kind, len, pin))| {
                let key = (i + 4).to_string().repeat(32);
                json!({"argument":i,"kind":kind,"byte_length":len,"sha256":pin,"artifact":{
                "id":format!("a-{key}"),"uri":format!("hia://artifacts/{key}"),"sha256":pin}})
            })
            .collect();
        json!({"generation":"1","values":[361],"status":"returned","termination_confirmed":true,
               "artifact":b["session"]["artifact"],"buffers":buffers})
    }
    #[test]
    fn restart_revalidates_the_original_pin() {
        let b = fixture();
        let k = key(&b);
        for _ in 0..3 {
            let g = LocalF0::bind(true, &k, b.to_string().as_bytes()).unwrap();
            assert!(check(&g, Operation::Acquire, &lease(&b)));
            assert!(check(&g, Operation::Invoke, &output(&b)));
            assert!(check(&g, Operation::Release, &released()));
        }
        let mut stale = b.clone();
        stale["session"]["config_sha256"] = json!("9".repeat(64));
        assert!(LocalF0::bind(true, &k, stale.to_string().as_bytes()).is_err());
    }
    #[test]
    fn repinned_out_of_scope_input_is_still_rejected() {
        for path in [
            "/schema",
            "/owner",
            "/native_transition/image_sha256",
            "/session/slot",
            "/session/artifact/sha256",
            "/session/evaluation/uri",
            "/implementation/backend_sha256",
            "/session/installation/native_helpers_sha256",
            "/session/arguments/0/bytes_hex",
            "/session/arguments/1/fill_byte",
            "/session/arguments/2/byte_length",
        ] {
            let mut b = fixture();
            *b.pointer_mut(path).unwrap() = json!("changed");
            assert!(
                LocalF0::bind(true, &key(&b), b.to_string().as_bytes()).is_err(),
                "{path}"
            );
        }
        for extra in [
            "host",
            "file",
            "arguments_override",
            "function",
            "command",
            "complete_pipeline",
        ] {
            let mut b = fixture();
            b["session"][extra] = json!(true);
            assert!(
                LocalF0::bind(true, &key(&b), b.to_string().as_bytes()).is_err(),
                "{extra}"
            );
        }
    }
    #[test]
    fn output_provenance_and_termination_must_match() {
        let b = fixture();
        let g = gate(&b);
        for path in [
            "/generation",
            "/values/0",
            "/status",
            "/termination_confirmed",
            "/artifact/id",
            "/buffers/0/argument",
            "/buffers/1/sha256",
            "/buffers/1/artifact/sha256",
            "/buffers/2/byte_length",
            "/buffers/2/kind",
        ] {
            let mut v = output(&b);
            *v.pointer_mut(path).unwrap() = Value::Null;
            assert!(!check(&g, Operation::Invoke, &v), "{path}");
        }
        let mut v = output(&b);
        v["buffers"][1]["artifact"]["id"] = v["buffers"][0]["artifact"]["id"].clone();
        assert!(!check(&g, Operation::Invoke, &v));
        assert!(!check(&g, Operation::Acquire, &released()));
        assert!(!check(&g, Operation::Close, &released()));
    }
    #[test]
    fn pending_is_observable_only() {
        let b = fixture();
        let g = gate(&b);
        let mut view = json!({"owner":"f0-session","owner_state":"open","lease":lease(&b),"state":"active",
            "request_id":"hold","pending_invocations":["call1"],"release_result":null,
            "request":{"target_slot":b["session"]["slot"],"expected_generation":"1",
                       "expected_artifact":b["session"]["artifact"]}});
        assert!(check(&g, Operation::Lookup, &view));
        for op in [Operation::Invoke, Operation::Release, Operation::Close] {
            assert!(!check(&g, op, &view));
        }
        view["state"] = json!("released");
        assert!(!check(&g, Operation::Lookup, &view));
        view["pending_invocations"] = json!([]);
        view["owner_state"] = json!("closed");
        view["release_result"] = released();
        assert!(check(&g, Operation::Lookup, &view));
        let mut closed = json!({"owner":"f0-session","state":"closed","active":[],"blocked":[],
                              "released":[],"closed":true});
        assert!(check(&g, Operation::Close, &closed));
        closed["blocked"] = json!(["hold"]);
        assert!(!check(&g, Operation::Close, &closed));
    }
    #[test]
    fn abi_distinguishes_precheck_and_receipt() {
        let b = fixture();
        let k = key(&b);
        let raw = b.to_string();
        let send = |op: u32, ptr: *const u8, n: usize| unsafe {
            hia_local_f0_v1(1, op, k.as_ptr(), 32, raw.as_ptr(), raw.len(), ptr, n)
        };
        let r = output(&b).to_string();
        assert_eq!(send(3, std::ptr::null(), 0), 3);
        assert_eq!(send(3, r.as_ptr(), r.len()), 259);
        assert!(send(5, r.as_ptr(), r.len()) < 0);
        assert!(send(3, r.as_ptr(), 0) < 0);
        assert!(send(3, std::ptr::null(), 1) < 0);
        assert!(send(0, r.as_ptr(), r.len()) < 0);
    }
}
