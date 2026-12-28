# Copyright 2026 TrillionniumFoundation. SPDX-License-Identifier: Apache-2.0
"""Run the fixed direct backend cohort on one opted-in Android development device."""
import base64
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zlib


def pin(data):
    return hashlib.sha256(data).hexdigest()


def require(cond, message):
    if not cond:
        raise ValueError(message)


def device(cases):
    require(len(cases)==62 and all(re.fullmatch("[a-z0-9_]+", k) for k in cases), "cohort")
    manifest = {k:v[1:] for k,v in cases.items()}
    require(pin(json.dumps(manifest,sort_keys=True).encode())==
            "a37d8b21285f327d7c9a923f1ebc8998ce60e700275fd7fc87c146c3c55df9b5","cohort digests")
    keys = sorted(cases)
    files = {k:"p%02d"%i for i,k in enumerate(keys)}
    record = {k:dict(image=cases[k][1], outputs=[]) for k in keys}
    adb = shutil.which("adb")
    require(adb is not None, "missing adb")

    def run(*args):
        r = subprocess.run([adb, *args], capture_output=True, stdin=subprocess.DEVNULL,
                           check=False, timeout=30)
        require(r.returncode==0, "adb exit")
        if "shell" in args:
            require(not r.stderr, "unexpected shell stderr")
        return r.stdout

    devices = [x.split() for x in run("devices").decode().splitlines()[1:] if x.strip()]
    require(len(devices)==1 and devices[0][1]=="device", "expected one authorized test device")
    def cmd(*args):
        return run("-s", devices[0][0], *args)

    def shell(s):
        return cmd("shell","-T",s)

    abi = shell("getprop ro.product.cpu.abi").strip().decode()
    api = shell("getprop ro.build.version.sdk").strip().decode()
    require(abi=="arm64-v8a" and api=="36", "target")
    with tempfile.TemporaryDirectory() as work:
        directory = Path(work)/"images"
        directory.mkdir(mode=0o700)
        for k, f in files.items():
            image = base64.b64decode(cases[k][0], validate=True)
            require(pin(image)==cases[k][1], "local image")
            (directory/f).write_bytes(image)
        addr = shell("mktemp -d /data/local/tmp/hia-direct.XXXXXXXX").decode().strip()
        require(re.fullmatch("/data/local/tmp/hia-direct[.][a-zA-Z0-9]{8}", addr), "temporary directory")
        prefix = "cd "+addr+"/images && "
        names = " ".join(files.values())
        def check():
            lines = shell(prefix+"sha256sum "+names).decode().splitlines()
            require([x.split() for x in lines]==[[cases[k][1], files[k]] for k in keys],
                    "device images")

        try:
            cmd("push", str(directory), addr+"/")
            shell(prefix+"chmod 500 "+names)
            check()
            for order in (keys, reversed(keys)):
                for k in order:
                    result = shell(prefix+"./"+files[k])
                    require(len(result)==256 and pin(result)==cases[k][2], "device output "+k)
                    record[k]["outputs"].append(pin(result))
                check()
        finally:
            shell("cd "+addr+" && if test -d images; then (cd images && rm -f "+names+
                  ") && rmdir images; fi && cd / && rmdir "+addr+" && test ! -e "+addr)
    return dict(schema="hia.direct-byte.android.v1", abi=abi, api=int(api), cases=record,
                cleanup=True, complete_image_checks=3, exit_zero=124, orders=["sorted","reversed"],
                output_bytes=31744, program_inputs=15872, release_authority=False)


def verify_record(cert, cases):
    keys = sorted(cases)
    require(len(keys)==62, "expected 62 cases")
    manifest = {k:[c["image"],c["outputs"]] for k,c in cases.items()}
    require(pin(json.dumps(manifest,sort_keys=True).encode())==
            "a37d8b21285f327d7c9a923f1ebc8998ce60e700275fd7fc87c146c3c55df9b5","cohort digests")
    rows = {k:dict(image=cases[k]["image"],outputs=[cases[k]["outputs"]]*2) for k in keys}
    expected = dict(schema="hia.direct-byte.android.v1", abi="arm64-v8a", api=36, cases=rows,
                    cleanup=True, complete_image_checks=3, exit_zero=124, orders=["sorted","reversed"],
                    output_bytes=31744, program_inputs=15872, release_authority=False)
    require(json.dumps(cert,sort_keys=True)==json.dumps(expected,sort_keys=True), "device record")


if __name__ == "__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--execute-on-device",type=Path,metavar="REBUILD_OUTPUT",
                   help="Opt in to executing the pinned images on exactly one attached development device.")
    a=p.parse_args()
    here=Path(__file__).resolve().parent
    cases=json.loads((here/"rebuild.json").read_text())["cases"]
    if a.execute_on_device:
        cohort = {k:[base64.b64encode((a.execute_on_device/(k+".elf")).read_bytes()).decode(),
                     c["image"], c["outputs"]] for k,c in cases.items()}
        report = device(cohort)
        verify_record(report,cases)
        print(json.dumps(report,indent=2,sort_keys=True))
    else:
        report=json.loads((here/"device.json").read_text())
        verify_record(report,cases)
        print("Offline device record matches all 62 images and both output orders.")
