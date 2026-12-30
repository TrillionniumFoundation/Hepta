# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare archived public provenance with a local source checkout. Never execute archived drivers."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PINS = {
    "COMPILER_INPUT_IDENTITIES.json": "dc98070457a5e58d42da86df71f197a47cfa74ca150bbd26979649244f9c3316",
    "PROTOCOL_PUBLIC.json": "1ba18be480aa80d3b7f8ed4663e00b84996151dab6a59f703e888589ad9558c1",
    "PUBLIC_RESULT.json": "f8b8e27c638a60296c8fb33359b9f72808ce818d6cfc633afd7a3c8a375b963d",
    "README_ZH.md": "8d143626d128e4e445dd97bd6ddbeb8d3371051dd0f5fa3d93529f38186510e3",
    "qualification/BUILD_DRIVER_PROVENANCE.json": "3aafeb743faad2026ec18e55e429f56ab278e5e4bac52dbd5cade6852398101a",
    "qualification/BUILD.json": "5651b1a63d8face53be94f2f8fc617f7ea826e6230fae2b09a822d58966cd89a",
    "qualification/CHUNK_PREPARATION_RESULT.json": "9fc0a131e5635198b8c8b040efccbbab1c7d01676b2d3eebf79fb9f5a135a6a9",
    "qualification/EMIT.json": "4048b935f95027d466fbe36298a5271e81ec4c29fc050283fd24afa680656fe0",
    "qualification/INDEPENDENT_SAVED_BYTE_AUDIT.json": "125006a905616aa8600a86af272d7eef14f72fbb1f488b54af519486cfbf9320",
    "qualification/MACHINE_INSPECTION.json": "386a68bcf76bcda2ecc557c46d0ce2b0dca68d2feef00397bc725362094da324",
    "qualification/PREPARATION_FAILURE_AND_RELOCATION.json": "66eda887b0b42d649c6a21758171827db9e72e8f04f0485e1fd3ba34fadf60c3",
    "qualification/REVISION.json": "357fe2ca856b39a70862793dcd4e3986299320a3e7c27d0d311b1aa17f538bc5",
    "qualification/V1_ABI_FAILURE_RESULT.json": "963cbd10f71e0a695bd221ef09c63fbce5ac256f7c9745982ad60580caef4574",
    "source/prepare_inputs.py": "e30381865689e3d3b64992145ca76ef7f3c89f3607f8f651b1d77c796b001b10",
    "source/residual85.hepta": "fb1ebf6b20c72edef76240dd5058cc603719b0d653cb19fff1688af1e0e720aa"
}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def compare(root, reference):
    docs = {}
    for key, expected in PINS.items():
        raw = (reference/key).read_bytes()
        require(sha256(raw).hexdigest()==expected,key)
        if key.endswith(".json"):
            docs[key] = json.loads(raw)
    inputs = docs["COMPILER_INPUT_IDENTITIES.json"]
    names = {}
    different = []
    for row in inputs:
        key = row["path"].split("/compiler/",1)[1]
        require(key not in names,"duplicate")
        names[key] = row["sha256"]
        current = (root/key).read_bytes()
        if sha256(current).hexdigest()!=row["sha256"]:
            different.append(key)
    protocol = docs["PROTOCOL_PUBLIC.json"]
    result = docs["PUBLIC_RESULT.json"]
    machine = docs["qualification/MACHINE_INSPECTION.json"]
    artifact = docs["qualification/BUILD.json"]
    audit = docs["qualification/INDEPENDENT_SAVED_BYTE_AUDIT.json"]
    emit = docs["qualification/EMIT.json"]
    revision = docs["qualification/REVISION.json"]
    decision = "REJECT_FRESH64_REGRESSION"
    require(protocol["candidate_decision"]==result["candidate_decision"]==audit["candidate_decision"]==decision
            and revision["candidate_adoption"] is False,"retained decision")
    require(result["build_sha256"]==machine["artifact"]["sha256"]==artifact["artifact_sha256"],"historical ELF")
    require(result["fresh64_result"]["sha256"]==revision["actual_fresh64_result_sha256"],"historical decision")
    require(protocol["generated_hia"]["sha256"]==PINS["source/residual85.hepta"],"original source")
    return dict(runtime_revision="27536d056f1e61517b6e3a02358461c034c149f6", public_files=len(PINS),
                historical_compiler_inputs=len(inputs), equal=len(inputs)-len(different), different=different,
                historical_build=machine["artifact"], historical_kind=artifact["binary_inventory"]["kind"],
                historical_fp_counts=machine["static_instruction_counts"], historical_emit=emit,
                fresh64_result_sha256=result["fresh64_result"]["sha256"], candidate_decision=decision)


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1]),Path(sys.argv[2])),indent=2,sort_keys=True))
