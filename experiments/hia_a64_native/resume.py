"""Native Android recompilation from an isolated, phone-produced three-file kit."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import handoff
import native as n
from native import need, pin, canonical, compose, wide, Case
import boundary
import evaluate
import workload
import challenges

SUPPORT = ("resume.py", "workload.py", "boundary.py", "evaluate.py")
ROLES = "docs/evidence/hia-native-f94386a/roles.json"


def roster(root):
    source = (root/ROLES).read_bytes()
    held = json.loads((HERE.parent/"hia_native_partition/records.json").read_bytes())
    cases = {}
    for row in sorted(json.loads(source)["cases"], key=lambda r:(-r["source_bytes"], r["path"])):
        p = (root/row["path"]).resolve(strict=True)
        name = p.stem
        need(p.is_relative_to(root) and name not in cases, "unique program")
        raw = p.read_bytes()
        need(pin(raw) == row["source_sha256"] == held[name]["source"] and
             len(raw) == row["source_bytes"] == held[name]["bytes"], "held corpus")
        cases[name] = raw
    need(len(cases) == 62 and sum(map(len, cases.values())) == 8209909, "source extent")
    return cases, pin(source)


def check_all(tmp, batch, kit, tool, subjects, *, edited=False, fill=0):
    start, runtime = kit["start.o"], kit["runtime.o"]
    built = {}
    ordered = list(subjects)
    for i in range(0, len(ordered), 6):
        rows, refs = [], {}
        for key in ordered[i:i+6]:
            source = subjects[key]
            stages, meta = n.stages(start, runtime, source, edited=edited)
            refs[key] = meta
            for m, suffix in ((1, ".packet"), (2, ".text"), (3, ".object"), (0, "")):
                rows.append(Case(key+suffix, n.envelope(start, runtime, source, m), stages[m], fill=fill))
        results = batch(tool, rows)
        for key, meta in refs.items():
            need(n.object_bytes(results[key+".text"]) == results[key+".object"], "observed text and ELF")
            built[key] = n.image(tmp, key, results[key], results[key+".text"], meta)
    return built


def probes(batch, app, source):
    unit = wide.admit(source)
    rows, ticks = [], []
    for i, payload in enumerate(evaluate.INPUTS):
        status, output, steps = evaluate.evaluate(unit, payload)
        ticks.append(steps)
        if status is None:
            if rows:
                batch(app, rows)
                rows = []
            batch(app, [Case("probe"+str(i), payload, trap=True)])
        else:
            rows.append(Case("probe"+str(i), payload, output, rc=status))
    if rows:
        batch(app, rows)
    return ticks


def execute(root, manifest, folder, output):
    need(not sys.flags.optimize and not output.exists() and not output.is_relative_to(root)
         and not output.is_relative_to(folder), "fresh private output")
    output.mkdir(mode=0o700)
    sys.path.insert(0, str(root))
    previous = handoff.basis()
    manifest_bytes = manifest.read_bytes()
    config = json.loads(manifest_bytes)
    tools = n.device_tools(config, previous)
    counts, git = n.process_audit(root, Path(tools["adb"]["resolved_binary"]))
    from tools.qualify_hia_android_arm64_scalar import require_shell_v2_feature
    from tools import qualify_hia_selfhost as q
    source, files = handoff.sources(root)
    support = {key:pin((HERE/key).read_bytes()) for key in SUPPORT}
    raw, stages, meta, identities = frozen = handoff.verify(folder, source)
    doc = dict(schema="hepta.hia.a64-native-resume.v1", commit=previous["commit"], predecessor=handoff.EARLIER,
               files=identities, sources=files, support=support, git_sha256=git, adb_sha256=tools["adb"]["sha256"],
               device={}, images={}, probes={}, phases=[])
    corpus, doc["roles_sha256"] = roster(root)
    changed = compose.assembly(edited=True)
    need(source != changed and len(changed.splitlines()) == len(source.splitlines()) and
         sum(a != b for a, b in zip(changed.splitlines(), source.splitlines())) == 1, "instruction edit")
    doc["edited_source_sha256"] = pin(changed)
    try:
        with tempfile.TemporaryDirectory(dir=output) as temp:
            tmp = Path(temp)
            with n.session(tools, config["device"], require_shell_v2_feature, tmp, doc["device"]) as batch:
                current = n.image(tmp, "kit", raw["native"], stages[2], meta)
                images = doc["images"]
                images["kit"] = current[2]

                def generate(tool, subjects, *, edited=False, fill=0):
                    need(not (set(images) & set(subjects)), "unused artifact name")
                    produced = check_all(tmp, batch, raw, tool, subjects, edited=edited, fill=fill)
                    images.update({k:v[2] for k, v in produced.items()})
                    doc["phases"].append(dict(tool=tool[2]["key"], sources={k:pin(v) for k, v in subjects.items()},
                                              edited=edited, fill=fill))
                    return produced

                for i in range(1, 4):
                    key = "generation"+str(i)
                    current = generate(current, {key:source}, fill=165 if i == 3 else 0)[key]
                    need(current[0].read_bytes() == raw["native"], "whole generation "+key)
                edit = generate(current, {"edit1":changed})["edit1"]
                for i in (2, 3):
                    key = "edit"+str(i)
                    edit = generate(edit, {key:changed}, edited=True)[key]
                revert = generate(edit, {"revert":source}, edited=True)["revert"]
                restored = generate(revert, {"restored":source})["restored"]
                for field in ("text_sha256", "executable_sha256"):
                    need(images["edit2"][field] == images["edit3"][field] and
                         images["kit"][field] == images["restored"][field] and
                         len({images[key][field] for key in ("kit", "edit1", "edit2", "revert")}) == 4,
                         "instruction edit and restoration")
                tools_src = workload.tools(root)
                checks = boundary.programs()
                partition = (n.cycle.link.prior.PART/"partition.hepta").read_bytes()
                apps = generate(restored, {**{"app-"+k:v for k, v in tools_src.items()}, **checks,
                                            "partition":partition})
                agent = {k:apps["app-"+k] for k in tools_src}
                doc["workload"] = workload.replay(root, q, batch, agent)
                for key in ("dispatch", "json"):
                    doc["probes"]["app-"+key] = probes(batch, agent[key], tools_src[key])
                batch(apps["partition"], challenges.planner(root, n.cycle.link.prior.PART))
                boundary.exercise(batch, apps, checks)
                sample = (root/n.cycle.link.prior.SRC/"bytesum.hepta").read_bytes()
                batch(restored, boundary.reject(raw["start.o"], raw["runtime.o"], sample))
                compiled = generate(current, corpus, fill=165)
                for key, data in corpus.items():
                    doc["probes"][key] = probes(batch, compiled[key], data)
                need(set(images) == {r["key"] for r in doc["device"]["runs"]}, "all generated programs ran")
            need(doc["device"]["cleanup_confirmed"] and doc["device"]["pin_rechecked"], "cleanup")
            need(all(pin((tmp/key).read_bytes()) == row["executable_sha256"] for key, row in images.items()),
                 "immutable executable files")
        need((corpus, doc["roles_sha256"]) == roster(root) and handoff.sources(root) == (source, files)
             and frozen == handoff.verify(folder, source) and manifest.read_bytes() == manifest_bytes
             and n.device_tools(config, previous) == tools and
             all(pin((HERE/k).read_bytes()) == v for k, v in support.items()), "immutable inputs")
    except Exception as exc:
        doc["incomplete"] = type(exc).__name__
        (output/"incomplete.json").write_bytes(canonical(doc))
        raise
    doc["host_process_requests"] = dict(counts)
    payload = canonical(doc)
    (output/"results.json").write_bytes(payload)
    print("verified", len(payload), pin(payload), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("root", "manifest", "kit", "output"):
        parser.add_argument("--"+arg, type=Path, required=True)
    args = parser.parse_args()
    execute(*(item.resolve() for item in vars(args).values()))
