"""Offline checks of the 8476a26 evidence. No generated code is executed."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
HEAD = "8476a26e6890ff57d5525af0154adc89d94c57b6"
TREE = "e22fa1bc816a03d817e5d3ff9d3548d7d77523dc"
COLD = "e4d05abc9ad751b8845454f3d62b7386f7a22b15f619fb342d438b144ea0fd28"
OBJECT = "f84ed62f275337a0aad8d69a4216116efb6791147b468d9f04f69d2f11f344f6"
FLAT = "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
SCALARS = ["f32", "f66", "f67", "f92", "f96", "f97", "f98", "f99"]


def need(ok):
    if not ok:
        raise ValueError("inconsistent evidence")


def check(report, pairs, static, front):
    chain, public = report["chain"], report["public_profiles"]
    worker, scope = chain["compiler"], report["scope"]
    need(all(x["status"] == "PASS" for x in (report, pairs, static, front)))
    need(chain["head"] == pairs["commit"] == HEAD and chain["tree"] == pairs["tree"] == TREE)
    need(all(x["cold_sha256"] == COLD for x in (chain, pairs, static, front)))
    need(chain["processes"] == len(chain["times"]) == 73 and chain["tool_calls"] == 71
         and len(chain["worker_checks"]) == 19 and all(x is True for x in chain["worker_checks"].values()))
    need(chain["manifest_files"] == 225 and chain["m0_native_calls"] == 38
         and chain["m3_generation_calls"] == pairs["m3_generation_calls"] == 175
         and pairs["m3_installation_calls"] == 16 and chain["controlled_installation_interruptions"] == 3
         and chain["manifest_pins"]["install"]["sha256"] == pairs["m3_manifest_sha256"]
         and chain["reports"]["m3-gen/result.json"] == pairs["generation_result_sha256"])
    intake = report["native_intake"]
    need(intake["m3_module_compiler_sha256"] == pairs["m3_image_sha256"]
         and intake["native_core_receipts_checked"] == 2
         and intake["fresh_execution_on_receipt_replay"] is False
         and set(intake["per_phase_calls"]) == {"import", "verification", "emission"}
         and all(row == {"json_decode_identity": 3, "core_admission_identity": 1,
                         "json_canonical_identity": 1} for row in intake["per_phase_calls"].values()))
    need(worker["canonical_core_sha256"] == report["worker_core_sha256"]
         == public["core_inputs"]["flat"]["core_sha256"]
         and worker["object_sha256"] == report["layout"]["worker"]["sha256"] == OBJECT)
    need(worker["native_target_executions"] == scope["worker_object_native_invocations"] == 0
         and scope["worker_object_only"] is True and not worker["compiler_entry_f0_exported"]
         and public["worker_object_linked"] is scope["release_qualified"] is False
         and report["inputs_rechecked"] is True)
    need(report["layout"]["identity"]["body_bytes"] == 628030 and len(report["rejected_layout_controls"]) == 8)
    scalar = public["scalar_rebuild"]
    need(scalar["native_calls"] == 5424 and scalar["vm_disagreements"] == 0
         and sorted(scalar["exports"]) == SCALARS and scalar["input_object_sha256"] == OBJECT
         and all(row["cases"] == 678 and row["permissions"] == "r-xp" for row in scalar["exports"].values())
         and scalar["sealed_descriptor_verified_before_and_after"] and scalar["observed_echild"])
    need(public["public_elf"]["exports"] == ["f0"] and public["public_elf"]["text_sha256"] == FLAT
         and public["public_elf"]["object_sha256"] != OBJECT and public["rejected_swapped_abis"] == 2
         and len(public["rejected_profile_pairs"]) == 6 and not public["standalone_elf"]["dynamic_loader"])
    built = {r["case"]: r["produced_sha256"] for r in public["native_compiler_calls"]}
    cli = {r["case"]: r for r in public["cli_calls"]}
    need(len(built) == 9 and len(cli) == 12 and all(cli["reject-" + k]["returncode"] == 2
         for k in ("empty", "header", "malformed")))
    for kind, pin in (("flat", FLAT), ("scalar", OBJECT), ("elf", public["public_elf"]["object_sha256"]),
                      ("exec", public["standalone_elf"]["sha256"])):
        need(built["shared-to-" + kind] == pin)
        if kind != "flat":
            need(built["slot-to-" + kind] == pin)
        key = {"elf": "E3-to-object", "exec": "exec-to-E3"}.get(kind, "E3-to-" + kind)
        need(cli[key]["output_sha256"] == pin and cli[key]["returncode"] == 0)
    e = pairs["execution"]
    need(e["assembly_count"] == front["accepted_assemblies"] == 36 and len(e["v2"]) == 12
         and e["x86_linux_execs"] == e["aarch64_emulated_exit_requests"] == static["executions"] == 192
         and not e["aarch64_hardware"] and not e["aarch64_kernel_exec"])
    x86 = []
    for key in sorted(e["v2"]):
        ref, row = front["rows"][key]["v2"], static["valid"][key]
        need(e["v2"][key] == {"assembly_sha256": ref["assembly_sha256"], "core_sha256": ref["core_sha256"],
              "text": ref["x64"], "native_wire_sha256": ref["wire_sha256"]})
        need(all(row[k] == v for k, v in e["v2"][key].items()))
        x86.extend([key, i, row["executables"][i], code] for i, code in enumerate(row["exit_codes"]))
    need(e["x86"] == x86 and len({x[2] for x in x86}) == 192)
    need(len({r[1] for r in e["arm"]}) == 192)
    for (key, _, _, code), (packet, _, observed) in zip(x86, e["arm"], strict=True):
        need(packet[:28] == key + front["rows"][key]["v2"]["arm64"] and observed == code)
    for name, pin in report["driver_sha256"].items():
        need(Path(name).name == name and sha256((HERE / name).read_bytes()).hexdigest() == pin)


class Snapshot(unittest.TestCase):
    def setUp(self):
        self.docs = [json.loads((HERE / name).read_bytes()) for name in
                     ("replay.json", "pairs.json", "b3-static.json", "b3-front.json")]

    def test_full(self):
        check(*self.docs)

    def test_controls(self):
        changes = [
            (0, "chain.head", "other"), (0, "chain.processes", 72),
            (0, "chain.compiler.compiler_entry_f0_exported", True),
            (0, "native_intake.per_phase_calls.import.json_decode_identity", 2),
            (0, "native_intake.fresh_execution_on_receipt_replay", True),
            (0, "scope.worker_object_native_invocations", 1), (0, "scope.release_qualified", True),
            (0, "public_profiles.public_elf.object_sha256", OBJECT),
            (0, "public_profiles.scalar_rebuild.vm_disagreements", 1),
            (0, "public_profiles.scalar_rebuild.exports.f66.cases", 0),
            (0, "public_profiles.scalar_rebuild.exports.f32.permissions", "rw-p"),
            (1, "execution.aarch64_hardware", True), (1, "m3_manifest_sha256", ""),
            (1, "execution.v2.0000.native_wire_sha256", ""),
            (2, "valid.0000.native_wire_sha256", ""), (3, "rows.0000.v2.wire_sha256", "")]
        for index, path, value in changes:
            with self.subTest(path=path):
                changed = deepcopy(self.docs)
                fields = path.split(".")
                row = changed[index]
                for key in fields[:-1]:
                    row = row[key]
                row[fields[-1]] = value
                with self.assertRaises(ValueError):
                    check(*changed)


if __name__ == "__main__":
    unittest.main()
