# Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
"""Offline check of the extra frozen context, ordinary machine proof and retained v2 preflight."""
from base64 import b64encode
import json

import check as c
import check_native as n
import check_scalar_v9 as s
from check import decode, fields, fingerprint, need, same, sha, wire, without

SOURCES = dict(hepta=dict(commit="ad61c55263e033cf19234b91b07d6ec60f0ba11a", tree="8a535d91ed90214bcdfa5ef6a46772e73423077c"),
               runtime=dict(commit="7daf7537daf43a665a7b8adf385149bbddc22c8c", tree="c55be1c6fe4197d9bff11a68402872663edd8a86"))
PINS = dict(n.PINS, worker_sha256="4994274e95a5e070eeb89d994b037ca4371532ddfaf58e2fe4d63c294f39e1d2")
IMPORTS = [dict(files=1692,source_sha256="30030f4772a56a79e8e9234ef6c3baae42d8e698ceca3fbadf57ccaf86e19a02"),
           dict(files=546,source_sha256="df3eaae620d40ac92bedc35ffd60ff2b450f5a6115ef87ead96dae2ba348b666")]
INPUTS = "1bb8d351010fd544a307d9f64d83e3abb7a2c4f1c5f90cc1ec18810a6b62bb29"
RELEASE = "3c9c3aae40cc8e0f5ee70ffa1c13bc6c1cb94d259ff40359341863d1ddbd727c"
SELECTION = dict(pins=PINS,context_sha="e9e087373e138de447ecde97b0600ff884be5d8fa27eccf8c3e71fb828e308e0",
                 verify_sha="87f3feaa8c564c1554448a268924402c833e82c8f1d1da6f7630c218f9efd9be")
PROFILE = dict(id="hia-validation_scalar_v9-v1",sha256="763037447b3a8b09e6d4aebcb8857f4b52bfd7e9f042a300afe510ad720f3437")
CHECKS = s.CHECKS+["frozen_baseline_equivalence_and_v9_worker_originals",
                   "frozen_baseline_client_v3_and_retained_build_bound","wrong_baseline_receipt_pins_refused"]
BASE = c.HASHES["base"]
OBJECT = "2c57fcbd77edab7aa2362fa090b4a07978c9b6519875ac28d31364d1e8d48628"
IMAGE = "8d9c21e02a5555a6d356ff6ff8c6c21183dc78b4404eb2dc257ab97e6952acb6"
QUERIES = [*n.V3_QUERIES[:2],
           "82a85e8779aaaa961ad3d7f1b32231c958db208d47e44afccb3882d6aa3b5f35",
           "b64758ac738b8655d33f277e27ed29dc677cb04fcceebf883ea10c1b02358f31",
           "ec4fbb7d690aa14a445f68245feea76e6f4d6e0845875523a23652e419b24b23"]
PREFIX = "frozen-baseline/"


def verify(e,d):
    rows = d["calls"]
    need(len(rows) == 52)
    result = lambda i:rows[i]["response"]["result"]
    p = decode(result(1)["content"])["profiles"]
    same(p["validation_scalar_v9"],PROFILE)
    files, journal = {}, {}

    def step(i, tool, label=None, **args):
        if label:
            args["request_key"] = "pair8-frozen/"+label
        args["catalog_sha256"] = c.CATALOG
        response = dict(contract_version=c.CONTRACT,status="completed",result=result(i),
                        request_id="r-"+fingerprint(dict(tool=tool,arguments=args)))
        same(without(rows[i],"elapsed_ns"),dict(tool=tool,arguments=args,response=response))
        if label and tool != "hia_artifact":
            journal[label] = fingerprint(response)
        return result(i)

    def original(name):
        data = e.read(PREFIX+name,65536)
        files[name] = sha(data)
        return data

    def page(i,ref,name,binary=False):
        body = step(i,"hia_read",artifact=ref,max_bytes=65536)
        raw = original(name)
        need(sha(raw) == ref["sha256"])
        same(body,dict(artifact=ref,next_cursor=None,encoding="base64" if binary else "utf8",
                       content=(b64encode(raw) if binary else raw).decode()))
        return decode(raw) if name.endswith(".json") else raw

    inputs = dict(base=original("base.hepta"),candidate=original("candidate.hepta"),
        cost=wire(dict(schema="hepta.hia.agent.cost-policy.v1",external_costs=dict(model_tokens=None,
            model_wall_ns=None,discovery_wall_ns=None),external_costs_complete=False,expected_invocations="0")),
        workload=wire(dict(schema="hepta.hia.agent.workload.v1",warmup_iterations=0,repetitions=1,
                           cases=[dict(function="calculate",arguments=[0,0])])),
        objective=wire(dict(schema="hepta.hia.agent.objective.v1",metric="artifact_bytes",required_claims=n.CLAIMS,
                            allow_unchanged=True,min_improvement_ratio=0.0)))
    for j,name in enumerate(("base","candidate")):
        need(inputs[name] == e.read("local/"+name+".hepta") == result(12+j)["content"].encode())
        need(sha(inputs[name]) == c.HASHES[name])
    refs = {}
    for i,(name,data) in enumerate(inputs.items(),32):
        record = step(i,"hia_artifact","input-"+name,artifact_profile=p["artifact"],
                      source=dict(kind="utf8",text=data.decode()))
        ref = refs[name] = record["artifact"]
        need(ref["sha256"] == sha(data))
        same(record,dict(artifact=ref,byte_length=str(len(data)),execution_authority_granted=False,
                         content_admitted_as_program=False))
    context = step(37,"hia_context","context",compiler_profile=p["compiler"],target_profile=p["target"],
        workload=refs["workload"],objective=refs["objective"],baseline_program=refs["base"],
        budget=dict(max_candidates=2,max_memory_bytes="536870912",max_total_wall_ms=600000,
                    max_model_tokens=0,max_native_wall_ms=1000,cost_policy=refs["cost"]))
    fields(context,compiler_profile=p["compiler"],target_profile=p["target"],context_is_execution_authority=False,
           resource_reservation_held=False)
    ctx = context["context"]
    need(ctx["id"] != result(5)["context"]["id"] and ctx["sha256"] == context["manifest"]["sha256"])
    programs = {}
    for i,name in enumerate(("base","candidate"),38):
        admitted = step(i,"hia_candidate","admit-"+name,context=ctx,
                        change=dict(kind="import",format="core-json",source=refs[name]))
        fields(admitted,base_program=None,core_admitted=True,behavior_equivalence_proved=False,adopted=False)
        programs[name] = admitted["candidate"]
        need(programs[name]["sha256"] == c.HASHES[name])
    a,b = programs["base"],programs["candidate"]

    def verify_claims(i,label,program,claims,base=None,native=None):
        args = dict(context=ctx,candidate=program,base_program=base,subject=native or dict(kind="core"),
                    validation_profile=PROFILE if native else p["validation"])
        body = step(i,"hia_verify",label,**args,claims=claims)
        checks,ref = body["checks"],body["verification_receipt"]
        same(body,dict(adopted=False,subject=args["subject"],candidate=program,checks=checks,verification_receipt=ref))
        digests = dict(candidate_core_sha256=program["sha256"],base_core_sha256=BASE if base else None)
        need(fingerprint(dict(schema="hepta.hia.agent.verification.v1",**args,**digests,checks=checks,
                              installation=PINS)) == ref["sha256"])
        subject = dict(**args["subject"],**digests,candidate=program,context=ctx,base_program=base,target_profile=p["target"])
        for j,(claim,check) in enumerate(zip(claims,checks,strict=True)):
            fields(check,subject=subject,claim=claim,status="proved",execution_authority_granted=False,
                   global_safety_proved=False,profile=args["validation_profile"])
            prior = result(23 if native else 10)["checks"][j]
            same(without(check,"subject","evidence_artifact","assumptions_artifact"),
                 without(prior,"subject","evidence_artifact","assumptions_artifact"))
        return ref,checks[-1]

    eq,behavior = verify_claims(40,"equivalence",b,n.CLAIMS[:2],base=a)
    admission,_ = verify_claims(41,"admission",a,n.CLAIMS[:1])
    codegen = dict(kind="canonical",lowering_profile=p["lowering"])
    emitted = step(42,"hia_emit","build",context=ctx,candidate=a,backend_profile=p["backend"],output_kind="shared",
                   codegen=codegen,verification_receipts=[admission])
    build,image = emitted["build_receipt"],emitted["native_artifact"]
    same(emitted,dict(candidate=a,build_receipt=build,native_artifact=image,backend_profile=p["backend"],
        target_profile=p["target"],codegen_backend="hia-direct",linker_used=True,external_assembler_used=False,
        llvm_codegen_used=False,native_execution_observed=False,adopted=False))
    refined,machine = verify_claims(43,"refinement",a,n.CLAIMS[2:],native=dict(kind="native_artifact",
        backend_profile=p["backend"],build_receipt=build,native_artifact=image))
    core = page(44,behavior["evidence_artifact"],"equivalence.json")
    record = page(45,build,"build.json")
    obj = record["object_artifact"]
    need(sha(page(46,obj,"worker.o",True)) == OBJECT)
    elf = page(47,image,"worker.so",True)
    need(sha(elf) == IMAGE)
    ev = page(48,machine["evidence_artifact"],"evidence.json")
    fields(record,schema="hepta.hia.agent.build.v1",installation=PINS,context=ctx,candidate=a,
           core_sha256=BASE,backend_profile=p["backend"],target_profile=p["target"],output_kind="shared",
           codegen=codegen,verification_receipts=[admission],native_artifact=image,object_sha256=OBJECT,
           machine_plan=None,foreign_buffer_exports=[])
    actual = record["native_build"]
    fields(actual,core_sha256=BASE,input_sha256=BASE,object_sha256=OBJECT,artifact_sha256=IMAGE,
           implementation_sha256=PINS["backend_sha256"],machine_text_bytes=267,object_artifact=obj,
           machine_text_sha256="25dc688a285ba0ed3ad4c89df624d1dbb1f430ab34c4e025d8d093bb8da2342c")
    fields(actual["claims"],native_execution_qualified=False,backend_refinement_proved=False)
    need(actual["toolchain"]["sha256"] == d["local"]["linker_sha256"])
    for proof,check in ((core,behavior),(ev,machine)):
        same(proof["proof_binding"],without(check,"evidence_artifact","assumptions_artifact"))
    earlier = decode(result(11)["content"])
    same(without(core,"elapsed_ns","verification_sha256","proof_binding"),
         without(earlier,"elapsed_ns","verification_sha256","proof_binding"))
    need(fingerprint(without(core,"verification_sha256","proof_binding")) == core["verification_sha256"])
    need(type(core["elapsed_ns"]) is int and core["elapsed_ns"] > 0)
    fields(core,status="verified",base_sha256=BASE,candidate_sha256=n.CANDIDATE)
    independent = decode(original("independent-v3.json"))
    candidate = e.json("ordinary-native/independent-v3.json")
    same(without(independent,"subject","image_binding","core_sha256","input_sha256","obligations","elapsed_seconds"),
         without(candidate,"subject","image_binding","core_sha256","input_sha256","obligations","elapsed_seconds"))
    same(s.identity(independent),s.identity(ev["validation"]))
    fields(independent,core_sha256=BASE,input_sha256=BASE,subject=dict(core_sha256=BASE,input_sha256=BASE,
           entry_symbol="calculate",object_sha256=OBJECT,final_image_sha256=IMAGE,foreign_buffer_exports=[]))
    need(fingerprint(independent["image_binding"]) == "742ebf4d84f4a59b0657877ee4bca5990ce1e62a7c1e2e8c9573c8e71573e0e9")
    need(sha(elf[4128:4128+267]) == independent["image_binding"]["linked_text_sha256"])
    same(ev,dict(artifact_binding=dict(native_artifact=image,build_receipt=build,candidate_core_sha256=BASE,
             input_sha256=BASE,entry_symbols=["calculate"],foreign_buffer_exports=[],output_kind="shared",
             object_artifact=obj,object_sha256=OBJECT,final_image_sha256=IMAGE),
         checker_sha256=fingerprint(independent["source_identity"]),deadline_met=True,method=n.METHOD,
         outcome="proved",profile=n.V3,proof_binding=ev["proof_binding"],queries=ev["queries"],
         service_profile=s.SERVICE,solver=independent["solver"],source_identity=independent["source_identity"],
         validation=ev["validation"]))
    answers = []
    for i,(query,row,pin,(name,answer,_)) in enumerate(zip(ev["queries"],independent["obligations"],QUERIES,
                                                           c.QUERIES,strict=True)):
        file = f"{i:02}-{name}.smt2"
        fields(row,name=name,expected=answer,result=answer,query_sha256=pin,query_file=file,reason_unknown=None)
        same(query,dict(name=file,sha256=pin,artifact=query["artifact"]))
        raw = page(27+i if i < 2 else 47+i,query["artifact"],file)
        need(raw == e.read(PREFIX+"queries/"+file) and sha(raw) == pin)
        c.solve(raw,pin,answer)
        answers.append(dict(name=name,query_sha256=pin,result=answer))

    prior = d["native_refinement"]["proof"]
    specialist = e.json(n.STATE+"artifacts/"+prior["build_receipt_sha256"])
    need(fingerprint(specialist) == prior["build_receipt_sha256"] and specialist["context"]["sha256"] != ctx["sha256"])
    binding = dict(schema="hepta.hia.pair8-frozen-baseline.v1",baseline_service_profile=s.SERVICE,
        ordinary_context_sha256=ctx["sha256"],ordinary_core_proof=dict(context_sha256=ctx["sha256"],
        request_sha256=rows[40]["response"]["request_id"][2:],receipt_sha256=eq["sha256"],claims=n.CLAIMS[:2],
        verification_sha256=core["verification_sha256"]),admission_receipt_sha256=admission["sha256"],
        baseline_core_sha256=BASE,baseline_build_receipt_sha256=build["sha256"],
        baseline_refinement_receipt_sha256=refined["sha256"],baseline_image_sha256=IMAGE,baseline_object_sha256=OBJECT,
        workload_sha256=refs["workload"]["sha256"],objective_sha256=refs["objective"]["sha256"],
        ordinary_journal_sha256=fingerprint(journal),baseline_machine_query_sha256=QUERIES,eligibility_only=True,
        matched_frozen_inputs=True,matched_public_abi=True,execution_authority=False,
        specialist_context_sha256=specialist["context"]["sha256"],specialist_candidate_core_sha256=n.CANDIDATE,
        specialist_image_sha256=c.HASHES["image"],specialist_build_receipt_sha256=prior["build_receipt_sha256"],
        specialist_refinement_receipt_sha256=prior["refinement_receipt_sha256"])
    proof = dict(prior,schema="hepta.hia.pair8-native-refinement.v2",frozen_baseline=binding,
                 evaluation_baseline_bound=True,evaluation_performed=False,
                 outstanding=["adoption","future_calls","loaded_bytes"])
    expected = dict(d["worker_package"]["expected_review"],native_build_refinement=proof,
                    worker_release_evidence=d["static_publication"]["worker_release_evidence"])
    reports = {}
    for name in ("bound","rechecked"):
        raw = e.read(PREFIX+name+".json",32768)
        need(raw == json.dumps(expected,sort_keys=True,indent=2).encode()+b"\n")
        reports[name] = sha(raw)
    for name,reason in (("wrong-equivalence","different Core receipt"),("wrong-build","different baseline build or candidate"),
                        ("wrong-refinement","different or unproved baseline refinement")):
        raw = e.read(PREFIX+name+".json",1024)
        rejected = dict(ok=False,code="E_HIA_PAIR8_PACKAGE",message="E_HIA_PAIR8_PACKAGE: "+reason)
        need(raw == json.dumps(rejected).encode()+b"\n")
        reports[name] = sha(raw)
    same(d["frozen_baseline"],dict(schema="hepta.runtime.pair8-frozen-baseline.v1",sha256=files,
        cli_report_sha256=reports,independent_client_results=answers,proof=proof,evaluation_performed=False,
        image_executed=False,execution_authority=False,release_qualified=False))
    return dict(bound=True,baseline_image_sha256=IMAGE,static_recheck_sha256=reports["rechecked"],
                matching_client_queries=5,refused_wrong_pins=3,remaining=proof["outstanding"],evaluation_performed=False,
                execution_authority=False)
