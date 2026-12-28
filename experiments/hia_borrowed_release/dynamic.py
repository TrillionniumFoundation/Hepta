"""Exercise real checked releases with full-width data, unaligned offsets and both endian orders."""
from pathlib import Path
import json
import sys

from hepta.hia_agent_service import HIAAgentService
from hepta.hia_machine_x64 import _selected_owner
from hepta.hia_scalar_call_execution_scope import BORROWED_WORD, BORROWED_RANGES, borrowed_word_execution_scope
from hepta.hia_assurance_profile import release_objective
from tests.test_hia_safe_core_word_memory import word_document, ranges_document
from tests.test_hia_agent_buffer_lifecycle import workload
from tools.hia_agent_native_qualification import Session, ToolClient

PIN = "ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e"
root = Path(sys.argv[2])
root.mkdir(mode=0o700, exist_ok=False)


def check(value, message):
    if not value:
        raise ValueError(message)


def run(name, program, args, result, expected, profile):
    entry = program["functions"][0]["name"]
    with borrowed_word_execution_scope(profile, encoding_manifest=str(Path(sys.argv[1]).absolute()),
                                       encoding_manifest_sha256=PIN):
        service = HIAAgentService(root / name)
        try:
            s = Session(ToolClient(service.call), prefix=name)
            frozen = workload([{"function":entry, "arguments":args,
                "expected":{"status":"returned", "values":[result]}}], function=entry, extent=32, warmup=1, repetitions=2)
            s.freeze(frozen, baseline=s.artifact(program), objective=release_objective())
            c = s.import_program(program)
            checked = s.verify(c, base=c, claims=["core_admission","behavior_equivalence"])
            receipts = [checked["verification_receipt"]]
            built = s.emit(c, receipts=receipts)
            count = _selected_owner().calls["bswap"]
            check(count > 0, "BSWAP not observed")
            release = s.read_json(s.manifest["resources"]["checked_release"])
            p = s.client.result("hia_verify", s.arguments(candidate=c, base_program=None,
                validation_profile=release["native_validation_profile"], claims=["lowering_refinement"],
                subject={"kind":"native_artifact", "backend_profile":s.backend, "native_artifact":built["native_artifact"],
                         "build_receipt":built["build_receipt"]}))
            check(p["checks"][0]["status"] == "proved", "exact formal proof incomplete")
            receipts.append(p["verification_receipt"])
            e = s.evaluate(built, built, receipts=receipts)
            check(e["outcome"] == "unchanged" and e["planned_workload_complete"], "evaluation " + e["outcome"])
            adopted = s.client.result("hia_adopt", s.arguments(target_slot=name,
                expected_current={"generation":"0","epoch":"0"}, candidate_artifact=built["native_artifact"],
                evaluation_receipt=e["evaluation_receipt"], verification_receipts=receipts))
            lease = service.acquire_slot(name)
            try:
                observation = service.invoke_lease(lease, entry, args)
                check(observation["status"] == "returned" and observation["values"] == [result], "lease mismatch")
                data = [service.store.get(b["artifact"], kind="invocation-buffer")[0].hex() for b in observation["buffers"]]
                check(data == expected, "caller memory differs")
            finally:
                service.release_slot(lease)
            rollback = s.client.result("hia_rollback", s.arguments(target_slot=name, expected_current=adopted["current"],
                retained_generation="0", reason="restore test baseline"))
            check(rollback["current"] == {"generation":"0","epoch":"2"}, "rollback mismatch")
            print(json.dumps({"case":name, "status":"proved", "profile":profile, "encoder_bswap":count,
                "elf":built["native_artifact"]["sha256"], "full_rax":result, "lease_buffers":data,
                "adopted":adopted["current"], "rollback":rollback["current"]}, sort_keys=True), flush=True)
        finally:
            service.close()


src = {"bytes_hex":"aafe0123456789abcdbb"}
target = {"bytes_hex":"1234000000000000000056"}
value = 0xfe0123456789abcd
run("unaligned-load", word_document("load", "be"), [src, 1, value], 1, [src["bytes_hex"]], BORROWED_WORD)
run("unaligned-store", word_document("store", "be"), [target, 2, value], 0, ["1234fe0123456789abcd56"], BORROWED_WORD)
run("unaligned-copy", ranges_document(), [src, target, 1, 2], 0,
    [src["bytes_hex"], "1234cdab8967452301fe56"], BORROWED_RANGES)
