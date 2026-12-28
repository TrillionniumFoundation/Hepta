#!/usr/bin/env python3
# Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
"""Reprove all 144 Pair8 cells with the ordinary Worker and recheck all 40 admitted native builds."""
import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time


def require(ok):
    if not ok:
        raise ValueError("Unexpected Pair8 publication matrix result")


def digest(raw):
    return sha256(raw).hexdigest()


def qualify(root, index, retain=None):
    if retain is not None:
        retain.mkdir(mode=0o700, exist_ok=False)
    require(sys.flags.isolated and sys.dont_write_bytecode)
    text = (root/"benchmarks/hia_checked_plan/minimum.hepta").read_bytes()
    history = (root/"docs/evidence/hia-pair8/matrix.json").read_bytes()
    require(digest(text) == "755a2602898569c2a483a1e1832434520118285b6afe16e99a9faeb9a8ee903b"
            and digest(history) == "3fe289200f5374193692af41b502ec31c51ffacdd88c99d59d6e8e0f954132da")
    rows = json.loads(history)["rows"]
    sys.path.insert(0, str(root))
    from hepta import hia_pair8, hia_pair8_package as package, hia_pair8_worker as worker
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_agent_service import HIAAgentService
    from hepta.hia_agent_store import wire
    from tools.hia_agent_native_qualification import Session, ToolClient
    pins = worker.installation_manifest()
    require(pins == dict(worker_sha256="b764de12f8c1b724053854add92c95a456f93a3f520d1dfe70e0eece41f03615",
        backend_sha256="8308a2fe5cc0641e8504f6fd0cd18ba4e0d89bef3e6a409cd9fc026cc06b2fcc",
        catalog_sha256="e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9"))
    start = time.monotonic()
    programs, native = {}, {}
    for i, relation in enumerate(("eq", "ne", "lt", "le", "gt", "ge")):
        for order in (0, 1):
            code = text.decode().replace("compare.lt", "compare."+relation)
            if order:
                code = code.replace("select(lt,x,y)", "select(lt,y,x)")
            name = bytes((i, order)).hex()
            programs[name] = code
            native[name] = hia_pair8.build_pair8(assemble_program(code))
    require(len(rows) == 144 and {(r["source"],r["image"]) for r in rows} == {
        (a,b) for a in programs for b in programs})
    accepted = {}
    reflexive = refuted = matched = 0

    linker = "d2766988b6a1b1d1518cdc09242e726d1f24e151e16410ada3092b11ffd9081b"
    require({b.linker_sha256 for b in native.values()} == {linker})
    receipt_pins, snapshots = {}, {}
    for baseline in list(programs)[index::2]:
        with tempfile.TemporaryDirectory(prefix="hia-pair8-static-") as temporary:
            work = Path(temporary).resolve()
            state, inputs = work/"state", work/"inputs"
            inputs.mkdir()
            env = dict(PATH="/nonexistent", HOME=str(work), TMPDIR=str(work), LC_ALL="C.UTF-8")

            def invoke(module, args, stdin=b""):
                proc = subprocess.run([sys.executable, "-B", "-E", "-s", "-m", module, *args],
                                      input=stdin, capture_output=True, cwd=root, timeout=90, env=(dict(env,PATH="/usr/bin") if "--new-native-build-root" in args else env))
                require(proc.returncode == 0 and not proc.stderr)
                return proc.stdout

            with closing(HIAAgentService(state, artifact_roots=[inputs])) as service:
                require(service.identities == pins)
                client = ToolClient(service.call, validate=False)
                session = Session(client, prefix="matrix-"+baseline)
                session.freeze(dict(schema="hepta.hia.agent.workload.v1", warmup_iterations=0, repetitions=1,
                                    cases=[dict(function="calculate", arguments=[1, 2])]))
                refs = {name: session.import_program(code, format="hia-asm.v2") for name, code in programs.items()}
                raw = {name: session.read(ref) for name, ref in refs.items()}
                for name, data in raw.items():
                    require(data == assemble_program(programs[name]).canonical_bytes)
                    (work/name).write_bytes(data)
                for row in (r for r in rows if r["source"] == baseline):
                    image = row["image"]
                    issued = session.verify(refs[image], base=refs[baseline],
                                            claims=["core_admission","behavior_equivalence"])
                    key = client.records[-1]["arguments"]["request_key"]
                    first, second = issued["checks"]
                    require(first["status"] == "proved")
                    if row["status"] == "refuted":
                        require(second["status"] == "refuted")
                        refuted += 1
                        continue
                    require(row["status"] == "smt_validated" and second["status"] == "proved")
                    built = native[image]
                    payload, review = package.package_pair8(raw[baseline], raw[image], built.object_bytes, built.final_bytes)
                    pin = digest(payload)
                    upload = session.artifact(payload.decode())
                    request = worker.request_bytes(pins, session.profiles["artifact"], upload,
                                                   client.records[-1]["arguments"]["request_key"])
                    command = ["--pair8-package-review-profile", worker.PROFILE, "--state-root", state,
                               "--artifact-root", inputs, "--expected-package-sha256", pin, "--request-json-stdin"]
                    for field, value in pins.items():
                        command += ["--expected-"+field.replace("_", "-"), value]
                    report = invoke("hepta.hia_agent_worker", command, request)
                    require(wire(json.loads(report)["review"]) == wire(review))
                    obj, elf, request_path, report_path, target = (
                        work/(image+suffix) for suffix in (".o", ".so", ".in", ".out", ".json"))
                    for path, data in ((obj,built.object_bytes), (elf,built.final_bytes),
                                       (request_path,request), (report_path,report)):
                        path.write_bytes(data)
                    flags = ["--worker-state-root",state,"--worker-artifact-root",inputs,
                             "--worker-review-request",request_path,"--worker-review-report",report_path,
                             "--expected-worker-review-sha256",digest(report),"--worker-verification-key",key,
                             "--expected-core-receipt-sha256",issued["verification_receipt"]["sha256"]]
                    target.write_bytes(payload)
                    selected = ["--bootstrap","recheck-pair8-package",target, "--expected-sha256",pin,
                                "--expected-linker-sha256",linker,*flags]
                    with tempfile.TemporaryDirectory(dir=work) as holder:
                        build_state=Path(holder)/"build"
                        issued_build=json.loads(invoke("hepta",[*selected,"--new-native-build-root",build_state]))
                        nb=issued_build["native_build_refinement"]
                        checked=json.loads(invoke("hepta",[*selected, "--recheck-native-build-root",build_state,
                            "--expected-build-receipt-sha256",nb["build_receipt_sha256"],
                            "--expected-refinement-receipt-sha256",nb["refinement_receipt_sha256"]]))
                        require(wire(checked)==wire(issued_build) and target.read_bytes()==payload)
                        checked.pop("native_build_refinement")
                        require(nb["method"]=="independent_safe_core_machine_validation"
                          and nb["subject_sha256"]==review["subject_sha256"]
                          and nb["required_claims_checked"]==["core_admission","behavior_equivalence","lowering_refinement"]
                          and len(nb["machine_query_sha256"])==5 and nb["native_build_receipt_checked"] is True
                          and all(nb[k] is False for k in ("native_execution_observed","deployment_authority",
                              "execution_authority","checked_release_available","release_qualified")))
                        receipt_pins[baseline+"/"+image]=[nb["build_receipt_sha256"],nb["refinement_receipt_sha256"]]
                        print("PASS", baseline, image, round(time.monotonic()-start,2),file=sys.stderr,flush=True)
                    gate = checked.pop("worker_release_evidence")
                    require(wire(checked) == wire(review) and gate["release_qualified"] is False
                            and gate["execution_authority"] is False and gate["deployment_authority"] is False
                            and gate["core_verification"]["receipt_sha256"] == issued["verification_receipt"]["sha256"])
                    proof = gate["core_verification"]
                    if image == baseline:
                        require(proof["method"] == "canonical_core_identity" and proof["worker_core_queries"] == 0
                                and proof["evidence_sha256"] == second["evidence_artifact"]["sha256"]
                                and "verification_sha256" not in proof)
                        reflexive += 1
                    else:
                        require(proof["verification_sha256"] == session.read_json(second["evidence_artifact"])["verification_sha256"])
                        matched += 1
                    if retain is not None:
                        with (retain / (baseline+"-"+image+".json")).open("xb") as stream:
                            snapshot = wire(dict(package=target.read_text(encoding="ascii"), evidence=issued_build))
                            stream.write(snapshot)
                        snapshots[baseline+"/"+image] = digest(snapshot)
                    accepted[baseline+"/"+image] = pin

    require(worker.installation_manifest() == pins)
    require((matched, reflexive, refuted, len(accepted))==(14,6,52,20))
    return dict(accepted=accepted, receipts=receipt_pins, snapshots=snapshots, installation=pins,
                linker_sha256=linker, elapsed_seconds=round(time.monotonic()-start, 3),
                refuted=refuted, matched=matched, reflexive=reflexive)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--hepta", type=Path, required=True)
    parser.add_argument("--index",type=int,choices=(0,1),required=True)
    parser.add_argument("--retain", type=Path, help="new private test directory for the optional mapping experiment")
    args = parser.parse_args()
    print(json.dumps(qualify(args.hepta.resolve(strict=True), args.index, args.retain), separators=(",",":"), sort_keys=True))
