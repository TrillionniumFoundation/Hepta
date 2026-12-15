"""Add meaningful existing-validator controls without executing Rust/Workers."""
from build_candidate import AFTER, replace, write

path = 'src/mcp/hia_provider_tests.rs'
source = (AFTER / 'runtime' / path).read_text()
source += r'''

fn slot_status_arguments(id: &str, slot: &str) -> Value {
    json!({"catalog_sha256":hia_contract::catalog_sha256(),
           "observation_id":id,"target_slot":slot})
}

fn slot_status_prepared() -> PreparedRequest {
    prepare_request(&native_config(), "hia_slot_status",
        slot_status_arguments("observation:1", "slot:one"), Path::new("/controller")).unwrap()
}

fn slot_status_response(prepared: &PreparedRequest, replayed: bool) -> Value {
    json!({"contract_version":hia_contract::CONTRACT_VERSION,"request_id":"slot-observation",
        "status":"completed","result":{
            "observation_id":prepared.worker.arguments["observation_id"],
            "target_slot":prepared.worker.arguments["target_slot"],
            "current":{"generation":"0","epoch":"0"},
            "active_artifact":null,"context":null,"in_flight_leases":0,
            "snapshot_is_adoption_authority":false,"snapshot_replayed":replayed,
            "observation_delivery":"worker_observation","observation_operation":null}})
}

fn slot_status_operation(prepared: &PreparedRequest) -> Value {
    json!({"host":prepared.params.host,"job_id":"original-slot-job",
           "request_sha256":prepared.worker.request_sha256,"report_artifact":null})
}

#[test]
fn slot_observation_identity_is_durable_and_changed_retries_collide() {
    let first = slot_status_prepared();
    let repeat = slot_status_prepared();
    assert_eq!(first.params.idempotency_key, repeat.params.idempotency_key);
    assert_eq!(first.params.stdin, repeat.params.stdin);
    assert_eq!(first.params.idempotency_key,
        durable_request_owner_key("hia_slot_status", &first.worker.arguments).unwrap());
    let key = first.params.idempotency_key.as_ref().unwrap();
    assert!(key.starts_with("hia-agent-"));
    assert_eq!(key.len(), 74);
    let changed = slot_status_arguments("observation:1", "slot:two");
    let changed_request = prepare_request(&native_config(), "hia_slot_status",
        changed.clone(), Path::new("/controller")).unwrap();
    assert_eq!(first.params.idempotency_key, changed_request.params.idempotency_key);
    assert_ne!(first.worker.request_sha256, changed_request.worker.request_sha256);
    assert!(first.validate_frozen("hia_slot_status", &changed).is_err());
    let fresh = prepare_request(&native_config(), "hia_slot_status",
        slot_status_arguments("observation:2", "slot:one"), Path::new("/controller")).unwrap();
    assert_ne!(first.params.idempotency_key, fresh.params.idempotency_key);
    let mut profile = native_config();
    profile.hia_worker.as_mut().unwrap().worker_sha256 = "f".repeat(64);
    let changed_profile = prepare_request(&profile, "hia_slot_status",
        first.worker.arguments.clone(), Path::new("/controller")).unwrap();
    assert_eq!(first.params.idempotency_key, changed_profile.params.idempotency_key);
    assert_ne!(first.worker.request_sha256, changed_profile.worker.request_sha256);
    assert!(mutation_owner_key("hia_slot_status", &first.worker.arguments).unwrap().is_none());
}

#[test]
fn slot_observation_rejects_missing_native_selection_and_legacy_request_keys() {
    let arguments = slot_status_arguments("observation:1", "slot:one");
    assert!(prepare_request(&config(), "hia_slot_status", arguments.clone(), Path::new("/controller")).is_err());
    let mut changed = arguments.clone();
    changed["request_key"] = json!("legacy-key");
    assert!(prepare_request(&native_config(), "hia_slot_status", changed, Path::new("/controller")).is_err());
    for id in [json!(null), json!(false), json!(""), json!("x".repeat(193))] {
        let mut changed = arguments.clone();
        changed["observation_id"] = id;
        assert!(prepare_request(&native_config(), "hia_slot_status", changed, Path::new("/controller")).is_err());
    }
}

#[test]
fn slot_worker_report_binds_observation_slot_and_original_native_profile() {
    let request = slot_status_prepared();
    let mut report = rejected_report(&request);
    report["native_helpers_sha256"] = json!(request.profile.native_helpers_sha256);
    report["response"] = slot_status_response(&request, false);
    validate_report(&request, &serde_json::to_vec(&report).unwrap(), 0).unwrap();
    for (field, value) in [
        ("observation_id", json!("other-observation")),
        ("target_slot", json!("slot:other")),
        ("snapshot_is_adoption_authority", json!(true)),
        ("snapshot_replayed", json!(0)),
        ("observation_delivery", json!("new_observation")),
        ("observation_operation", slot_status_operation(&request)),
    ] {
        let mut changed = report.clone();
        changed["response"]["result"][field] = value;
        assert!(validate_report(&request, &serde_json::to_vec(&changed).unwrap(), 0).is_err(), "{field}");
    }
    let mut changed = report;
    changed["response"]["result"]["current"]["generation"] = json!("18446744073709551616");
    assert!(validate_report(&request, &serde_json::to_vec(&changed).unwrap(), 0).is_err());
}

#[test]
fn slot_delivery_uses_actual_owner_reuse_and_keeps_worker_replay_distinct() {
    let request = slot_status_prepared();
    let op = slot_status_operation(&request);
    for (reused, worker_replayed, expected) in [
        (false, false, "new_observation"),
        (true, false, "original_observation"),
        (false, true, "original_observation"),
        (true, true, "original_observation"),
    ] {
        let raw = slot_status_response(&request, worker_replayed);
        let result = slot_observation_delivery(ContractView::current(), &request,
            raw.clone(), op.clone(), Some(reused)).unwrap();
        assert_eq!(result["result"]["observation_delivery"], expected);
        assert_eq!(result["result"]["snapshot_replayed"], worker_replayed);
        assert_eq!(result["result"]["observation_operation"], op);
        assert_eq!(result["result"]["observation_id"], request.worker.arguments["observation_id"]);
        assert_eq!(raw["result"]["observation_delivery"], "worker_observation");
    }
    let unknown = slot_observation_delivery(ContractView::current(), &request,
        slot_status_response(&request, false), op.clone(), None).unwrap();
    assert_eq!(unknown["status"], "unknown");
    assert_eq!(unknown["operation"], op);
    assert!(unknown.get("result").is_none());
}

#[test]
fn slot_new_admission_marker_requires_exact_native_job_binding() {
    let request = slot_status_prepared();
    let raw = json!({"reused":false,"job":{
        "id":"original-slot-job","host":request.params.host,
        "idempotency_key":request.params.idempotency_key,
        "request_digest":super::super::runtime::jobs::request_digest(&request.params).unwrap()}});
    assert!(new_slot_observation_admission(&request, "original-slot-job", &raw));
    assert!(!new_slot_observation_admission(&request, "another-job", &raw));
    for value in [json!(true), json!(0), json!(null)] {
        let mut changed = raw.clone();
        changed["reused"] = value;
        assert!(!new_slot_observation_admission(&request, "original-slot-job", &changed));
    }
    for field in ["id", "host", "idempotency_key", "request_digest"] {
        let mut changed = raw.clone();
        changed["job"][field] = json!("changed");
        assert!(!new_slot_observation_admission(&request, "original-slot-job", &changed));
    }
}
'''
write('runtime', path, source)

path = 'src/mcp/hia_contract_tests.rs'
source = (AFTER / 'runtime' / path).read_text()
source += r'''

#[test]
fn slot_successor_preserves_each_original_eleven_tool_definition() {
    let old: Value = serde_json::from_slice(RETAINED_CURRENT_11_BYTES).unwrap();
    let new: Value = serde_json::from_slice(CATALOG_BYTES).unwrap();
    let previous = old["tools"].as_array().unwrap();
    let current = new["tools"].as_array().unwrap();
    assert_eq!(previous.len(), 11);
    assert_eq!(current.len(), 12);
    assert_eq!(previous.as_slice(), &current[..11]);
    assert_eq!(current[11]["name"], "hia_slot_status");
    let retained = ContractView::for_retained_owner(RETAINED_CURRENT_11_SHA256).unwrap();
    assert!(!retained.is_current());
    assert!(!retained.excludes_typed_workspace_profile());
    retained.validate_input("hia_describe", &json!({"section":"manifest"})).unwrap();
    let observation = json!({"catalog_sha256":catalog_sha256(),
        "observation_id":"observation:1","target_slot":"slot:one"});
    validate_input("hia_slot_status", &observation).unwrap();
    assert!(retained.validate_input("hia_slot_status", &observation).is_err());
    #[cfg(not(hia_c703_native_contract))]
    assert!(ContractView::for_retained_owner(RETAINED_EF881_SHA256).unwrap().excludes_typed_workspace_profile());
}

#[test]
fn slot_observation_schema_has_no_caller_host_or_cas_authority() {
    let original = json!({"catalog_sha256":catalog_sha256(),
        "observation_id":"observation:1","target_slot":"slot:one"});
    validate_input("hia_slot_status", &original).unwrap();
    for field in ["host", "request_key", "expected_current", "worker_release_manifest",
                  "native_helpers_manifest", "context"] {
        let mut changed = original.clone();
        changed[field] = json!("caller-value");
        assert!(validate_input("hia_slot_status", &changed).is_err(), "{field}");
    }
    let schema = input_schema("hia_slot_status");
    assert_eq!(schema["additionalProperties"], false);
    let output = output_schema("hia_slot_status");
    let result = &output["properties"]["result"];
    assert_eq!(result["properties"]["snapshot_is_adoption_authority"], json!({"const":false}));
}
'''
write('runtime', path, source)
print('Added five provider and two contract Rust controls; not compiled or executed.')
