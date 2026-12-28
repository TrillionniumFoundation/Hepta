# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Observe only the frozen 40-case test inventory in a private Linux x86-64 process."""
import argparse
from contextlib import ExitStack
import ctypes as ct
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import random
import struct
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "experiments/hia_pair_select8/live_mcp"))
sys.path.insert(0, str(ROOT))
from benchmark import mapped
from hepta.hia_agent_store import wire
from hepta.hia_pair8_package import recheck_pair8_package
from hepta.hia_safe_core_leaf_elf import bind_pair8_artifact

INVENTORY = "1a7e1f163427de0fb27c7d01b3866d2f75745dc9914d09c9afd81dda210f9107"
WORKER = "b764de12f8c1b724053854add92c95a456f93a3f520d1dfe70e0eece41f03615"
LINKER = "d2766988b6a1b1d1518cdc09242e726d1f24e151e16410ada3092b11ffd9081b"
LIMIT = 131072


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def read(path):
    with path.open("rb") as stream:
        data = stream.read(LIMIT + 1)
    require(0 < len(data) <= LIMIT, "record size")
    return data


def originals(directory, pins):
    packages, receipts, snapshots = {}, {}, {}
    for index, pin in enumerate(pins):
        raw = read(directory / f"part-{index}.json")
        require(digest(raw) == pin, "independent run pin")
        part = json.loads(raw)
        require(part["installation"]["worker_sha256"] == WORKER and part["linker_sha256"] == LINKER
                and [part[k] for k in ("refuted", "matched", "reflexive")] == [52, 14, 6]
                and len(part["accepted"]) == 20 and part["accepted"].keys() == part["receipts"].keys()
                and part["snapshots"].keys() == part["accepted"].keys()
                and packages.keys().isdisjoint(part["accepted"]), "wrong matrix shard")
        packages.update(part["accepted"])
        receipts.update(part["receipts"])
        for key in part["accepted"]:
            snapshots[key] = (directory / f"keep-{index}", part["snapshots"][key])
    require(len(packages) == 40 and digest(wire(packages)) == INVENTORY, "unlisted test package")
    require(len({s for pair in receipts.values() for s in pair}) == 80, "receipt reuse")
    result = {}
    for key in sorted(packages):
        folder, snapshot_pin = snapshots[key]
        data = read(folder / (key.replace("/", "-") + ".json"))
        require(digest(data) == snapshot_pin, "snapshot drift")
        record = json.loads(data)
        require(wire(record) == data, "noncanonical snapshot")
        payload = record["package"].encode("ascii")
        require(digest(payload) == packages[key], "package changed")
        result[key] = (payload, record["evidence"], receipts[key])
    return result


def verify(key, payload, evidence, receipts):
    proof = evidence["native_build_refinement"]
    approval = evidence["worker_release_evidence"]
    selection = proof["selection"]
    pin = digest(payload)
    require(selection["package_sha256"] == approval["package_sha256"] == pin
            and selection["worker_evidence_sha256"] == digest(wire(approval))
            and selection["linker_sha256"] == LINKER
            and approval["installation"]["worker_sha256"] == WORKER
            and proof["schema"] == "hepta.hia.pair8-native-refinement.v1"
            and proof["method"] == "independent_safe_core_machine_validation"
            and [proof["build_receipt_sha256"], proof["refinement_receipt_sha256"]] == receipts
            and proof["native_build_receipt_checked"] is True
            and proof["required_claims_checked"] == ["core_admission", "behavior_equivalence", "lowering_refinement"]
            and proof["outstanding"] == ["adoption", "baseline_equivalence", "future_calls", "loaded_bytes"]
            and all(proof[k] is False for k in ("checked_release_available", "loaded_bytes_bound",
                     "native_execution_observed", "evaluation_baseline_bound", "execution_authority",
                     "release_qualified", "deployment_authority", "slot_adopted")), "receipt or scope")
    receipt = recheck_pair8_package(payload, expected_sha256=pin)
    require(wire(dict(receipt, native_build_refinement=proof, worker_release_evidence=approval)) == wire(evidence)
            and proof["subject_sha256"] == approval["subject_sha256"] == receipt["subject_sha256"]
            and receipt["entry_symbol"] == "calculate" and receipt["machine_queries"] == 5
            and bytes(receipt["request"]).hex() == key.split("/")[1], "fresh proof differs")
    package = json.loads(payload)
    require(proof["machine_query_sha256"] == [row["query_sha256"] for row in package["proof"]["machine_queries"]],
            "native and package query identity")
    subjects = {k: bytes.fromhex(v) for k, v in package["subjects"].items()}
    bound = bind_pair8_artifact(subjects["object"], subjects["image"], "calculate")
    require(len(bound["text"]) == 8 and digest(bound["text"]) == receipt["text_sha256"], "entry mismatch")
    return subjects["image"], bound["text"]


# Linux x86-64 UAPI linux/fcntl.h. Some Python builds omit the symbolic names.
ADD = getattr(fcntl, "F_ADD_SEALS", 1033)
GET = getattr(fcntl, "F_GET_SEALS", 1034)
SEALS = (getattr(fcntl, "F_SEAL_SEAL", 1) | getattr(fcntl, "F_SEAL_SHRINK", 2)
         | getattr(fcntl, "F_SEAL_GROW", 4) | getattr(fcntl, "F_SEAL_WRITE", 8))


def sealed(image, stack):
    fd = os.memfd_create("hia-pair8-test", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    stack.callback(os.close, fd)
    require(os.write(fd, image) == len(image), "short write")
    fcntl.fcntl(fd, ADD, SEALS)
    require(fcntl.fcntl(fd, GET) & SEALS == SEALS
            and os.pread(fd, len(image)+1, 0) == image, "sealing")
    return ct.CDLL(f"/proc/self/fd/{fd}", mode=os.RTLD_LOCAL | os.RTLD_NOW), fd, image


def verify_span(handle, function, text):
    mapped_info = mapped(function, "calculate", handle)
    library, fd, image = handle
    require(fcntl.fcntl(fd, GET) & SEALS == SEALS, "unsealed file")
    info = os.fstat(fd)
    device = (os.major(info.st_dev), os.minor(info.st_dev))
    spans = []
    for line in Path("/proc/self/maps").read_bytes().splitlines():
        extent, perms, offset, dev, inode = line.split()[:5]
        if int(inode) != info.st_ino or tuple(int(a, 16) for a in dev.split(b":")) != device:
            continue
        if b"x" in perms:
            start, end = (int(a, 16) for a in extent.split(b"-"))
            spans.append((start, end, perms, int(offset, 16)))
    require(len(spans) == 1, "executable mappings")
    lo, hi, mode, pos = spans[0]
    symbol = ct.cast(library.calculate, ct.c_void_p).value
    require(mapped_info["entry"] == pos == 4096 and mapped_info["symbol_bytes"] == 8
            and mapped_info["text_sha256"] == digest(text)
            and hi - lo == 4096 and symbol == lo and mode == b"r-xp"
            and image[pos:pos+8] == text and len(image) >= pos+4096, "mapping extent")
    page = ct.string_at(lo, 4096)
    require(page == image[pos:pos+4096], "mapped executable page changed")
    return (lo, hi, device, info.st_ino, digest(page))


def relation(name, x, y):
    op, order = bytes.fromhex(name)
    return x if (x == y, x != y, x < y, x <= y, x > y, x >= y)[op] != bool(order) else y


def inputs():
    yield from ((x, y) for x in range(256) for y in range(256))
    boundaries = [0, 1, 255, 256, 65535, 65536, 2**31-1, 2**31, 2**32-2, 2**32-1]
    yield from ((x, y) for x in boundaries for y in boundaries)
    rng = random.Random(20261227)
    yield from ((rng.getrandbits(32), rng.getrandbits(32)) for _ in range(1024))


def reject(call, reason):
    try:
        call()
    except ValueError:
        return
    raise ValueError("missing refusal for " + reason)


def observe(records):
    # All fixture inputs and both matrix shards are verified before the first load.
    require(digest(wire({k: digest(v[0]) for k, v in records.items()})) == INVENTORY, "unlisted inventory")
    admitted = {key: verify(key, *case) for key, case in records.items()}
    require(len(set(image for image, text in admitted.values())) == 12, "image count")
    cases = list(inputs())
    expected = {}
    answers = {}
    for name in sorted({key.split("/")[0] for key in records}):
        expected[name] = [relation(name, x, y) for x, y in cases]
    with ExitStack() as stack:
        handles = {}
        for key, (image, text) in admitted.items():
            handle = sealed(image, stack)
            require(handle[2] == image, "different file")
            fn = handle[0].calculate
            fn.argtypes = [ct.c_uint32, ct.c_uint32]
            fn.restype = ct.c_uint32
            handles[key] = (handle, fn)
        before = {key: verify_span(h, fn, admitted[key][1]) for key, (h, fn) in handles.items()}
        require(len({item[0] for item in before.values()}) == 40, "mapping reuse")
        for key, (handle, fn) in handles.items():
            baseline, image = key.split("/")
            # A distinct instance of the exact same ELF must not satisfy the identity check.
            other = next(k for k in handles if k != key and k.endswith("/" + image))
            require(admitted[other] == admitted[key], "control bytes")
            reject(lambda: verify_span(handles[other][0], fn, admitted[key][1]), "crossed handle")
            sequence = [fn(x, y) for x, y in cases]
            require(sequence == expected[baseline] == expected[image], "behavior")
            answers[key] = digest(b"".join(struct.pack("<I", r) for r in sequence))
        for key, (handle, fn) in reversed(list(handles.items())):
            require(verify_span(handle, fn, admitted[key][1]) == before[key], "mapping changed")
            baseline, image = key.split("/")
            require(answers[key] == answers[baseline + "/" + baseline], "executed baseline mismatch")
            require(answers[key] == answers[image + "/" + image], "executed candidate mismatch")
    return dict(schema="hia.experiment.pair8-mapped.v1", status="PASS",
                cases_per_image=len(cases), pairs=len(records), calls=len(cases)*len(records),
                distinct_images=12, crossed_same_bytes_handles_rejected=40, checked_pages_before_and_after=40,
                package_inventory_sha256=INVENTORY, receipt_pairs_sha256=digest(wire({k:v[2] for k,v in records.items()})),
                images={k:dict(text_sha256=digest(t), file_sha256=digest(i), rx_page_sha256=before[k][-1],
                               output_sha256=answers[k]) for k, (i, t) in admitted.items()},
                observed_in_test_process=True, checked_release_available=False, deployment_authority=False,
                measured_speedup=False, future_calls_proved=False, evaluation_baseline_bound=False, slot_adopted=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False, description=__doc__)
    parser.add_argument("--observe-pinned-test-builds", action="store_true", required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--part-sha256", nargs=2, required=True)
    args = parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode and platform.system() == "Linux"
            and platform.machine() == "x86_64" and os.sysconf("SC_PAGE_SIZE") == 4096, "test platform")
    result = observe(originals(args.directory, args.part_sha256))
    result["shard_sha256"] = args.part_sha256
    print(json.dumps(result, sort_keys=True, indent=2))
