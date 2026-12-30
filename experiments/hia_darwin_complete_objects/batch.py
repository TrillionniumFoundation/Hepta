# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Bind the 113 original ARM64 cases to their original sources."""
from hashlib import sha256
import json
from struct import pack


def check(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def read(path, key):
    raw = path.read_bytes()
    check(not path.is_symlink() and digest(raw) == key, path.name)
    return raw


def cases(source):
    rows = [json.loads(line) for line in source.splitlines()]
    selected = rows
    check(len(rows) == 113 and
          sum(r["group"] == "core_json" for r in selected) == 56, "selection")
    return selected


# Source, Linux 1 MiB launcher and 4 MiB launcher respectively.
TOOLS = {
    "builder": (
        "20a1f3d8352ec1eb4f8c9525e9b737af3df0284e10e4c8373ab88cf5e113252e",
        "b9e6c0f2571938dd5487e7bdd7b500fed6174978cc95b514b80dafeb38b522b5",
        "c8f1dcb6a504aa5ce041f249ad0cfc412ab63c2f0696e0f17195d7e77f98c752",
    ),
    "frontend": (
        "9597f36505d8bf54fd6d6ee72445d00068ccfa85a297da30b74fa5e632ef1867",
        "9808b606d033ad4242fc25d8a7cc539c1f42adcefa3fcd864f1807380f9670f6",
        "614f4f0445133f46c86d4e92e3606384c5200b876a91e0f939598eda0c32b542",
    ),
    "emit": (
        "e93cb6809b5dd1d753b2f2fa49a9d84bd7fa433556852d3cd10b83004b621866",
        "41659b79207e7523c7cfc8dc740901ffb6c546105a6d01bcf61deed1b04e109d",
        "a658328fb42750b25208f1df05a20246c9fc871fd4b1f368af44dc56b0a85137",
    ),
    "lower": (
        "3fdd35379d7c2748331f3dbbf644ba4157611affd9d646948e8718976596a503",
        "3431049d7dbbd1162dbe4c99fdb62a53b82457e7e2e90dcabdb57bc0981daef3",
        "ca2d3f3c6620e52d370b20226db99c8460e8a814a0c8a848687ff0d21357d03c",
    ),
    "enum": (
        "92d7c04c533a513065be016f94b9cbd4ada56026863c59c52b2c1936e5d14d29",
        "0206c27d387833ad87911ed78cadf095a075718861f190db5d1a42d178540f5b",
        "56789fac507810e4fcd47fa4b90b3f8ea4417fd6423f1f9d391646a017adf48b",
    ),
}
MATRIX = "b1a4f6fad62b1fc290845f86de3e40c2c22d986cf0544370ca6b5eacda3ee077"


def route(row, src):
    if row["group"] != "core_json":
        return "frontend"
    doc = json.loads(src)
    if doc["schema"].startswith("hepta.hia.composite."):
        return "lower" if any(t["kind"] == "task" for t in doc["types"]) else "enum"
    return "direct"


def frame(data):
    return pack("<I", len(data))+data
