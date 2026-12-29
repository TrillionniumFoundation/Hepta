"""Three ARM64 generations on the original, previously bound USB development device."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

OLD_SUMMARY = "6259c9f342fe2a682f89e97166d16bd94a6fb6a890e95dcf7de503097a529cb5"
QEMU_REPORT = "9b143f87ee5a296b1e0ea33a0926c59e1cb202f3b228a4ab68bd58fa24134c4f"
SEED = "8356f88cd3de729e090564c24e406d8831cd4f73a46eeb3451258f606a8a1376"
APP = "36fd3085f05287ce724f645ac62d9ddc387a087b29d7600776485620e78375cb"
SOURCE = "5220c261f45463e78d2a96dfbffd39fe9fc8da5c139ee077efb0bf679b3991b4"
TOGGLE = "a66f142b730da5782579d886aa26b3fdce46d5c77beff4bf18c0b117fd080198"
PREVIOUS_TOOLS = {"adb": "05a1a4435e436230931acd8737fd68f31542d652731d3ca8c464cab7a42be226",
                  "clang": "7c19dc665abb898a09fe5976c44f7691d7c137534dd5fcf6a76dfaab334c90c8",
                  "linker": "ce0c705ade118b0de51c877112f08b312341a0e4127c057b77302748c7ce424d"}
SUPPORT = {"experiments/hia_assembler_android/usb.py": "8a8243f99e198bcad3032170ecbc308425c9bf0a944b9646e085d822453ca25f",
           "tools/qualify_hia_android_arm64_scalar.py": "509447ee93c28d43f5af655e70541d984a31ada251ace6423c6967af5b56f4b3",
           "tools/qualify_hia_macos_arm64_scalar.py": "c5339cabb61cc1363aeba131506489d3f7599ce5f0c5d8364846044aab8d12e4"}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def pin(raw):
    return sha256(raw).hexdigest()


def checked(path, digest):
    need(path.is_file() and not path.is_symlink(), "regular file required")
    data = path.read_bytes()
    need(pin(data) == digest, "unexpected file identity")
    return data


def replay(root, seed, manifest, prior, out):
    here = root / "experiments/hia_a64_assembler"
    for path, digest in SUPPORT.items():
        checked(root / path, digest)
    sys.path[:0] = [str(root / "experiments/hia_assembler_android"), str(root)]
    import usb
    from tools.qualify_hia_android_arm64_scalar import pinned_tools
    baseline = json.loads(checked(prior, OLD_SUMMARY))
    config_bytes = checked(manifest, baseline["tool_device_manifest_sha256"])
    config = json.loads(config_bytes)
    tools, binding = pinned_tools(config), config["device"]
    need({k: v["sha256"] for k, v in tools.items()} == PREVIOUS_TOOLS, "previous tool pins")
    source = checked(here / "assembler.hepta", SOURCE)
    toggle = checked(here / "toggle.hepta", TOGGLE)
    expected = json.loads(checked(here / "observation.json", QEMU_REPORT))
    need(expected["initial"]["sha256"] == SEED and expected["arm_app"]["sha256"] == APP,
         "previous admission and complete executable comparisons")
    original = checked(seed, SEED)
    need(not out.is_relative_to(root), "external directory required")
    out.mkdir(mode=0o700, parents=True)
    # Use only an existing server and the prior transport, serial, boot and build.
    need(subprocess.run(["pgrep", "-u", str(manifest.stat().st_uid), "-x", "adb"],
                        capture_output=True, timeout=5).returncode == 0, "existing server required")
    usb.bind(tools, binding)
    sessions, calls, generations = [], [], []

    def trial(tool, digest, cases):
        n = len(sessions)
        local = out / ("session" + str(n))
        local.mkdir(mode=0o700)
        facts = {}
        results = []
        with usb.standalone(tools, binding, tool, digest, local, facts) as invoke:
            for name, data, target in cases:
                p = invoke(data, ())
                need(p.returncode == 0 and not p.stderr and pin(p.stdout) == target, "unexpected result " + name)
                calls.append(dict(name=name, input_sha256=pin(data), input_bytes=len(data),
                                  tool_sha256=digest, status=0, output_sha256=pin(p.stdout), output_bytes=len(p.stdout)))
                results.append(p.stdout)
        row = facts["standalone_session"]
        need(row["cleanup_confirmed"] and row["pin_rechecked"] and
             row["sha256_checks"] == 2 * len(cases), "session receipts")
        sessions.append(row)
        return results

    current = seed
    for i in (1, 2, 3):
        product, = trial(current, SEED, [("generate" + str(i), source, SEED)])
        need(product == original, "complete image mismatch")
        current = out / ("stage" + str(i))
        with current.open("xb") as stream:
            stream.write(product)
        generations.append(pin(checked(current, SEED)))
    executable, = trial(current, SEED, [("build-toggle", toggle, APP)])
    app = out / "toggle-arm"
    with app.open("xb") as stream:
        stream.write(executable)
    samples = [b"", b"\x00", b"Hepta HIA\n", bytes(range(256)), bytes(range(256)) * 4096]
    cases = []
    for i, raw in enumerate(samples):
        answer = bytes(v ^ 32 for v in raw)
        cases.extend([("toggle" + str(i), raw, pin(answer)), ("restore" + str(i), answer, pin(raw))])
    outputs = trial(app, APP, cases)
    for i, raw in enumerate(samples):
        need(outputs[2*i] == bytes(v ^ 32 for v in raw) and outputs[2*i+1] == raw, "byte semantics")
    for name in ("toggle-arm", "toggle-x86"):
        previous = [(r["input"]["sha256"], r["output"]["sha256"])
                    for r in expected["trials"] if r["tool"] == name]
        need(previous == [(r["input_sha256"], r["output_sha256"]) for r in calls[4:]], "same cases " + name)
    checked(seed, SEED)
    checked(manifest, pin(config_bytes))
    need(pinned_tools(config) == tools, "tool identities changed")
    usb.bind(tools, binding)
    return dict(schema="hia.experimental.arm64-assembler-usb.v1", status="PASS",
                execution="physical Android API 36 arm64-v8a USB development shell",
                source_sha256=SOURCE, toggle_source_sha256=TOGGLE, seed_sha256=SEED,
                prior_summary_sha256=OLD_SUMMARY, qemu_receipt_sha256=QEMU_REPORT,
                tool_sha256=PREVIOUS_TOOLS, driver_sha256=pin(Path(__file__).read_bytes()),
                same_previous_binding=True, session_directories_removed=True,
                generations_sha256=generations, same_toggle_as_qemu_and_x86=True,
                device_app_installed=False, production_backend_changed=False, deployment_qualified=False,
                full_core_checked_on_device=False, sessions=sessions, calls=calls)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("root", "seed", "manifest", "prior", "out"):
        parser.add_argument("--" + field, required=True, type=Path)
    args = parser.parse_args()
    observation = replay(args.root.resolve(), args.seed, args.manifest, args.prior, args.out.resolve())
    raw = json.dumps(observation, sort_keys=True, indent=2).encode() + b"\n"
    (args.out / "usb.json").write_bytes(raw)
    print(observation["status"], len(observation["calls"]), len(observation["sessions"]), pin(raw))
