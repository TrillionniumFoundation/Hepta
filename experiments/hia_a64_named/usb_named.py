"""Replay pinned named-assembler builds in QEMU or on the original authorized USB device."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
import subprocess
import sys

SOURCE = "710965b929861b3667cb5c2c8b28283bedb2da12c51c8ae2cfd679aee7177c39"
NAMED = "061c084d5f4d49516e6737ae1e4437e62f2518f7409bdf7b6e47005e94ee0b61"
BULK_SOURCE = "ff926a3dd8b749949c55bf1d4ce30c7792ac83d7d8f1bc2c10128291743b5884"
BULK = "a3ed33c8821e293689ff95673429c6b5abc8f5e3ac49f74d9b6382f942792fa3"
TOGGLE = "daa4cf0c07f46494b261710d72495e65a8a4d3abfdc531ebea8a9e1b8d3b4d8e"
TRIAL = "6c50e3b434cbaf16a13d169e34621035596155a58ead3447c8b0682f2d8d5f71"
TRIAL_APP = "d8ef82d6d7b1953fc5d2b233730fa670b5013e6d476680a7f11e6e20998227cb"
REPLAY = "ceee4e88f60d44068e39a371906cfcfa7f1c3cae228d79313b927c85616008e0"
PREVIOUS = "e54e3362a2fef868ed3be4bb074cba4caed25e419fb2dea40b47d26cdbfdb655"
CANDIDATE = "51cd042ba2dd5250b40924397d2139a927edc336bc6a33c00814663300b07d04"
PRIOR_BULK = "caeaf5feb39b07162b9e05da46111139b3ba9564af790bf2af432ffc32c03b7f"
MOVE_PROOF = "28f9d01c0d329602e8cf0962099c1f4596e323cdd4498c58102e67e9ef5cd10b"
TOGGLE_PROOF = "97d13219e8495f3233c42bd0c9de9884c28bf5a9e39e3e6cdf16dcbd0894da0c"


def pin(data):
    return sha256(data).hexdigest()


def moves():
    cap = 1 << 20
    for d, s, n, a, b, p in ((1,0,2,70,79,113), (0,1,2,70,79,113),
                            (1,0,cap-1,0,cap-1,cap-8), (0,1,cap-1,0,cap-1,cap-8),
                            (cap,cap,0,0,cap-1,cap-8), (cap,0,1,0,cap-1,cap-8)):
        request = pack(">6Q",d,s,n,a,b,p) + bytes(range(256))
        if d+n > cap:
            yield request, b"", 86
        else:
            memory = bytearray(b"\xa5"*cap)
            memory[:256] = request[48:]
            memory[d:d+n] = memory[s:s+n]
            memory[a], memory[b] = memory[b], memory[a]
            memory[p:p+8] = a.to_bytes(8,"big")
            yield request, bytes(memory), 0


def replay(args):
    root, out = args.root.resolve(strict=True), args.out.resolve()
    base = root/"experiments/hia_a64_assembler"
    bulk = root/"experiments/hia_a64_bulk_assembler"
    here = root/"experiments/hia_a64_named"
    if pin((base/"usb_replay.py").read_bytes()) != REPLAY:
        raise ValueError("unexpected support library")
    sys.path.insert(0, str(base))
    import usb_replay as old
    checked, need = old.checked, old.need
    need(not out.is_relative_to(root), "fresh external directory")
    source = checked(here/"named.hepta", SOURCE)
    stable = checked(base/"assembler.hepta", old.SOURCE)
    preceding = checked(bulk/"bulk.hepta", BULK_SOURCE)
    toggle = checked(root/"experiments/hia_assembler_android/toggle.hepta", TOGGLE)
    trial = checked(bulk/"trial.hepta", TRIAL)
    seed = args.seed.resolve(strict=True)
    original = checked(seed, old.SEED)
    need(json.loads(checked(base/"usb.json", PREVIOUS))["generations_sha256"] == [old.SEED]*3,
         "previous physical seed")
    need(json.loads(checked(here/"observation.json", CANDIDATE))["tools"]["stage3"] == NAMED,
         "QEMU named comparison")
    need(json.loads(checked(bulk/"observation.json", PRIOR_BULK))["tools"]["stage3"] == BULK,
         "QEMU bulk comparison")
    need(json.loads(checked(bulk/"proof.json", MOVE_PROOF))["image_sha256"] == TRIAL_APP,
         "checked move segment")
    need(json.loads(checked(base/"toggle-proof.json", TOGGLE_PROOF))["image_sha256"] == old.APP,
         "checked toggle")
    out.mkdir(mode=0o700, parents=True)
    calls, sessions = [], []
    report = dict(schema="hia.experimental.named-usb.v1", device_execution=False,
                  driver_sha256=pin(Path(__file__).read_bytes()), previous_usb_sha256=PREVIOUS,
                  named_qemu_sha256=CANDIDATE, bulk_qemu_sha256=PRIOR_BULK, seed_sha256=old.SEED,
                  named_image_sha256=NAMED, move_proof_sha256=MOVE_PROOF, toggle_proof_sha256=TOGGLE_PROOF,
                  app_installed=False, production_backend_changed=False, deployment_qualified=False,
                  full_core_checked_on_device=False, host_rewritten_inputs=0)

    if args.qemu:
        need(args.manifest is None and args.prior is None, "emulator only")
        qemu = args.qemu.resolve(strict=True)
        qpin = pin(qemu.read_bytes())
        report.update(execution="Linux QEMU ARM64", qemu_sha256=qpin)
    else:
        need(args.manifest is not None and args.prior is not None, "previous binding required")
        for name, digest in old.SUPPORT.items():
            checked(root/name, digest)
        sys.path[:0] = [str(root/"experiments/hia_assembler_android"), str(root)]
        import usb
        from tools.qualify_hia_android_arm64_scalar import pinned_tools
        baseline = json.loads(checked(args.prior, old.OLD_SUMMARY))
        manifest = checked(args.manifest, baseline["tool_device_manifest_sha256"])
        config = json.loads(manifest)
        tools, binding = pinned_tools(config), config["device"]
        need({k:v["sha256"] for k,v in tools.items()} == old.PREVIOUS_TOOLS, "original toolchain")
        need(subprocess.run(["pgrep", "-u", str(args.manifest.stat().st_uid), "-x", "adb"],
                            capture_output=True, timeout=5).returncode == 0, "existing server required")
        usb.bind(tools, binding)
        report.update(execution="physical Android API 36 arm64-v8a USB development shell", device_execution=True,
                      original_binding=True, tool_sha256=old.PREVIOUS_TOOLS, prior_summary_sha256=old.OLD_SUMMARY)

    @contextmanager
    def session(tool, digest):
        checked(tool, digest)
        if args.qemu:
            def invoke(data, extra):
                checked(tool, digest)
                return subprocess.run([qemu, tool, *extra], input=data, env={"PATH":""}, cwd=out,
                                      capture_output=True, timeout=65)
            yield invoke
        else:
            tmp = out/("run" + str(len(sessions)))
            tmp.mkdir(mode=0o700)
            facts, initial = {}, len(calls)
            with usb.standalone(tools,binding,tool,digest,tmp,facts) as invoke:
                yield invoke
            proof = facts["standalone_session"]
            need(proof["pin_rechecked"] and proof["cleanup_confirmed"] and
                 proof["sha256_checks"] == 2*(len(calls)-initial), "session cleanup")
            sessions.append(proof)
        checked(tool, digest)

    def run(invoke, name, image, data, target, status=0):
        result = invoke(data, ())
        need(result.returncode == status and not result.stderr, "exit " + name)
        if isinstance(target, bytes):
            need(result.stdout == target, "output bytes " + name)
        else:
            need(pin(result.stdout) == target, "output pin " + name)
        calls.append(dict(name=name, executable=image, input_bytes=len(data), input_sha256=pin(data),
                          status=status, output_bytes=len(result.stdout), output_sha256=pin(result.stdout)))
        return result.stdout

    def save(name, data, digest):
        path = out/name
        with path.open("xb") as stream:
            stream.write(data)
        path.chmod(0o500)
        checked(path,digest)
        return path

    current, digest = seed, old.SEED
    for i in range(4):
        with session(current,digest) as invoke:
            product = run(invoke, "generation" + str(i), digest, source, NAMED if i == 0 else first)
        if i == 0:
            first = product
        current, digest = save("stage"+str(i), product, NAMED), NAMED
    with session(current,NAMED) as invoke:
        previous = run(invoke, "rebuild-bulk", NAMED, preceding, BULK)
        restored = run(invoke, "rebuild-stable", NAMED, stable, original)
        app = run(invoke, "assemble-toggle", NAMED, toggle, old.APP)
        overlap = run(invoke, "assemble-move", NAMED, trial, TRIAL_APP)
    save("recovered-bulk", previous, BULK)
    save("recovered-stable", restored, old.SEED)
    with session(save("toggle", app, old.APP),old.APP) as invoke:
        for i, sample in enumerate((b"", b"\x00", b"HIA native names", bytes(range(256)),bytes(range(256))*4096)):
            answer = run(invoke, "toggle"+str(i), old.APP, sample, bytes(x ^ 32 for x in sample))
            run(invoke, "restore"+str(i), old.APP, answer, sample)
    with session(save("trial", overlap, TRIAL_APP),TRIAL_APP) as invoke:
        for i, (data, answer, status) in enumerate(moves()):
            run(invoke, "move"+str(i), TRIAL_APP, data, answer, status)
    if args.qemu:
        checked(qemu,qpin)
    else:
        checked(args.manifest, pin(manifest))
        need(pinned_tools(config) == tools and len(sessions) == 7, "pinned toolchain and sessions")
        usb.bind(tools,binding)
        report.update(sessions=sessions, session_directories_removed=True)
    report.update(status="PASS", calls=calls, generations_sha256=[NAMED]*3,
                  predecessor_bytes_restored=True, toggle_calls=10, move_calls=6)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("root","seed","out","manifest","prior","qemu"):
        parser.add_argument("--" + field, type=Path, required=field in ("root","seed","out"))
    args = parser.parse_args()
    report = replay(args)
    data = json.dumps(report, sort_keys=True, indent=2).encode()+b"\n"
    (args.out/"receipt.json").write_bytes(data)
    print(report["status"], len(report["calls"]), len(report.get("sessions", [])), pin(data))
