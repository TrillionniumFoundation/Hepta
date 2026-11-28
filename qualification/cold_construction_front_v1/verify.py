#!/usr/bin/env python3
"""Read back the retained component evidence without extracting or executing it."""
from collections import Counter
import argparse
import hashlib
import json
from pathlib import Path
import struct
import tarfile


def require(value, message):
    if not value:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def manifest(raw):
    require(raw[:8] == b"HIASXM01", "manifest magic")
    count, version, reserved = struct.unpack_from("<3Q", raw, 8)
    require((version, reserved) == (1, 0), "manifest version")
    rows, at = {}, 32
    for _ in range(count):
        size, extent = struct.unpack_from("<2Q", raw, at)
        digest = raw[at + 16:at + 48]
        name = raw[at + 48:at + 48 + size].decode("ascii")
        require(name not in rows, "duplicate manifest path")
        rows[name] = {"bytes": extent, "sha256": digest.hex()}
        at += 48 + size
    require(at == len(raw) and list(rows) == sorted(rows), "manifest extent/order")
    return rows


def main():
    directory = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path,
                        help="Location of the separately retained, exactly pinned archive.")
    args = parser.parse_args()
    report = json.loads((directory / "verification.json").read_bytes())
    for flag in ("whole_cold_qualified", "whole_native_delivery_qualified",
                 "execution_trace_observed"):
        require(report[flag] is False, "component evidence cannot qualify " + flag)
    archive = args.archive if args.archive is not None else directory / report["archive"]["path"]
    require(pin(archive.read_bytes()) == {k: report["archive"][k]
                                        for k in ("bytes", "sha256")}, "archive pin")
    observed, raw = {}, {}
    with tarfile.open(archive, "r:*") as tar:
        for member in tar:
            require(member.isfile() and member.name not in observed, "archive member type/name")
            data = tar.extractfile(member).read()
            observed[member.name] = pin(data)
            # Keep only the small data needed for semantic comparisons. Complete
            # journals are hash-checked against their actual native receipts.
            if (member.name.startswith(("baseline/", "candidate/"))
                    and not member.name.endswith(".hiaqj")) or member.name in (
                        "frontend/cases.jsonl", "frontend/original-assembly",
                        "frontend/cached-assembly", "preparation/source-manifest.hiasxm"):
                raw[member.name] = data
    require(observed == report["archive"]["members"], "archive member custody")
    require(len(observed) == report["archive"]["member_count"], "archive member count")

    cases = [json.loads(line) for line in raw["frontend/cases.jsonl"].splitlines()]
    require(Counter(c["group"] for c in cases) == {"construction": 88, "diagnostic": 65},
            "actual input population")
    statuses = Counter()
    for case in cases:
        left, right = case["runs"]["original"], case["runs"]["cached"]
        require(case["complete_stdout_stderr_status_equal"], "whole-output comparison")
        require(all(left[k] == right[k] for k in ("returncode", "stdout", "stderr")),
                "original/cached process result")
        if case["group"] == "diagnostic":
            statuses[left["returncode"]] += 1
    require(statuses == {0: 7, 2: 58}, "accepted/refused diagnostics")

    installed, source = {}, {}
    for label in ("baseline", "candidate"):
        prefix = label + "/toolchain/"
        installed[label] = manifest(raw[prefix + "toolchain.manifest.hiasxm"])
        source[label] = manifest(raw[prefix + "source.manifest.hiasxm"])
        require(len(installed[label]) == 45 and len(source[label]) == 1293, "manifest populations")
        for name, expected in installed[label].items():
            require(observed[prefix + name] == expected, "installed entire-image pin: " + name)
        owner = raw[prefix + "process-owner.receipt"]
        require(owner[:8] == b"HIACOR01", "owner magic")
        words = struct.unpack_from("<32Q", owner)
        require(len(owner) == 256 + words[16] * 40 + words[18] * 48, "owner complete extent")
        require(words[6:8] == (180, 3000000000) and words[8] >= 2, "original owner budgets")
        require(words[1] == words[9] == 0 and words[11:14] == (1, 1, 1), "owner success/reaping")
        require(all(words[i] == 0 for i in (10, 14, 15, 17, 21, 24)) and words[22] == 1,
                "owner cleanup and census")
        require(words[16] <= 16384 and words[18] <= 4096, "owner census bounds")
        require(words[25:32] == (4096, 16384, 65536, 1, 0, 0, 0), "owner unchanged controls")
        require(words[5] == words[4] + 180000000000, "owner deadline")
        require(words[4] <= words[19] <= words[5] and words[20] == words[19] + 3000000000,
                "owner inner time")
        require(words[19] <= words[23] <= words[20], "owner cleanup time")
        profile = json.loads(raw[label + "/profile.json"])
        require(profile["returncode"] == 0 and profile["qualification_passed"] is False,
                "development profile remains distinct from admission")

    require(list(installed["baseline"]) == list(installed["candidate"]), "installed paths")
    different = []
    for name in installed["baseline"]:
        if raw["baseline/toolchain/" + name] != raw["candidate/toolchain/" + name]:
            different.append(name)
    require(different == ["cold-bundle.hiadat", "hia-cold", "hia-cold-build"],
            "only source-bound outputs may differ")
    for name in ("hia-seed-assembly", "hia-seed-projector", "hia-seed-backend", "hia-seed-filter-pack"):
        wanted = raw["baseline/bootstrap/" + name]
        require(raw["candidate/bootstrap/" + name] == wanted, "original root input")
        require(raw["baseline/toolchain/" + name] == wanted
                and raw["candidate/toolchain/" + name] == wanted, "original root entire-image equality")
    require(raw["frontend/original-assembly"] == raw["candidate/bootstrap/hia-seed-assembly"],
            "fresh component rebuild of original complete frontend")

    bundles = [raw[label + "/toolchain/cold-bundle.hiadat"] for label in ("baseline", "candidate")]
    masks = []
    for label, bundle in zip(("baseline", "candidate"), bundles):
        source_bytes = raw[label + "/toolchain/source.manifest.hiasxm"]
        at = len(bundle) - len(source_bytes)
        require(at == 304864 and bundle[at:] == source_bytes, "descriptor actual source manifest")
        require(bundle[128:160] == hashlib.sha256(source_bytes).digest(), "descriptor source digest")
        prefix = bytearray(bundle[:at])
        prefix[128:160] = bytes(32)
        masks.append(prefix)
    require(masks[0] == masks[1], "all original descriptor root/phase tables remain exact")
    require(raw["candidate/toolchain/source.manifest.hiasxm"]
            == raw["preparation/source-manifest.hiasxm"], "actual prepared source custody")
    for name, offset, target in (("hia-cold", 832, "toolchain/cold-bundle.hiadat"),
                                 ("hia-cold-build", 864, "cold_build_recipe.hiadat")):
        masked = []
        for label in ("baseline", "candidate"):
            image = bytearray(raw[label + "/toolchain/" + name])
            expected = hashlib.sha256(raw[label + "/" + target]).digest()
            require(image[offset:offset + 32] == expected, "actual source binding in " + name)
            image[offset:offset + 32] = bytes(32)
            masked.append(image)
        require(masked[0] == masked[1], "unchanged executable policy outside source binding: " + name)

    plan = json.loads(raw["candidate/build-plan.json"])
    totals = {}
    for label in ("baseline", "candidate"):
        total = 0
        for stage in plan["stages"]:
            name = Path(stage["plan"]).name
            data = raw[label + "/plans/" + name]
            require(data[:8] == b"HIAQPL01", "native plan magic")
            nodes = struct.unpack_from("<Q", data, 8)[0]
            total += nodes
            require(pin(data) == source[label][stage["plan"]], "actual source-bound construction plan")
            prefix = label + "/toolchain/build-evidence/s" + str(stage["id"]) + "/"
            receipt = raw[prefix + "driver.receipt"]
            journal = observed[prefix + "evidence.hiaqj"]
            require(len(receipt) == 64 and struct.unpack_from("<4Q", receipt) == (
                int.from_bytes(b"HIAQOK01", "little"), nodes, len(data), journal["bytes"]),
                "complete stage receipt")
            require(receipt[32:].hex() == journal["sha256"], "complete stage journal")
        totals[label] = total
    require(totals == {"baseline": 4614, "candidate": 4728}, "derived cost retained")
    for label in ("baseline", "candidate"):
        require(pin(raw[label + "/cold_build_recipe.hiadat"])
                == source[label]["examples/hia_bootstrap/cold_build_recipe.hiadat"], "actual bound recipe")
    derived = pin(raw["frontend/cached-assembly"])
    samples = [json.loads(line) for line in raw["candidate/samples.jsonl"].splitlines()]
    require(any(process.get("image") == derived for sample in samples for process in sample["processes"]),
            "derived native frontend actually executed")
    print(json.dumps({"component_archive_readback_passed": True, "members": len(observed),
                      "native_cases": len(cases), "installed_each": 45, "whole_byte_equal": 42,
                      "binding_only_differences": different, "native_stage_nodes": totals,
                      "whole_cold_qualified": False, "execution_trace_observed": False}, indent=2))


if __name__ == "__main__":
    main()
