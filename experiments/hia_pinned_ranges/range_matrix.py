"""Retain multi-range fixture objects and ELF files. Replay each query separately."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

import z3
from hepta.hia_machine_encoding_native import CheckedMachineEncoding
from hepta.hia_machine_x64 import _checked_encoding_scope
from hepta.hia_program import verify_program
from hepta.hia_program_native import compile_program_machine, emit_program_machine
from hepta.hia_safe_core import (
    validate_safe_core_artifact, MULTI_WORD_LAYOUT, MULTI_WORD_ARTIFACT_PROFILE, ARTIFACT_OBLIGATIONS,
)
from tests.test_hia_safe_core_word_memory import ranges_document


def require(value, message):
    if not value:
        raise ValueError(message)


def main():
    enc = CheckedMachineEncoding(str(Path(sys.argv[1]).resolve(strict=True)),
        "ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e")
    root = Path(sys.argv[2]).resolve()
    root.mkdir()
    reports = []
    for n in (2, 3):
        for order in product(("readbuf", "mutbuf"), repeat=n):
            label = "".join(p[0] for p in order)
            work = root / label
            work.mkdir()
            core = verify_program(ranges_document(order))
            manifest = (("ranges", 32),)
            enc.check()
            swaps = enc.owner.calls["bswap"]
            with _checked_encoding_scope(enc.owner):
                image = emit_program_machine(core, foreign_buffer_exports=manifest)
                compile_program_machine(image, program=core, output=work / "candidate.so", linker="ld")
            enc.check()
            used = enc.owner.calls["bswap"] - swaps
            require(used > 0, "missing checked BSWAP")
            (work / "candidate.o").write_bytes(image.object_bytes)
            (work / "core.json").write_bytes(core.canonical_bytes)
            report = validate_safe_core_artifact(core, image.object_bytes, (work / "candidate.so").read_bytes(),
                profile_version=3, artifact_layout=MULTI_WORD_LAYOUT, foreign_buffer_exports=manifest,
                timeout_ms=60000, query_directory=work / "queries")
            require(report["complete"] and report["profile"] == MULTI_WORD_ARTIFACT_PROFILE and
                    report["status"] == "smt_validated", "wrong proof")
            require(tuple((r["name"], r["result"]) for r in report["obligations"]) == ARTIFACT_OBLIGATIONS,
                    "wrong obligation results")
            (work / "validation.json").write_text(json.dumps(report, indent=2, sort_keys=True))
            for item in report["obligations"]:
                data = (work / "queries" / item["query_file"]).read_bytes()
                require(sha256(data).hexdigest() == item["query_sha256"], "changed query")
                solver = z3.Solver(ctx=z3.Context())
                solver.set(timeout=60000)
                solver.from_string(data.decode())
                require(str(solver.check()) == item["expected"], "independent query replay differs")
            row = {"order": label, "result": report["status"], "replayed": len(report["obligations"]),
                   "object": report["subject"]["object_sha256"], "image": report["subject"]["final_image_sha256"],
                   "bswap": used}
            reports.append(row)
            print(json.dumps(row, sort_keys=True), flush=True)
    enc.check()
    require(len(reports) == 12, "incomplete permission matrix")
    print(json.dumps({"encoder": dict(enc.identity), "profiles": len(reports),
                      "original_queries": 60, "fresh_replays": 60, "executed_candidate": False}, sort_keys=True))


if __name__ == "__main__":
    main()
