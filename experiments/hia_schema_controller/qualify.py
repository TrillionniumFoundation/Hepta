"""Re-admit three complete schema bridges before testing any executable."""
from __future__ import annotations

import argparse
from hashlib import sha256
from importlib.util import spec_from_file_location, module_from_spec
import json
import os
from pathlib import Path
import subprocess
import sys

SOURCE = "f94386a753e5812a18f73afab68d749010ac271d"
SCHEMAS = {"input": ("agent_schema", "mcp-input-schema"),
           "response": ("agent_response_schema", "mcp-response-schema"),
           "verify": ("agent_verify_response_schema", "mcp-proof-schema")}
PIN = {
    "modular": "4ef84e5f91c4d333a09253761eca08ece73192f49387c8430b20dcd4c597a548",
    "generations": "2e562da8ae628ac21c4276fc9a71fc5d364e7a48d199c690d2210357f87cf330",
    "word64": "88fee3d8146af3a11fd06c2fea8fda0934006c107ed002c63b095e999fbf1ec3",
    "slot": "49dfe664d58b788120fd93629e2a6c13ce7361ad43a6355e5c5c02b7fdbe32eb",
    "input": ("b2821a92750c436f946288f5f0a00e5be6c34fb9f3a8c24e6c67de134196a3f4",
              "592cbcf575a3f3eb7dc212ec643b3e65918bf67172c64b7484d849670fa15f48"),
    "response": ("e0d55b31ab5e33c00719faf0cb21cf5561351e536e28d3ebb8d86d72c6c4f1af",
                 "b0dd3ad4e00349318f32c23a526ca8c38c970051f80262d0297ce3814bd67a0a"),
    "verify": ("a075c43ea90b311401b1de651a4200fc566047706dedfb051d851d65ed928f02",
               "34936d376157eaa5e5291c77645265f5fb5ca6aa762147235fe12dab38243cf8"),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def save(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write("\n")


def options():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("compiler-root", "chain", *SCHEMAS, "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    for key, value in vars(args).items():
        setattr(args, key, value.resolve(strict=key != "output"))
    require(sys.flags.isolated and sys.dont_write_bytecode, "use -I -B")
    require(not any(args.output.is_relative_to(root) for key, root in vars(args).items()
                    if key != "output"), "output inside evidence or source")
    os.umask(0o077)
    args.output.mkdir(parents=True, exist_ok=False)
    return args


def admit(args):
    root, chain = args.compiler_root, args.chain
    def git(*cmd):
        return subprocess.check_output(["git", "--no-optional-locks", "--no-replace-objects", *cmd], cwd=root)
    require(git("rev-parse", "HEAD").decode().strip() == SOURCE and
            not git("status", "--porcelain=v1"), "exact clean source checkout required")
    driver_path = root / "experiments/hia_word64_slot_bridge/run_word64_source_slot_bridge.py"
    spec = spec_from_file_location("_schema_bridge_driver", driver_path)
    driver = module_from_spec(spec)
    spec.loader.exec_module(driver)
    gate = driver.admission_module()
    current = gate.current()
    require(current.BUDGETS == {"wall_seconds": 20, "CPU_seconds": 10, "cleanup_seconds": 3},
            "owner limits changed")
    print("Re-admitting baseline and G0-G3", flush=True)
    context = current.CurrentG3(root, chain / "modular", PIN["modular"], chain / "generations",
                                PIN["generations"], args.output)
    retained = [context]
    images, details = {}, {}
    for key, (name, role) in SCHEMAS.items():
        print("Re-admitting", name, flush=True)
        consumer = getattr(args, key)
        bridge = consumer.with_name(consumer.name + "-bridge")
        source = context.selection.capture_file(root / "examples/hia_bootstrap" / (name + ".hepta"), 1 << 20)
        actual = context.selection.capture_file(consumer / "input.hepta", 1 << 20)
        require(actual.raw == source.raw, "source and actual consumer differ")
        image, meta, captures = gate.admit_bridge(context, bridge, PIN[key][1], consumer,
                                                  PIN[key][0], chain / "slot", PIN["slot"])
        require(meta["all_160_predecessor_calls_admitted"] is True and meta["classic_entry_offset"] == 0
                and meta["image_sha256"] == digest(image) and meta["source_sha256"] == digest(source.raw)
                and meta["object_report_sha256"] == PIN["word64"] and meta["packer_report_sha256"] == PIN["slot"]
                and meta["bridge_report_sha256"] == PIN[key][1], "lineage differs")
        consumer_report = context.selection.capture_file(consumer / "report.json", 2 << 20)
        require(digest(consumer_report.raw) == PIN[key][0] and
                json.loads(consumer_report.raw)["completed_native_calls"] == 10, "compiler count or digest differs")
        retained.extend((source, actual, consumer_report, *(item for item in captures if item is not context)))
        images[key] = image
        details[key] = {"source": name, "role": role, "classic_bytes": len(image),
            "image_sha256": digest(image), "source_sha256": digest(source.raw),
            "compile_calls": 10, "bridge_calls": 25}
    save(args.output / "admissions.json", details)
    return images, details, retained


def build(root, area):
    from hepta.hia_agent_assembly import render_assembly
    from tools.generate_hia_agent_schema import document
    from tools import generate_hia_controller_stdio_packer as packer
    from tools.qualify_hia_selfhost import build_seed, compile_stage
    from tools.qualify_hia_controller_stdio import snapshot

    compiled = area / "compiled"
    compiled.mkdir()
    directory = root / "examples/hia_bootstrap"
    sources = {}
    for name in ("selfhost", "controller_stdio_packer", *[row[0] for row in SCHEMAS.values()]):
        sources[name] = snapshot(directory / (name + ".hepta"))
    require(packer.render().encode() == sources["controller_stdio_packer"][0], "packer author mismatch")
    for profile, (name, _) in SCHEMAS.items():
        require(render_assembly(document(profile=profile)).encode() == sources[name][0],
                "schema author mismatch: " + profile)
    source = sources["selfhost"][0]
    seed, _ = build_seed(compiled)
    first, _ = compile_stage(compiled, "B1", seed, source, image_format="seed-shared")
    second, _ = compile_stage(compiled, "B2", first, source)
    compiler = digest(second.read_bytes())
    require(first.read_bytes() == second.read_bytes() and
            compiler == "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96",
            "compiler fixed point differs")
    image, receipt = compile_stage(compiled, "controller_stdio_packer", second,
                                  sources["controller_stdio_packer"][0])
    require(all(snapshot(directory / (name + ".hepta")) == old for name, old in sources.items()),
            "source changed during packing build")
    summary = {"compiler": compiler, "packer": digest(image.read_bytes()),
               "author_replayed": {key: digest(value[0]) for key, value in sources.items()}}
    save(area / "build.json", summary)
    return image, summary


def pack(area, packer, key, classic):
    import struct
    from tools.generate_hia_controller_stdio_packer import MAGIC, MODES, template
    from tools.qualify_hia_selfhost import invoke
    from tools.qualify_hia_selfhost_cli import inspect_executable
    name, role = SCHEMAS[key]
    mode = MODES[role]
    require(mode == 6, "wrong schema transport")
    wire = struct.pack("<2Q", MAGIC, mode) + classic
    limit = 1 << 20
    prefix, call = template(mode)
    size = len(prefix) + len(classic)
    require(size <= limit and digest(packer.read_bytes()) ==
            "7d56d14be296e0deca00736a301ce383b67e89e967d57f0ac99e67eac84f0213",
            "unexpected packer identity or capacity")

    def invoke_packer(label, request, capacity):
        receipt, output = invoke(area, key + "-" + label, packer, request, capacity=capacity, workspace_size=0,
                                 output_initial=b"\xa5" * capacity)
        require(receipt.get("status") == "returned" and receipt.get("abi_status") == 0
                and receipt.get("source_unchanged") is True and receipt.get("forbidden_compiler_modules_loaded") == []
                and receipt.get("input_sha256") == digest(request)
                and receipt.get("artifact_sha256") == digest(packer.read_bytes()), "packing child did not complete")
        require(json.loads((area / (key + "-" + label + ".receipt.json")).read_bytes()) == receipt,
                "original packing receipt changed")
        return receipt["core_u32"], output

    actual, output = invoke_packer("pack", wire, limit)
    expected = bytearray(prefix + classic)
    struct.pack_into("<QQ", expected, 96, size, size)
    struct.pack_into("<i", expected, call, len(prefix) - call - 4)
    require(actual == size and output[:size] == expected and output[size:] == b"\xa5" * (limit - size),
            "controller executable bytes or untouched extent differ")
    require(inspect_executable(output[:size])["bytes"] == size, "bad ELF")
    target = area / ("hia-agent-" + role)
    with target.open("xb") as stream:
        stream.write(output[:size])
    target.chmod(0o700)
    denied = {}
    for label, request, capacity, code in (
        ("short-output", wire, size - 1, 0xfffffffe),
        ("bad-mode", struct.pack("<2Q", MAGIC, 4) + classic, 128, 0xffffffff),
        ("bad-magic", struct.pack("<2Q", MAGIC ^ 1, mode) + classic, 128, 0xffffffff),
        ("empty", wire[:16], 128, 0xffffffff),
    ):
        status, data = invoke_packer(label, request, capacity)
        require(status == code and data == b"\xa5" * capacity, "packer did not refuse before writing")
        denied[label] = status
    return {"role": role, "source": name, "mode": mode, "elf_bytes": size,
            "elf_sha256": digest(output[:size]), "packer_refusals": denied}


def fixture(area):
    from hepta.hia_agent_service import HIAAgentService
    from tools.hia_agent_native_qualification import Session, ToolClient, scripted_loop
    service = HIAAgentService(area / "state")
    try:
        client = ToolClient(service.call)
        result = scripted_loop(Session(client), source_format="hia-asm.v2")
        require(result["evaluation"]["outcome"] == "improved" and
                result["stale_adoption"]["status"] == "rejected" and result["slot_status"]["present"] is True,
                "incomplete real tool workload")
        require(len(set(row["tool"] for row in client.records)) == 12, "tool coverage differs")
        save(area / "records.json", client.records)
    finally:
        service.close()


def source_tests(root, area):
    import unittest
    from tests import test_hia_controller_stdio_transport as transport
    from tests import test_hia_agent_schema_sources as author
    from tests import test_hia_agent_schema_literals as literals
    from tests.test_hia_mcp_request_native import McpRequestSourceTests
    suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(mod)
                               for mod in (transport, author, literals))
    suite.addTest(McpRequestSourceTests("test_controller_packer_keeps_exact_image_and_rejects_before_writing"))
    with (area / "source-tests.log").open("x") as log:
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    require(result.wasSuccessful() and not result.skipped and result.testsRun > 0, "original source tests failed")
    return result.testsRun


def exercise(root, area, profile, child):
    import signal
    command = [sys.executable, "-I", "-B", str(child), str(root), str(area), str(area), profile]
    process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, start_new_session=True, cwd=area)
    try:
        output, error = process.communicate(timeout=20)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.communicate(timeout=3)
        raise
    (area / (profile + ".stdout")).write_bytes(output)
    (area / (profile + ".stderr")).write_bytes(error)
    require(process.returncode == 0 and not error, "schema test child failed: " + profile)
    result = json.loads(output)
    require(result["profile"] == profile and result["controller_calls"] ==
            {"input": 133, "response": 124, "verify": 25}[profile], "incomplete schema coverage")
    require(result["native_adapter_calls"] == result["controller_calls"] - 4, "adapter coverage differs")
    require(digest((area / ("cases-" + profile) / "records.json").read_bytes()) ==
            result["case_ledger_sha256"], "case ledger changed")
    return result


def main():
    args = options()
    root, area = args.compiler_root, args.output
    child = Path(__file__).resolve().with_name("run_cases.py")
    scripts = (Path(__file__).resolve(), child)
    scripts_sha = {path.name: digest(path.read_bytes()) for path in scripts}
    images, admission, retained = admit(args)
    # The admitted classic bytes are retained in memory from the original
    # custody check. There is no CLI path for substituting a payload image.
    print("Building fixed-point packer", flush=True)
    image, compilation = build(root, area)
    products = {}
    for key, data in images.items():
        (area / (key + ".classic.bin")).write_bytes(data)
        products[key] = pack(area, image, key, data)
    print("Replaying service and controller cases", flush=True)
    fixture(area)
    cases = {key: exercise(root, area, key, child) for key in SCHEMAS}
    print("Running independent source tests", flush=True)
    tests = source_tests(root, area)
    require(tests == 25, "original test count differs")
    for record in retained:
        record.recheck()
    require(scripts_sha == {path.name: digest(path.read_bytes()) for path in scripts}, "script changed")
    require(not subprocess.check_output(["git", "--no-optional-locks", "--no-replace-objects", "status",
                                        "--porcelain=v1"], cwd=root), "source checkout changed")
    result = {"status": "PASS", "source_commit": SOURCE, "script_sha256": scripts_sha,
        "predecessor_calls_readmitted": 160, "pins": PIN, "classic_admission": admission,
        "compiler": compilation, "products": products, "tests": tests, "cases": cases,
        "tool_kinds": 12, "service_records": 42, "controller_calls": sum(x["controller_calls"] for x in cases.values()),
        "native_adapter_calls": sum(x["native_adapter_calls"] for x in cases.values()),
        "transport_deadline_seconds": 3, "owner_wall_cpu_cleanup_seconds": [20, 10, 3],
        "address_space_mib": 256, "stack_mib": 8, "controller_installation_qualified": False,
        "runtime_mcp_qualified": False}
    save(area / "report.json", result)
    print("PASS", flush=True)


if __name__ == "__main__":
    main()
