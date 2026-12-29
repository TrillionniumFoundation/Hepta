"""Build all 124 x86 MCP artifacts with the ARM64-hosted borrowed compiler and selector."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from checked_owner import ARM, PRODUCT
from owner_reference import src
from checked_unit import prepare as unit_prepare
from qualify_arm import pin, checked, need, record

MANIFEST = "f8cf254f984ac241abe9e12f7c1121a51418eccd9416b1f2c7aeb923b28497d0"
SELECTOR = "31c073f9dbf2cfeca72b3468debeb08fceedfc7a5851e5184e305255675929b8"
SELECTOR_ARM = "0df45f91005c8ada93e5ef1870322da7bd284127034c356fcb86edc50bf38b85"


def replay(args):
    qemu = args.qemu.resolve(strict=True)
    qpin = pin(qemu.read_bytes())
    out = args.out.resolve()
    need(not out.is_relative_to(src.ROOT) and not out.is_relative_to(HERE), "external directory")
    out.mkdir(mode=0o700, parents=True)
    tests = src.ROOT / "experiments/hia_wide_direct"
    rows = [line.split() for line in checked(tests/"native.list", MANIFEST).decode("ascii").splitlines()]
    need(len(rows) == 62 and len({r[0] for r in rows}) == 62 and
         sum(r[1] == "HBR1" for r in rows) == 3, "full list")
    selector = checked(tests/"selector.hepta", SELECTOR)
    wanted = unit_prepare(selector, kind="exec")
    need(pin(wanted) == SELECTOR_ARM, "independent selector")
    tools = {}

    def install(key, data, digest):
        need(pin(data) == digest, "expected ARM image " + key)
        file = out/key
        with file.open("xb") as f:
            f.write(data)
        file.chmod(0o500)
        tools[key] = (file, digest)

    def call(key, data, status=0):
        path, digest = tools[key]
        checked(path, digest)
        p = subprocess.run([qemu, path], cwd=out, input=data, capture_output=True,
                           env={"PATH": ""}, timeout=60)
        need(p.returncode == status and not p.stderr, str((key, status, p.returncode)))
        return p.stdout

    install("assembler", args.assembler.read_bytes(), PRODUCT)
    install("borrowed", args.borrowed.read_bytes(), ARM["borrowed"])
    image = call("assembler", selector)
    need(image == wanted, "selector ELF bytes")
    install("selector", image, SELECTOR_ARM)

    def test(row):
        name, profile, source_pin, flat, obj = row
        need(profile in ("ordinary", "HBR1"), "source profile")
        raw = checked(src.ROOT/"examples/hia_bootstrap"/(name+".hepta"), source_pin)
        tagged = profile == "HBR1"
        if tagged:
            need(call("borrowed", raw, 2) == b"", "untagged recursion " + name)
        pair = {}
        for key, letter, digest in (("flat", b"f", flat), ("object", b"o", obj)):
            data = call("selector", (letter.upper() if tagged else letter) + raw)
            need(data and (data.startswith(b"HBR1") == tagged), "selector profile")
            if key == "flat" and not tagged:
                need(raw == data, "unmodified input")
            product = call("borrowed", data)
            need(pin(product) == digest, "native.list " + key + " mismatch for " + name)
            pair[key] = dict(request=record(data), product=record(product))
        return dict(name=name, profile=profile, source=record(raw), **pair)

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(test, rows))
    for file, digest in tools.values():
        checked(file, digest)
    checked(qemu, qpin)
    return dict(schema="hia.experimental.a64-owner-mcp.v1", status="PASS", execution="QEMU AArch64",
                qemu=qpin, profiles=results, flat=len(results), objects=len(results),
                selector_sha256=SELECTOR, manifest_sha256=MANIFEST, untagged_refusals=3,
                checked_images={k: v[1] for k, v in tools.items()}, product_execution=False,
                service_started=False, device_execution=False, verifier_proof=False,
                driver_sha256=pin(Path(__file__).read_bytes()))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for field in ("assembler", "borrowed", "qemu", "out"):
        cli.add_argument(field, type=Path)
    cli.add_argument("--jobs", type=int, choices=range(1, 5), default=1)
    args = cli.parse_args()
    result = replay(args)
    data = json.dumps(result, sort_keys=True, indent=2).encode() + b"\n"
    (args.out/"mcp.json").write_bytes(data)
    print(pin(data), result["flat"], result["objects"], result["untagged_refusals"])
