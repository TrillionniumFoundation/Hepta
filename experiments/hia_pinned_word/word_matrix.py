"""Four Agent admissions. Exercise an unaligned success and one-byte-short trap."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_buffers import buffer_observation
from hepta.hia_machine_encoding_native import CheckedMachineEncoding
from hepta.hia_machine_x64 import _checked_encoding_scope
from hepta.hia_safe_core import ARTIFACT_OBLIGATIONS, ARTIFACT_PROFILE_V3
from tests.test_hia_safe_core_word_memory import word_document
from tests.test_hia_agent_buffer_lifecycle import workload
from tools.hia_agent_native_qualification import Session, ToolClient
from tools.qualify_hia_agent_buffer_lifecycle import require


def run(service, enc, kind, order):
    key = kind + "-" + order
    s = Session(ToolClient(service.call), prefix="proof/" + key)
    value = 0x0102030405060708
    word = value.to_bytes(8, "big" if order == "be" else "little")
    after = b"\xaa" + word + b"\xbb"
    before = after if kind == "load" else b"\xaa" + bytes(8) + b"\xbb"
    abi = "readbuf" if kind == "load" else "mutbuf"
    cases = [{"function": "word_access", "arguments": [{"bytes_hex": before.hex()}, offset, value],
              "expected": {"status": "trapped"} if offset == 3 else
                          {"status": "returned", "values": [int(kind == "load")]}}
             for offset in (1, 3)]
    s.freeze(workload(cases, function="word_access", extent=32),
        objective={"schema": "hepta.hia.agent.objective.v1", "metric": "artifact_bytes",
                   "required_claims": ["core_admission", "encoding_check", "lowering_refinement"],
                   "allow_unchanged": True, "min_improvement_ratio": 0})
    c = s.import_program(word_document(kind, order))
    ac = s.verify(c)
    previous = enc.owner.calls["bswap"]
    built = s.emit(c, receipts=[ac["verification_receipt"]])
    encoded = s.encoding(c, built)
    swaps = enc.owner.calls["bswap"] - previous
    require((swaps > 0) == (order == "be"), "unexpected use of BSWAP")
    args = s.arguments(candidate=c, base_program=None,
        validation_profile=s.profiles["validation_borrowed_word"], claims=["lowering_refinement"],
        subject={"kind": "native_artifact", "backend_profile": s.backend,
                 "native_artifact": built["native_artifact"], "build_receipt": built["build_receipt"]})
    proof = s.client.result("hia_verify", args)
    require(proof == s.client.result("hia_verify", args), "receipt replay changed")
    require(previous + swaps == enc.owner.calls["bswap"], "verifier called the encoder")
    results = (ac, encoded, proof)
    require(all(row["checks"][0]["status"] == "proved" for row in results), "missing proof")
    check = proof["checks"][0]
    e = s.read_json(check["evidence_artifact"])
    queries = [(r["name"], r["result"]) for r in e["validation"]["obligations"]]
    require(e["profile"] == ARTIFACT_PROFILE_V3 and tuple(queries) == ARTIFACT_OBLIGATIONS, "wrong theorem")
    ev = s.evaluate(built, built, receipts=[r["verification_receipt"] for r in results])
    require(ev["outcome"] == "unchanged" and ev["planned_workload_complete"], "incomplete evaluation")
    observations = s.read_json(ev["measurements"])["observations"]
    require(len(observations) == 2, "expected return and trap")
    for row, expected, data in zip(observations, cases, [after, before]):
        for key2 in ("baseline_vm", "candidate_vm", "baseline_native", "candidate_native"):
            result = row[key2]
            require(result["buffers"] == [buffer_observation(0, abi, data)], "wrong caller bytes")
            require(result["status"] == expected["expected"]["status"], "wrong machine result")
    return {"operation": key, "proof": check["status"], "profile": e["profile"],
            "replay_identical": True, "bswap_calls": swaps, "obligations": queries,
            "object_sha256": e["artifact_binding"]["object_sha256"],
            "image_sha256": e["artifact_binding"]["final_image_sha256"],
            "checker_sha256": e["checker_sha256"], "solver": e["solver"],
            "proof_grants_execution": check["execution_authority_granted"],
            "native_vm_buffer_match": True, "observation_statuses": [r["candidate_native"]["status"] for r in observations],
            "unaligned_success_bytes": after.hex(), "short_trap_bytes": before.hex()}


enc = CheckedMachineEncoding(str(Path(sys.argv[1]).resolve(strict=True)),
    "ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e")
enc.check()
with _checked_encoding_scope(enc.owner), tempfile.TemporaryDirectory(prefix="word-proof-") as folder:
    service = HIAAgentService(Path(folder) / "state")
    try:
        rows = []
        for op in ("load", "store"):
            for order in ("be", "le"):
                rows.append(run(service, enc, op, order))
                enc.check()
    finally:
        service.close()
enc.check()
print(json.dumps({"rows": rows, "encoder": dict(enc.identity), "scalar_release_selected": False}, sort_keys=True))
