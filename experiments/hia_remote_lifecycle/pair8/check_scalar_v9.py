# Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
"""Recheck all additional ordinary-Worker scalar v9 originals against the independent client."""
import check as c
import check_native as n
from check import decode, fields, fingerprint, need, same, sha, without

SOURCES = dict(hepta=dict(commit="eb7e69615c0e1ff69a407d1ca4516ad9808f4aef", tree="ca3484fe6281aa3b5f88c453e2288ef5c55e1637"),
               runtime=dict(commit="84e5f406d3964db462e77e196cac1881da836126", tree="62cef0efaccdff143b7ada026e8e942233d2e0f3"))
PINS = dict(n.PINS, worker_sha256="fb7ff436b17f34431e571f49838a0eafaf3f5d6b54f737bc887718fb5445e3e2")
IMPORTS = [dict(files=1690,source_sha256="ddf9ddf5c1c75abffd9a84af24dbc6604a7015cce53d0c3e7c176b1ac81e1fbf"),
           dict(files=544,source_sha256="61ccad497f94d34d1fa9dd9aca34d6ab72fc888be79bff764580f20c3e264101")]
INPUTS = "fd4cd853fd3c0d80ab915473dd789bc5e00560a129e83677c8c965a6db1a041e"
RELEASE = "ce0631961e76d9e52902321384884e8609907b983c65d1f888b67862a7db92de"
SELECTION = dict(pins=PINS, context_sha="20351a756d0698daac7e4cdb94857e2605be3c2b6eff7f71b474061010b97738",
                 verify_sha="c5e39581a9450d4eea9fec4f44c6f70d4eef0e5c053c4414bd781da3a51027e0")
CHECKS = n.CHECKS+["explicit_v9_worker_profile_receipt_and_five_query_reads",
                   "worker_v3_matches_exact_client_elf_and_query_bytes"]
SERVICE = "hia.agent.safe-core.scalar-v9-supplied-elf.x86_64.v3"
PROFILE = dict(id="hia-validation_scalar_v9-v1",sha256="9616807c5198e48bf0e9e5742e65a3b76459fe83121b7ceb4363fc2848fe86f3")


def identity(value):
    for row in value["obligations"]:
        need(type(row["solver_timeout_ms"]) is int and row["solver_timeout_ms"] > 0)
        need(type(row["elapsed_seconds"]) in (float,int) and row["elapsed_seconds"] >= 0)
    return dict(without(value,"elapsed_seconds","obligations"),
        obligations=[without(row,"elapsed_seconds","solver_timeout_ms") for row in value["obligations"]])


def verify(e,d, *, pins=PINS, profile=PROFILE):
    calls = d["calls"]
    need(len(calls) == 32)
    raw = {}
    result = lambda i: calls[i]["response"]["result"]
    manifest = decode(result(1)["content"])
    same(manifest["profiles"]["validation_scalar_v9"], profile)
    issued = manifest["profile_manifests"]["validation_scalar_v9"]
    need(issued["sha256"] == profile["sha256"])

    def step(i, tool, **args):
        args["catalog_sha256"] = c.CATALOG
        response = dict(contract_version=c.CONTRACT,status="completed",result=result(i),
                        request_id="r-"+fingerprint(dict(tool=tool,arguments=args)))
        same(without(calls[i],"elapsed_ns"),dict(tool=tool,arguments=args,response=response))
        return result(i)

    def read(i, ref, name):
        page = step(i, "hia_read", artifact=ref, max_bytes=65536)
        data = e.read("worker-scalar-v9/"+name,65536)
        same(page, dict(artifact=ref,content=data.decode(),next_cursor=None,encoding="utf8"))
        need(sha(data) == ref["sha256"])
        raw[name] = sha(data)
        return decode(data) if name.endswith(".json") else data

    fields(read(22,issued,"profile.json"), implementation=pins, execution_authority_granted=False,
           evaluation_or_adoption_accepted=False, default_validation_profile_changed=False,
           artifact_profile=n.V3,service_profile=SERVICE)
    old = result(15)
    common = dict(context=result(5)["context"],candidate=result(9)["candidate"],base_program=None,
                  subject=old["subject"],validation_profile=profile)
    verified = step(23, "hia_verify", **common, request_key="pair8-ordinary/v9",claims=["lowering_refinement"])
    ref = verified["verification_receipt"]
    need(ref != old["verification_receipt"])
    check, = verified["checks"]
    same(verified, dict(candidate=common["candidate"], checks=[check], subject=common["subject"],
                        verification_receipt=ref, adopted=False))
    same(read(24,ref,"verification.json"),dict(**common,schema="hepta.hia.agent.verification.v1",
         checks=[check],candidate_core_sha256=n.CANDIDATE,base_core_sha256=None,installation=pins))
    ev = read(25,check["evidence_artifact"],"evidence.json")
    assumptions = read(26,check["assumptions_artifact"],"assumptions.json")
    other = e.json("ordinary-native/independent-v3.json")
    prior = e.json("ordinary-native/lowering_refinement.json")
    fields(check,claim="lowering_refinement",status="proved",profile=profile,validator=profile,
           execution_authority_granted=False,global_safety_proved=False,subject=old["checks"][1]["subject"],
           checker=dict(old["checks"][1]["checker"],solver=other["solver"]))
    same(assumptions,dict(schema="hepta.hia.agent.proof-assumptions.v1",assumptions_proved_here=False,
         universal_core_to_machine_refinement_proved=False,
         **{k:check[k] for k in ("assumptions","checker","profile","property","subject")}))
    binding = without(check,"evidence_artifact","assumptions_artifact")
    need(fingerprint(without(binding,"subject","checker","profile","validator")) ==
         "845c54f06ca68a4d3cd50222ea9d4b6fe88f699aa06f07036de8050b01f0a9f6")
    same(identity(ev["validation"]),identity(other))
    same(ev, dict(artifact_binding=prior["artifact_binding"],checker_sha256=fingerprint(other["source_identity"]),
        deadline_met=True, method=n.METHOD, outcome="proved", profile=n.V3, proof_binding=binding,
        queries=ev["queries"], service_profile=SERVICE, solver=other["solver"], source_identity=other["source_identity"],
        validation=ev["validation"]))
    for i,(query,row,pin) in enumerate(zip(ev["queries"],other["obligations"],n.V3_QUERIES,strict=True)):
        name = row["query_file"]
        same(query, dict(name=name,sha256=pin,artifact=query["artifact"]))
        need(query["artifact"]["sha256"] == pin)
        need(read(i+27,query["artifact"],name) == e.read("ordinary-native/queries/"+name))
    same(d["scalar_v9"],dict(schema="hepta.runtime.worker-scalar-v9.v1",service_profile=SERVICE,status="proved",
         sha256=raw, subject=other["subject"],original_build_receipt_sha256=old["subject"]["build_receipt"]["sha256"],
         matching_independent_client_queries=5, default_lowering_refinement="unsupported",image_executed=False,
         deployment_authority=False, execution_authority=False,release_qualified=False))
    return dict(profile=SERVICE,lowering_refinement="proved",matching_client_queries=5, original_files=9,
                verification_receipt_sha256=ref["sha256"],execution_authority=False)
