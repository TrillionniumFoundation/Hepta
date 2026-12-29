"""Rebuild the pinned ARM64-hosted v2 to x86-64 assembler, then compare byte outputs."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
COLD = HERE.parent / "hia_a64_cold"
sys.path[:0] = [str(HERE), str(HERE.parent / "hia_v9_arm64"), str(ROOT)]
import caller
import qualify as v9

sys.path.insert(0, str(COLD))
import run_cold as driver
from device import Case, observe, session
from tools.qualify_hia_android_arm64_scalar import pinned_tools, require_shell_v2_feature

PIN = {
    "experiments/hia_a64_cold/cold.hepta": "ed5306323d1cca630b65e0eee8aef76eb0eb1e14d2dd85c5ca822da76c279dd6",
    "experiments/hia_assembler_android/packer.hepta": "ee40a5ea929d6473f3085185eeec40904cca88af62109c1a4394624040b6c64e",
    "examples/hia_bootstrap/assembly_v2_frontend.hepta": "ef9a3980d0025299bddd42739472308ac8fea8a5c4cc0a233432a376d0bb09ad",
    "examples/hia_bootstrap/selfhost.hepta": "30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35",
    "examples/hia_assembler/adjust.hepta": "34c0ab7d920148fc157ba93b0ef0dbd5ee1628250fd66e2260444f1f603193a0",
    "experiments/hia_assembler_android/toggle.hepta": "daa4cf0c07f46494b261710d72495e65a8a4d3abfdc531ebea8a9e1b8d3b4d8e",
    "experiments/hia_assembler_android/sum.hepta": "9e0decfd4502c490cc746773baae2c32479d8832abf3b22020959cddfb6ca00d",
    "examples/hia_assembler/cli_frame.hepta": "ac966319b3117454d3ee6690ec27a8630f13cc97e3f34e9f323eb3b626073849",
}
SEED = "4cc3ed67ead7396869c26fe863e37a59b45d28d955d5ad6df04bf646bc507d0f"
PRODUCT = "463470676334f6d15ab87ee3d1ff43b8df4cd690b61ba385589c1eba64cc0f90"
EXPECTED = {
    "sum": (832, "e8257ed268cdb067a4ba2b2ef21d8773efc581164320361478fc7303c60aecce"),
    "toggle": (1584, "c7dc325905cd16c907a5a6ce34eac955b7aa7e603f0d6031d47f01b8f219ac6b"),
    "adjust": (832, "fdc125adbfd5f81de768a7399487f2ed8839e5f5d89e58058181b57d1f5d8db6"),
    "frame": (2323, "a94129d7860678e7837b794b952085ac5d7e8d3ff30db94cfb315372378e89df"),
    "compiler": (628108, "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"),
    "frontend": (136038, "0c6b3d173378745a9f568e69a4020f76e048b5e7c0efeea30fec32eadaaf1ffe"),
}


def pin(raw):
    return sha256(raw).hexdigest()


def need(ok, message):
    if not ok:
        raise ValueError(message)


def inputs():
    raw = {name: (ROOT / name).read_bytes() for name in PIN}
    need({key: pin(value) for key, value in raw.items()} == PIN, "source identity")
    return tuple(raw.values())


def test_cases():
    _, _, front, core, adjust, toggle, add, frame = inputs()
    for name, src in (("adjust", adjust), ("toggle", toggle), ("sum", add), ("frame", frame), ("compiler", core), ("frontend", front)):
        yield name, src, (), 0
    yield "extra", adjust, ("extra",), 64
    yield "empty", b"", (), 2
    yield "truncated", b"hia-asm.v2\n", (), 2
    yield "reference", adjust.replace(b"ret(y)", b"ret(absent)"), (), 2
    yield "range", adjust.replace(b"const 255", b"const 256"), (), 2
    yield "export", adjust.replace(b"exports(adjust)", b"exports(missing)"), (), 2
    yield "leading-zero", adjust.replace(b"const 255", b"const 0255"), (), 2
    yield "oversized", bytes((1 << 20) + 1), (), 3


def compile_assembler(batch, seed, directory, summary):
    """Select only the bytes returned by the ARM64 HIA compiler and HIA packer."""
    _, packer, front, core, _, _, _, _ = inputs()
    need(caller.assembly(driver.cold) == packer, "HIA packer authoring")
    products = {}
    requests = []
    for name, src, mode in (("packer", packer, 0), ("frontend", front, 2), ("compiler", core, 2)):
        result, meta = driver.reference(src)
        products[name] = result, meta
        requests.append(Case(name, driver.frame(src, mode), result[mode]))
    emitted = batch(seed, requests)
    parts, metadata = products["packer"]
    packer_image = driver.n.image(directory, "packer", emitted["packer"], parts[2], metadata)
    a, b = emitted["frontend"], emitted["compiler"]
    expected = caller.oracle(driver.layout, a, b)
    need(pin(expected) == PRODUCT, "reference product pin")
    payload = struct.pack("<QQ", len(a), len(b)) + a + b
    invalid = struct.pack("<QQ", len(a) + 8, len(b) - 8) + a + b
    results = batch(packer_image, [
        Case("package", payload, expected),
        Case("wrong-boundary", invalid, rc=0xffffffff),
        Case("short-package", payload[:-1], rc=0xffffffff),
        Case("short-workspace", payload, area=(1 << 20) - 1, rc=0xfffffffe),
    ])
    image = results["package"]
    need(image == expected and pin(image) == PRODUCT, "HIA product")
    summary["stages"] = {k: {"bytes": len(v), "sha256": pin(v)} for k, v in emitted.items()}
    summary["stages"]["hia-as-android"] = {"bytes": len(image), "sha256": PRODUCT}
    summary["packer_refusals"] = 3
    path = directory / "hia-as-android"
    with path.open("xb") as stream:
        stream.write(image)
    path.chmod(0o500)
    return path


def check_cli(invoke, directory):
    rows = []
    for name, src, args, status in test_cases():
        p = invoke(src, args)
        need(p.returncode == status and not p.stderr, "status or stderr " + name)
        if status:
            need(not p.stdout, "refusal produced bytes " + name)
        else:
            need((len(p.stdout), pin(p.stdout)) == EXPECTED[name], "wrong x86 bytes " + name)
            with (directory / (name + ".x86")).open("xb") as stream:
                stream.write(p.stdout)
        rows.append({"name": name, "input_sha256": pin(src), "input_bytes": len(src),
                     "status": status, "output_sha256": pin(p.stdout), "output_bytes": len(p.stdout)})
    return rows


def run_qemu(qemu, seed, directory, report):
    def run(path, data, args=()):
        path.chmod(0o500)
        return subprocess.run([qemu, path, *args], input=data, capture_output=True, timeout=60,
                              env={"PATH": ""}, cwd=directory)

    def batch(image, cases):
        path, text, meta = image
        need(pin(text) == meta["text_sha256"] and pin(path.read_bytes()) == meta["executable_sha256"],
             "QEMU image identity")
        packet = struct.pack("<I", len(cases)) + b"".join(c.wire() for c in cases)
        p = run(path, packet)
        need(not p.stderr, "unexpected QEMU stderr")
        rows, outputs = observe(cases, text, p.stdout, p.returncode)
        report.setdefault("batches", []).append(rows)
        return outputs

    report["qemu_sha256"] = pin(qemu.read_bytes())
    product = compile_assembler(batch, seed, directory, report)
    report["cases"] = check_cli(lambda src, args: run(product, src, args), directory)
    need(pin(product.read_bytes()) == PRODUCT and pin(qemu.read_bytes()) == report["qemu_sha256"],
         "stable QEMU and assembler")
    report["execution"] = "qemu-aarch64 Linux user emulation"


def run_android(manifest, seed, directory, report):
    import usb
    raw = manifest.read_bytes()
    config = json.loads(raw)
    tools = pinned_tools(config)
    report["adb_sha256"] = tools["adb"]["sha256"]
    binding = config["device"]
    usb.bind(tools, binding)
    native = {}
    with session(tools, binding, require_shell_v2_feature, directory, native) as batch:
        product = compile_assembler(batch, seed, directory, report)
    need(native["cleanup_confirmed"] and native["pin_rechecked"], "build cleanup")
    report["compiler_session"] = native
    with usb.standalone(tools, binding, product, PRODUCT, directory, report) as invoke:
        report["cases"] = check_cli(invoke, directory)
    need(manifest.read_bytes() == raw and tools == pinned_tools(config), "tool pins changed")
    report["execution"] = "physical USB Android arm64-v8a API 36 development shell"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--qemu", type=Path)
    mode.add_argument("--android-tools", type=Path)
    args = parser.parse_args()
    directory = args.out.resolve()
    need(not directory.is_relative_to(ROOT), "external output directory required")
    directory.mkdir(mode=0o700, parents=True)
    report = {"schema": "hia.experimental.arm64-hosted-x86-assembler.v1",
              "inputs_sha256": PIN, "host_isa": "AArch64", "target_isa": "x86-64",
              "app_installed": False, "default_abi_changed": False, "self_hosted_arm_target": False,
              "qualified_for_deployment": False, "x86_output_executed_by_this_driver": False}
    source = inputs()[0]
    need(driver.cold.assembly() == source, "cold source")
    seed = driver.boot(directory, source, report)
    need(pin(seed[0].read_bytes()) == SEED and report["boot"]["steps"] == 22651017, "cold compiler")
    report["cold_compiler_sha256"] = SEED
    if args.qemu:
        run_qemu(args.qemu.resolve(strict=True), seed, directory, report)
    else:
        run_android(args.android_tools.resolve(strict=True), seed, directory, report)
    inputs()
    report["status"] = "PASS"
    (directory / "report.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    print(json.dumps({"execution": report["execution"], "status": report["status"],
                      "assembler_sha256": PRODUCT, "cases": len(report["cases"])}))


if __name__ == "__main__":
    main()
