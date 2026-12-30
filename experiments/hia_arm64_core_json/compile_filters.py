# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Rebuild the expanded launcher assembler and six unmodified HIA JSON filters."""
from pathlib import Path
import json
import resource
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import layout4
from layout4 import pin, need, digest

SOURCE = "20a1f3d8352ec1eb4f8c9525e9b737af3df0284e10e4c8373ab88cf5e113252e"
IMAGE = "b9e6c0f2571938dd5487e7bdd7b500fed6174978cc95b514b80dafeb38b522b5"
TOOLS = {
    "admit": "admit.flat.hepta",
    "version": "version.flat.hepta",
    "render": "render.flat.hepta",
    "render-flat": "render-flat.flat.hepta",
    "enum": "enum.hepta",
    "lower": "lower.hepta",
}


def limits():
    for key, cap in [(resource.RLIMIT_CPU, 20), (resource.RLIMIT_AS, 2 << 30),
                     (resource.RLIMIT_STACK, 8 << 20), (resource.RLIMIT_CORE, 0)]:
        resource.setrlimit(key, (cap, cap))


def arm(path, data, status=0):
    receipt = subprocess.run(["qemu-aarch64", path], input=data, capture_output=True,
                             timeout=12, preexec_fn=limits, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
    if status is not None:
        need(receipt.returncode == status and not receipt.stderr and
             (status == 0 or not receipt.stdout), (path.name, "exit", receipt.returncode, receipt.stderr[:128]))
        return receipt.stdout
    return receipt


def save(dest, raw):
    with dest.open("xb") as fd:
        fd.write(raw)
    pin(dest, digest(raw))
    dest.chmod(0o500)


def build(root, region, src, dest):
    dest.mkdir(mode=0o700)
    extend, reference, cli = layout4.setup(root, region)
    raw, patch = layout4.source(root, region, extend, cli)
    need(digest(raw) == SOURCE and patch == (HERE/"entry.patch").read_bytes(), "generation")
    expected, _ = reference(raw)
    builder = arm(region/"g3", raw)
    need(builder == expected and digest(builder) == IMAGE, "builder ELF")
    save(dest/"builder", builder)
    records = [json.loads(line) for line in (region/"result.jsonl").read_text().splitlines()]
    previous = {r["path"]: r for r in records if r["group"] == "dual/src"}
    images = {}
    for tool, name in TOOLS.items():
        prior = previous[name]
        data = pin(src/name, prior["source"])
        ordinary, body = reference(data)
        need(prior["image"] == digest(ordinary) and prior["text"] == digest(body), name)
        expected = layout4.image4(cli, body)
        actual = arm(dest/"builder", data)
        need(actual == expected and actual[8192:] == ordinary[8192:], ("image", name))
        save(dest/tool, actual)
        images[tool] = dict(source=prior["source"], old=prior["image"], image=digest(actual),
                            body=digest(body), code_bytes=len(body), file_bytes=len(actual))
    return dict(builder=IMAGE, tools=images)


if __name__ == "__main__":
    print(json.dumps(build(*(Path(s).resolve() for s in sys.argv[1:])), indent=2, sort_keys=True))
