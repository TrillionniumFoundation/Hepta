"""Boot the standalone HIA ARM64 compiler from source. Recompile and test on Android."""
import argparse
import json
from pathlib import Path
from struct import pack
import sys
import tempfile
from time import monotonic_ns

HERE = Path(__file__).resolve().parent
NATIVE = HERE.parent/"hia_a64_native"
ARENA = HERE.parent/"hia_a64_arena"
sys.path[:0] = [str(HERE), str(NATIVE), str(ARENA)]
import cold
import interpreter
import layout
import native as n
from native import Case, pin, need, canonical, wide
import handoff
import receipts
import resume
import arena
import boundary
import challenges
import workload
import fixtures
import scalar

PREVIOUS = "d9fe6387e4fbdb1afb75f2428874bdaec15f5045f36639abd5fa5caf4d747d4c"
LARGE = "60b1e03efa698407a50639868f305ceeb463679b01ce04c7cfc81e4b6ba54b31"
SOURCE = "ed5306323d1cca630b65e0eee8aef76eb0eb1e14d2dd85c5ca822da76c279dd6"
FILES = ("cold.hepta", "cold.py", "observer.py", "layout.py", "interpreter.py", "run_cold.py")


def frame(source, mode=0):
    return pack("<8s4Q", cold.MAGIC, mode, 0, 0, len(source))+source


def inputs(root):
    old = receipts.combine(NATIVE)
    extra = (ARENA/"results.json").read_bytes()
    need(pin(canonical(old)) == PREVIOUS and pin(extra) == LARGE, "earlier results")
    extra = json.loads(extra)
    need(handoff.sources(root)[1] == old["sources"], "compiler support")
    for directory, records in ((NATIVE, old["support"]), (ARENA, extra["sources"])):
        for name, digest in records.items():
            need(pin((directory/name).read_bytes()) == digest, "historical input "+name)
    raw = (HERE/"cold.hepta").read_bytes()
    need(pin(raw) == SOURCE and raw == cold.assembly(), "checked HIA compiler")
    return raw, old, extra, {k:pin((HERE/k).read_bytes()) for k in FILES}


def reference(source, edited=False, sparse=False):
    unit = wide.admit(source)
    text = n.encoding.reference(unit, edited=edited)
    exe, meta = layout.expected(text, sparse)
    return (exe, unit.packet, text, n.object_bytes(text)), meta


def boot(tmp, source, doc):
    # The first ELF comes from executing the checked HIA program. Run
    # the independent machine-code oracle only after this has returned.
    unit = wide.admit(source)
    need(pin(source) == SOURCE, "retained compiler")
    start = monotonic_ns()
    executable, steps = interpreter.evaluate(unit, frame(source))
    elapsed = monotonic_ns()-start
    stages, meta = reference(source)
    need(executable == stages[0], "cold binary and independent reference")
    doc["boot"] = dict(input_sha256=pin(frame(source)), steps=steps, elapsed_ns=elapsed,
                       caller_bytes=len(layout.entry()), caller_sha256=pin(layout.entry()),
                       model=n.cycle.model(unit))
    return n.image(tmp, "cold", executable, stages[2], meta)


def refusal_cases(sample):
    ordinary = frame(sample)
    changed = sample.replace(b"v3:", b"v2240:", 1)
    need(changed != sample, "boundary identifier")
    rows = [Case("bad-"+r.name, frame(r.src), rc=0xffffffff) for r in challenges.bad_source(sample)[:-2]]
    for k, data in (("empty", b""), ("short", ordinary[:39]), ("tag", b"_"+ordinary[1:]),
                    ("mode", frame(sample, 4)), ("over", ordinary+b"!"),
                    ("start-object", ordinary[:16]+pack("<Q", 1)+ordinary[24:]),
                    ("runtime-object", ordinary[:24]+pack("<Q", 1)+ordinary[32:]),
                    ("high-slot", frame(changed)), ("max-length", ordinary[:32]+b"\xff"*8+ordinary[40:]),
                    ("old-frame", b"HIA64BN1"+ordinary[8:])):
        rows.append(Case(k, data, rc=0xffffffff))
    rows += [Case("short-output", ordinary, cap=1048575, rc=0xfffffffe),
             Case("short-workspace", ordinary, area=1048575, rc=0xfffffffe)]
    return rows


def experiment(root, config, tools, tmp, args, doc):
    from tools import qualify_hia_android_arm64_scalar as q
    from tools import qualify_hia_selfhost as selfhost
    source, old, extra, files = args
    initial = boot(tmp, source, doc)
    images = doc["images"] = {"cold":initial[2]}
    phases = doc["phases"] = []
    checks = doc["probes"] = {}
    device = doc["device"] = {}
    corpus, digest = resume.roster(root)
    doc["roles_sha256"] = digest
    edited_source = cold.assembly(edited=True)
    sparse_source = cold.assembly(sparse=True)
    need(sum(x != y for x, y in zip(source.splitlines(), edited_source.splitlines(), strict=True)) == 1,
         "source-sensitive compile")
    doc["variants"] = dict(edited=pin(edited_source), sparse=pin(sparse_source),
                           sparse_entry=pin(layout.entry(True)), sparse_entry_bytes=len(layout.entry(True)))
    with n.session(tools, config["device"], q.require_shell_v2_feature, tmp, device) as batch:
        def generate(tool, tasks, *, edited=False, sparse=False, fill=0):
            need(not set(tasks).intersection(images), "unique targets")
            begin = len(device["runs"])
            result = {}
            names = list(tasks)
            for i in range(0, len(names), 6):
                plan, rows = {}, []
                for k in names[i:i+6]:
                    stages, meta = reference(tasks[k], edited, sparse)
                    plan[k] = meta
                    for mode, suffix in ((1, ".packet"), (2, ".text"), (3, ".object"), (0, "")):
                        rows.append(Case(k+suffix, frame(tasks[k], mode), stages[mode], fill=fill))
                observed = batch(tool, rows)
                for k, meta in plan.items():
                    need(n.object_bytes(observed[k+".text"]) == observed[k+".object"], "exact program object")
                    prior = old["images"].get(k.removeprefix("large-"))
                    if prior and k not in ("generation1", "generation2", "generation3",
                                           "edit1", "edit2", "edit3", "revert", "restored"):
                        need(prior["text_sha256"] == meta["text_sha256"], "preserve earlier machine text "+k)
                    result[k] = n.image(tmp, k, observed[k], observed[k+".text"], meta)
                    images[k] = result[k][2]
            phases.append(dict(tool=tool[2]["key"], begin=begin, end=len(device["runs"]),
                               sources={k:pin(v) for k, v in tasks.items()}, edited=edited, sparse=sparse, fill=fill))
            return result

        current = initial
        for i in range(1, 4):
            k = "generation"+str(i)
            current = generate(current, {k:source}, fill=165 if i == 3 else 0)[k]
            need(current[0].read_bytes() == initial[0].read_bytes(), "entire executable fixed point")
        changed = generate(current, {"edit1":edited_source})["edit1"]
        for i in (2, 3):
            k = "edit"+str(i)
            changed = generate(changed, {k:edited_source}, edited=True)[k]
        reverted = generate(changed, {"revert":source}, edited=True)["revert"]
        restored = generate(reverted, {"restored":source})["restored"]
        for key in ("text_sha256", "executable_sha256"):
            need(images["edit2"][key] == images["edit3"][key] and images["restored"][key] == images["cold"][key]
                 and len({images[k][key] for k in ("edit1", "edit2", "revert", "cold")}) == 4, "restoration")
        original = workload.tools(root)
        controls = boundary.programs()
        partition = (n.cycle.link.prior.PART/"partition.hepta").read_bytes()
        apps = generate(restored, {**{"app-"+k:v for k, v in original.items()}, **controls, "partition":partition})
        agent = {k:apps["app-"+k] for k in original}
        doc["workload"] = workload.replay(root, selfhost, batch, agent)
        for k in ("json", "dispatch"):
            checks["app-"+k] = resume.probes(batch, agent[k], original[k])
        batch(apps["partition"], challenges.planner(root, n.cycle.link.prior.PART))
        boundary.exercise(batch, apps, controls)
        sample = (root/n.cycle.link.prior.SRC/"bytesum.hepta").read_bytes()
        batch(restored, refusal_cases(sample))

        compiled = generate(current, corpus, fill=165)
        for k, data in corpus.items():
            checks[k] = resume.probes(batch, compiled[k], data)
        need(checks == old["probes"], "previous 64 entry comparisons")
        names = sorted(extra["records"])
        platform = generate(current, {"sparse":sparse_source})["sparse"]
        variants = generate(platform, {"large-"+k:corpus[k] for k in names}, sparse=True)
        for k in names:
            requests, _, observations = arena.cases(wide.admit(corpus[k]))
            need(observations == extra["records"][k] and
                 variants["large-"+k][1] == compiled[k][1], "same method body, sparse caller")
            batch(variants["large-"+k], requests)
        components = {k:(root/n.cycle.link.prior.SRC/(k+".hepta")).read_bytes() for k in scalar.WORDS}
        subjects = generate(current, components)
        objects = fixtures.objects(q, batch, subjects)
        doc["scalar_objects"] = {k:pin(v) for k, v in objects.items()}
        need(set(images) == {r["key"] for r in device["runs"]}, "all generated images executed")
    need(device["cleanup_confirmed"] and device["pin_rechecked"] and
         all(pin((tmp/k).read_bytes()) == im["executable_sha256"] for k, im in images.items()), "device cleanup")
    need(resume.roster(root) == (corpus, digest), "corpus custody")


def execute(root, manifest, output):
    need(not sys.flags.optimize and not output.exists() and not output.is_relative_to(root), "external output")
    output.mkdir(mode=0o700)
    sys.path.insert(0, str(root))
    m = manifest.read_bytes()
    config = json.loads(m)
    seed = handoff.basis()
    tools = n.device_tools(config, seed)
    counts, git = n.process_audit(root, Path(tools["adb"]["resolved_binary"]))
    args = inputs(root)
    doc = dict(schema="hepta.hia.a64-source-cold.v1", commit=seed["commit"], prior=PREVIOUS, arena=LARGE,
               sources=args[-1], git_sha256=git, adb_sha256=tools["adb"]["sha256"])
    try:
        with tempfile.TemporaryDirectory(dir=output) as work:
            experiment(root, config, tools, Path(work), args, doc)
        need(inputs(root) == args and manifest.read_bytes() == m and tools == n.device_tools(config, seed),
             "inputs after execution")
    except Exception as exc:
        doc["incomplete"] = type(exc).__name__
        (output/"incomplete.json").write_bytes(canonical(doc))
        raise
    doc["host_process_requests"] = dict(counts)
    data = canonical(doc)
    (output/"results.json").write_bytes(data)
    print("verified", len(data), pin(data), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("root", "manifest", "output"):
        parser.add_argument("--"+arg, type=Path, required=True)
    execute(*(v.resolve() for v in vars(parser.parse_args()).values()))
