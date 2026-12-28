# Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
"""Additional retained originals for --worker-native-refinement. Never load or execute a retained image."""
from base64 import b64encode
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

import check as c
from check import decode, fields, fingerprint, need, same, sha, wire, without

SOURCES = dict(hepta=dict(commit="f28961aebb93b4eedc4ccf6534a79ef09e1e5b6e", tree="fcbb807d6bf8bf36addb188a1aecee56e0c81b7d"),
               runtime=dict(commit="3abcfa5cc5fa2519de7d01f6fb979728974036d7", tree="c172bf1551db5383a20836208b90bffada06d792"))
PINS = dict(c.PINS, worker_sha256="b764de12f8c1b724053854add92c95a456f93a3f520d1dfe70e0eece41f03615")
IMPORTS = [
    dict(files=1689, source_sha256="2c40c7099504df7f91a57ad78d3e03a918f8da35ad81d8dd913953464c2fc6f4"),
    dict(files=542, source_sha256="994e8344f597075fc6fab3f0a95b9d4e9b7db485833629c700e499f42ddeacf6")]
INPUTS = "9394570371c73dfcc8c1ee8d6e08948188da967aa1f7326783ac3120e9a08e55"
CHECKS = ["ordinary_emit_verify_and_exact_receipt_reads", "ordinary_worker_supplied_v9_elf_independent_client_proof",
          "local_pair8_native_build_receipt_and_refinement_replayed", "wrong_native_receipt_pins_refused"]
RELEASE = "4c45d3e5af4536b0f146ed79b5548c3f5bd491bef1331616f8e11081ffd4ff3d"
SELECTION = dict(pins=PINS, context_sha="1a0d755768295b98a49480058b1180d8198044fba294f94126b8e9af65478e14",
                 verify_sha="6a10c67ef2c63a4af75a7056c2066845331705db17926435eae609c56095a6a6")
BUILD = dict(binding_pin="eb55f13cbe94161a59b5632131904152462c91976a5c300173a2d0a3e6bd2cca",
             native_pin="ef99d4047465a464684c4954a85fdada0c12e71a02bb02d5d5b6d9d08ec2734e")
V3 = "hia.safe-core.unsigned-acyclic-single-borrow-word64.supplied-elf.x86_64.v3"
METHOD = "independent_safe_core_machine_validation"
SERVICE = "hia.agent.pair8.checked-build.x86_64.v1"
CLAIMS = ["core_admission", "behavior_equivalence", "lowering_refinement"]
CANDIDATE = c.HASHES["candidate"]
OBJECT = "0a738367370810cea326358a3f4eb44e79b466b5552d21558534895fa0c1ae63"
IMAGE = "650d6307d1ff84e90496bf6b3e3ca10994039c0fe9cc0d410bedd9d37aa2f368"
V3_QUERIES = [c.QUERIES[0][2], c.QUERIES[1][2],
    "5c2b85a0de2376d5b8566f939707871464e3d47ef025c164d7c0d65e6a9f0dbd",
    "888b4ff6a87f4140eb55446cd82f05930e3adf7654a90d55a6e69328e74d3123",
    "b16cca79d3b3bd3bf6bea8c11cb5ee32be92c6dc79f387b30b886ec651993d6e"]
PREFIX = "native-refinement/"
STATE = PREFIX+"build-state/"


def ordinary(e, d, *, pins=PINS):
    """Bind ordinary Worker receipts and bytes to both sessions and the separate v3 client proof."""
    calls = d["calls"]
    need(len(calls) == 22)
    results = [row["response"]["result"] for row in calls]
    p = decode(results[1]["content"])["profiles"]
    candidate = results[9]["candidate"]
    core = results[10]["verification_receipt"]
    common = dict(context=results[5]["context"], candidate=candidate)
    emitted, verified = results[14:16]
    artifact, build = emitted["native_artifact"], emitted["build_receipt"]
    subject = dict(kind="native_artifact", backend_profile=p["backend"], native_artifact=artifact,
                   build_receipt=build)
    codegen = dict(kind="canonical", lowering_profile=p["lowering"])

    def call(i, name, **args):
        row = calls[i]
        need(set(row) == {"arguments","tool","response","elapsed_ns"} and row["tool"] == name)
        args["catalog_sha256"] = c.CATALOG
        same(row["arguments"], args)
        same(row["response"], dict(contract_version=c.CONTRACT, status="completed", result=results[i],
             request_id="r-"+fingerprint(dict(tool=name, arguments=args))))

    call(14, "hia_emit", **common, request_key="pair8-ordinary/emit", backend_profile=p["backend"],
         output_kind="shared", codegen=codegen, verification_receipts=[core])
    call(15, "hia_verify", **common, request_key="pair8-ordinary/prove", subject=subject, base_program=None,
         validation_profile=p["validation"], claims=["encoding_check","lowering_refinement"])
    same(emitted, dict(candidate=candidate, backend_profile=p["backend"], target_profile=p["target"],
         native_artifact=artifact, build_receipt=build, codegen_backend="hia-direct", linker_used=True,
         llvm_codegen_used=False, external_assembler_used=False, native_execution_observed=False, adopted=False))
    fields(verified, subject=subject, candidate=candidate, adopted=False)
    ref, checks = verified["verification_receipt"], verified["checks"]
    names = ("build.json","verification.json","worker.o","worker.so","encoding_check.json",
             "lowering_refinement.json","independent-v3.json")
    raw = {k:e.read("ordinary-native/"+k, 65536) for k in names}
    record, receipt = map(decode, (raw["build.json"], raw["verification.json"]))
    refs = (build, ref, record["object_artifact"], artifact, *(ck["evidence_artifact"] for ck in checks))
    for i, (name, r) in enumerate(zip(names[:-1], refs, strict=True),16):
        call(i, "hia_read", artifact=r, max_bytes=65536)
        binary = i in (18,19)
        need(sha(raw[name]) == r["sha256"])
        same(results[i], dict(artifact=r, encoding="base64" if binary else "utf8", next_cursor=None,
             content=(b64encode(raw[name]) if binary else raw[name]).decode()))
    fields(record, **common, schema="hepta.hia.agent.build.v1", core_sha256=CANDIDATE, installation=pins,
           backend_profile=p["backend"], target_profile=p["target"], output_kind="shared", codegen=codegen,
           native_artifact=artifact, verification_receipts=[core], object_sha256=OBJECT, machine_plan=None,
           foreign_buffer_exports=[])
    need(sha(raw["worker.o"]) == OBJECT and sha(raw["worker.so"]) == IMAGE)
    same(receipt, dict(**common, schema="hepta.hia.agent.verification.v1", base_program=None, base_core_sha256=None,
         candidate_core_sha256=CANDIDATE, subject=subject, checks=checks, installation=pins, validation_profile=p["validation"]))
    for ck, (name, status, method) in zip(checks, (("encoding_check","proved","complete_native_rederivation"),
            ("lowering_refinement","unsupported",METHOD)), strict=True):
        fields(ck, claim=name, status=status, profile=p["validation"], global_safety_proved=False,
               execution_authority_granted=False, subject=dict(**subject, **common, target_profile=p["target"],
               candidate_core_sha256=CANDIDATE, base_program=None, base_core_sha256=None))
        fields(ck["checker"], method=method, installation=pins)
        ev = decode(raw[name+".json"])
        fields(ev, method=method, proof_binding=without(ck,"evidence_artifact","assumptions_artifact"))
        if name == "encoding_check":
            fields(ev, actual_sha256=IMAGE, rederived_sha256=IMAGE, bytes_equal=True, object_identity_equal=True,
                   no_llvm_or_external_assembler=True)
            for b in (record["native_build"],ev["native_build"]):
                fields(b, core_sha256=CANDIDATE, input_sha256=CANDIDATE, object_sha256=OBJECT, artifact_sha256=IMAGE,
                       implementation_sha256=pins["backend_sha256"], machine_text_bytes=267,
                       machine_text_sha256="2480c5b873cec04e16be512b9e3861d42161f48842522cf499ad6809152e77d2")
                fields(b["claims"], native_execution_qualified=False, backend_refinement_proved=False)
        else:
            fields(ev, outcome="unsupported", solver=None, validation=None, queries=[],
                   reason="E_HIA_SAFE_CORE: Safe Core admits exactly one primitive function",
                   artifact_binding=dict(native_artifact=artifact, build_receipt=build, candidate_core_sha256=CANDIDATE,
                   input_sha256=CANDIDATE, entry_symbols=["calculate"], foreign_buffer_exports=[], output_kind="shared",
                   object_artifact=record["object_artifact"], object_sha256=OBJECT, final_image_sha256=IMAGE))

    v3 = decode(raw["independent-v3.json"])
    pair8 = e.json("local/recheck.json")["machine_validation"]
    need(fingerprint(without(v3,"obligations","elapsed_seconds","checker","solver","image_binding","subject"))
         == "5f3620497de6d3f8d76469909f99a9f022867b8610db70f5d7a7678580f2f45d")
    fields(v3, profile=V3, checker=pair8["checker"], solver=pair8["solver"],
           subject=dict(core_sha256=CANDIDATE, input_sha256=CANDIDATE, entry_symbol="calculate",
                        object_sha256=OBJECT, final_image_sha256=IMAGE, foreign_buffer_exports=[]))
    need(fingerprint(v3["image_binding"]) == "f271c12c18c18e645bca09d39b63f206e8f260d5f38921bce7e3e77eea77c704")
    instructions = raw["worker.so"][4128:4128+267]
    need(sha(instructions) == v3["image_binding"]["linked_text_sha256"])
    answers = []
    for i,(row,pin,(name,answer,_)) in enumerate(zip(v3["obligations"], V3_QUERIES, c.QUERIES, strict=True)):
        file = f"{i:02}-{name}.smt2"
        fields(row, name=name, expected=answer, result=answer, query_sha256=pin, query_file=file, reason_unknown=None)
        c.solve(e.read("ordinary-native/queries/"+file),pin,answer)
        answers.append(dict(name=name,query_sha256=pin,result=answer))
    same(d["ordinary_native"], dict(schema="hepta.runtime.ordinary-native-witness.v1",
         sha256={k:sha(v) for k,v in raw.items()}, core_sha256=CANDIDATE, ordinary_encoding_check="proved",
         ordinary_lowering_refinement="unsupported", independent_client_profile=V3,
         independent_client_results=answers, image_executed=False, deployment_authority=False, release_qualified=False))
    return dict(ordinary_encoding_check="proved", ordinary_lowering_refinement="unsupported",
                independent_client_profile=V3, independent_client_queries=len(answers), object_sha256=OBJECT,
                image_sha256=IMAGE, machine_text_bytes=len(instructions), build_receipt_sha256=build["sha256"],
                verification_receipt_sha256=ref["sha256"])


def _store(e, proof, db):
    """Read the closed operator journal, rederive its eleven requests and verify every artifact."""
    install = proof["installation"]
    seen = set()

    def get(ref, kind, metadata=None):
        need(set(ref) == {"id","sha256","uri"})
        pin = c.digest(ref["sha256"])
        row, = db.execute("SELECT * FROM artifacts WHERE id=?", (ref["id"],))
        fields(dict(row), **ref, kind=kind)
        data = e.read(STATE+"artifacts/"+pin)
        need(sha(data) == pin)
        content = {} if metadata is None else metadata
        need(row["metadata"] == wire(content).decode() and row["content_key"] == fingerprint(
             dict(sha256=pin,kind=kind,metadata=content)))
        seen.add(ref["id"])
        return data

    profiles = {}
    for row in db.execute("SELECT * FROM profiles LIMIT 7"):
        ref = decode(row["artifact"])
        body = decode(get(ref,"profile"))
        fields(body, implementation=install, execution_authority=False)
        role = row["id"].removeprefix("hia-pair8-").removesuffix("-v1")
        need(role not in profiles and ref["sha256"] == row["sha256"])
        profiles[role] = dict(id=row["id"],sha256=row["sha256"])
        need(row["id"] == "hia-pair8-"+role+"-v1")
        common = dict(implementation=install, execution_authority=False, output_kind="shared")
        if role == "validate":
            same(body, dict(**common, schema="hepta.hia.agent.validation-profile.v1", service_profile=SERVICE,
                 artifact_profile="hia.safe-core.u32-pair-select8.supplied-elf.x86_64.v1",
                 method=METHOD, required_claims=CLAIMS, native_subject="native_artifact"))
        else:
            same(body, dict(**common, schema="hepta.hia.pair8.static-profile.v1", role=role,
                 inline_utf8_only=True, target="x86_64-unknown-linux-gnu", selection=proof["selection"],
                 deployment_authority=False))
    same(sorted(profiles),["artifact","backend","compiler","lowering","target","validate"])
    used = set()
    costs = iter(db.execute("SELECT * FROM costs ORDER BY sequence LIMIT 12"))

    def call(tool, label, **args):
        args.update(request_key="pair8-build/"+label, catalog_sha256=c.CATALOG)
        key = fingerprint(dict(tool=tool,key=args["request_key"]))
        row, = db.execute("SELECT * FROM requests WHERE key=?", (key,))
        request = fingerprint(dict(tool=tool,arguments=args,pair8_static_backend=install["backend_sha256"]))
        fields(dict(row), tool=tool, state="completed", digest=request)
        response = decode(row["response"])
        fields(response, status="completed", contract_version=c.CONTRACT, request_id="r-"+request)
        need(row["response"] == wire(response).decode() and key not in used)
        used.add(key)
        cost = next(costs, None)
        need(cost is not None)
        fields(cost, sequence=len(used), tool=tool, request_id=response["request_id"], status="completed",
               context_id=args.get("context",{}).get("id"), details=wire(dict(error=None, replayed=False)).decode())
        c.nanos(cost["wall_ns"])
        return response["result"]

    originals = {key: e.read("local/"+name) for key,name in c.FILES.items()}
    inputs = dict(base=originals["base"],candidate=originals["candidate"],
        cost=wire(dict(schema="hepta.hia.agent.cost-policy.v1",external_costs=dict(model_tokens=None,
            model_wall_ns=None,discovery_wall_ns=None), external_costs_complete=False,expected_invocations="0")),
        workload=wire(dict(schema="hepta.hia.agent.workload.v1", warmup_iterations=0, repetitions=1,
                           cases=[dict(function="calculate",arguments=[0,0])])),
        objective=wire(dict(schema="hepta.hia.agent.objective.v1",metric="artifact_bytes",
                            required_claims=CLAIMS,allow_unchanged=True,min_improvement_ratio=0.0)))
    upload = {}
    for label, data in inputs.items():
        row = call("hia_artifact",label,artifact_profile=profiles["artifact"],source=dict(kind="utf8",text=data.decode()))
        fields(row, byte_length=str(len(data)),content_admitted_as_program=False,execution_authority_granted=False)
        upload[label] = row["artifact"]
        need(get(row["artifact"],"input") == data)
    frozen = dict(compiler_profile=profiles["compiler"],target_profile=profiles["target"],
                  workload=upload["workload"],objective=upload["objective"],baseline_program=upload["base"],
                  budget=dict(max_candidates=2,max_model_tokens=0,max_total_wall_ms=600000,
                              max_native_wall_ms=1000,max_memory_bytes="536870912",cost_policy=upload["cost"]))
    result = call("hia_context","context",**frozen)
    ctx = result["context"]
    row, = db.execute("SELECT * FROM contexts")
    fields(dict(row), **ctx, artifact=wire(result["manifest"]).decode(), attempts=2)
    need(result["manifest"]["sha256"] == ctx["sha256"])
    context = decode(get(result["manifest"],"context"))
    fields(context, **frozen, installation=install, baseline_core_sha256=c.HASHES["base"],
           context_is_execution_authority=False, resource_reservation_held=False)
    need("acceptance_profile" not in context)
    programs = {}
    for label in ("base","candidate"):
        row = call("hia_candidate","admit-"+label,context=ctx,
                   change=dict(kind="import",format="core-json",source=upload[label]))
        fields(row, core_admitted=True, behavior_equivalence_proved=False, adopted=False, base_program=None)
        get(row["diagnostics"],"candidate-diagnostics")
        programs[label] = row["candidate"]
        need(get(programs[label],"core",dict(context=ctx)) == originals[label])
    common = dict(context=ctx,candidate=programs["candidate"])
    verification = dict(**common,validation_profile=profiles["validate"])

    def verify(label,subject,claims,base=None):
        item = call("hia_verify",label,**verification,base_program=base,subject=subject,claims=claims)
        pin = proof["core_receipt_sha256" if base else "refinement_receipt_sha256"]
        ref = item["verification_receipt"]
        need(ref["sha256"] == pin)
        record = decode(get(ref,"verification-receipt"))
        fields(item, adopted=False, subject=subject, candidate=common["candidate"])
        relation = dict(candidate_core_sha256=CANDIDATE, base_core_sha256=c.HASHES["base"] if base else None,
                        base_program=base)
        same(record,dict(schema="hepta.hia.agent.verification.v1",**verification,**relation,
             subject=subject,checks=item["checks"],installation=install))
        for ck, name in zip(item["checks"],claims,strict=True):
            fields(ck, claim=name,status="proved",execution_authority_granted=False,global_safety_proved=False,
                   subject=dict(**common,**relation,**subject,target_profile=profiles["target"]),
                   profile=profiles["validate"])
            fields(ck["checker"], installation=install)
            assumptions = decode(get(ck["assumptions_artifact"],"verification-assumptions"))
            same(assumptions,dict(schema="hepta.hia.agent.proof-assumptions.v1",assumptions_proved_here=False,
                 universal_core_to_machine_refinement_proved=False,
                 **{k:ck[k] for k in ("assumptions","checker","profile","property","subject")}))
            ev = decode(get(ck["evidence_artifact"],"verification-evidence"))
            fields(ev,proof_binding=without(ck,"evidence_artifact","assumptions_artifact"))
            if name == "core_admission":
                fields(ev, core_sha256=CANDIDATE,input_sha256=CANDIDATE)
            elif name == "behavior_equivalence":
                same(c.proof_identity(ev),c.proof_identity(e.json("local/behavior.json")))
        return ref,ev

    core,_ = verify("core",{"kind":"core"},CLAIMS[:2],programs["base"])
    codegen = dict(kind="canonical",lowering_profile=profiles["lowering"])
    emit = dict(**common,backend_profile=profiles["backend"], output_kind="shared", codegen=codegen,
                verification_receipts=[core])
    built = call("hia_emit","build",**emit)
    fields(built,candidate=common["candidate"],backend_profile=profiles["backend"],target_profile=profiles["target"],
           codegen_backend="hia-direct",linker_used=True,native_execution_observed=False,adopted=False,
           external_assembler_used=False,llvm_codegen_used=False)
    build,artifact = built["build_receipt"],built["native_artifact"]
    need(build["sha256"] == proof["build_receipt_sha256"])
    b = decode(get(build,"build-receipt"))
    fields(b, **emit, installation=install,target_profile=profiles["target"], native_artifact=artifact,
           schema="hepta.hia.agent.build.v1", core_sha256=CANDIDATE,machine_plan=None,foreign_buffer_exports=[],
           object_sha256=c.HASHES["object"])
    meta = without(b,"native_artifact","native_build","verification_receipts","target_profile","backend_profile","schema")
    need("execution_profile" not in meta and "execution_subject" not in meta)
    need(get(artifact,"native",meta) == originals["image"])
    obj = b["object_artifact"]
    need(get(obj,"build-object",dict(schema="hepta.hia.agent.build-object.v1",installation=install,
             core_sha256=CANDIDATE,machine_plan_sha256=None)) == originals["object"])
    same(b["native_build"],dict(schema="hepta.hia.pair8.native-build.v1", selection=proof["selection"],kind="shared",
         implementation_sha256=install["backend_sha256"],machine_plan_sha256=None,core_sha256=CANDIDATE,
         input_sha256=CANDIDATE,foreign_buffer_exports=[],artifact_sha256=c.HASHES["image"],object_artifact=obj,
         object_sha256=c.HASHES["object"],text_sha256=sha(c.TEXT),entry_symbol="calculate",request=[2,0],
         encoder_source_sha256="17ac0ee70d478d609fd97901cd5a5d133b543978d5881dc201a112c652dcfc11",
         encoder="bounded-hia-core-vm",object_writer="hosted",linker="GNU ld",execution_observed=False))
    subject = dict(kind="native_artifact",backend_profile=profiles["backend"],build_receipt=build,native_artifact=artifact)
    _,ev = verify("native",subject,CLAIMS[2:])
    v = e.json("local/recheck.json")["machine_validation"]
    del v["elapsed_seconds"]
    for row in v["obligations"]:
        del row["elapsed_seconds"], row["solver_timeout_ms"]
    fields(ev, method=METHOD,outcome="proved",deadline_met=True,service_profile=SERVICE,validation=v,
           solver=v["solver"],source_identity=v["source_identity"], checker_sha256=fingerprint(v["source_identity"]),
           artifact_binding=dict(candidate_core_sha256=CANDIDATE,input_sha256=CANDIDATE,object_artifact=obj,
           object_sha256=c.HASHES["object"], final_image_sha256=c.HASHES["image"], output_kind="shared",
           native_artifact=artifact,build_receipt=build,entry_symbols=["calculate"],foreign_buffer_exports=[],
           artifact_layout=v["subject"]["artifact_layout"],selection=proof["selection"]))
    for i,(row,(name,_,pin)) in enumerate(zip(ev["queries"],c.QUERIES,strict=True)):
        filename = f"{i:02}-{name}.smt2"
        fields(row,name=filename,sha256=pin)
        need(row["artifact"]["sha256"] == pin and get(row["artifact"],"machine-validation-query")
             == e.read("local/queries/"+filename))
    need(len(seen) == 32 and len(used) == 11 and next(costs,None) is None)
    budget, = db.execute("SELECT * FROM execution_budgets LIMIT 2")
    same(dict(budget), dict(context_id=ctx["id"], owner=None, used_native_ns="0"))
    for table in ("slots", "leases", "versions", "cursors"):
        need(db.execute("SELECT 1 FROM "+table+" LIMIT 1").fetchone() is None)
    same(sorted(r[0] for r in db.execute("SELECT id FROM artifacts LIMIT 33")),sorted(seen))
    same(sorted(r[0] for r in db.execute("SELECT key FROM requests LIMIT 12")),sorted(used))


def verify(e,d, *, pins=PINS):
    reference = ordinary(e,d,pins=pins)
    gate = d["static_publication"]["worker_release_evidence"]
    review = d["worker_package"]["expected_review"]
    selection = dict(profile=SERVICE,linker_sha256=d["local"]["linker_sha256"],
                     producer_sha256="3df681aed54d63e4fa4aa8b5923bb1e69f94e67e76ac38677a83c4ef0484acda",
                     package_sha256=review["package_sha256"],worker_evidence_sha256=fingerprint(gate))
    backend = fingerprint(dict(ordinary=pins,selection=selection))
    proof = d["native_refinement"]["proof"]
    refs = {key:c.digest(proof[key]) for key in
            ("core_receipt_sha256","build_receipt_sha256","refinement_receipt_sha256")}
    need(len(set(refs.values())) == len(refs))
    same(proof,dict(schema="hepta.hia.pair8-native-refinement.v1",profile=SERVICE,method=METHOD,
         installation=dict(pins,backend_sha256=backend),selection=selection,subject_sha256=c.HASHES,**refs,
         required_claims_checked=CLAIMS, machine_query_sha256=[q[2] for q in c.QUERIES],
         checked_release_profile="hia-checked-release-v1",checked_release_available=False,
         outstanding=["adoption","baseline_equivalence","future_calls","loaded_bytes"], native_build_receipt_checked=True,
         evaluation_baseline_bound=False,loaded_bytes_bound=False,native_execution_observed=False,slot_adopted=False,
         execution_authority=False,deployment_authority=False,release_qualified=False))
    expected = dict(review,worker_release_evidence=gate,native_build_refinement=proof)
    refused = dict(ok=False,code="E_HIA_PAIR8_PACKAGE",message="E_HIA_PAIR8_PACKAGE: incorrect build or native proof pin")
    results = {}
    for name in ("issued","rechecked","wrong-build","wrong-refinement"):
        raw = e.read(PREFIX+name+".json",16384)
        exact = json.dumps(refused) if name.startswith("wrong") else json.dumps(expected,sort_keys=True,indent=2)
        need(raw == exact.encode()+b"\n")
        results[name] = sha(raw)
    same(d["native_refinement"],dict(schema="hepta.runtime.pair8-operator-refinement.v1",cli_report_sha256=results,
         proof=proof,operator_local_only=True,execution_authority=False,release_qualified=False))
    # The operator closed the private store. Only a checkpointed DB is accepted.
    # Open a bounded immutable copy to prevent sqlite from creating or repairing evidence.
    try:
        need(e.read(STATE+"state.sqlite3-wal",0) == b"")
    except FileNotFoundError:
        pass
    data = e.read(STATE+"state.sqlite3", 1 << 20)
    with TemporaryDirectory(prefix="hia-native-receipt-") as tmp:
        path = Path(tmp)/"state.sqlite3"
        path.write_bytes(data)
        with closing(sqlite3.connect(path.as_uri()+"?mode=ro&immutable=1", uri=True)) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA query_only=ON")
            db.row_factory = sqlite3.Row
            db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH,1<<20)
            count = iter(range(1000))
            db.set_progress_handler(lambda:next(count,None) is None,1000)
            _store(e,proof,db)
    return dict(ordinary_worker=reference,operator_only=True,profile=SERVICE,
                native_build_receipt_checked=True,original_artifacts=32,original_requests=11,
                original_costs=11, unused_native_budget=True, empty_slot_and_lease_tables=True,
                exact_operator_machine_queries=5,matched_recheck=True,refused_wrong_build_and_refinement=True,
                **refs,required_claims_checked=CLAIMS,remaining=proof["outstanding"],checked_release_available=False,
                image_executed=False,execution_authority=False,deployment_authority=False,release_qualified=False)
