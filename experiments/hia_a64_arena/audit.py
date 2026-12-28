"""Validate original traps, new normal returns and every captured workspace byte."""
import argparse
from collections import Counter
import json
from pathlib import Path
from struct import pack
import sys

HERE = Path(__file__).resolve().parent
NATIVE = HERE.parent/"hia_a64_native"
sys.path.insert(0, str(NATIVE))
from receipts import canonical, combine, delta, need, pin, recover, untimed

FIRST = "60b1e03efa698407a50639868f305ceeb463679b01ce04c7cfc81e4b6ba54b31"
DELTA = "85e38b974f5464bb8548d322012a7e4c4b7e6008c5ccf289c83602fa3c5e053e"
SECOND = "7a9087670511a1a01ca02f8467ea670410557b5b76581726b1819316f6f3c622"
SEMANTIC = "a6d747d3f7b0fbd5d9de922a7355ea8a9c50131fe01c4c309b44ebdac03a87a3"
TRACE = "633ff04f4d99895fe5b63dc3c4326febb9eb8e84449d5e13eb498a381b8cb5a2"
PRIOR = "d9fe6387e4fbdb1afb75f2428874bdaec15f5045f36639abd5fa5caf4d747d4c"
PREPARED = "08ac4466a625e2f1fb69ad5179546aab04195e7b955bf1c5dbbd6eb76144cd03"


def load(name, digest):
    raw = (HERE/name).read_bytes()
    need(pin(raw) == digest, name)
    return json.loads(raw)


def verify(doc):
    prior = combine(NATIVE)
    manifest = load("prepared.json", PREPARED)
    need(pin(canonical(prior)) == doc["predecessor"] == PRIOR and doc["preparation"] == PREPARED
         and doc["schema"] == "hepta.hia.a64-arena.v1" and doc["commit"] == manifest["commit"] == prior["commit"]
         and doc["kit"] == prior["files"] and doc["room"] == 256 << 20 and doc["sector"] == 65536, "binding")
    for name, digest in doc["sources"].items():
        need(pin((HERE/name).read_bytes()) == digest, "arena source")
    for name, digest in {**prior["support"], **prior["sources"]}.items():
        need(pin((NATIVE/name).read_bytes()) == digest, "native source")
    trace = load("trace.json", TRACE)
    need(trace["schema"] == "hepta.hia.a64-arena-trace.v1" and trace["results_sha256"] == SECOND and
         trace["trace_driver_sha256"] == pin((HERE/"trace_arena.py").read_bytes()) and
         trace["counts"] == {"python":1, "git":60, "adb":442} and
         doc["host_process_requests"] == {"adb":442, "spawn-adb":442, "git-archive":2, "git-rev-parse":4,
                                         "git-show":54} and
         all(doc[k+"_sha256"] == prior[k+"_sha256"] == trace["binaries"][k] for k in ("adb", "git")), "trace")
    device = doc["device"]
    old = prior["device"]["runs"][46:]
    names = sorted(set(run["key"] for run in old if run["status"] == 86))
    runs = device["runs"]
    need(len(names) == 7 and device["pin_rechecked"] is True and device["cleanup_confirmed"] is True and
         device["abi"] == "arm64-v8a" and device["api"] == 36 and len(runs) == 39 and
         set(names) == set(doc["images"]) == set(doc["records"]), "device and coverage")
    need(Counter(r["status"] for r in runs) == {0:11, 86:28} and sum(len(r["rows"]) for r in runs) == 112,
         "call coverage")
    original = prior["images"]
    for run in runs:
        image = original[run["key"]]
        size = image["rx_bytes"]-image["text_offset"]
        need(run["loaded_before"] == image["text_sha256"], "loaded text")
        if run["status"]:
            need(run["loaded_after"] is None and len(run["rows"]) == 1 and run["stdout_bytes"] == size
                 and run["stdout_sha256"] == run["loaded_before"], "terminal")
        else:
            need(run["loaded_after"] == run["loaded_before"] and
                 run["wire_bytes"] == 4+sum(20+r["input_bytes"] for r in run["rows"]) and
                 run["stdout_bytes"] == 2*size+sum(24+r["rc"] for r in run["rows"]) and
                 all(0 < row["rc"] == row["output_bytes"] <= 1048576 and
                     type(row["elapsed_ns"]) is int and 0 < row["elapsed_ns"] <= 20000000000
                     for row in run["rows"]), "returned extent")
    normal, sparse = [{r["name"]:r for run in runs[i:i+2] for r in run["rows"]} for i in (0, 2)]
    need(len(normal) == len(sparse) == 28 and all(run["key"] == "kit" for run in runs[:4]), "generation calls")
    total = 0
    for i, name in enumerate(names):
        orig, new = original[name], doc["images"][name]
        for suffix in (".packet", ".text", ".object"):
            key = name+suffix
            need(normal[key]["output_sha256"] == sparse[key]["output_sha256"], "identical HIA stage")
        need(normal[name]["output_sha256"] == orig["executable_sha256"] != new["executable_sha256"] ==
             sparse[name]["output_sha256"] and new["text_sha256"] == orig["text_sha256"] ==
             normal[name+".text"]["output_sha256"], "only support linkage changed")
        group = runs[4+5*i:9+5*i]
        need(len(group) == 5 and all(s["key"] == name for s in group) and
             group[:-1] == [s for s in old if s["key"] == name] and group[-1]["status"] == 0,
             "reproduced all earlier guard responses")
        for j, (control, actual, known) in enumerate(zip(group[:-1], group[-1]["rows"], doc["records"][name],
                                                         strict=True)):
            sectors = known["sectors"]
            need(known["label"] == actual["name"] == control["rows"][0]["name"] == f"probe{j}" and
                 control["rows"][0]["input_sha256"] == known["input_sha256"] and
                 known["first_guard"][2]+known["first_guard"][3] > 1048576 and
                 1 <= len(sectors) <= 14 and sorted(set(sectors)) == sectors and sectors[0] >= 0
                 and sectors[-1] < 4096 and known["observed_workspace_bytes"] == len(sectors)*65536 and
                 actual["rc"] == known["observed_workspace_bytes"]+8+known["value"] and
                 actual["output_sha256"] == known["response_sha256"], "observed action and arena")
            total += known["observed_workspace_bytes"]
    need(total == 4980736 and untimed(doc) == SEMANTIC, "complete observation")


def retained():
    a = load("results.json", FIRST)
    b = recover(a, load("second.json", DELTA))
    need(pin(canonical(b)) == SECOND, "second result")
    verify(a)
    verify(b)
    return a, b


def reconstruct(a, b, root, kit, support):
    sys.path[:0] = [str(HERE), str(root)]
    import arena
    from arena import n
    previous, subjects, raw, code, meta, obj, sources = arena.frozen(root, kit, support)
    targets = {}
    frames = {}
    for k, source in subjects.items():
        for i, runtime in enumerate((raw["runtime.o"], obj)):
            btn, meta = n.stages(raw["start.o"], runtime, source)
            need(dict(meta, key=k) == (a if i else previous)["images"][k], "both whole images")
            targets[k] = btn[2]
            for mode, suffix in enumerate(("", ".packet", ".text", ".object")):
                wire = n.envelope(raw["start.o"], runtime, source, mode)
                frames[i, k+suffix] = n.Case(k+suffix, wire, btn[mode], fill=165 if i else 0)
    checks = {k:arena.cases(n.wide.admit(source)) for k, source in subjects.items()}
    for doc in (a, b):
        for i, run in enumerate(doc["device"]["runs"]):
            k = run["key"]
            if i < 4:
                text = code
                cases = [frames[i//2, r["name"]] for r in run["rows"]]
            else:
                text = targets[k]
                extended, original, rows = checks[k]
                need(rows == doc["records"][k], "workspace pages from independent Core")
                j = (i-4) % 5
                cases = [original[j]] if j < 4 else extended
            wire = pack("<I", len(cases))+b"".join(c.wire() for c in cases)
            reply = [text]
            for row, case in zip(run["rows"], cases, strict=True):
                need(row["name"] == case.name and pin(case.src) == row["input_sha256"], "input")
                if not case.trap:
                    need(pin(case.expected) == row["output_sha256"], "full observed output")
                    reply.extend([pack("<3Q", len(case.expected), row["elapsed_ns"], int(row["output_unchanged"])),
                                  case.expected])
            if run["status"] == 0:
                reply.append(text)
            need(pin(wire) == run["wire_sha256"] and pin(b"".join(reply)) == run["stdout_sha256"],
                 "full caller streams")
    print("PASS reconstructed all 14 ELF images and all physical streams for both trials")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("root", "kit", "support", "compare", "recover"):
        parser.add_argument("--"+arg, type=Path)
    args = parser.parse_args()
    if len({bool(v) for v in (args.root, args.kit, args.support)}) != 1:
        parser.error("use --root, --kit, --support together")
    a, b = retained()
    if args.compare:
        raw = args.compare.read_bytes()
        trial = json.loads(raw)
        verify(trial)
        need(canonical(recover(a, delta(trial))) == raw, "timing-only replay")
    if args.recover:
        with args.recover.open("xb") as f:
            f.write(canonical(b))
    if args.root:
        reconstruct(a, b, *(p.resolve(strict=True) for p in (args.root, args.kit, args.support)))
    print("PASS two Android trials, 28 small-arena guards and 28 successful returns each")
