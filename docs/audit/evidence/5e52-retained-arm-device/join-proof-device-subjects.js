function joinRetainedSubjects(oldProof, deviceSummaries, exportBinding, rawReviews) {
  const assert = (ok, message) => { if (!ok) throw new Error(message); };
  const fixed = new Map(exportBinding.fixtures.map(x => [x.path.split("/").pop(), x]));
  assert(fixed.size === 22, "unique source fixture inventory");
  assert(oldProof.targets.length === 2, "old target count");
  const rows = [], queryHashes = new Set(), proofSubjectKeys = new Set(), deviceKeys = new Set();
  let queryRecords = 0;
  for (const target of oldProof.targets) {
    assert(target.objects.length === 11, "old objects per target");
    const device = deviceSummaries.find(s => s.subjects.every(x => x.target === target.target));
    assert(device && device.subjects.length === 11, "matching unique device target");
    assert(device.producer_source_commit === exportBinding.commit, "producer commit");
    assert(device.producer_source_tree === exportBinding.tree, "producer tree");
    assert(device.finite_subjects_qualified === true && device.status === "PASS", "original device qualification");
    assert(device.observation.programs === 11 && device.observation.cases === 868 && device.observation.all_expected_results, "finite case scope");
    const raw = rawReviews[device.mode];
    assert(raw && raw.programs === 11 && raw.cases === 868 && raw.whole_loaded_text_before_after, "root original stdout review");
    for (const original of target.objects) {
      const key = target.target + "/" + original.program;
      assert(!proofSubjectKeys.has(key), "unique old proof subject"); proofSubjectKeys.add(key);
      const matches = device.subjects.filter(s => s.program === original.program && s.target === target.target);
      assert(matches.length === 1 && !deviceKeys.has(key), "unique new device subject"); deviceKeys.add(key);
      const current = matches[0], core = fixed.get(original.program + ".core.json"), cases = fixed.get(original.program + ".cases.json");
      assert(core && cases, "fixed raw inputs exist");
      assert(original.raw_core.bytes === core.bytes && original.raw_core.sha256 === core.sha256, "raw Core exact");
      assert(original.cases.bytes === cases.bytes && original.cases.sha256 === cases.sha256, "cases exact");
      assert(device.fixed_fixture_sha256[original.program + ".core.json"] === core.sha256, "device Core exact");
      assert(device.fixed_fixture_sha256[original.program + ".cases.json"] === cases.sha256, "device cases exact");
      assert(original.canonical_core_sha256 === current.canonical_core_sha256, "canonical Core exact");
      assert(original.supplied_object.bytes === current.object_bytes && original.supplied_object.sha256 === current.object_sha256, "whole object exact");
      assert(original.text_sha256 === current.text_sha256, "object function text exact");
      const code = raw.codes.find(c => c.program === original.program);
      assert(code && code.sha256 === current.text_sha256 && code.bytes === current.text_bytes, "root full loaded-text observation exact");
      assert(original.status === "PASS_SUPPLIED_OBJECT_ONLY", "old proof scope");
      assert(original.obligations.length === 5 && original.obligations[0].result === "sat" &&
        original.obligations.slice(1).every(q => q.result === "unsat") &&
        original.obligations.every(q => q.expected === q.result), "old obligation results");
      for (const q of original.obligations) { queryRecords++; queryHashes.add(q.smt2_sha256); }
      rows.push({target:target.target, program:original.program, raw_core:original.raw_core,
        cases:original.cases, canonical_core_sha256:current.canonical_core_sha256,
        object:{bytes:current.object_bytes,sha256:current.object_sha256},
        whole_function_text:{bytes:current.text_bytes,sha256:current.text_sha256},
        historical_proof_query_execution_records:5, original_device_raw_stdout_review_passed:true});
    }
  }
  assert(rows.length === 22 && proofSubjectKeys.size === 22 && deviceKeys.size === 22, "complete 22 subject join");
  assert(queryRecords === 110 && queryHashes.size === 28, "historical query count");
  return {schema:"hepta.audit.readonly-proof-device-subject-join.v1", status:"PASS_EXACT_SUBJECT_JOIN",
    historical_proof_source:oldProof.source.published_commit, historical_proof_tree:oldProof.source.tree,
    device_producer_source:exportBinding.commit, device_producer_tree:exportBinding.tree,
    exact_subject_pairs:22, distinct_programs:11, cases_per_device:868, devices:2,
    historical_proof_query_execution_records:queryRecords, historical_distinct_smt2_contents:queryHashes.size,
    new_solver_queries:0, new_native_invocations:0, producer_reemissions:0,
    source_qualification_inherited:false, continuous_old_raw_custody_proved:false,
    old_public_projection_is_raw_execution_authority:false, whole_backend_refinement_proved:false,
    whole_language_or_abi_proved:false, performance_claim:false, rows,
    conclusion:"Exact retained Core/cases/object/text identities join historical supplied-object model proof records to new original Mac and Android device observations. Each proof/run retains its original source, method, assumptions and authority; no qualification is rerun or inherited."};
}
