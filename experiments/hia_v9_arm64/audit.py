"""Offline receipt audit with an optional independent frozen input checkout."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
PART = HERE.parent / "hia_native_partition"
PIN = "2ba4b4d6367cf09e9c3a6cf77413849089ffed7ff81553e031221339c51cf6cb"
REFERENCE = "d6d43c4c01556a392b01f808973c2feef8c1bb3324cc250604f29c0f9c279859"
COMMIT = "c462f377d6c8da77b61e2f1ede73a70ddd1b59a4"


def pin(raw):
    return sha256(raw).hexdigest()


def need(ok, why):
    if not ok:
        raise ValueError("AArch64 v9 evidence mismatch: " + why)


def validate_build(receipt):
    build = receipt["build"]
    need(len(build["commands"]) == 3 and
         [x[0] for x in build["commands"]] == ["clang", "clang", "linker"] and
         list(build["commands"][2][-5:]) == ["start.o", "planner.o", "word.o", "-o", "observer.elf"] and
         not any(name in arg for name in ("planner", "word") for cmd in build["commands"][:2] for arg in cmd),
         "observer-only compilation")
    need(set(receipt["tools"]) == {"clang", "linker", "adb"}, "tool digests")
    for name, export, count, calls in (("planner", "f0", 8, 18), ("word", "transfer", 1, 2)):
        image = build["images"][name]
        need(image["target"] == "aarch64-linux-android" and
             image["profile"] == "hepta.hia.program.direct-aarch64-borrowed-v9.v1" and
             image["foreign_buffer_exports"] == [[export, 1048576]] and
             image["object_sha256"] == build["files"][name+".o"] and
             image["native_execution_qualified"] is False and image["backend_refinement_proved"] is False,
             "image profile")
        symbols = image["symbols"]
        need(len(symbols) == count+1 and len(image["frames"]) == count and
             all(size > 0 and size % 16 == 0 for _, size in image["frames"]) and
             [s["name"] for s in symbols if s["global"]] == [export] and
             symbols[0]["offset"] == 0 and all(a["offset"] + a["size"] == b["offset"]
             for a, b in zip(symbols, symbols[1:])) and
             symbols[-1]["offset"]+symbols[-1]["size"] == image["text_bytes"], "function spans")
        targets = {s["name"] for s in symbols if not s["global"]} | set(image["imports"])
        need(len(image["calls"]) == len({x["offset"] for x in image["calls"]}) == calls and
             all(r["type"] == 283 and r["symbol"] in targets and r["addend"] == 0 and
                 0 <= r["offset"] <= image["text_bytes"]-4 and r["offset"] % 4 == 0
                 for r in image["calls"]), "CALL26 sites")
    main = build["images"]["planner"]
    need(main["core_sha256"] == "d6ab5897c22af810db1f2e0432a6b9ee8a3cae278afb74c5b3699fa04fef49f7" and
         main["text_bytes"] == 78156 and main["imports"] == ["abort", "memset"] and
         [main["opcodes"][s] for s in ("call", "buffer.load.u64.le", "buffer.store.u64.le")] == [8, 29, 27],
         "planner code inventory")


def verify(data, records):
    need(data["schema"] == "hepta.hia.aarch64.v9.partition.v1" and data["commit"] == COMMIT and
         data["x86_sha256"] == "9724ebb67c30cbc21bd5b34f647cfd654fdc2d4377fcc04edaea6d462328070f" and
         data["replay_verified"] is True and data["sources"]["records.json"] == REFERENCE, "source and replay")
    for name, digest in data["sources"].items():
        if "/" in name:
            continue  # Historical source digests are checked by --root.
        path = (PROJECT / "hepta" / name if name == "hia_v9_aarch64.py" else
                PART / name if name in ("partition.hepta", "native_partition.py", "controls.py", "records.json")
                else HERE / name)
        need(pin(path.read_bytes()) == digest, name)
    validate_build(data)
    obs = data["observations"]
    need(obs["pin_rechecked"] is True and obs["cleanup_confirmed"] is True and
         obs["api"] >= 26 and obs["abi"] == "arm64-v8a" and obs["trap_exits"] == [87]*6 and
         len(obs["runs"]) == 2, "device, controls and cleanup")
    need(len(records) == 62 and [sum(r[k] for r in records.values()) for k in
         ("bytes", "functions", "components")] == [8209909, 2112, 2104], "reference corpus")
    names = sorted(records, key=lambda k: -records[k]["bytes"])
    need(names[0] == "agent_response_schema", "largest source")
    extra = ["chain-"+str(n) for n in (2, 4, 31, 64, 128, 255, 256)] + ["cycles"]
    keys = names + extra + ["reject-"+str(i) for i in range(8)]
    code_bytes = sum(x["text_bytes"] for x in data["build"]["images"].values())
    first, timings = None, []
    for run in obs["runs"]:
        rows = run["rows"]
        need(run["loaded_before_sha256"] == run["loaded_after_sha256"] == obs["loaded_text_sha256"] and
             run["stdout_bytes"] == 2*code_bytes + 16*len(rows) + sum(r["output_bytes"] for r in rows)
             and [r["key"] for r in rows] == keys, "loaded text and full output framing")
        stable = [{k: v for k, v in row.items() if k != "elapsed_ns"} for row in rows]
        need(first is None or stable == first, "new-process result agreement")
        first = stable
        for r in rows:
            need(type(r["elapsed_ns"]) is int and 0 < r["elapsed_ns"] <= 20000000000, "elapsed")
            key = r["key"]
            if key.startswith("reject-"):
                need(r["return_u64"] == 0xffffffff and r["output_bytes"] == 0 and
                     r["output_sha256"] == pin(b""), "refused graph")
                continue
            need(24 < r["return_u64"] == r["output_bytes"] <= 80000, "successful return")
            if key in records:
                ref = records[key]
                n = ref["functions"]
                need(r["input_bytes"] == ref["bytes"]+1 and r["output_bytes"] == 24+40*n+n*n and
                     r["output_sha256"] == ref["native"], "x86-64 record "+key)
        need(sum(r["output_bytes"] for r in rows[:62]) == 200888, "all real outputs")
        timings.append(sum(r["elapsed_ns"] for r in rows[:62]))
    return timings


def check_checkout(data, root, records):
    for name, expected in data["sources"].items():
        if "/" in name:
            need(pin((root / name).read_bytes()) == expected, "historical support "+name)
    rows = {r["key"]: r for r in data["observations"]["runs"][0]["rows"]}
    roster = json.loads((root / "docs/evidence/hia-native-f94386a/roles.json").read_bytes())["cases"]
    need({Path(c["path"]).stem for c in roster} == set(records), "historical roster")
    for item in roster:
        path = (root / item["path"]).resolve(strict=True)
        need(path.is_relative_to(root), "ordinary source")
        raw = path.read_bytes()
        need(pin(raw) == item["source_sha256"] == records[path.stem]["source"] and
             pin(b"\x04"+raw) == rows[path.stem]["input_sha256"], "reconstructed request")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    args = parser.parse_args()
    raw, ref = (HERE / "results.json").read_bytes(), (PART / "records.json").read_bytes()
    need(pin(raw) == PIN and pin(ref) == REFERENCE, "published results")
    data, records = json.loads(raw), json.loads(ref)
    ns = verify(data, records)
    if args.root:
        check_checkout(data, args.root.resolve(), records)
    print("62 matched inputs per run, 200888 output bytes each, 8 extra graphs, 8 refusals, 6 traps")
    print("real request totals in ms", *(f"{value/1e6:.3f}" for value in ns))
