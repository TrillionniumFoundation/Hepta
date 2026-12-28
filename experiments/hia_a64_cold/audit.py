"""Verify two independent source-only Android cold starts and their full tool outputs."""
import argparse
from collections import Counter
import json
from pathlib import Path
from struct import pack
import sys

HERE = Path(__file__).resolve().parent
NATIVE = HERE.parent/"hia_a64_native"
ARENA = HERE.parent/"hia_a64_arena"
sys.path.insert(0, str(HERE))
import record
from record import canonical, combine, need, pin, recover, untimed, receipts

FIRST = "70df1bb203a5a52d887eadf995302837b99b8aa3b8622a65176cdedebc2bcf1e"
SECOND = "1c820078371c61cfa00a1c8582af4d20bbbe937907f27bc7b4ac6d62ca99a411"
DELTA = "570d4e83f2653127f4a5649b908f564d574fe6db3f02ede162511e4715557f8c"
FIXED = "01be8a0640c6f07ed2280f0bef8977ad521855f1825dffd8771d6405a9e93c06"
TRACE = "2ab4627cb8ab3f6b9337c3e3a6873f129460e65964af387636b6ec19e50beed5"
PREVIOUS = "d9fe6387e4fbdb1afb75f2428874bdaec15f5045f36639abd5fa5caf4d747d4c"
LARGE = "60b1e03efa698407a50639868f305ceeb463679b01ce04c7cfc81e4b6ba54b31"
COLD = "4cc3ed67ead7396869c26fe863e37a59b45d28d955d5ad6df04bf646bc507d0f"
SOURCE = "ed5306323d1cca630b65e0eee8aef76eb0eb1e14d2dd85c5ca822da76c279dd6"


def load(path, digest):
    raw = path.read_bytes()
    need(pin(raw) == digest, path.name)
    return json.loads(raw)


def prior(doc):
    old = receipts.combine(NATIVE)
    large = load(ARENA/"results.json", LARGE)
    need(doc["prior"] == pin(canonical(old)) == PREVIOUS and doc["arena"] == LARGE
         and doc["commit"] == old["commit"] == large["commit"] and doc["roles_sha256"] == old["roles_sha256"]
         and doc["workload"] == old["workload"] and doc["probes"] == old["probes"], "historical equivalence")
    for folder, records in ((HERE, doc["sources"]), (NATIVE, {**old["sources"], **old["support"]}),
                            (ARENA, large["sources"])):
        for k, digest in records.items():
            need(pin((folder/k).read_bytes()) == digest, "source "+k)
    boot = doc["boot"]
    model = boot["model"]
    need(model["source_sha256"] == doc["sources"]["cold.hepta"] == SOURCE and model["source_bytes"] == 224876
         and model["functions"] == 59 and model["blocks"] == 552 and model["operations"] == 4054 and
         boot["steps"] == 22651017 and boot["caller_bytes"] == 2696 and
         0 < boot["elapsed_ns"] <= 300000000000 and doc["images"]["cold"]["executable_sha256"] == COLD,
         "HIA cold interpreter")
    return old, large


def host(doc, trace):
    commands = doc["host_process_requests"]
    need(trace["schema"] == "hepta.hia.a64-source-cold-trace.v1" and trace["manifest_keys"] == ["adb", "device"]
         and trace["results_sha256"] == SECOND and trace["trace_driver_sha256"] ==
         pin((HERE/"trace_cold.py").read_bytes()) and set(trace["binaries"]) == {"git", "python", "adb"} and
         trace["counts"] == {"python":1, "git":60, "adb":commands["adb"]} and
         all(trace["binaries"][k] == doc[k+"_sha256"] for k in ("git", "adb")), "process trace")
    need(commands == {"adb":1597, "spawn-adb":1597, "git-archive":2, "git-rev-parse":4, "git-show":54},
         "host audit")


def hardware(doc):
    device, images = doc["device"], doc["images"]
    runs = device["runs"]
    need(doc["schema"] == "hepta.hia.a64-source-cold.v1" and "incomplete" not in doc and
         device["abi"] == "arm64-v8a" and device["api"] == 36 and device["cleanup_confirmed"] is True
         and device["pin_rechecked"] is True and len(runs) == 144 and len(images) == 94
         and set(images) == {r["key"] for r in runs}, "all generated images executed")
    calls = Counter()
    for run in runs:
        rows = run["rows"]
        k = run["key"]
        im = images[k]
        code = im["text_sha256"]
        n = im["rx_bytes"]-8192
        need(im["key"] == k and im["text_offset"] == 8192 and 0 < n <= 786432 and not n % 4
             and im["rw_bytes"] == 0x540000 and im["file_bytes"] == ((im["rx_bytes"]+65535)//65536)*65536
             and run["loaded_before"] == code and 0 < len(rows) == len({r["name"] for r in rows}) <= 128,
             "loaded code "+k)
        calls[run["status"]] += len(rows)
        if run["status"]:
            need(len(rows) == 1 and run["status"] == rows[0]["trap_status"] == 86 and run["loaded_after"] is None
                 and run["stdout_bytes"] == n and run["stdout_sha256"] == code, "controlled terminal")
            continue
        need(run["loaded_after"] == code and len(bytes.fromhex(run["stdout_sha256"])) == 32 and
             run["wire_bytes"] == 4+sum(20+r["input_bytes"] for r in rows) and
             run["stdout_bytes"] == 2*n+sum(24+r["output_bytes"] for r in rows), "response extents")
        for r in rows:
            cap, rc = r["cap"], r["rc"]
            need(0 <= cap <= 1 << 20 and 0 <= r["area"] <= 1 << 20 and 0 <= rc < 1 << 32
                 and type(r["elapsed_ns"]) is int and 0 < r["elapsed_ns"] <= 20000000000 and
                 r["output_bytes"] == (cap+8 if r["full"] else rc if rc <= cap else 0) and
                 (not r["full"] or r["area"] == 8), "return shape")
    need(calls == {0:934, 86:34}, "individual calls")


def generated(doc):
    images = doc["images"]
    runs = doc["device"]["runs"]
    known = {"cold"}
    emitted, observed = set(), {}
    for phase in doc["phases"]:
        sources = phase["sources"]
        need(phase["tool"] in known and not set(sources).intersection(known)
             and phase["sparse"] is (phase["tool"] == "sparse"), "dependency order")
        groups = range(phase["begin"], phase["end"])
        batch = set()
        for i in groups:
            need(i not in emitted, "distinct batches")
            emitted.add(i)
            run = runs[i]
            rows = run["rows"]
            need(phase["tool"] == run["key"] and len(rows) % 4 == 0, "four observed modes")
            for j in range(0, len(rows), 4):
                packet, body, obj, image = group = rows[j:j+4]
                key = image["name"]
                need(key in sources and key not in batch and
                     [r["name"] for r in group] == [key+".packet", key+".text", key+".object", key] and
                     len({r["input_bytes"] for r in group}) == 1 and len({r["input_sha256"] for r in group}) == 4
                     and all(r["fill"] == phase["fill"] for r in group), "wire identity "+key)
                im = images[key]
                need(40 < packet["rc"] <= 858112 and body["rc"] == im["rx_bytes"]-8192 and
                     body["output_sha256"] == im["text_sha256"] and obj["rc"] == (body["rc"]+7)//8*8+680
                     and image["output_sha256"] == im["executable_sha256"] and image["rc"] == im["file_bytes"],
                     "complete artifact "+key)
                observed[key] = tuple(r["output_sha256"] for r in group)
                batch.add(key)
        need(batch == set(sources), "all phase outputs")
        known.update(batch)
    need(set(images) == known and len(observed) == 93 and doc["boot"]["input_sha256"] ==
         runs[0]["rows"][3]["input_sha256"], "source and producer coverage")
    need(observed["generation1"] == observed["generation2"] == observed["generation3"] == observed["restored"]
         and observed["restored"][-1] == COLD and observed["edit2"] == observed["edit3"]
         and len({observed[k][-1] for k in ("restored", "edit1", "edit2", "revert")}) == 4,
         "fixed points and source edit")
    return observed


def stable_rows(run):
    return [{k:v for k, v in x.items() if k != "elapsed_ns"} for x in run["rows"]]


def comparison(doc, old, large, outputs):
    runs = doc["device"]["runs"]
    # Different surrounding ELF code must preserve the old HIA bodies
    # and all prior returned data, including negative control statuses.
    previous = old["device"]["runs"]
    for i in (*range(10, 34), *range(46, 129)):
        before, after = previous[{23:24, 24:23}.get(i, i)], runs[i]
        fields = ("key", "loaded_before", "loaded_after", "stdout_bytes", "wire_sha256", "status")
        need(all(before[k] == after[k] for k in fields) and stable_rows(before) == stable_rows(after),
             "historical invocation "+str(i))
    need(len(runs[34]["rows"]) == 20 and all(row["rc"] == (0xfffffffe if j >= 18 else 0xffffffff)
         and row["output_bytes"] == 0 for j, row in enumerate(runs[34]["rows"])), "compiler refusals")
    roles = {**old["phases"][8]["sources"], **old["phases"][9]["sources"]}
    need(len(roles) == 73 and roles == {**doc["phases"][8]["sources"], **doc["phases"][9]["sources"]},
         "same 73 programs")
    records = {row["name"]:row for run in previous[8:10]+previous[35:46] for row in run["rows"]}
    for key in roles:
        need(outputs[key][:3] == tuple(records[key+suffix]["output_sha256"] for suffix in
             (".packet", ".text", ".object")), "unchanged HIA artifacts "+key)
    for i, name in enumerate(sorted(large["records"])):
        prev = large["device"]["runs"][8+5*i]
        run = runs[132+i]
        need(run["key"] == "large-"+name and outputs[name][:3] == outputs[run["key"]][:3] and
             prev["wire_sha256"] == run["wire_sha256"] and stable_rows(prev) == stable_rows(run) and
             prev["loaded_before"] == run["loaded_before"], "sparse workspace "+name)
    need([len(r["rows"]) for r in runs[140:]] == [13, 12, 35, 12] and len(doc["scalar_objects"]) == 11,
         "integer tooling")


def verify(doc):
    old, large = prior(doc)
    host(doc, load(HERE/"trace.json", TRACE))
    hardware(doc)
    comparison(doc, old, large, generated(doc))
    need(untimed(doc) == FIXED, "all semantic fields")


def retained():
    a = combine(HERE)
    need(pin(canonical(a)) == FIRST, "first receipt")
    b = recover(a, load(HERE/"second.json", DELTA))
    need(pin(canonical(b)) == SECOND, "second receipt")
    for item in (a, b):
        verify(item)
    return a, b


def rebuild(a, b, root, replay=None):
    """Regenerate the cold ELF, all compiler streams and every sparse observation."""
    sys.path[:0] = [str(HERE), str(root)]
    import run_cold as r
    source, old, large, _ = r.inputs(root)
    unit = r.wide.admit(source)
    cold, steps = r.interpreter.evaluate(unit, r.frame(source))
    stages, meta = r.reference(source)
    need(cold == stages[0] and pin(cold) == COLD and steps == a["boot"]["steps"] and
         dict(meta, key="cold") == a["images"]["cold"] and pin(r.layout.entry()) == a["boot"]["caller_sha256"],
         "source-only interpreted bootstrap")
    corpus, digest = r.resume.roster(root)
    sparse = r.cold.assembly(sparse=True)
    edited = r.cold.assembly(edited=True)
    need(digest == a["roles_sha256"] and pin(sparse) == a["variants"]["sparse"] and
         pin(r.layout.entry(True)) == a["variants"]["sparse_entry"] and pin(edited) == a["variants"]["edited"],
         "inputs and variants")
    components = [(root/r.n.cycle.link.prior.SRC/(k+".hepta")).read_bytes() for k in r.scalar.WORDS]
    partition = (r.n.cycle.link.prior.PART/"partition.hepta").read_bytes()
    subjects = {pin(v):v for v in (source, sparse, edited, partition, *components, *corpus.values(),
                *r.boundary.programs().values(), *r.workload.tools(root).values())}
    bodies = {"cold":stages[2]}

    checked = set()

    def stream(index, cases, producer):
        need(index not in checked, "unique reconstructed process")
        checked.add(index)
        for doc in ((a, b) if replay is None else (a, b, replay)):
            run = doc["device"]["runs"][index]
            text = bodies[producer]
            wire = pack("<I", len(cases))+b"".join(c.wire() for c in cases)
            need(run["key"] == producer and pin(wire) == run["wire_sha256"], "producer and request stream")
            if len(cases) == 1 and cases[0].trap:
                need(run["status"] == 86 and run["rows"][0]["name"] == cases[0].name and
                     pin(cases[0].src) == run["rows"][0]["input_sha256"] and
                     run["stdout_sha256"] == pin(text), "expected guard")
                continue
            reply = [text]
            for case, row in zip(cases, run["rows"], strict=True):
                value = len(case.expected) if case.rc is None else case.rc
                need(row["name"] == case.name and row["rc"] == value and row["input_sha256"] == pin(case.src)
                     and row["output_sha256"] == pin(case.expected), "observed return")
                reply.extend((pack("<3Q", value, row["elapsed_ns"], int(row["output_unchanged"])), case.expected))
            need(pin(b"".join(reply)+text) == run["stdout_sha256"], "complete compiler or probe stream")
        return {c.name:c.expected for c in cases}

    for phase in a["phases"]:
        for i in range(phase["begin"], phase["end"]):
            rows = a["device"]["runs"][i]["rows"]
            cases = []
            for j in range(0, len(rows), 4):
                k = rows[j+3]["name"]
                raw = subjects[phase["sources"][k]]
                expected, meta = r.reference(raw, phase["edited"], phase["sparse"])
                need(dict(meta, key=k) == a["images"][k], "reconstructed ELF "+k)
                bodies[k] = expected[2]
                for mode, ext in ((1, ".packet"), (2, ".text"), (3, ".object"), (0, "")):
                    cases.append(r.Case(k+ext, r.frame(raw, mode), expected[mode], fill=phase["fill"]))
            stream(i, cases, phase["tool"])
    need(set(bodies) == set(a["images"]), "image coverage")
    index = 23

    def observe(producer, cases):
        nonlocal index
        index += 1
        return stream(index-1, cases, producer)

    for key in ("json", "dispatch"):
        name = "app-"+key
        raw = subjects[a["phases"][8]["sources"][name]]
        need(r.resume.probes(observe, name, raw) == a["probes"][name], "frontend probe evaluator")
    planner = r.challenges.planner(root, r.n.cycle.link.prior.PART)
    for case, row in zip(planner, a["device"]["runs"][25]["rows"], strict=True):
        need(case.name == row["name"] and pin(case.src) == row["input_sha256"] and
             case.rc == row["rc"] and case.digest == row["output_sha256"], "partition benchmark")
    index = 26
    tests = r.boundary.programs()
    r.boundary.exercise(observe, {k:k for k in tests}, tests)
    need(index == 34, "boundary cases")
    index = 46
    for key, raw in corpus.items():
        need(r.resume.probes(observe, key, raw) == a["probes"][key], "role probe evaluator")
    need(index == 129, "role coverage")
    for j, k in enumerate(sorted(large["records"])):
        inputs, _, records = r.arena.cases(r.wide.admit(corpus[k]))
        need(records == large["records"][k], "predicted sectors")
        stream(132+j, inputs, "large-"+k)
    sample = (root/r.n.cycle.link.prior.SRC/"bytesum.hepta").read_bytes()
    stream(34, r.refusal_cases(sample), "restored")
    from tools import qualify_hia_android_arm64_scalar as q
    index = 140
    outputs = r.fixtures.objects(q, observe, {k:k for k in r.scalar.WORDS})
    need(a["scalar_objects"] == {k:pin(obj) for k, obj in outputs.items()}, "scalar objects and tools")
    need(checked == set(range(144)) - set(range(10, 23)) - {25}, "reconstructed streams")
    print("PASS interpreted cold image and all 93 successors from source, no kit or support objects")
    print("PASS full response streams for 810 calls, retained outputs for 96 Agent and 62 partition calls")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "recover", "compare"):
        parser.add_argument("--"+key, type=Path)
    args = parser.parse_args()
    a, b = retained()
    trial = None
    if args.compare:
        raw = args.compare.read_bytes()
        trial = json.loads(raw)
        verify(trial)
        need(canonical(recover(a, record.delta(trial))) == raw, "unexpected replay differences")
    if args.recover:
        args.recover.mkdir(mode=0o700)
        for i, item in enumerate((a, b), 1):
            (args.recover/f"trial{i}.json").write_bytes(canonical(item))
    if args.root:
        rebuild(a, b, args.root.resolve(strict=True), trial)
    print("PASS two source cold starts, each 144 Android processes and 968 native invocations")
