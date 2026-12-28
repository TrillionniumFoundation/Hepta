"""Rebuild both closed pipelines using one retained, verified HIA executable as the only seed."""
import argparse
import json
import os
from pathlib import Path
import struct
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from programs import SEED, prior, inventory, handoff, digest, require

SOURCES = {
    "basic": "514eaf0a0a460310e8b5c28c56bb1fdcb1eecac94a300f0a1d0377c02324614e",
    "extended": "7bae68d80fec41e3d654ada6341a665d77808b5b7ba0b5e3ca69a9216afd2372",
    "exec_packer": "ad9f254445b4daecdc76511d04d0b89ba585c35b82cd8426cd2c4f3de77e32ff",
    "handoff": "16be4ef2bc093ccc490b0a4cdd65cbc5269880f3ddb2dd00a56e0cf5c8e200bc",
}
IMAGES = {
    "basic": "b19b703aa4772426681688a1f3dfe2aca3b4f7f95a92575d7a21a64efa5e2da6",
    "extended": "f7f3546c48031279c13103fd065e41e567f213bbd9206eadd498dc524e24525c",
    "exec_packer": "e57912a9685606d051d2ebf47fe644aa967bd95a5d8b1fceb172e07b7c36655c",
    "handoff": "45ae069e912768399e352b60660c484093f6f5dcc072f69407b210dbdea709c4",
}
PROGRAMS = {
    "compiler": SEED,
    "handoff": IMAGES["handoff"],
    "exec_packer": "2328e149bd09d8e42f1310f408ee1fda94f06bb85d74810e7d1c1189f043217a",
    "basic": "5cbeee279203132e1a898a9f9e634b9c497db384abecb5bdbd89f8e61f532fc4",
    "extended": "d469f052c670f66f8d6d04d350eb89bfb441f3176af8710b711fc0260cb16eae",
}
PRODUCTS = {
    "selfhost": SEED,
    "core_admission_cli_packer": "c1433ca5f0a3407a5f204ec38aa504c5a8f20f779cb0209b8455d877d930da39",
    "closed": "d4dd065ca581c8e6376d883153fc60c308401c4a5c58a9b1a56b2c5332b425df",
    "rebuild": "44b9dcc50dbda7e2e6904e525fb751ced207884e818a0affa5bb19456ad0eb6a",
}
POLICIES = ("basic", "extended", "extended", "basic")
REFERENCE = "19d7a0167da7ee9e54ae974a8954e5b67ca3af2403f79750f3ddd74c04f65d25"


def validate_seed(image, root):
    from tools.qualify_hia_selfhost_cli import inspect_executable
    raw = (root / "experiments/hia_worker_public_f0/qualification.json").read_bytes()
    require(digest(raw) == REFERENCE, "prior qualification record")
    record = json.loads(raw)
    case, = [row for row in record["qualification"]["f0_calls"] if row["case"] == "standalone"]
    require(record["status"] == "PASS" and case["source_unchanged"] and case["abi_status"] == 0
            and case["produced_bytes"] == len(image) == 628650
            and case["produced_sha256"] == SEED == digest(image), "wrong previously qualified seed")
    inspect_executable(image)


def inputs(root, v):
    programs = inventory(root, v)
    programs["handoff"] = handoff(root, programs)
    require({k: digest(raw) for k, raw in programs.items()} == {**v.APPROVED, **v.SOURCE, **SOURCES},
            "changed fixed input")
    return programs


def generation(work, seed, policy, files, v):
    """Only the preceding HIA compiler and fixed source bytes cross this boundary."""
    from tools.generate_hia_core_admission_cli import MAGIC as FILTER
    from tools.generate_hia_core_workspace_pipeline import MAGIC as PIPE
    from tools.hia_selfhost_native_observer import execute
    from tools.qualify_hia_selfhost_cli import inspect_executable

    require(policy in POLICIES and digest(seed) == SEED, "unknown operator policy or seed")
    pins = {**v.APPS, **PROGRAMS}
    calls = []
    def invoke(label, role, image, data, *, refused=False):
        require(digest(image) == pins[role], "wrong executable " + role)
        inspect_executable(image)
        result = execute(image, data, cwd=work, timeout=10, _sealed_stdin=True)
        require(result.returncode == (2 if refused else 0) and not result.stderr
                and (not refused or not result.stdout), "wrong process result " + label)
        calls.append([label, role, digest(data), result.returncode, len(result.stdout), digest(result.stdout)])
        return result.stdout

    def build(compiler, key):
        require(digest(files[key]) == {**v.APPROVED, **v.SOURCE, **SOURCES}[key], "input changed")
        data = invoke("compile-" + key, "compiler", compiler, files[key])
        require(digest(data) == {**v.FLAT, **v.EXTRA, **IMAGES}[key], "wrong HIA image " + key)
        return data

    def wrap(label, adapter, code):
        frame = struct.pack("<QQ", FILTER, len(code)) + code
        output = invoke("wrap-" + label, "adapter", adapter, frame)
        require(output[489:] == code, "wrapped filter payload")
        return output

    def package(label, role, packer, parts, profile):
        frame = struct.pack("<6Q", PIPE, *map(len, parts), profile) + b"".join(parts)
        app = invoke(label, role, packer, frame)
        require(app[855:] == frame[48:], "wrong static component layout")
        return app

    boot = build(seed, "adapter")
    builder = wrap("exec", boot, build(seed, "exec_packer"))
    components = [build(seed, k) for k in (policy, *v.COMPONENTS)]
    app = package("build-exec", "exec_packer", builder, components, 2)
    outputs = {}
    for key, pin in PRODUCTS.items():
        refused = policy == "basic" and key != "selfhost"
        raw = invoke("issue-" + key, policy, app, files[key], refused=refused)
        if not refused:
            require(digest(raw) == pin, "unreviewed fixed output " + key)
            inspect_executable(raw)
            outputs[key] = raw
    for key, sample in (("extra-byte", files["selfhost"] + b"\n"), ("other", files["core_admission"]),
                        ("retag", files["adapter"])):
        invoke("deny-" + key, policy, app, sample, refused=True)

    successor = outputs["selfhost"]
    require(successor == seed, "successor compiler differs")
    if policy == "extended":
        # From this point, the adapter, gate and frame generator are newly issued by the pipeline.
        adapter = outputs["core_admission_cli_packer"]
        require(adapter == boot, "new adapter mismatch")
        export = build(successor, "handoff")
        for key in ("closed", "rebuild"):
            bad = bytearray(outputs[key])
            bad[542] ^= 1
            invoke("deny-" + key, "handoff", export, bytes(bad), refused=True)
        gate = invoke("recover-gate", "handoff", export, outputs["closed"])
        frame = invoke("recover-frame", "handoff", export, outputs["rebuild"])
        require(gate == build(successor, "closed") == outputs["closed"][542:]
                and frame[16:] == build(successor, "rebuild") == outputs["rebuild"][542:],
                "direct compilation of newly issued components differs")
        reframe = invoke("wrap-rebuild", "adapter", adapter, frame)
        packer = wrap("object", adapter, build(successor, v.PACKER))
        parts = [gate, *(build(successor, k) for k in v.COMPONENTS)]
        first = package("build-object", "packer", packer, parts, 1)
        objects = {}
        for key in (v.PACKER, *v.COMPONENTS):
            obj = invoke("object-" + key, "pipeline", first, files[key])
            v.validate_object(key, obj)
            objects[key] = obj
        small = invoke("new-packer-frame", "rebuild", reframe, objects[v.PACKER])
        new_packer = invoke("new-packer", "adapter", adapter, small)
        group = gate + b"".join(objects[k] for k in v.COMPONENTS)
        message = invoke("new-object-frame", "rebuild", reframe, group)
        regenerated = invoke("new-object", "packer", new_packer, message)
        require(new_packer == packer and regenerated == first, "component regeneration failed")
        for key in v.APPROVED:
            actual = invoke("regenerate-" + key, "pipeline", regenerated, files[key])
            v.validate_object(key, actual)
    return successor, calls


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=HERE.parents[2])
    parser.add_argument("--seed", type=Path, required=True)
    parser.add_argument("--approve-compiler-selftest", action="store_true", required=True)
    args = parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use -I -B")
    os.umask(0o077)
    root = args.root.resolve(strict=True)
    v = prior(root)
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_selfhost import _read

    def identity():
        return {name: digest((HERE / name).read_bytes()) for name in
                ("run_seed.py", "programs.py", "exec-tag.hepta.inc", "extend.hepta.inc", "handoff.hepta.inc")}

    pins = identity()
    require(args.seed.resolve(strict=True) == args.seed, "canonical absolute retained seed path required")
    retained = _read(args.seed, 1 << 20)
    validate_seed(retained.raw, root)
    files = inputs(root, v)
    cores = {k: assemble_program(raw).sha256 for k, raw in files.items()}
    current = retained.raw
    stages = []
    for policy in POLICIES:
        with tempfile.TemporaryDirectory(prefix="hia-source-only-") as work:
            current, calls = generation(work, current, policy, files, v)
            stages.append(calls)
    require(stages[0] == stages[3] and stages[1] == stages[2] and stages[0] != stages[1], "policy replay")
    require(pins == identity() and files == inputs(root, v) and _read(args.seed, 1 << 20) == retained,
            "bootstrap input changed")
    validate_seed(current, root)
    records = [r for stage in stages for r in stage]
    result = {"schema": "hia.public-f0.standalone.v1", "status": "PASS", "drivers": pins,
              "prior_qualification_sha256": REFERENCE, "seed_sha256": SEED,
              "source_sha256": {k: digest(raw) for k, raw in files.items()}, "checked_core_sha256": cores,
              "policies": POLICIES, "programs": {**v.APPS, **PROGRAMS}, "issued": PRODUCTS,
              "call_columns": ["case", "role", "stdin_sha256", "status", "stdout_bytes", "stdout_sha256"],
              "stages": stages, "completed": sum(r[3] == 0 for r in records),
              "refused": sum(r[3] == 2 for r in records),
              "cold_compiler_supplied": False, "module_installation_supplied": False,
              "external_linker": False, "host_orchestration": True, "semantic_proof": False,
              "execution_authority": False, "release_qualified": False}
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
