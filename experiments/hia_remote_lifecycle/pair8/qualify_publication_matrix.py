#!/usr/bin/env python3
# Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
"""Reprove all 144 Pair8 cells with the ordinary Worker and require static publication for every proof."""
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


def qualify(root):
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
    require(pins == dict(worker_sha256="0f1b6fe5d98b21769876f1581871c7c9c1cb51b97cf38171759b5c25916f1d54",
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

    for baseline in programs:
        with tempfile.TemporaryDirectory(prefix="hia-pair8-static-") as temporary:
            work = Path(temporary).resolve()
            state, inputs = work/"state", work/"inputs"
            inputs.mkdir()
            env = dict(PATH="/nonexistent", HOME=str(work), TMPDIR=str(work), LC_ALL="C.UTF-8")

            def invoke(module, args, stdin=b""):
                proc = subprocess.run([sys.executable, "-B", "-E", "-s", "-m", module, *args],
                                      input=stdin, capture_output=True, cwd=root, timeout=90, env=env)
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
                    published = json.loads(invoke("hepta", ["--bootstrap","package-pair8",work/baseline,
                        "--candidate",work/image,"--route","standalone-hia","--object",obj,"--image",elf,"-o",target,*flags]))
                    checked = json.loads(invoke("hepta", ["--bootstrap","recheck-pair8-package", target,
                                                        "--expected-sha256",pin,*flags]))
                    require(target.read_bytes() == payload and wire(published) == wire(dict(checked,
                            publication=dict(bytes=len(payload),sha256=pin))))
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
                    accepted[baseline+"/"+image] = pin

    require((matched, reflexive, refuted, len(accepted)) == (28, 12, 104, 40))
    inventory = digest(wire(accepted))
    require(inventory == "1a7e1f163427de0fb27c7d01b3866d2f75745dc9914d09c9afd81dda210f9107"
            and worker.installation_manifest() == pins)
    return dict(status="PASS", installation=pins, elapsed_seconds=round(time.monotonic()-start,3),
                pair8_matrix_cells=144, instructions=12, worker_counterexamples=refuted,
                worker_core_identity=reflexive, worker_core_equivalence_smt=matched,
                packages_published_and_rechecked=len(accepted), package_inventory_sha256=inventory,
                image_executed=False, runtime_mcp=False, deployment_authority=False, release_qualified=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--hepta", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(qualify(args.hepta.resolve(strict=True)), separators=(",",":"), sort_keys=True))
