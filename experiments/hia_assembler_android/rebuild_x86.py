"""Use the phone-produced assembler in QEMU to start the pinned x86-64 three-stage rebuild."""
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys

ARM = "463470676334f6d15ab87ee3d1ff43b8df4cd690b61ba385589c1eba64cc0f90"
SOURCE = "6ebf259b69e3dee671e4a2c11e1c3679098417550adacf998f494a091334ddf2"
PRODUCTS = "03a070d0fc56cf0d74ea0afbf191f5627893710c4b77de21d109b60405373d23"


def need(ok, message):
    if not ok:
        raise ValueError(message)


def pin(raw):
    return sha256(raw).hexdigest()


def verified(path, expected):
    raw = path.read_bytes()
    need(pin(raw) == expected and not path.is_symlink(), "input identity " + path.name)
    return raw


def rebuild(root, arm, qemu, output):
    need(platform.machine() == "x86_64" and platform.system() == "Linux", "Linux x86-64")
    root, arm, qemu = [Path(p).resolve(strict=True) for p in (root, arm, qemu)]
    destination = Path(output).resolve()
    need(not destination.is_relative_to(root), "fresh external directory")
    destination.mkdir(mode=0o700, parents=True)
    directory = root / "examples/hia_assembler"
    expected = verified(directory / "standalone-products.sha256", PRODUCTS)
    pins = {name: value for value, name in (line.split() for line in expected.decode().splitlines())}
    sources = {}
    for line in verified(directory / "standalone.sha256", SOURCE).decode().splitlines():
        digest, name = line.split()
        paths = [d / name for d in (directory, root / "examples/hia_function_author",
                                    root / "examples/hia_bootstrap") if (d / name).is_file()]
        need(len(paths) == 1, "unique input")
        sources[name] = verified(paths[0], digest)
    need(len(sources) == 8 and len(pins) == 11, "pinned inventory")
    qemu_hash = pin(qemu.read_bytes())
    tool = arm
    repeated = []
    for stage in ("first", "second", "third"):
        work = destination / stage
        work.mkdir(mode=0o700)
        generated = {}

        def run(exe, data, name):
            if exe == arm:
                verified(arm, ARM)
                need(pin(qemu.read_bytes()) == qemu_hash, "QEMU changed")
                command = [qemu, arm]
            else:
                verified(exe, pins[exe.name])
                exe.chmod(0o500)
                command = [exe]
            process = subprocess.run(command, input=data, cwd=work, capture_output=True, timeout=30,
                                     env={"PATH": ""}, check=True)
            need(not process.stderr and pin(process.stdout) == pins[name], "unexpected output " + name)
            generated[name] = process.stdout
            with (work / name).open("xb") as stream:
                stream.write(process.stdout)
            return process.stdout

        run(tool, sources["assemble.hepta"], "compose")
        run(tool, sources["source_build_bootstrap.hepta"], "length")
        run(tool, sources["cli_frame.hepta"], "frame")
        source = run(work / "compose", sources["exec8.hia.inc"] + sources["core_json_cli_packer.hepta"],
                     "packer.hepta")
        run(tool, source, "packer")
        core = run(tool, sources["selfhost.hepta"], "core")
        frontend = run(tool, sources["assembly_v2_frontend.hepta"], "frontend")
        record = run(work / "length", b"L" + frontend, "record")
        joined = run(work / "frame", b"\0" + record + core, "joined")
        run(work / "packer", joined, "hia-as-native")
        tool = work / "hia-as-native"
        run(tool, sources["adjust.hepta"], "adjust.o")
        need(set(generated) == set(pins), "all products")
        if repeated:
            need(repeated[0] == generated, "changed product bytes")
        repeated.append(generated)
        print("matched", stage, len(generated), file=sys.stderr, flush=True)
    return {"schema": "hia.arm-hosted-x86-rebuild.v1", "arm_assembler_sha256": ARM,
            "qemu_sha256": qemu_hash, "arm_executed_under_qemu": True, "new_device_execution": False,
            "source_manifest_sha256": SOURCE, "products_manifest_sha256": PRODUCTS,
            "driver_sha256": pin(Path(__file__).read_bytes()),
            "arm_compiler_calls": 6, "stages": len(repeated), "checked_products_per_stage": len(pins),
            "all_stages_byte_identical": True, "products": pins}


if __name__ == "__main__":
    need(len(sys.argv) == 5, "rebuild_x86.py HEPTA_ROOT ARM_ASSEMBLER QEMU NEW_OUTPUT")
    print(json.dumps(rebuild(*sys.argv[1:]), sort_keys=True, indent=2))
