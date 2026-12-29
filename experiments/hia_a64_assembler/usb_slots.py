"""Verify a private two-image selection trial under QEMU or on the original USB transport."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import secrets
import shlex
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import usb_replay as prior
from usb_replay import checked, pin, need

MIXED = "6df64b7d1ee457c8bc4ba019b192310bf756cee0365541d6bf2790beb7c7ac71"
CANDIDATE = "95150d2e0c89955adbaae24d353cf7b4ba59f8d48af6ebc669573776aa58d75d"
SCRIPT = "6974bdb716b6cd4b28fb4b609eccab6a070f9f7e20a610e0edb1f58ccd6de866"
TRANSCRIPT = "77bed9273a3ceaa55fba925eba917048602f8a1883924616a46cc8eba1818991"
PHYSICAL = "e54e3362a2fef868ed3be4bb074cba4caed25e419fb2dea40b47d26cdbfdb655"
VARIANT = "681f6f0708852b5a359f6c5e6e379865338374df83cf046d5dd73adcf840b2fb"
FRONT = "4e63aaee11d415de876c10392ca4deb5929966b748a51ff1e42a357fcfa4c727"
BRIDGE = "2084222e6e7c1fe2c080faf51de2ce40027e89c2fdf99a08617cabc6e78ac53b"
RESULTS = ("initial", "oldfront", "oldbridge", "draft0", "draft1", "draft2", "draft3",
           "updated", "newfront", "newbridge", "badselector", "badimage", "pending",
           "reverted", "reversedfront", "reversedbridge")


def inputs(root, stable, mixed):
    directory = root / "experiments/hia_a64_assembler"
    receipt = json.loads(checked(directory / "usb.json", PHYSICAL))
    variant = json.loads(checked(directory / "mixed-case.json", VARIANT))
    need(receipt["generations_sha256"] == [prior.SEED] * 3 and variant["candidate_source"]["sha256"] == MIXED
         and variant["candidate_assembler"]["sha256"] == CANDIDATE, "previous observations")
    return {"stable": checked(stable, prior.SEED), "slots.sh": checked(HERE / "slots.sh", SCRIPT),
            "mixed.hepta": checked(mixed, MIXED), "toggle.hepta": checked(directory / "toggle.hepta", prior.TOGGLE),
            "front.hepta": checked(root / "examples/hia_bootstrap/agent_store/frontend.hepta", FRONT),
            "bridge.hepta": checked(root / "experiments/hia_compiler_owners_modular/slot_bridge.hepta", BRIDGE)}


def verify(transcript, files):
    need(pin(transcript) == TRANSCRIPT, "wrong transition log")
    events = []
    for line in transcript.decode().splitlines():
        name, code, digest = line.split()
        if name != "wrong-update":
            need(name in files and pin(files[name]) == digest, "trial output " + name)
        events.append(dict(name=name, status=int(code), digest=digest))
    need(files["choice"] == b"A\n" and pin(files["candidate"]) == CANDIDATE, "rollback")
    need([e["name"] for e in events if e["name"] != "wrong-update"] == list(RESULTS), "all results")
    need(all(files[name] == files["candidate"] for name in ("draft0", "draft1", "draft2", "draft3")),
         "all generations equal")
    need(files["initial"] == files["updated"] == files["reverted"], "unchanged application")
    need(files["newbridge"] == files["pending"], "prepared rollback not visible")
    return events


def emulate(qemu, data, out, report):
    qemu = qemu.resolve(strict=True)
    report.update(execution="local sh and qemu-aarch64", device_execution=False,
                  qemu_sha256=pin(qemu.read_bytes()))
    script = data["slots.sh"]
    need(script.count(b'    exec "./$image"') == 1, "one executable launch")
    local = script.replace(b'    exec "./$image"', b'    exec ' + shlex.quote(str(qemu)).encode() + b' "./$image"')
    for name, raw in {**data, "slots.sh": local}.items():
        (out / name).write_bytes(raw)
    (out / "stable").chmod(0o500)
    run = subprocess.run(["sh", "./slots.sh"], cwd=out, capture_output=True, timeout=180)
    need(not run.returncode and not run.stderr, "QEMU process")
    checked(qemu, report["qemu_sha256"])
    results = {name: (out / name).read_bytes() for name in (*RESULTS, "candidate", "choice")}
    return run.stdout, results


def physical(root, manifest, summary, data, out, report):
    for name, digest in prior.SUPPORT.items():
        checked(root / name, digest)
    sys.path[:0] = [str(root / "experiments/hia_assembler_android"), str(root)]
    import usb
    from tools.qualify_hia_android_arm64_scalar import pinned_tools
    old = json.loads(checked(summary, prior.OLD_SUMMARY))
    raw = checked(manifest, old["tool_device_manifest_sha256"])
    config = json.loads(raw)
    tools, binding = pinned_tools(config), config["device"]
    need({name: row["sha256"] for name, row in tools.items()} == prior.PREVIOUS_TOOLS, "original toolchain")
    need(subprocess.run(["pgrep", "-u", str(manifest.stat().st_uid), "-x", "adb"],
                        capture_output=True, timeout=5).returncode == 0, "existing server")
    prefix = usb.bind(tools, binding)
    remote = "/data/local/tmp/hia-as-test-" + secrets.token_hex(12)
    names = [*data, *RESULTS, "candidate", "choice", "saved", "candidate.next", "choice.next"]
    report.update(execution="physical Android API 36 arm64-v8a USB development shell", device_execution=True,
                  adb_sha256=tools["adb"]["sha256"], directory_removed=False, transport_rechecked=False)

    def shell(*args, timeout=30):
        return usb.command([*prefix, "shell", "-T", *args], timeout=timeout)

    def inventory():
        rows = shell("sha256sum", *[remote + "/" + name for name in data]).decode().splitlines()
        need([line.split()[0] for line in rows] == [pin(value) for value in data.values()], "selected files")

    shell("mkdir", "-m", "700", remote)
    try:
        for name, value in data.items():
            local = out / name
            local.write_bytes(value)
            usb.command([*prefix, "push", str(local), remote + "/" + name], timeout=60)
            shell("chmod", "500" if name == "stable" else "400", remote + "/" + name)
        inventory()
        usb.bind(tools, binding)
        # All fallback and selection logic happens in this single request.
        # No host file is transferred or choice supplied between launches.
        transcript = shell("sh", remote + "/slots.sh", timeout=150)
        inventory()
        results = {}
        for name in (*RESULTS, "candidate", "choice"):
            results[name] = shell("cat", remote + "/" + name)
            (out / name).write_bytes(results[name])
        verify(transcript, results)
    finally:
        usb.bind(tools, binding)
        report["transport_rechecked"] = True
        shell("rm", "-f", *[remote + "/" + name for name in names])
        shell("rmdir", remote)
        shell("test", "!", "-e", remote)
        report["directory_removed"] = True
    checked(manifest, pin(raw))
    need(pinned_tools(config) == tools, "toolchain stable")
    return transcript, results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("root", "stable", "mixed", "out"):
        parser.add_argument("--" + arg, type=Path, required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--qemu", type=Path)
    group.add_argument("--manifest", type=Path)
    parser.add_argument("--prior", type=Path)
    a = parser.parse_args()
    need(bool(a.manifest) == bool(a.prior), "USB replay requires original private summary")
    root, out = a.root.resolve(strict=True), a.out.resolve()
    need(not out.is_relative_to(root), "new external directory")
    data = inputs(root, a.stable, a.mixed)
    out.mkdir(mode=0o700, parents=True)
    report = dict(schema="hia.experimental.arm64-private-selection.v1",
                  stable_sha256=prior.SEED, candidate_sha256=CANDIDATE, source_sha256=MIXED,
                  script_sha256=SCRIPT, driver_sha256=pin(Path(__file__).read_bytes()),
                  prior_device_receipt_sha256=PHYSICAL, candidate_receipt_sha256=VARIANT,
                  app_installation=False, package_signature=False, device_reboot=False,
                  network_disconnection_tested=False, crash_durability_tested=False, release_authority=False)
    if a.qemu:
        transcript, products = emulate(a.qemu, data, out, report)
    else:
        transcript, products = physical(root, a.manifest, a.prior, data, out, report)
    need(data == inputs(root, a.stable, a.mixed), "input stability")
    report.update(status="PASS", launches=len(RESULTS), events=verify(transcript, products),
                  transcript_sha256=pin(transcript), final_choice="A")
    result = json.dumps(report, indent=2, sort_keys=True).encode() + b"\n"
    (out / "events.log").write_bytes(transcript)
    (out / "selection.json").write_bytes(result)
    print("PASS", pin(result), len(RESULTS))


if __name__ == "__main__":
    main()
