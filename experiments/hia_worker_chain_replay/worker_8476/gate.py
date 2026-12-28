"""Pinned, trusted-source checks for the 8476a26 reproduction only."""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

HEAD = "8476a26e6890ff57d5525af0154adc89d94c57b6"
TREE = "e22fa1bc816a03d817e5d3ff9d3548d7d77523dc"
ARCHIVE = ("e34644b877621cb6e549c15f2cfd2f894d1b24ae", "8ce93732979a069a2bd9ccf08fa43bd65eb8453b")
PINS = {
    "experiments/hia_worker_chain_replay/check_chain.py":
        "e31084bdd2a6e0c06a9722268e1838e788659b4fd069b01585229d9180342637",
    "experiments/hia_worker_chain_replay/compare_m3_b3.py":
        "5a221337fb2fdde0026ffc8524289d45826176054d692015b413af576c382e55",
    "experiments/hia_pair_select8/cold_native.py":
        "3be96bd899d3a49b8e9d810726c45c6240f36f4d46231819336887ff56751c2e",
    "tools/qualify_hia_selfhost.py":
        "4ecf8bc5029dc2ee6c64bb359deca1a8e3103c5a39e281427c7b04ea4879a80e",
    "tools/qualify_hia_selfhost_cli.py":
        "251f730a360092e4e141c5cbafd1a0d6ecbed8cef8cc73e06ddf6929b1e64c4b",
}
SLOT = "generation.m3-slot.compiler.image.bin"


def digest(data):
    return sha256(data).hexdigest()


def require(test, message):
    if not test:
        raise ValueError(message)


def checkout(root):
    require(platform.system() == "Linux" and platform.machine() == "x86_64" and
            sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use Linux x86-64, -I -B")
    require(not any(k.startswith(("HEPTA_", "HIA_")) for k in os.environ), "unexpected selector")
    require(root.resolve(strict=True) == root, "expected canonical checkout path")

    def git(*argv):
        return subprocess.check_output(["git", "-C", str(root), *argv], timeout=30).decode().strip()

    require(git("rev-parse", "HEAD", "HEAD^{tree}") == HEAD + "\n" + TREE and
            not git("status", "--porcelain"), "checkout identity")
    for name, pin in PINS.items():
        require(digest((root / name).read_bytes()) == pin, name)


def readers(root):
    """Use the existing checkers with only the expected checkout identity updated."""
    checkout(root)
    sys.path[:0] = [str(root), str(root / "experiments/hia_worker_chain_replay")]
    import check_chain
    import compare_m3_b3
    for reader in (check_chain, compare_m3_b3):
        require((reader.HEAD, reader.TREE) == ARCHIVE, "unexpected archive reader")
        reader.HEAD, reader.TREE = HEAD, TREE
    return check_chain, compare_m3_b3


def observations(worker, worker_pin, wire, installed, obj):
    from hepta.hia_module_core_json_intake import validate_intake
    from hepta.hia_module_compiler_v9_core_producer import validate_observation
    from hepta.hia_program import verify_program

    report = json.loads(obj.read(worker / "report.json", worker_pin, 64 << 20))
    subject = report["complete_compiler"]
    core, native = subject["native_core_observations"], subject["native_json_observations"]
    evidence = core["verification_evidence"]
    program = verify_program(json.loads(wire))
    require(program.canonical_bytes == wire and evidence["core_admission_owner"] == "HIA"
            and core["retained_replay_is_new_native_execution"] is False, "native Core binding")
    for observation in (core["compiler_observation"], evidence["module_native_core_admission"]):
        validate_observation(observation, program, report["native_core_installation"])
    owners = report["native_json_installation"]["owner_binding"]
    require(owners == native["owner_binding"] and native["retained_replay_is_new_native_execution"] is False
            and native["json_environment_selectors"] is False, "native JSON binding")
    obj.read(installed / "generation.m3-modules.compiled.elf", owners["compiler_sha256"])
    counts, scopes = {}, set()
    for phase in ("import", "verification", "emission"):
        row = native[phase + "_observation"]
        artifact = subject["source_artifact" if phase == "import" else "candidate"]
        validate_intake(row, wire, wire, artifact, owners)
        scopes.add(row["observation_scope"])
        counts[phase] = row["completed_owner_calls_by_role"]
    require(len(scopes) == 3 and all(row == {"json_decode_identity": 3,
            "json_canonical_identity": 1, "core_admission_identity": 1} for row in counts.values()),
            "private JSON intake controls")
    return {"m3_module_compiler_sha256": owners["compiler_sha256"], "per_phase_calls": counts,
            "image_sha256": {k: v["image_sha256"] for k, v in owners.items() if k.endswith("_identity")},
            "fresh_execution_on_receipt_replay": False, "native_core_receipts_checked": 2}


def evidence(args, chain, obj):
    for path in (args.cold, args.work):
        require(path.resolve(strict=True) == path, "expected canonical evidence path")
    summary = chain.summarize(args.work, args.cold, args.cold_sha256, args.worker_sha256)
    flat = obj.cold_check(args.cold, args.cold_sha256)
    worker = args.work / "m3-json-core-worker"
    data = obj.worker_check(worker, args.worker_sha256)
    layout = obj.layout(data, flat)
    controls = obj.controls(data, flat)
    require(len(controls) == 8, "missing object controls")
    installed = args.work / "m3-install/installation-files"
    manifest = installed / "module-generation-manifest.json"
    doc = chain.cold._decode(obj.read(manifest, summary["manifest_pins"]["install"]["sha256"]))
    slot = obj.read(installed / SLOT, obj.FLAT)
    require(doc["files"][SLOT]["sha256"] == obj.FLAT and slot == flat ==
            obj.read(args.work / "m3-gen/m3-slot/compiler.image.bin", obj.FLAT), "M3 slot provenance")
    wire = obj.read(worker / "agent-state/artifacts" / obj.CORE, obj.CORE)
    require(wire == obj.read(worker / "inputs/complete-current-v9.json", obj.CORE), "Worker Core")
    provenance = observations(worker, args.worker_sha256, wire, installed, obj)
    return ({"native_intake": provenance, "chain": summary, "layout": layout, "rejected_layout_controls": controls},
            slot, wire, data)
