"""No-device evidence audit and optional full AArch64 ELF reconstruction."""
import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
import sys

HERE = Path(__file__).resolve().parent
PIN = "d12176c0c96f8b8a91e239b072b33c71517b7799de49ac10518aa9f81a63cb99"
SECOND = "791dfc9f95178ab7a4c7d7147a22e3b03e84d926d3134c4204d797ef251cf9c1"
FULL_SECOND = "b025e449722489aa1c7d5ad687a4734f6a6f4a1aef690b82edf15fc2eca8a815"
TRACE = "0f6b6c3cd1822204b4c5f689d607c9019bc2610420cc8bdad692a8a6a9853170"
SEMANTICS = "90fc901e4cd5cd9a726dce6d1aba34c8b989156cdb3228f4802b227e60461a87"
PREPARED = "43db552f2fc23b8a32fac4b6a7f525bf5a0017c436f8597d768e42b61fa4067b"
PREVIOUS = "05d736d9e73bfdad3d42c043cac87c2c98700b4091897228ab60e5b10004ab75"
ROLES = ("reader", "compiler", "writer", "linker")
STARTS = (2, 6, 10, 14, 18, 22, 26, 32)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def pin(raw):
    return sha256(raw).hexdigest()


def canonical(doc):
    return (json.dumps(doc, sort_keys=True, separators=(",", ":"))+"\n").encode()


def held(name, expected):
    raw = (HERE/name).read_bytes()
    need(pin(raw) == expected, name)
    return json.loads(raw)


def host(d, trace):
    commands = d["host_process_requests"]
    need(commands == {"adb":728, "spawn-adb":728, "git-archive":2, "git-show":54, "git-rev-parse":4},
         "Python process audit")
    need(trace["schema"] == "hepta.hia.a64-static-trace.v1" and trace["results_sha256"] == FULL_SECOND
         and trace["verifier_sha256"] == pin((HERE/"trace.py").read_bytes())
         and trace["counts"] == {"python":1, "adb":commands["adb"], "git":60}
         and set(trace["binaries"]) == {"adb", "git", "python"}
         and all(trace["binaries"][key] == d[key+"_sha256"] for key in ("adb", "git")), "host process trace")


def provenance(d):
    seed = held("prepared.json", PREPARED)
    prev = held("../hia_a64_self/results.json", PREVIOUS)
    need(d["schema"] == "hepta.hia.a64-static-replay.v1" and "incomplete" not in d and
         d["commit"] == seed["commit"] == prev["commit"] and d["preparation"] == PREPARED and
         d["predecessor"] == seed["predecessor"] == PREVIOUS and d["adb_sha256"] == prev["tools"]["adb"]
         and d["cross_check"] == prev["checks"]["x86_compiler_object"], "predecessor")
    need(set(d["support"]) == {"fixtures.py", "negative.py", "qualify_static.py", "reference.py"}, "sources")
    for key, digest in {**d["support"], **seed["inputs"]}.items():
        need(pin((HERE/key).read_bytes()) == digest, "frozen source "+key)
    for key, digest in prev["sources"].items():
        if "/" not in key:
            need(pin((HERE.parent/"hia_a64_self"/key).read_bytes()) == digest, "predecessor source "+key)
    need(d["subjects"]["linker"]["source_sha256"] == seed["inputs"]["linker.hepta"] and
         {k:v for k, v in d["subjects"].items() if k != "linker"} == prev["programs"], "verified sources")
    for key, image in prev["images"].items():
        if "hosted_seed" not in image:
            actual = d["images"]["restore" if key == "restored" else key]
            need(all(image[f] == actual[f] for f in ("text_sha256", "object_sha256")), "earlier object "+key)
    return seed, prev


def stable_rows(run):
    return [{k:v for k, v in item.items() if k != "elapsed_ns"} for item in run["rows"]]


def hardware(d, seed, previous):
    device, images = d["device"], d["images"]
    runs = device["runs"]
    need(device["api"] == 36 and device["abi"] == "arm64-v8a" and device["cleanup_confirmed"] is True
         and device["pin_rechecked"] is True and len(runs) == 65 and len(images) == 41
         and {run["key"] for run in runs} == set(images)|{"bootstrap"}, "hardware and executable coverage")
    normal, terminals, scalar = [], [], Counter()
    for i, run in enumerate(runs):
        k = run["key"]
        im = seed["first"] if k == "bootstrap" else images[k]
        size = im["text_bytes"] if k == "bootstrap" else im["rx_bytes"]-im["text_offset"]
        need(run["loaded_before"] == im["text_sha256"] and len(bytes.fromhex(run["stdout_sha256"])) == 32,
             "loaded text "+k)
        if run["status"]:
            one, = run["rows"]
            need(k == "controls" and run["status"] == one["trap_status"] == 86 and run["loaded_after"] is None
                 and run["stdout_bytes"] == size and run["stdout_sha256"] == im["text_sha256"], "guard terminal")
            terminals.append(one["name"])
            continue
        need(run["loaded_after"] == im["text_sha256"], "returned text "+k)
        if i >= 51:
            n = run["scalar_cases"]
            need(0 < n <= 128 and run["first_index"] == scalar[k] and 0 < run["scalar_ns"] <= 20000000000
                 and im["scalar"] is True and run["wire_bytes"] == 4+68*n and run["stdout_bytes"] == 2*size+32*n,
                 "scalar extent "+k)
            scalar[k] += n
            continue
        rows = run["rows"]
        need(0 < len(rows) == len({r["name"] for r in rows}) <= 128 and
             run["wire_bytes"] == 4+sum(20+r["input_bytes"] for r in rows) and
             run["stdout_bytes"] == 2*size+sum(24+r["output_bytes"] for r in rows), "frame extents")
        for r in rows:
            rc, cap = r["rc"], r["cap"]
            need(type(rc) is int and 0 <= rc < 1 << 32 and 0 <= cap <= 1 << 20 and 0 <= r["area"] <= 1 << 20
                 and type(r["elapsed_ns"]) is int and 0 < r["elapsed_ns"] <= 20000000000 and
                 r["output_bytes"] == (cap+8 if r["full"] else rc if rc <= cap else 0), "return extent")
            normal.append(r)
    need(len(normal) == 434 and sum(r["rc"] >= 0xfffffffb for r in normal) == 175 and
         sum(r["rc"] >= 0xfffffffb and not r["output_unchanged"] for r in normal) == 41 and
         len(terminals) == 6 and scalar == {k:v["cases"] for k, v in d["scalar"].items()}
         and len(scalar) == 11 and sum(scalar.values()) == 868, "result coverage")
    for a, b in zip(runs[36:50], previous["android"]["runs"][24:], strict=True):
        need(a["key"] == b["key"] and a["wire_sha256"] == b["wire_sha256"] and stable_rows(a) == stable_rows(b),
             "same workload and outcomes "+a["key"])


def chain(d, seed):
    images, runs = d["images"], d["device"]["runs"]
    linked = set()
    for i in (0, 1, *(j+3 for j in STARTS), 50):
        batch = runs[i]
        failures = []
        for item in batch["rows"]:
            k = item["name"]
            if k.startswith("link-"):
                need(item["rc"] == (0xfffffffe if k in ("link-capacity", "link-workspace") else 0xffffffff)
                     and not item["output_bytes"], "no failed artifact")
                failures.append(k)
                continue
            im = images[k]
            need(k not in linked and im["key"] == k and im["from_linker"] == batch["key"] and
                 im["request_sha256"] == item["input_sha256"] and im["executable_sha256"] == item["output_sha256"]
                 and im["file_bytes"] == item["rc"] <= 1048576 and im["file_bytes"] % 65536 == 0
                 and 240 < im["text_offset"] <= im["entry_offset"] < im["rx_bytes"] <= im["file_bytes"]
                 and im["rw_bytes"] == (131080 if i == 50 else 4325576) and im["scalar"] is (i == 50),
                 "linker custody "+k)
            linked.add(k)
        need(len(failures) == (22 if i in (0, 13, 35) else 0), "link refusals")
    need(linked == set(images) and sum(sum(x["relocations"].values()) for x in images.values()) == 3977,
         "relocation population")
    for k in ROLES:
        need(images[k+"0"]["object_sha256"] == seed["files"][k+".o"], "seed object")
    phases = d["phases"]
    known = {k+"0" for k in ROLES}|{"relinked"}
    for i, phase in zip(STARTS, phases, strict=True):
        steps = runs[i:i+4]
        names = phase["assignments"]
        need([s["key"] for s in steps] == phase["previous"] and set(phase["previous"]) <= known and
             not (set(names) & known), "generation order")
        known.update(names)
        tables = [{r["name"]:r for r in s["rows"]} for s in steps]
        for k, subject in names.items():
            a, b, c, _ = (t[k] for t in tables)
            m = d["subjects"][subject]
            im = images[k]
            need(a["input_sha256"] == m["source_sha256"] and a["input_bytes"] == m["source_bytes"] and
                 a["output_sha256"] == m["packet_sha256"] == b["input_sha256"] and a["rc"] == b["input_bytes"]
                 == m["packet_bytes"] and b["output_sha256"] == im["text_sha256"] and b["rc"] ==
                 im["rx_bytes"]-im["text_offset"] == c["input_bytes"]-66 and c["full"] is True
                 and c["cap"] == 590856 and c["rc"] == 0, "source to object "+k)
    need(len(known) == 30 and set(images)-known == set(d["scalar"]), "all producers")
    for field in ("object_sha256", "text_sha256", "executable_sha256"):
        for k in ROLES:
            need(images[k+"0"][field] != images[k+"1"][field] == images[k+"2"][field] ==
                 images[k+"3"][field], "fixed point "+k)
        need(images["linker0"][field] == images["relinked"][field] and images["edit2"][field] ==
             images["edit3"][field] and images["roundtrip"][field] == images["compiler3"][field] and
             len({images[k][field] for k in ("edit1", "edit2", "restore", "compiler3")}) == 4, "source edit")
    a, b = (run["rows"][0] for run in runs[30:32])
    need(runs[31]["key"] == "roundtrip" and a["input_sha256"] == d["subjects"]["compiler"]["source_sha256"]
         and a["output_sha256"] == b["input_sha256"] == d["subjects"]["compiler"]["packet_sha256"]
         and b["output_sha256"] == images["compiler3"]["text_sha256"], "restored compiler execution")


def verify(d):
    seed, previous = provenance(d)
    host(d, held("trace.json", TRACE))
    hardware(d, seed, previous)
    chain(d, seed)
    frozen = deepcopy(d)
    for run in frozen["device"]["runs"]:
        if not run["status"]:
            del run["stdout_sha256"]
        run.pop("scalar_ns", None)
        for item in run.get("rows", []):
            item.pop("elapsed_ns", None)
    need(pin(canonical(frozen)) == SEMANTICS, "all untimed fields")


def retained():
    doc = held("results.json", PIN)
    verify(doc)
    return doc


def reconstruct(d, root, folder):
    """Rebuild HIA text, ELF objects and every static-link request and response offline."""
    sys.path[:0] = [str(HERE), str(root)]
    from base import cycle, evidence, machine_code, programs
    from qualify_static import frozen
    import reference
    import negative
    import objects
    import scalar
    from device import Case
    from hepta.hia_machine_aarch64_elf import write_elf_object
    from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object
    from hepta.hia_program import verify_program
    from hepta.hia_program_runtime import execute_program
    from tools import qualify_hia_android_arm64_scalar as q

    seed, raw = frozen(folder)
    need(seed["inputs"] == evidence(root), "historical source")
    units = programs(root)
    need(d["subjects"] == {k:cycle.model(u) for k, u in units.items()}, "all Core inputs")
    runs, images = d["device"]["runs"], d["images"]
    start = raw["start.o"]
    objects_by_name = {k+"0":raw[k+".o"] for k in ROLES}
    objects_by_name["relinked"] = raw["linker.o"]
    for index, phase in zip(STARTS, d["phases"], strict=True):
        writer = {r["name"]:r for r in runs[index+2]["rows"]}
        for k, source in phase["assignments"].items():
            unit = units[source]
            data = machine_code(unit, edited=phase["edited"])
            obj = write_elf_object(data, [{"name":"f0", "global":True, "offset":0, "size":len(data)}], [])
            record = scalar.complete(k, objects.envelope(data), objects.CAP, pack("<Q", len(obj))+obj)
            need(writer[k]["input_sha256"] == pin(record.src) and writer[k]["output_sha256"] == pin(record.expected)
                 and pin(data) == images[k]["text_sha256"], "object writer "+k)
            objects_by_name[k] = obj
    container = {r["name"]:r for r in runs[49]["rows"]}
    for fixture in q.fixtures():
        k = fixture["name"]
        cases = fixture["cases"]
        verified = verify_program(q.canonical(fixture["document"]))
        compiled = emit_android_arm64_scalar_object(verified)
        obj = compiled.object_bytes
        code = compiled.text_bytes
        source = pack("<8s7Q", b"HIAA64O1", 1, len(k), len(code), 0, 0, 0, 0)+k.encode()+code
        witness = scalar.complete(k, source, 4104, pack("<Q", len(obj))+obj)
        need(pin(source) == container[k]["input_sha256"] and pin(witness.expected) == container[k]["output_sha256"],
             "scalar object "+k)
        objects_by_name[k] = obj
        vectors, frames = [], []
        for case in cases:
            args = case["arguments"]
            value = execute_program(verified, k, args, max_steps=128)
            need(value["status"] == "returned" and value["values"] == [case["expected"]], "scalar reference")
            vectors.append(pack("<Q", value["values"][0]))
            frames.append(pack("<5I6Q", 48, 8, 8, 0, 0, *args, *([0]*(6-len(args)))))
        for run in runs[51:]:
            if run["key"] == k:
                i, n = run["first_index"], run["scalar_cases"]
                need(run["results_sha256"] == pin(b"".join(vectors[i:i+n])) and
                     run["wire_sha256"] == pin(pack("<I", n)+b"".join(frames[i:i+n])), "scalar stream "+k)
        need(d["scalar"][k] == dict(cases=len(cases), domain=fixture["domain"], expected_sha256=pin(q.canonical(cases)),
                                    observed_sha256=pin(b"".join(vectors))), "full vector "+k)
    need(set(images) == set(objects_by_name), "all reconstructed objects")
    code_by_name = {}
    workload = {}
    for k, obj in objects_by_name.items():
        entry = images[k]
        alias = k if k in d["scalar"] else ""
        support = raw["scalar.o"] if alias else raw["runtime.o"]
        exe, code, meta = reference.expected(start, support, obj, alias)
        wire = reference.request(start, support, obj, alias)
        meta.update(key=k, object_sha256=pin(obj), request_sha256=pin(wire), scalar=bool(alias),
                    from_linker=entry["from_linker"])
        need(entry == meta, "whole ELF "+k)
        code_by_name[k] = code
        workload[k] = wire, exe
    elf = raw["first.elf"]
    size = seed["first"]["text_bytes"]
    from build import addresses
    _, off, length = addresses(elf)["f0"]
    code_by_name["bootstrap"] = elf[off+length-size:off+length]
    need(pin(code_by_name["bootstrap"]) == seed["first"]["text_sha256"], "bootstrap content")
    for i in (0, 1, *(j+3 for j in STARTS), 50):
        run = runs[i]
        text = code_by_name[run["key"]]
        wire = [pack("<I", len(run["rows"]))]
        reply = [text]
        if i in (0, 13, 35):
            obj = objects_by_name[run["rows"][0]["name"]]
            controls = {c.name:c for c in negative.cases(start, raw["runtime.o"], obj)}
        else:
            controls = {}
        for r in run["rows"]:
            k = r["name"]
            if k in controls:
                case = controls.pop(k)
                need(case.rc == r["rc"], "link refusal")
            else:
                case = Case(k, *workload[k], fill=165 if i in (13, 35) else 0)
            need(pin(case.src) == r["input_sha256"] and pin(case.expected) == r["output_sha256"], "link frame")
            wire.append(case.wire())
            reply.extend([pack("<3Q", r["rc"], r["elapsed_ns"], int(r["output_unchanged"])), case.expected])
        need(not controls and pin(b"".join(wire)) == run["wire_sha256"] and
             pin(b"".join(reply)+text) == run["stdout_sha256"], "link batch "+str(i))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--seed", type=Path)
    args = parser.parse_args()
    if bool(args.root) != bool(args.seed):
        parser.error("use --root and --seed together")
    sys.path.insert(0, str(HERE))
    from repeat import recover
    first = retained()
    second = recover(first, held("second.json", SECOND))
    verify(second)
    need(pin(canonical(second)) == FULL_SECOND, "complete independent replay")
    if args.root:
        for doc in (first, second):
            reconstruct(doc, args.root.resolve(strict=True), args.seed.resolve(strict=True))
        print("PASS reconstructed both sets of ELF64 bytes, link streams, and scalar vectors")
    print("PASS two Android runs, each 41 linked executables, 440 tool calls and 868 scalar calls")
