"""Offline evidence checks, with optional whole-corpus ARM64 reconstruction."""
import argparse
from collections import Counter
import json
from pathlib import Path
from struct import pack
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from receipts import canonical, combine, delta, need, pin, recover, untimed
HAND1 = "24a51a2de262697ed09fed8c59cb3e2198a8f4e49398cfba89bd7993d923b3c7"
HAND2 = "b7d1cb3c9ccfc499e04822c00a91a356d7ee58215821fc75c94b542e9fbf775d"
FIRST = "d9fe6387e4fbdb1afb75f2428874bdaec15f5045f36639abd5fa5caf4d747d4c"
SEMANTICS = "7f06befb7d2c28ea2725a9c64e7834a73bd1d869bc4792a3744ea065845fffa1"
SECOND = "bd10f84c516ca6978629ae8cd513461d79f46f9e547f16bb25670c167543d85d"
FULL_SECOND = "56ff8b5f1dd19b328e7833c1df823b5f67c5ad2ddecc1b57916614df93b02b5e"
TRACE = "53acd937223593a21bd897b19a6fba05a35b75cb88ab29c1976b8161d2003f9e"
STATIC = "d12176c0c96f8b8a91e239b072b33c71517b7799de49ac10518aa9f81a63cb99"
WORKLOAD = "23e4b1893ed6591ec8092ce323c302327b78c8d49916e2359ccd6c11935c485c"
PLANNER = "d6d43c4c01556a392b01f808973c2feef8c1bb3324cc250604f29c0f9c279859"
KIT = "cb3d940eb32cac8c45768108b7e923438edb3e4e0e8e31fda464806e1585152f"
PHASES = [*(range(i, i+1) for i in range(8)), range(8, 10), range(35, 46)]


def load(name, digest):
    raw = (HERE/name).read_bytes()
    need(pin(raw) == digest, "evidence "+name)
    return json.loads(raw)


def host(d, trace):
    counts = d["host_process_requests"]
    need(counts == {"adb":1432, "spawn-adb":1432, "git-archive":2, "git-show":54, "git-rev-parse":4},
         "host audit")
    need(trace["schema"] == "hepta.hia.a64-native-trace.v1" and trace["results_sha256"] == FULL_SECOND and
         trace["counts"] == {"adb":1432, "git":60, "python":1} and
         set(trace["binaries"]) == {"python", "git", "adb"} and
         all(trace["binaries"][k] == d[k+"_sha256"] for k in ("git", "adb")) and
         trace["trace_driver_sha256"] == pin((HERE/"trace_resume.py").read_bytes()), "process trace")


def receipt(d):
    earlier = load("../hia_a64_static/results.json", STATIC)
    prepared = load("../hia_a64_static/prepared.json", earlier["preparation"])
    need(d["schema"] == "hepta.hia.a64-native-resume.v1" and d["commit"] == earlier["commit"]
         and d["predecessor"] == STATIC and d["adb_sha256"] == earlier["adb_sha256"]
         and "incomplete" not in d, "identity")
    for key, digest in {**d["sources"], **d["support"]}.items():
        need(pin((HERE/key).read_bytes()) == digest, "source "+key)
    for key, digest in {**earlier["support"], **prepared["inputs"]}.items():
        need(pin((HERE.parent/"hia_a64_static"/key).read_bytes()) == digest, "prior source "+key)
    need(d["files"] == {k:prepared["files"][k] for k in ("start.o", "runtime.o")} | {"native":KIT},
         "three-file restart")
    for name, digest in (("handoff.json", HAND1), ("handoff2.json", HAND2)):
        boot = load(name, digest)
        runs = boot["device"]["runs"]
        need(boot["schema"] == "hepta.hia.a64-native-handoff.v1" and boot["earlier"] == STATIC
             and boot["commit"] == d["commit"] and boot["sources"] == d["sources"] and boot["files"] == d["files"]
             and boot["device"]["cleanup_confirmed"] is True and boot["device"]["pin_rechecked"] is True
             and boot["initial"]["executable_sha256"] != boot["successor"]["executable_sha256"] == KIT
             and [r["key"] for r in runs] == ["bootstrap", "reader", "compiler", "writer", "linker", "native0"]
             and runs[-1]["rows"][-1]["output_sha256"] == KIT and runs[-1]["loaded_before"] ==
             runs[-1]["loaded_after"] == boot["initial"]["text_sha256"], "independent handoff")
    host(d, load("trace.json", TRACE))


def hardware(d):
    dev, images = d["device"], d["images"]
    runs = dev["runs"]
    need(len(runs) == 129 and len(images) == 82 and dev["api"] == 36 and dev["abi"] == "arm64-v8a" and
         dev["pin_rechecked"] is True and dev["cleanup_confirmed"] is True and
         {r["key"] for r in runs} == set(images), "all images on hardware")
    count = Counter()
    for run in runs:
        img = images[run["key"]]
        size = img["rx_bytes"] - img["text_offset"]
        code = img["text_sha256"]
        rows = run["rows"]
        count[run["status"]] += len(rows)
        need(img["key"] == run["key"] and 0 < len(rows) == len(set(r["name"] for r in rows)) <= 128 and
             run["loaded_before"] == code and 0 < size <= 786432 and size % 4 == 0 and
             img["entry_offset"] == img["text_offset"] == 4272 and img["rw_bytes"] == 4325576 and
             img["file_bytes"] == (img["rx_bytes"]+65535)//65536*65536 and
             len(bytes.fromhex(run["stdout_sha256"])) == 32, "loaded image")
        if run["status"]:
            need(len(rows) == 1 and run["status"] == rows[0]["trap_status"] == 86 and
                 run["loaded_after"] is None and run["stdout_sha256"] == code and
                 run["stdout_bytes"] == size, "guard")
            continue
        need(run["loaded_after"] == code and run["wire_bytes"] == 4+sum(r["input_bytes"]+20 for r in rows)
             and run["stdout_bytes"] == 2*size+sum(24+r["output_bytes"] for r in rows), "response extents")
        for row in rows:
            rc, cap = row["rc"], row["cap"]
            need(row["full"] is False and type(rc) is int and 0 <= rc < 1 << 32 and 0 <= cap <= 1048576 and
                 0 <= row["area"] <= 1048576 and row["output_bytes"] == (rc if rc <= cap else 0) and
                 type(row["elapsed_ns"]) is int and 0 < row["elapsed_ns"] <= 20000000000, "tool return")
    need(count == {0:784, 86:34}, "result and trap counts")


def chains(d):
    images, runs = d["images"], d["device"]["runs"]
    need(len(d["phases"]) == 10 and images["kit"]["executable_sha256"] == KIT, "kit start")
    known = {"kit"}
    objects = {}
    for phase, indices in zip(d["phases"], PHASES, strict=True):
        subjects = phase["sources"]
        need(phase["tool"] in known and not known.intersection(subjects), "dependency order")
        seen = set()
        for index in indices:
            run = runs[index]
            need(run["key"] == phase["tool"] and len(run["rows"]) % 4 == 0, "producer")
            rows = run["rows"]
            for off in range(0, len(rows), 4):
                group = rows[off:off+4]
                packet, text, obj, exe = group
                k = exe["name"]
                im = images[k]
                need(k in subjects and k not in seen and [r["name"] for r in group] ==
                     [k+".packet", k+".text", k+".object", k] and all(r["fill"] == phase["fill"] for r in group)
                     and len({r["input_bytes"] for r in group}) == 1 and len({r["input_sha256"] for r in group}) == 4
                     and 40 < packet["rc"] <= 858112 and text["rc"] == im["rx_bytes"]-im["text_offset"]
                     and text["output_sha256"] == im["text_sha256"] and obj["rc"] == (text["rc"]+7)//8*8+680
                     and exe["rc"] == im["file_bytes"] and exe["output_sha256"] == im["executable_sha256"],
                     "packet, machine text, complete object and image "+k)
                seen.add(k)
                objects[k] = obj["output_sha256"]
        need(seen == set(subjects), "generation subjects")
        known.update(seen)
    need(set(images) == known and len(d["phases"][-1]["sources"]) == 62, "all generators")
    for table in (objects, *({k:i[field] for k, i in images.items()} for field in ("text_sha256", "executable_sha256"))):
        need(table["generation1"] == table["generation2"] == table["generation3"] == table["restored"] and
             table["edit2"] == table["edit3"] and len({table[k] for k in ("edit1", "edit2", "revert", "restored")})
             == 4, "two fixed points and rollback")
    need(images["generation3"]["executable_sha256"] == KIT, "kit regenerated")


def workloads(d):
    old = load("../hia_compiler_android/results.json", WORKLOAD)
    checks = d["workload"]
    need(checks["calls"] == 96 and checks["prior"] == WORKLOAD and checks["target"] == "Linux x86-64"
         and checks["compiler_object"] == old["verification"]["compiler_object"], "cross target")
    runs = d["device"]["runs"]
    for previous, current in zip(old["android"]["runs"], runs[10:23], strict=True):
        role = previous["tool"]
        need(current["key"] == "app-"+role+("_driver" if role in ("json", "dispatch") else ""), "workload tool")
        for observed, held in zip(current["rows"], previous["rows"], strict=True):
            need(observed["name"] == held["key"] and observed["input_sha256"] == held["input_sha256"] and
                 observed["rc"] == held["return_u64"] and observed["output_sha256"] ==
                 (pin(b"\xa5"*held["route"]) if held["route"] else held["output_sha256"]), "M3 and Agent outputs")
    records = load("../hia_native_partition/records.json", PLANNER)
    need(d["phases"][-1]["sources"] == {k:v["source"] for k, v in records.items()} and
         sum(v["bytes"] for v in records.values()) == 8209909 and len(runs[25]["rows"]) == 62, "real inputs")
    for r in runs[25]["rows"]:
        need(records[r["name"]]["native"] == r["output_sha256"], "partition result")
    need(len(runs[26]["rows"]) == 42 and all(r["status"] == 86 for r in runs[27:33]) and
         len(runs[33]["rows"]) == 14 and len(runs[34]["rows"]) == 18 and
         all(r["rc"] in (0xffffffff, 0xfffffffe) for r in runs[34]["rows"]), "control coverage")
    probes = Counter(r["key"] for r in runs[46:] for _ in r["rows"])
    need(probes == {k:4 for k in records} and sum(r["status"] == 86 for r in runs[46:]) == 28,
         "all corpus outputs invoked")


def verify(d):
    receipt(d)
    hardware(d)
    chains(d)
    workloads(d)
    need(untimed(d) == SEMANTICS, "all fixed fields")


def retained():
    a = combine(HERE)
    need(pin(canonical(a)) == FIRST, "first receipt")
    b = recover(a, load("second.json", SECOND))
    need(pin(canonical(b)) == FULL_SECOND, "second receipt")
    verify(a)
    verify(b)
    return a, b


def reconstruct(a, b, root, folder):
    """Check every link and each bounded role execution without invoking generated code."""
    sys.path.insert(0, str(root))
    import resume
    from resume import n, handoff, wide, evaluate, boundary, workload
    import challenges
    source, _ = handoff.sources(root)
    raw, _, _, _ = handoff.verify(folder, source)
    kit = (raw["start.o"], raw["runtime.o"])
    corpus, digest = resume.roster(root)
    need(digest == a["roles_sha256"], "role manifest")
    tools = workload.tools(root)
    partition = (n.cycle.link.prior.PART/"partition.hepta").read_bytes()
    inputs = [source, n.compose.assembly(edited=True), partition, *tools.values(), *boundary.programs().values(),
              *corpus.values()]
    data = {pin(v):v for v in inputs}
    code = {"kit":n.stages(*kit, source)[0][2]}
    probes = {}
    for phase, indices in zip(a["phases"], PHASES, strict=True):
        producer = code[phase["tool"]]
        for index in indices:
            rows = a["device"]["runs"][index]["rows"]
            frames = [pack("<I", len(rows))]
            results = []
            for j in range(0, len(rows), 4):
                key = rows[j+3]["name"]
                src = data[phase["sources"][key]]
                stages, meta = n.stages(*kit, src, edited=phase["edited"])
                need(dict(meta, key=key) == a["images"][key], "reconstructed image "+key)
                code[key] = stages[2]
                if key in a["probes"]:
                    unit = wide.admit(src)
                    probes[key] = [evaluate.evaluate(unit, x) for x in evaluate.INPUTS]
                for row, mode in zip(rows[j:j+4], (1, 2, 3, 0), strict=True):
                    request = n.envelope(*kit, src, mode)
                    reply = stages[mode]
                    need(pin(request) == row["input_sha256"] and pin(reply) == row["output_sha256"]
                         and len(reply) == row["rc"], "mode "+str(mode)+" "+key)
                    frames.append(n.Case(row["name"], request, reply, fill=phase["fill"]).wire())
                    results.append(reply)
            for doc in (a, b):
                run = doc["device"]["runs"][index]
                stream = [producer]
                for row, payload in zip(run["rows"], results, strict=True):
                    stream.extend((pack("<3Q", row["rc"], row["elapsed_ns"], int(row["output_unchanged"])), payload))
                need(pin(b"".join(frames)) == run["wire_sha256"] and
                     pin(b"".join(stream)+producer) == run["stdout_sha256"], "full compiler stream")
    need(set(code) == set(a["images"]) and set(probes) == set(a["probes"]), "all reconstructed images")
    for doc in (a, b):
        runs = doc["device"]["runs"]
        for index in (23, 24, *range(46, len(runs))):
            run = runs[index]
            k = run["key"]
            text = code[k]
            wire = [pack("<I", len(run["rows"]))]
            stream = [text]
            for r in run["rows"]:
                i = int(r["name"].removeprefix("probe"))
                status, payload, ticks = probes[k][i]
                frame = n.Case(r["name"], evaluate.INPUTS[i], payload, rc=status, trap=status is None)
                need(ticks == doc["probes"][k][i] and pin(frame.src) == r["input_sha256"], "independent probe")
                wire.append(frame.wire())
                if status is None:
                    need(run["status"] == 86, "expected bounds guard")
                else:
                    need(status == r["rc"] and pin(payload) == r["output_sha256"], "reference return")
                    stream.extend((pack("<3Q", status, r["elapsed_ns"], int(r["output_unchanged"])), payload))
            if run["status"] == 0:
                stream.append(text)
            need(pin(b"".join(wire)) == run["wire_sha256"] and pin(b"".join(stream)) == run["stdout_sha256"],
                 "complete bounded probe stream")
    for c, row in zip(challenges.planner(root, n.cycle.link.prior.PART), a["device"]["runs"][25]["rows"], strict=True):
        need(pin(c.src) == row["input_sha256"] and c.digest == row["output_sha256"] and c.rc == row["rc"],
             "original partitioner request")
    print("PASS reconstructed 81 outputs, every compiler mode and all four-input role probe streams")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--kit", type=Path)
    parser.add_argument("--compare", type=Path)
    parser.add_argument("--recover", type=Path)
    args = parser.parse_args()
    if bool(args.root) != bool(args.kit):
        parser.error("supply --root and --kit together")
    a, b = retained()
    if args.compare:
        raw = args.compare.read_bytes()
        trial = json.loads(raw)
        verify(trial)
        need(canonical(recover(a, delta(trial))) == raw, "unexpected replay differences")
        print("PASS compared", pin(raw))
    if args.recover:
        args.recover.mkdir(mode=0o700)
        for i, doc in enumerate((a, b), 1):
            (args.recover/f"trial{i}.json").write_bytes(canonical(doc))
    if args.root:
        reconstruct(a, b, args.root.resolve(strict=True), args.kit.resolve(strict=True))
    print("PASS two 818-call Android trials and two independent kit builds")
