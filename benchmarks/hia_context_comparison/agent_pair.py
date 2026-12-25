"""Replay an explicit machine plan with the legacy 11-tool HIA MCP contract.

Pass a callable returning the decoded HIA response for a tool and arguments.
No deployment or adoption. Keep the run key and reuse it only for recovery.
For local reproduction, use the CLI with the clean source path and receipt.
"""
import base64
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HEPTA = "cb9167f7ccb31016b0b93e3b73fe09821dc56a27"
CATALOG = "61325aadc2fa6740c84037227c9410f5e299267d908cfbbd0be6b05eedfbfbf8"
SOURCE = """hia-asm.v2 hepta.hia.program.v8 context_bridge_demo
# Explicit wrapping arithmetic, typed constants and entry parameters.
fn transform(x:u8) -> (u8) effects() entry(entry)
block entry(*)
  increment:u8 = const 7
  answer:u8 = int.add.wrap(x,increment)
  ret(answer)
end
"""


def digest(data):
    return sha256(data).hexdigest()


def require(ok, label):
    if not ok:
        raise ValueError(label)


def polynomial(depth):
    rows = ["hia-asm.v2 hepta.hia.program.v8 layout_example", "fn transform(x:u8) -> (u8) effects() entry(entry)",
            "block entry(*)", "  seed:u8 = const 7"]
    prior = "seed"
    for i in range(1, depth + 1):
        rows += [f"  product{i}:u8 = int.mul.wrap({prior},x)", f"  term{i}:u8 = const {i+7}",
                 f"  value{i}:u8 = int.add.wrap(product{i},term{i})"]
        prior = f"value{i}"
    return "\n".join(rows + [f"  ret({prior})","end",""])

def answer(x, depth):
    y = 7
    for i in range(1, depth + 1):
        y = (y * x + i + 7) % 256
    return y

def example(depth):
    require(depth in range(0, 65, 8), "use one of the fixed examples")
    return polynomial(depth) if depth else SOURCE


def result_byte(i, depth):
    return answer(i, depth) if depth else (i + 7) % 256


def plan_for(core, depth):
    return {
        "schema": "hepta.hia.agent.machine-plan.v4",
        "core_sha256": core,
        "block_order": {
            "transform": [
                "entry"
            ]
        },
        "function_order": [
            "transform"
        ],
        "scratch_registers": {
            "r10": "r10",
            "r11": "r11"
        },
        "function_alignment": 1,
        "instruction_selection": {
            "alu_immediate": "imm8_if_exact",
            "move_immediate": "mov32_if_exact",
            "scalar_select": "branch"
        },
        "value_registers": {
            "transform": {
                "x": "r8",
                ("seed" if depth else "increment"): "r9"
            }
        }
    }


def prepare(checkout, depth):
    root = Path(checkout).resolve(strict=True)
    require(sys.flags.isolated and sys.dont_write_bytecode and
            subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip() == HEPTA
            and not subprocess.check_output(["git", "status", "--porcelain"], cwd=root), "checkout")
    sys.path.insert(0, str(root))
    from hepta import hia_agent_assembly as asm
    require(Path(asm.__file__).resolve() == root / "hepta/hia_agent_assembly.py", "assembly origin")
    source = example(depth)
    original = asm.assemble_program(source)
    conversion = asm.canonicalize_assembly(source, include_provenance=True)
    mapping = conversion["normalization_provenance"]
    require(original.canonical_bytes == asm.assemble_program(conversion["source"]).canonical_bytes
            and conversion["source_header"] == "hia-asm.v2" and conversion["canonical_header"] == "hia-asm.v1"
            and conversion["core_schema"] == "hepta.hia.program.v8"
            and mapping["complete"] and not mapping["mapping_grants_admission"], "normalization")
    return original, conversion, plan_for(original.sha256, depth)


def workload(depth):
    return {"cases": [{"arguments": [i], "expected": {"status": "returned", "values": [result_byte(i, depth)]},
                       "function": "transform"} for i in range(256)], "repetitions": 1,
            "schema": "hepta.hia.agent.workload.v1", "warmup_iterations": 0}


def exercise(call, checkout, run_key, depth=0):
    """Use an authenticated adapter and a fresh application run key.

    The adapter owns transport and polling. On pending status retry this same
    operation under its original identity. Never start a second candidate.
    """
    require(re.fullmatch("[a-zA-Z0-9_-]{1,80}", run_key), "stable key")
    program, conversion, plan = prepare(checkout, depth)
    calls = []

    def invoke(tool, label, **args):
        if tool != "describe":
            args["catalog_sha256"] = CATALOG
        if tool not in ("describe", "read", "inspect"):
            args["request_key"] = run_key + "-" + label
        r = call("hia_" + tool, args)
        require(r.get("status") == "completed", "unresolved operation " + label)
        calls.append(tool)
        return r["result"]

    def read(ref):
        r = invoke("read", "", artifact=ref, max_bytes=32768)
        require(r["artifact"] == ref and r["next_cursor"] is None
                and r["encoding"] in ("utf8", "base64"), "complete read")
        data = (r["content"].encode() if r["encoding"] == "utf8"
                else base64.b64decode(r["content"], validate=True))
        require(digest(data) == ref["sha256"], "read bytes")
        return data

    info = invoke("describe", "", section="manifest", max_bytes=32768)
    require(info["catalog_sha256"] == CATALOG, "discover the active contract before importing v1")
    manifest = json.loads(read(info["manifest"]))
    profiles = manifest["profiles"]
    require(manifest["catalog_sha256"] == CATALOG and profiles["artifact"] in info["artifact_profiles"],
            "catalog/profile pair")

    def retain(label, text):
        doc = invoke("artifact", label, artifact_profile=profiles["artifact"],
                     source={"kind": "utf8", "text": text})
        require(doc["artifact"]["sha256"] == digest(text.encode())
                and not doc["execution_authority_granted"] and not doc["content_admitted_as_program"], label)
        return doc["artifact"]

    retain("v2", example(depth))
    canonical = retain("v1", conversion["source"])
    cost = retain("cost", '{"expected_invocations":"0","external_costs":{"discovery_wall_ns":null,"model_tokens":null,"model_wall_ns":null},"external_costs_complete":false,"schema":"hepta.hia.agent.cost-policy.v1"}')
    work = retain("work", json.dumps(workload(depth), separators=(",", ":"), sort_keys=True))
    obj = retain("obj", '{"allow_unchanged":true,"metric":"artifact_bytes","min_improvement_ratio":0.0,"required_claims":["core_admission","encoding_check"],"schema":"hepta.hia.agent.objective.v1"}')
    budget = {"cost_policy": cost, "max_candidates": 128, "max_memory_bytes": "536870912",
              "max_model_tokens": 0, "max_native_wall_ms": 10000, "max_total_wall_ms": 600000}
    context = invoke("context", "context", baseline_program=None, workload=work, objective=obj,
                     compiler_profile=profiles["compiler"], target_profile=profiles["target"],
                     budget=budget)["context"]
    candidate = invoke("candidate", "import", context=context,
                       change={"kind": "import", "format": "hia-asm.v1", "source": canonical})
    core = candidate["candidate"]
    require(candidate["core_admitted"] and not candidate["adopted"]
            and read(core) == program.canonical_bytes, "readback of imported Core")
    view = invoke("inspect", "", context=context, program=core, view="lowering", max_bytes=32768)
    lower = json.loads(read(view["view_artifact"]))
    require(lower["core_sha256"] == core["sha256"] and not lower["optimizer_used"], "lowering")
    checked = {}

    def verify(label, claim, subject):
        result = invoke("verify", label, candidate=core, context=context, base_program=None,
                        subject=subject, claims=[claim], validation_profile=profiles["validation"])
        check, = result["checks"]
        require(check["claim"] == claim and check["status"] == "proved" and not result["adopted"]
                and not check["global_safety_proved"] and not check["execution_authority_granted"]
                and check["checker"]["installation"] == manifest["installation"], label)
        checked[label] = {"claim": claim, "status": check["status"], "method": check["checker"]["method"]}
        return result["verification_receipt"]

    base = verify("verified", "core_admission", {"kind": "core"})
    policy = {"kind": "canonical", "lowering_profile": profiles["lowering"]}
    ref = retain("plan4", json.dumps(plan, separators=(",", ":")))
    choice = {"plan_profile": profiles["plan"], "plan": ref}
    approval = verify("plan4check", "lowering_refinement", {"kind": "agent_machine_plan",
                      "backend_profile": profiles["backend"], **choice})
    explicit = {"kind": "agent_plan", "verification_receipt": approval, **choice}
    products, built, receipts = {}, {}, {}
    for tag, kind, codegen, proofs, check_name in (
        ("emitObj", "object", policy, [base], "encoded"),
        ("plannedObj", "object", explicit, [base, approval], "planEncoding"),
        ("defaultShared", "shared", policy, [base], "defaultSharedCheck"),
        ("plannedShared", "shared", explicit, [base, approval], "plannedSharedCheck"),
    ):
        native = invoke("emit", tag, context=context, backend_profile=profiles["backend"], candidate=core,
                        output_kind=kind, codegen=codegen, verification_receipts=proofs)
        blob = native["native_artifact"]
        require(native["codegen_backend"] == "hia-direct" and not native["external_assembler_used"]
                and not native["llvm_codegen_used"] and not native["adopted"]
                and native["linker_used"] == (kind == "shared"), tag)
        report = json.loads(read(native["build_receipt"]))
        build = report["native_build"]
        data = read(blob)
        require(build["artifact_sha256"] == digest(data) and build["artifact_bytes"] == len(data)
                and report["core_sha256"] == program.sha256 and report["native_artifact"] == blob
                and not build["implicit_profitability_optimizer_used"], "build receipt")
        receipts[tag] = verify(check_name, "encoding_check", {"kind": "native_artifact",
            "backend_profile": profiles["backend"], "native_artifact": blob, "build_receipt": native["build_receipt"]})
        products[tag] = {k: build[k] for k in ("artifact_bytes", "artifact_sha256", "machine_text_bytes",
                                               "machine_text_sha256", "object_sha256", "target")}
        built[tag] = native
    outcome = invoke("evaluate", "evalPair", context=context,
                     baseline_artifact=built["defaultShared"]["native_artifact"],
                     candidate_artifact=built["plannedShared"]["native_artifact"],
                     build_receipt=built["plannedShared"]["build_receipt"],
                     verification_receipts=[base, receipts["plannedShared"]])
    require(outcome["planned_workload_complete"] and outcome["termination_confirmed"]
            and outcome["report_complete"] and not outcome["adopted"], "workload")
    return {"hepta": HEPTA, "degree": depth, "driver_sha256": digest(Path(__file__).read_bytes()),
            "installation": manifest["installation"], "semantic_calls": len(calls),
            "source_sha256": conversion["source_sha256"], "v1_sha256": canonical["sha256"],
            "mapped_nodes": conversion["normalization_provenance"]["node_count"],
            "core_sha256": core["sha256"], "plan_sha256": ref["sha256"], "products": products,
            "checks": checked, "workload_sha256": work["sha256"], "workload_cases": len(workload(depth)["cases"]),
            "objective": "artifact_bytes", "outcome": outcome["outcome"], "adopted": outcome["adopted"],
            "complete": outcome["planned_workload_complete"], "receipt_sha256": outcome["evaluation_receipt"]["sha256"],
            "measurements_sha256": outcome["measurements"]["sha256"], "net_benefit_proved": False}


def check_measurements(data, record):
    """Check complete hia_read output after concatenating all receipt pages."""
    require(digest(data) == record["measurements_sha256"], "wrong evaluation")
    rows = json.loads(data)
    depth = record["degree"]
    require(rows["metric"] == record["objective"] == "artifact_bytes"
            and rows["planned_workload_complete"] and rows["planned_cases"] == len(rows["observations"]) == 256
            and rows["outcome"] == record["outcome"] and not rows["universal_equivalence_or_native_refinement_proved"],
            "workload scope")
    products = record["products"]
    observed = {}
    for name, key in (("baseline", "defaultShared"), ("candidate", "plannedShared")):
        report = rows["native_runs"][name]["normal"]["report"]
        require(report["complete"] and report["completed_cases"] == report["measured_calls"] == 256
                and report["artifact_sha256"] == products[key]["artifact_sha256"]
                and int(rows[name + "_value"]) == products[key]["artifact_bytes"], "workload denominator")
        for suffix in ("native", "vm"):
            arm = name + "_" + suffix
            answers = bytearray()
            for i, row in enumerate(rows["observations"]):
                value = row[arm]
                require(row["arguments"] == [i] and row["function"] == "transform"
                        and value["status"] == "returned" and value["values"] == [result_byte(i, depth)], arm)
                if suffix == "native":
                    require(not value["mismatch"] and value == report["observations"][i], "native result")
                else:
                    require(value["ledger"]["program_sha256"] == record["core_sha256"], "VM program")
                answers.append(value["values"][0])
            observed[arm] = digest(answers)
    return observed


def local(checkout, expected):
    """Build from the fixed example only. Do not load input from an MCP response."""
    depth = expected['degree']
    program, migration, plan = prepare(checkout, depth)
    from hepta.hia_program_native import emit_program_machine, compile_program_machine
    require(expected["driver_sha256"] == digest(Path(__file__).read_bytes())
            and expected["hepta"] == HEPTA and expected["installation"]["catalog_sha256"] == CATALOG
            and expected["core_sha256"] == program.sha256
            and expected["v1_sha256"] == migration["canonical_source_sha256"]
            and expected["source_sha256"] == digest(example(depth).encode())
            and expected["mapped_nodes"] == migration["normalization_provenance"]["node_count"]
            and expected["plan_sha256"] == digest(json.dumps(plan, separators=(",", ":")).encode())
            and expected["workload_sha256"] == digest(json.dumps(workload(depth), separators=(",", ":"),
                                                                 sort_keys=True).encode()), "local inputs")
    reference = bytes(result_byte(i, depth) for i in range(256))
    require(set(expected["outputs"]) == {"baseline_native", "baseline_vm", "candidate_native", "candidate_vm"}
            and set(expected["outputs"].values()) == {digest(reference)}, "evaluation outputs")
    with tempfile.TemporaryDirectory() as folder:
        for obj, linked, selection in [("emitObj", "defaultShared", None), ("plannedObj", "plannedShared", plan)]:
            image = emit_program_machine(program, machine_plan=selection)
            output = Path(folder) / (obj + ".so")
            compile_program_machine(image, program=program, output=output, machine_plan=selection, linker="ld")
            for tag, raw in ((obj, image.object_bytes), (linked, output.read_bytes())):
                wanted = expected["products"][tag]
                require(wanted["artifact_sha256"] == digest(raw) and wanted["artifact_bytes"] == len(raw)
                        and wanted["machine_text_sha256"] == digest(image.text_bytes)
                        and wanted["machine_text_bytes"] == len(image.text_bytes)
                        and wanted["object_sha256"] == image.sha256, "emission mismatch " + tag)
            library = ctypes.CDLL(str(output))
            transform = library.transform
            transform.argtypes = [ctypes.c_uint8]
            transform.restype = ctypes.c_uint8
            require(bytes(transform(i) for i in range(256)) == reference, "local result " + obj)
            print(obj, len(image.text_bytes), len(image.object_bytes), output.stat().st_size, "256/256")


if __name__ == "__main__":
    checkout, report = sys.argv[1:]
    local(checkout, json.loads(Path(report).read_bytes()))
