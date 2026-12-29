"""Replay the two original unsigned development archives in a fresh Linux directory."""
from __future__ import annotations

import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import platform
import subprocess
import tarfile
from tempfile import TemporaryDirectory

LINUX = "HIA-Linux-x86_64"
ANDROID = "HIA-Android-arm64-to-x86_64"
ARCHIVES = {LINUX: "f667c028f26eee7ae0f6042c996a9b1061db89cfd3b1f5de5fa63d2cae09f146",
            ANDROID: "f5e6395e27a59fe108a1f7de2c39661d903d183e016236c61cee9f46a03eb6de"}
SUM = "e8257ed268cdb067a4ba2b2ef21d8773efc581164320361478fc7303c60aecce"


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def pin(raw):
    return sha256(raw).hexdigest()


def replay(directory, qemu):
    need(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64")
    qemu = qemu.resolve(strict=True)
    qpin = pin(qemu.read_bytes())
    report = {"schema": "hia.experimental.archive-replay.v1", "archives": ARCHIVES,
              "qemu_sha256": qpin, "driver_sha256": pin(Path(__file__).read_bytes()),
              "execution": "Linux x86-64 and qemu-aarch64", "device_execution": False,
              "package_signing": False, "installation": False, "manifests": {}}
    with TemporaryDirectory(prefix="hia-archives-") as private:
        work = Path(private)

        def run(cmd, cwd=work, data=b""):
            p = subprocess.run(cmd, input=data, cwd=cwd, timeout=60, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                               capture_output=True)
            need(p.returncode == 0 and not p.stderr, "process did not pass")
            return p.stdout

        for name, expected in ARCHIVES.items():
            raw = (directory / (name + ".tar.gz")).read_bytes()
            need(pin(raw) == expected, "unexpected input archive")
            with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as tar:
                members = tar.getmembers()
                need(len(members) == 6 and all(row.isdir() or row.isfile() for row in members), "archive shape")
                tar.extractall(work, filter="data")
            run(["sha256sum", "--check", "--strict", "--status", "SHA256SUMS"], cwd=work/name)
            report["manifests"][name] = pin((work / name / "SHA256SUMS").read_bytes())
        demo = run(["bash", "./demo.sh"], cwd=work/LINUX)
        need(demo.endswith(b"Hepta -> hEPTA -> Hepta\n"), "Linux demonstration")
        source = (work / ANDROID / "sum.hepta").read_bytes()
        actual = run([qemu, work / ANDROID / "hia-as-android"], data=source)
        comparison = run([work / LINUX / "hia-as-native"], data=source)
        need(actual == comparison and pin(actual) == SUM and len(actual) == 832, "target object")
        (work / "sum.o").write_bytes(actual)
        run(["gcc", "-O2", "-std=c11", "-Wl,-z,noexecstack", ANDROID + "/trial.c", "sum.o", "-o", "check-sum"])
        trial = run(["./check-sum"])
        need(trial == b"65536/65536 byte pairs passed\n", "Linux byte-pair oracle")
        report.update(status="PASS", object_sha256=SUM, object_bytes=832,
                      identical_products=True, linux_demo=demo.decode().splitlines()[-1],
                      linux_trial=trial.decode().strip(), compiler=run(["gcc", "-dumpfullversion"]).decode().strip())
    need(pin(qemu.read_bytes()) == qpin, "emulator changed")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", type=Path)
    parser.add_argument("qemu", type=Path)
    args = parser.parse_args()
    print(json.dumps(replay(args.archives, args.qemu), indent=2, sort_keys=True))
