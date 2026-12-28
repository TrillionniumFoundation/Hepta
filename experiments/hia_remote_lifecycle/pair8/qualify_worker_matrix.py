#!/usr/bin/env python3
# Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
"""Exercise the twelve Pair8 encodings through a selected trusted Worker installation.

Use python -IB qualify_worker_matrix.py --hepta <f68c664 source> --installed <wheel target>.
Run locally with the exact Python installation and Z3 4.15.4. No SSH, MCP or image loading.
"""
import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time


def require(ok):
    if not ok:
        raise ValueError("Worker matrix mismatch")


def sha(raw):
    return sha256(raw).hexdigest()


def pinned(path, expected):
    raw = path.read_bytes()
    require(sha(raw) == expected)
    return raw


def qualify(root, installed):
    require(sys.flags.isolated and sys.dont_write_bytecode)
    source = pinned(root/"benchmarks/hia_checked_plan/minimum.hepta",
                    "755a2602898569c2a483a1e1832434520118285b6afe16e99a9faeb9a8ee903b")
    matrix = json.loads(pinned(root/"docs/evidence/hia-pair8/matrix.json",
                    "3fe289200f5374193692af41b502ec31c51ffacdd88c99d59d6e8e0f954132da"))
    tests = root/"tests/test_hia_pair8_worker.py"
    raw = pinned(tests, "68e76f9ce8731991938cf73b73088c2c5a5d2d2e1ffcf2cd5b16a0099347679f")
    sys.path.insert(0, str(installed))
    from hepta import hia_pair8, hia_pair8_package, hia_pair8_worker
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_agent_store import wire
    from hepta.hia_optimization import OptimizationRejected
    from hepta.hia_agent_contract import installation_manifest
    require(Path(hia_pair8.__file__).resolve().parent == installed/"hepta")
    installation = installation_manifest()
    require(installation == dict(worker_sha256="65b63bacd77d8eaec99cb1116901703895506955dcd1130acf2cb217445025ef",
        backend_sha256="8308a2fe5cc0641e8504f6fd0cd18ba4e0d89bef3e6a409cd9fc026cc06b2fcc",
        catalog_sha256="e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9"))
    fixture = importlib.util.module_from_spec(importlib.util.spec_from_file_location("worker_controls", tests))
    exec(compile(raw, str(tests), "exec"), fixture.__dict__)

    class Installed(fixture.WorkerReview):
        @classmethod
        def invoke(cls, args, data=b"", *, env=None):
            return subprocess.run([*cls.command, *args], cwd=installed, input=data, capture_output=True,
                                  timeout=60, env=cls.env if env is None else env)

    start = time.monotonic()
    try:
        Installed.setUpClass()
        t = Installed()
        require(t.installation == installation)
        programs = {}
        for i, relation in enumerate(("eq", "ne", "lt", "le", "gt", "ge")):
            for order in (0, 1):
                text = source.replace(b"compare.lt", b"compare."+relation.encode())
                if order:
                    text = text.replace(b"select(lt,x,y)", b"select(lt,y,x)")
                core = assemble_program(text)
                programs[bytes((i, order)).hex()] = core, hia_pair8.build_pair8(core)
        verified = {}
        rejected = changed = 0
        for cell in matrix["rows"]:
            source_id, image_id = cell["source"], cell["image"]
            candidate, built = programs[image_id]
            try:
                package, review = hia_pair8_package.package_pair8(programs[source_id][0], candidate,
                    built.object_bytes, built.final_bytes)
            except OptimizationRejected as error:
                require(str(error) == "E_HIA_OPT_NOT_VERIFIED: rejected: a scalar/effect/trap counterexample exists"
                        and cell["status"] == "refuted")
                rejected += 1
                continue
            require(cell["status"] == "smt_validated")
            name = source_id+"/"+image_id
            key = "installed-pair/"+name
            ref = t.upload(package, key)
            request = hia_pair8_worker.request_bytes(installation, t.profile, ref, key)
            reply = t.checked(request, t.options(sha(package)))
            require(wire(reply["review"]) == wire(review) and reply["package_sha256"] == sha(package)
                    and reply["request_sha256"] == json.loads(request)["request_sha256"])
            verified[name] = reply["package_sha256"]
            if source_id == image_id:
                doc = json.loads(package)
                doc["proof"]["core_queries"][0]["result"] = "sat"
                payload = wire(doc)+b"\n"
                key = "installed-refusal/"+name
                ref = t.upload(payload, key)
                request = hia_pair8_worker.request_bytes(installation, t.profile, ref, key)
                reply = t.checked(request, t.options(sha(payload)), code=2)
                require(reply["reason"] == "fresh checked package differs" and "review" not in reply
                        and reply["request_sha256"] == json.loads(request)["request_sha256"]
                        and reply["package_sha256"] == sha(payload))
                changed += 1
        require(len(verified) == 40 and rejected == 104 and changed == 12)
        require(sha(wire(verified)) == "1a7e1f163427de0fb27c7d01b3866d2f75745dc9914d09c9afd81dda210f9107")
        return dict(status="PASS", worker_installation=installation, package_inventory_sha256=sha(wire(verified)),
                    pair8_matrix_cells=144, distinct_instructions=12, elapsed_seconds=round(time.monotonic()-start,3),
                    core_counterexamples_before_packaging=rejected, packages_reverified_by_worker=len(verified),
                    rehashed_core_result_mutations_refused=changed, execution_authority=False, network_used=False,
                    image_executed=False)
    finally:
        Installed.doClassCleanups()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--hepta", type=Path, required=True)
    parser.add_argument("--installed", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = qualify(args.hepta.resolve(strict=True), args.installed.resolve(strict=True))
    except Exception:
        print('{"status":"HOLD"}')
        raise SystemExit(1)
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
