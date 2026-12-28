#!/usr/bin/env python3
# Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
"""Offline receipt check for both private Pair8 sessions and two explicit operator jobs.

Read only retained originals. Never dispatch a command from the evidence.
Re-solve six independently pinned queries. No execution or release authority.
"""
import argparse
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check as c
from check import decode, fields, fingerprint, need, same, sha, wire

SOURCES = dict(
    hepta=dict(commit="221e5f3717945c52a911c1997aaa79b3f1468fb1", tree="b32d8817240884254ee511eb812d5bcb87e7301a"),
    runtime=dict(commit="130cd818f28e2740d9ac8933b4b07e1f5f096b88", tree="97c360aa1cc49943a906c2b6dd6f8805b7fa773d"))
PINS = dict(c.PINS, worker_sha256="b2b8cb1353cf1faee7afad89749210060e2de3c2c3bb385e38f5324fc8b85824")
IMPORTS = [
    dict(files=1679, source_sha256="64999317351f59de27f8e361224d0cb3d99122fb0a99ea38944452c301aa9e82"),
    dict(files=538, source_sha256="7c62dc194026fd1434120a3d8702b0f063972784e79ba2eeb261d7010915e91d")]
INPUTS = "577801cb89927ed2ac1531b120a7a0251f8816c62704f9c836647555e4406fce"
CHECKS = c.CHECKS + ("operator_package_bound_to_issued_subjects_and_queries "
    "package_opaque_worker_bytes_and_original_owners operator_process_verified_and_rehashed_proof_refused "
    "package_restart_retained_four_workers_two_verifiers operator_package_fixture_closed").split()
PROFILE = "u32-pair-select8.supplied-package.v1"
REPORT = "9cb0b911e9d781c24cee08b7b564ac8e0aeac24e6a05b6d9458ea5ae29611e8e"
PACKAGE = "093d1c62da1dff5ded234006a5934164b2b759966bfd6177e6cf62c936a85e02"
CHANGED = "b3653002b831715611d6e3dacd87f8dabf8e5e673119b126ba4bef3233ceabaa"
CLAIMS = dict(fresh_core_equivalence_checked=True, fresh_final_image_checked=True, producer_reemission_used=False,
              artifact_executed=False, loaded_bytes_bound=False, deployment_authority=False)
REFUSAL = dict(ok=False, code="E_HIA_PAIR8_PACKAGE",
               message="E_HIA_PAIR8_PACKAGE: fresh checked package differs")
SCOPE = dict(worker_opaque_artifact_only=True, worker_package_verification=False, explicit_operator_process=True,
             image_executed=False, deployment_authority=False)


class Second:
    """A fixed second subdirectory with the same descriptor and total evidence budget."""
    def __init__(self, source):
        self.source = source

    def read(self, name, limit=1 << 20):
        return self.source.read("operator/" + name, limit)

    def json(self, name):
        return decode(self.read(name))


def package(e, expected):
    raw = e.read("local/supplied.json", 65536)
    doc = decode(raw)
    need(sha(raw) == PACKAGE and raw == wire(doc) + b"\n")
    subjects = {k: e.read("local/" + path).hex() for k, path in c.FILES.items()}
    proof = doc["proof"]
    same(doc, dict(schema="hepta.hia.pair8-supplied-package.v1", profile=PROFILE, subject_sha256=c.HASHES,
                   subjects=subjects, claims=CLAIMS, proof=proof))
    local = e.json("local/recheck.json")
    v, binding, machine = local["verification"], local["binding"], local["machine_validation"]
    core, = v["obligations"]
    queries = [dict(name=name, query_sha256=pin, result=answer,
                    smt2=e.read(f"local/queries/{i:02}-{name}.smt2").decode())
               for i, (name, answer, pin) in enumerate(c.QUERIES)]
    same(proof, dict(target="x86_64-unknown-linux-gnu", entry_symbol="calculate", request=[2, 0],
         text_sha256=sha(c.TEXT), instruction_profile="u32-pair-select8.v1", core_profile=v["profile"],
         machine_profile=machine["profile"], policy_sha256=v["policy_sha256"],
         rechecker_sha256=binding["rechecker_sha256"], core_checker_sha256=v["checker_sha256"],
         machine_sources_sha256=sha(wire(machine["source_identity"])+b"\n"), solver=machine["solver"],
         core_queries=[dict(name="core_0", result="unsat", query_sha256=c.CORE_QUERY, smt2=core["smt2"])],
         machine_queries=queries, assumptions=machine["assumptions"], unproved_obligations=machine["unproved_obligations"]))
    success = dict(schema="hepta.hia.pair8-package-review.v1", ok=True, status="verified", profile=PROFILE,
        package_sha256=PACKAGE, package_bytes=len(raw), subject_sha256=c.HASHES, claims=CLAIMS,
        target=proof["target"], entry_symbol="calculate", request=[2, 0], text_sha256=sha(c.TEXT),
        core_queries=1, machine_queries=5, execution_authority=False, release_qualified=False)
    same(expected, success)
    same(e.json("local/package-receipt.json"), dict(success, publication=dict(bytes=len(raw), sha256=PACKAGE)))
    proof["machine_queries"][-1]["result"] = "sat"
    changed = wire(doc) + b"\n"
    need(sha(changed) == CHANGED and e.read("operator/issued.json") == raw
         and e.read("operator/changed-proof.json") == changed)
    return (("issued", raw, success), ("changed-proof", changed, REFUSAL))


def opaque(calls, cfg, raw, *, pins=PINS, key="pair8-operator-package/1/call"):
    same([x["tool"] for x in calls], ["hia_describe", "hia_read", "hia_artifact", "hia_read"])
    args = [row["arguments"] for row in calls]
    results = [row["response"]["result"] for row in calls]
    for row in calls:
        need(set(row) == {"tool", "arguments", "response", "elapsed_ns"})
        same(row["response"], dict(contract_version=c.CONTRACT, status="completed", result=row["response"]["result"],
             request_id="r-"+fingerprint(dict(tool=row["tool"], arguments=row["arguments"]))))
    same(args[0], dict(section="manifest"))
    fields(results[0], catalog_sha256=c.CATALOG, next_cursor=None)
    manifest = results[1]["content"].encode()
    for i, ref, data in ((1, results[0]["manifest"], manifest), (3, results[2]["artifact"], raw)):
        need(len(data) <= 65536 and sha(data) == ref["sha256"])
        same(args[i], dict(catalog_sha256=c.CATALOG, artifact=ref, max_bytes=65536))
        same(results[i], dict(artifact=ref, content=data.decode(), encoding="utf8", next_cursor=None))
    profile = c.artifact_profile(decode(manifest), cfg["hia_worker"]["artifact_roots"], pins=pins)
    same(args[2], dict(catalog_sha256=c.CATALOG, request_key=key,
                       artifact_profile=profile, source=dict(kind="utf8", text=raw.decode())))
    same(results[2], dict(artifact=results[3]["artifact"], byte_length=str(len(raw)),
                          content_admitted_as_program=False, execution_authority_granted=False))


SELECTION = dict(pins=PINS, context_sha="7e9e3c8678834904e2fc629723fac1c5bb86df5b8d140f1b1248899c546aa6fb",
                 verify_sha="293f890df727b6d12b49fc394c2b11034358e076a875540b971a51c6ff1d7f28")


WORKER_SOURCES = dict(
    hepta=dict(commit="f68c664c60a8bcae03153f36d8aabfc41290cd5d", tree="2e835c84df2cfb86e63cc5b4be2fcc61f6ff0acf"),
    runtime=dict(commit="66645ef62088aeabe86b8b51b5d5b32e2d3969e2", tree="d2a63d75772ea928a178d64dd63ce66891fa41a8"))
WORKER_PINS = dict(PINS, worker_sha256="65b63bacd77d8eaec99cb1116901703895506955dcd1130acf2cb217445025ef")
WORKER_IMPORTS = [
    dict(files=1683, source_sha256="f635749a2f52699c72d33402ceb9563183dbf228e76cdb01b8ec5113618f72de"),
    dict(files=538, source_sha256="18c32546ddc51a4ea0dcda9c091e9e502e5c9e0247b445c28998ce686c5b4f2b")]
WORKER_INPUTS = "e5c17726a4ced8dd9c9e4d0f6caaab518eb88a1889445c6951759c4f80490b0d"
WORKER_CHECKS = c.CHECKS + ("operator_package_bound_to_issued_subjects_and_queries "
    "worker_review_both_packages_upload_readback_and_owners worker_review_verified_and_rehashed_proof_refused "
    "package_restart_retained_six_workers_two_worker_reviews operator_package_fixture_closed").split()
WORKER_SELECTION = dict(pins=WORKER_PINS, context_sha="aae88d3c33eedd3aee05d4ed62362636a1fcc82e14832229da2b394b58825759",
                        verify_sha="3a1943dd736ab197643868ed33e5d98a578c16e8fa29f976b8a841fa9deb380b")
WORKER_SCOPE = dict(SCOPE, worker_opaque_artifact_only=False, worker_package_verification=True,
                    ordinary_hia_verify_used_for_package=False, publication_or_execution_authority=False)


PUBLICATION_SOURCES = dict(
    hepta=dict(commit="13b28c2ba8c200857fb09fb52980a4f213642c78", tree="99ac994b10b445dbfe892fb09f8e5c0bbf07ef32"),
    runtime=dict(commit="9eb94df6cf42af01215ca3b9334aa13728bf2f96", tree="ec16f586681471a085e287081caec8ac4dc9e627"))
PUBLICATION_PINS = dict(PINS, worker_sha256="df92cd3af494cd68053e29da6513d0a1830ed7aef407e9e0fc0ef31f9c17f560")
PUBLICATION_IMPORTS = [
    dict(files=1685, source_sha256="9978f01401ab0b2690a84d6e9d672f56fe2678af55a160b6d863cfa6f70946bb"),
    dict(files=540, source_sha256="f381de172213032ce1caca071c7ca13ec44ea82875378826b618135b2875eae4")]
PUBLICATION_INPUTS = "9852b617c94a6686172f4aae5c8c68bf9a8328a284ebd45ac414f304fd931d22"
PUBLICATION_CHECKS = WORKER_CHECKS + [
    "original_core_and_worker_review_required_for_static_publication",
    "wrong_core_pin_and_rehashed_worker_report_refused"]
PUBLICATION_RELEASE = "f61575a478b1510748ed0e3b57bb533fc4fcf5054f8fdaf72a4380b0a6454d43"
PUBLICATION_SELECTION = dict(pins=PUBLICATION_PINS,
    context_sha="e37aa9f8fcbef2926bf90af8f80a947bbd31a337cd41ecad8126991c712eaf61",
    verify_sha="bdc0b7e50287d7f6125f23a1ac45927529ddd363287dbe33e044cf96135f6e5a")


def static_publication(e, d, phase, original_case, *, pins=PUBLICATION_PINS, release=PUBLICATION_RELEASE):
    """Compare retained CLI streams and the new output to the original, independently checked subjects."""
    _, draft, expected = original_case
    calls = d["calls"]
    resource = decode(calls[1]["response"]["result"]["content"].encode())["resources"]["checked_release"]
    need(resource["sha256"] == release)
    original = phase["reviewers"][0]
    review = original["outcome"]
    proof = e.json("local/behavior.json")
    core = calls[10]["response"]["result"]
    core_evidence = dict(request_sha256=fingerprint(dict(tool="hia_verify", arguments=calls[10]["arguments"])),
        receipt_sha256=c.digest(core["verification_receipt"]["sha256"]),
        context_sha256=c.digest(calls[10]["arguments"]["context"]["sha256"]),
        claims=["core_admission", "behavior_equivalence"], verification_sha256=c.digest(proof["verification_sha256"]))
    remaining = ["adoption", "baseline_equivalence", "future_calls", "loaded_bytes", "native_refinement"]
    gate = dict(schema="hepta.hia.pair8-worker-evidence.v1", installation=pins,
        checked_release_profile="hia-checked-release-v1", checked_release_available=False,
        checked_release_sha256=release, outstanding=remaining,
        required_claims=["core_admission", "behavior_equivalence", "lowering_refinement"],
        core_verification=core_evidence, review_sha256=original["report_sha256"],
        review_request_sha256=review["request_sha256"], upload_request_sha256=review["upload_request_sha256"],
        package_sha256=PACKAGE, subject_sha256=c.HASHES, supplied_image_reverified=True,
        native_build_receipt_checked=False, loaded_bytes_bound=False, evaluation_baseline_bound=False,
        slot_adopted=False, execution_authority=False, deployment_authority=False, release_qualified=False)
    result = dict(expected, worker_release_evidence=gate)
    publish = dict(result, publication=dict(bytes=len(draft), sha256=PACKAGE))
    prefix = "static-publication/"
    need(e.read(prefix+"checked.json", 65536) == draft)
    need(e.read(prefix+"altered.stdout", 8192) == wire(dict(review, release_qualified=True))+b"\n")

    def answer(name, *, result=None, error=None):
        raw = e.read(prefix+name+".json", 16384)
        if error is not None:
            obj = dict(ok=False, code="E_HIA_PAIR8_PACKAGE", message="E_HIA_PAIR8_PACKAGE: "+error)
            expected = json.dumps(obj)
        else:
            obj, expected = result, json.dumps(result, sort_keys=True, indent=2)
        same(decode(raw), obj)
        need(raw == expected.encode()+b"\n")
        return sha(raw)

    streams = dict(wrong_core=answer("wrong-core", error="different Core receipt"),
                   changed_review=answer("changed-review", error="review report is not the fresh Worker result"),
                   published=answer("published", result=publish), rechecked=answer("rechecked", result=result))
    same(d["static_publication"], dict(schema="hepta.runtime.pair8-worker-publication.v1",
         worker_release_evidence=gate, cli_report_sha256=streams, published_bytes=len(draft),
         release_qualified=False, local_only=True, image_executed=False, deployment_authority=False))
    return dict(checked_release_profile=gate["checked_release_profile"], checked_release_available=False,
                checked_release_sha256=release, outstanding=remaining, package_sha256=PACKAGE,
                publication_and_recheck_matched=True, core_receipt_sha256=core_evidence["receipt_sha256"],
                worker_review_sha256=gate["review_sha256"], refused_wrong_core_pin=True,
                refused_rehashed_report=True, image_executed=False, release_qualified=False,
                deployment_authority=False, local_only=True)


def worker_uploads(phase, cfg, cases, *, pins=WORKER_PINS):
    calls = phase["calls"]
    need(len(calls) == 6 and len(cases) == 2)
    for seq, (_, raw, _) in enumerate(cases, 1):
        selected = calls[:2]+calls[2*seq:2*seq+2]
        opaque(selected, cfg, raw, pins=pins, key=f"pair8-worker-package/{seq}/call")


def worker_protocol(profile, case, upload, *, pins=WORKER_PINS):
    """Independently bind reviewer argv, stdin and exact report to a validated hia_artifact operation."""
    name, raw, expected = case
    pin = sha(raw)
    artifact = upload["response"]["result"]["artifact"]
    need(set(artifact) == {"id", "uri", "sha256"} and artifact["sha256"] == pin
         and re.fullmatch("a-[a-f0-9]{32}", artifact["id"]) and re.fullmatch("hia://artifacts/[a-f0-9]{32}", artifact["uri"]))
    argv = ["-B", "-E", "-s", "-m", "hepta.hia_agent_worker", "--pair8-package-review-profile", PROFILE,
            "--state-root", profile["state_root"], "--artifact-root", profile["artifact_roots"][0]]
    for key, value in pins.items():
        argv.extend(["--expected-"+key.replace("_", "-"), value])
    argv.extend(["--expected-package-sha256", pin, "--request-json-stdin"])
    args = upload["arguments"]
    key = "pair8-worker-review/"+name+"/"+pin
    body = dict(schema="hepta.hia.worker.pair8-review-request.v1", profile=PROFILE, installation=pins,
                artifact_profile=args["artifact_profile"], artifact=artifact, upload_request_key=args["request_key"])
    body["request_sha256"] = fingerprint(body)
    stdin = wire(body)+b"\n"
    need(len(stdin) <= 4096)
    result = dict(schema="hepta.hia.worker.pair8-review-report.v1", profile=PROFILE, installation=pins,
                  artifact=artifact, artifact_profile=args["artifact_profile"], request_sha256=body["request_sha256"],
                  upload_request_sha256=fingerprint(dict(tool="hia_artifact", arguments=args)), package_sha256=pin,
                  package_bytes=len(raw), artifact_executed=False, execution_authority=False,
                  deployment_authority=False, release_qualified=False)
    if name == "issued":
        result.update(status="verified", review=expected)
    else:
        need(name == "changed-proof")
        result.update(status="rejected", code="E_HIA_PAIR8_PACKAGE", reason="fresh checked package differs")
    return argv, key, stdin, result


def reviewer(e, cfg, case, row, replay, *, upload=None, pins=WORKER_PINS):
    """Reconstruct the entire fixed verifier process, including the supplied package pin."""
    name, data, expected = case
    owner, status = row["owner"], row["status"]
    job, nonce = owner["id"], status["launch_nonce"]
    need(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,191}", job) and re.fullmatch("[a-f0-9]{32}", nonce))
    path = name + ("-replay/" if replay else "-original/")
    proc_raw, owner_raw = e.read(path+"request.json"), e.read(path+"owner-record.json")
    proc = decode(proc_raw)
    same(decode(owner_raw), owner)
    host, profile = cfg["hosts"]["loopback"], cfg["hia_worker"]
    pin = sha(data)
    remote = host["remote_state_dir"]+"/jobs/"+job
    if upload is None:
        filename = cfg["controller_workspace_roots"][0] + "/" + name + ".json"
        args = ["-B", "-E", "-s", "-m", "hepta", "--bootstrap", "recheck-pair8-package", filename,
                "--expected-sha256", pin]
        stdin = None
        key = "pair8-review/"+name+"/"+pin
        need("stdin_path" not in proc)
    else:
        args, key, stdin, expected = worker_protocol(profile, case, upload, pins=pins)
        need(proc["stdin_path"] == remote+"/stdin.bin" and e.read(path+"stdin.bin",4096) == stdin)
    process = dict(args=args, executable=profile["python_executable"], cwd=profile["working_directory"],
                   env={}, timeout_seconds=120, cpu_quota_percent=100, memory_max_bytes=1073741824, nice=0)
    binding = fingerprint(dict(process, host="loopback", stdin=None if stdin is None else stdin.decode()))
    unit = "hepta-runtime-job-"+job
    fields(owner, host="loopback", ssh_target=host["ssh_target"], execution_mode="operator", idempotency_key=key,
           remote_job_dir=remote, request_digest=binding, request_fingerprint=int(binding[:16],16), system_jobctl=False,
           launch_state="launched", launch_error=None, unit=unit, cwd=process["cwd"], executable=process["executable"],
           args=args, env_keys=[])
    need("stdin" not in proc and "hia_worker_release" not in proc)
    fields(proc, **process, unit=unit, job_id=job, launch_nonce=nonce, job_dir=remote, execution_mode="operator",
           request_digest=binding, request_fingerprint=binding, terminal_publication_protocol=1,
           platform="linux", allow_detached_fallback=False)
    out = e.read(path+job+".stdout", 8192)
    need(e.read(path+job+".stderr") == b"")
    same(decode(out), expected)
    code = 0 if name == "issued" else 2
    c.terminal(status, job, nonce, len(out), exit_code=code)
    streams = {}
    for stream, raw in (("stdout",out), ("stderr",b"")):
        streams[stream] = dict(path=job+"."+stream, retained_bytes=len(raw), sha256=sha(raw),
                               observation=dict(next_offset=len(raw), size=len(raw), eof=True))
    meta = dict(job_id=job, host="loopback", limit_per_stream=524288, read_calls=1, status="COMPLETE", streams=streams)
    same(e.json(path+job+".json"), meta)
    evidence = dict(owner=owner, status=status, capture=meta, outcome=expected, input_sha256=pin,
                    request_sha256=sha(proc_raw), owner_record_sha256=sha(owner_raw))
    if stdin is not None:
        need(out == wire(expected)+b"\n")
        evidence.update(stdin_sha256=sha(stdin), report_sha256=sha(out))
        process["stdin"] = stdin.decode()
    same(row, evidence)
    return dict(process, idempotency_key=key), out


def reviews(e, cfg, phase, cases, *, worker_review=False, pins=WORKER_PINS):
    same(phase["reviewers"], phase["replayed_reviewers"])
    data = []
    for i, (case, row) in enumerate(zip(cases, phase["reviewers"], strict=True)):
        upload = phase["calls"][2+2*i] if worker_review else None
        first = reviewer(e, cfg, case, row, False, upload=upload, pins=pins)
        need(reviewer(e, cfg, case, row, True, upload=upload, pins=pins) == first)
        data.append((row, *first))

    def reconcile(session, call, inventory, jobs, replay):
        for row, args, raw in data:
            inventory(session)
            launch = call(session, "process_start", **args)
            job = row["owner"]["id"]
            fields(launch, reused=replay, audit_recorded=True, job=row["owner"])
            if replay:
                fields(launch, retried_launch=False, launch=None)
                need(job in jobs)
            else:
                need(job not in jobs)
                jobs.append(job)
            status = call(session, "process_status", job_id=job)
            while status.get("terminal_publication_confirmed") is not True:
                need(not replay and status["job_id"] == job)
                status = call(session, "process_wait", job_id=job, timeout_seconds=30)
            same(status, row["status"])
            inventory(session)
            page = call(session, "process_read", job_id=job, limit=16384, stdout_offset=0, stderr_offset=0)
            need(page["job_id"] == job)
            for stream, content in (("stdout",raw), ("stderr",b"")):
                fields(page[stream], bytes_hex=content.hex(), offset=0, next_offset=len(content), size=len(content), eof=True)
        need(len(set(jobs)) == len(jobs) == (8 if worker_review else 6))

    return reconcile


def workers(e, cfg, d, *, pins=PINS):
    return [c.original(e, cfg, call, owner, status, i, pins=pins)
            for i, (call, owner, status) in enumerate(zip(d["calls"], d["original_owners"],
                                                          d["replayed_terminals"], strict=True))]


def summarize(directory: Path, report_sha256=REPORT, runtime_sha256=c.BINARY_SHA, *, worker_review=False,
              publication=False, native=False, scalar_v9=False, frozen=False) -> dict:
    need(sum(map(int, (publication, worker_review, native, scalar_v9, frozen))) <= 1)
    scalar_v9 = scalar_v9 or frozen
    count_expected = 14
    static_pins, local_pins = {}, {}
    if native or scalar_v9:
        import check_native as n
        selected, count_expected = n, 22
        if scalar_v9:
            import check_scalar_v9 as scalar
            selected, count_expected = scalar, 32
        if frozen:
            import check_baseline as selected
            count_expected = 52
        sources, checks, pins = selected.SOURCES, PUBLICATION_CHECKS + selected.CHECKS, selected.PINS
        inputs, imports, selection = selected.INPUTS, selected.IMPORTS, selected.SELECTION
        static_pins, local_pins = dict(pins=pins, release=selected.RELEASE), n.BUILD
        publication = worker_review = True
        scope, mode = WORKER_SCOPE, "worker"
    elif publication:
        worker_review = True
        sources, checks, pins = PUBLICATION_SOURCES, PUBLICATION_CHECKS, PUBLICATION_PINS
        inputs, imports, selection = PUBLICATION_INPUTS, PUBLICATION_IMPORTS, PUBLICATION_SELECTION
        scope, mode = WORKER_SCOPE, "worker"
    elif worker_review:
        sources, checks, pins = WORKER_SOURCES, WORKER_CHECKS, WORKER_PINS
        inputs, imports, selection, scope = WORKER_INPUTS, WORKER_IMPORTS, WORKER_SELECTION, WORKER_SCOPE
        mode = "worker"
    else:
        sources, checks, pins = SOURCES, CHECKS, PINS
        inputs, imports, selection, scope = INPUTS, IMPORTS, SELECTION, SCOPE
        mode = "operator"
    with c.Evidence(directory) as e:
        raw = e.read("report.json", (32 if frozen else 24) << 20)
        need(sha(raw) == c.digest(report_sha256))
        d = decode(raw)
        del raw
        c.header(d, runtime_sha256, sources=sources, checks=checks, pins=pins, inputs_sha=inputs, imports=imports,
                 count=count_expected)
        cfg, count = c.private(e, d, pins=pins)
        reads = c.snapshots(d["calls"][:14], cfg["hia_worker"]["artifact_roots"], **selection)
        first = c.transcript(e, d, workers(e, cfg, d, pins=pins))
        build = c.local(e, d["local"], reads, **local_pins)
        need(set(d) & {"worker_package", "operator_package"} == {mode+"_package"})
        phase = d[mode+"_package"]
        fields(phase, schema=f"hepta.runtime.pair8-{mode}-mcp.v1", profile=PROFILE, **scope)
        need(sum(c.nanos(row["elapsed_ns"]) for row in d["calls"]+phase["calls"]) <= c.nanos(d["elapsed_ns"]))
        cases = package(e, phase["expected_review"])
        extra = Second(e)
        root = cfg["controller_workspace_roots"][0]
        cfg2, count2 = c.private(extra, phase, pins=pins, private_root=root+".private/operator")
        same(cfg2["controller_workspace_roots"], [root+"/operator"])
        for key in ("working_directory", "python_executable"):
            same(cfg2["hia_worker"][key], cfg["hia_worker"][key])
        identity = e.json("private-local-ssh-identity.json")["observed"]
        identity2 = extra.json("private-local-ssh-identity.json")["observed"]
        for key in ("uid", "python", "boot_sha256"):
            same(identity[key], identity2[key])
        need(identity["original_sha256"] != identity2["original_sha256"])
        if worker_review:
            worker_uploads(phase, cfg2, cases, pins=pins)
        else:
            opaque(phase["calls"], cfg2, cases[0][1])
        owners = d["original_owners"] + phase["original_owners"]
        jobs = [row["owner"] for row in owners] + [r["owner"]["id"] for r in phase["reviewers"]]
        nonces = [row["nonce"] for row in owners] + [r["status"]["launch_nonce"] for r in phase["reviewers"]]
        need(len(set(jobs)) == len(set(nonces)) == count_expected + (8 if worker_review else 6))
        second = c.transcript(extra, phase, workers(extra, cfg2, phase, pins=pins),
                              reviews=reviews(extra, cfg2, phase, cases, worker_review=worker_review, pins=pins))
        need(("static_publication" in d) == publication)
        need(("scalar_v9" in d) == scalar_v9)
        need(("frozen_baseline" in d) == frozen)
        if publication:
            mode = "publication"
            extra_result = dict(static_publication=static_publication(e, d, phase, cases[0], **static_pins))
            if native or scalar_v9:
                mode = "native-refinement"
                previous = dict(d, calls=d["calls"][:22]) if scalar_v9 else d
                extra_result["native_refinement"] = n.verify(e, previous, pins=pins)
            if scalar_v9:
                mode = "scalar-v9"
                previous = dict(d, calls=d["calls"][:32]) if frozen else d
                extra_result["scalar_v9"] = scalar.verify(e, previous, pins=pins, profile=selected.PROFILE)
            if frozen:
                mode = "frozen-baseline"
                extra_result["frozen_baseline"] = selected.verify(e, d)
                # Keep the public summary bounded. The original five queries were verified above.
                build = dict(c.without(build,"machine_queries"),
                             machine_query_manifest_sha256=fingerprint(build["machine_queries"]))
        else:
            extra_result = {}
        return dict(schema=f"hepta.hia.pair8-{mode}-offline-receipt.v1", status="PASS", sources=sources,
            **extra_result,
            runtime_binary_sha256=runtime_sha256, installation=pins, qualification_inputs_sha256=inputs,
            driver_checks=checks, recorded_elapsed_ns=c.nanos(d["elapsed_ns"]), scope=c.SCOPE,
            ssh=dict(profile=c.PROFILE, recorded_cleanups=2, credential_removals=6, command_captures=[count, count2]),
            transport=first, local=build, verified_files=len(e.entries), verified_inventory_sha256=fingerprint(e.entries),
            operator=dict(profile=PROFILE, claims=CLAIMS, scope=scope, package_sha256=PACKAGE,
                          package_bytes=len(cases[0][1]), transport=second, verifier_processes=2,
                          matching_reused_verifiers=2, verified_exit=0, changed_proof_exit=2,
                          changed_proof_sha256=CHANGED, changed_proof_refusal=REFUSAL["code"],
                          execution_authority=False, release_qualified=False),
            evidence={k: e.entries[k] for k in ("report.json", "calls.jsonl", "private-local-ssh-cleanup.json",
                      "local/behavior.json", "local/build.json", "local/recheck.json", "local/package-receipt.json",
                      "operator/calls.jsonl", "operator/private-local-ssh-cleanup.json")})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("directory", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--worker-package-review", action="store_true")
    mode.add_argument("--worker-checked-publication", action="store_true")
    mode.add_argument("--worker-native-refinement", action="store_true")
    mode.add_argument("--worker-scalar-v9", action="store_true")
    mode.add_argument("--worker-frozen-baseline", action="store_true",
                      help="Check all 52+8 original owners and the separate static baseline preflight")
    parser.add_argument("--report-sha256", default=REPORT)
    parser.add_argument("--runtime-sha256", default=c.BINARY_SHA)
    args = parser.parse_args(argv)
    try:
        result = summarize(args.directory, args.report_sha256, args.runtime_sha256,
                           worker_review=args.worker_package_review, publication=args.worker_checked_publication,
                           native=args.worker_native_refinement, scalar_v9=args.worker_scalar_v9,
                           frozen=args.worker_frozen_baseline)
    except Exception as exc:
        tb = exc.__traceback__
        lines = []
        while tb:
            filename = tb.tb_frame.f_code.co_filename
            if filename in (__file__, c.__file__):
                lines.append(("base" if filename == c.__file__ else "operator", tb.tb_lineno))
            elif filename.endswith("/check_native.py"):
                lines.append(("native", tb.tb_lineno))
            elif filename.endswith("/check_scalar_v9.py"):
                lines.append(("scalar_v9", tb.tb_lineno))
            elif filename.endswith("/check_baseline.py"):
                lines.append(("baseline", tb.tb_lineno))
            tb = tb.tb_next
        print(wire(dict(status="HOLD", checker_lines=lines)).decode())
        return 1
    print(wire(result).decode())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
