"""Link and execute four HIA tools on Android, starting from a pinned preparation."""
from collections import Counter
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from base import HERE, PREVIOUS, ROLES, canonical, cycle, evidence, machine_code, need, pin, programs, seed_bytes
from build import addresses
import challenges
from device import session, Case
import fixtures
import negative
import objects
from pins import PINS
import reference
import scalar

PREPARED = "43db552f2fc23b8a32fac4b6a7f525bf5a0017c436f8597d768e42b61fa4067b"


def frozen(path):
    raw = (path/"prepared.json").read_bytes()
    need(pin(raw) == PREPARED and raw == (HERE/"prepared.json").read_bytes(), "reviewed preparation")
    prepared = json.loads(raw)
    return prepared, seed_bytes(path, prepared)


def device_tools(manifest, prepared):
    row = manifest["adb"]
    path = Path(row["invocation_path"])
    binary = path.resolve(strict=True)
    earlier = json.loads((HERE.parent/"hia_a64_self/results.json").read_bytes())
    need(path.is_absolute() and binary.is_file() and str(binary) == row["resolved_binary"] and
         pin(binary.read_bytes()) == row["sha256"] == earlier["tools"]["adb"] and
         {k:v for k, v in earlier["tools"].items() if k != "adb"} == prepared["tools"],
         "original adb and preparation identities")
    return {"adb":dict(invocation_path=str(path), resolved_binary=str(binary), sha256=row["sha256"])}


def process_audit(root, adb):
    commands = Counter()
    git = Path(shutil.which("git")).resolve(strict=True)
    allowed = {"rev-parse", "archive", "show"}

    def gate(event, args):
        if event in ("subprocess.Popen", "os.posix_spawn"):
            exe, argv = args[:2]
            exe = os.fsdecode(exe)
            executable = Path(shutil.which(exe) or exe).resolve(strict=True)
            prefix = "spawn-" if event == "os.posix_spawn" else ""
            if executable == git:
                need(len(argv) >= 4 and str(argv[1]) == "-C" and Path(argv[2]) == root and
                     argv[3] in allowed, "only frozen Git input reads")
                commands[prefix+"git-"+argv[3]] += 1
            else:
                need(executable == adb, "unexpected host program in static replay")
                commands[prefix+"adb"] += 1
        elif event in ("os.system", "os.exec", "os.spawn", "os.fork"):
            raise ValueError("unexpected host execution route")

    sys.addaudithook(gate)
    return commands, pin(git.read_bytes())


def bootstrap(tmp, raw, manifest):
    elf = raw["first.elf"]
    wrapper, = [r for r in reference.Relocatable(raw["linker.o"]).symbols if r[0] == "f0"]
    _, start, n = addresses(elf)["f0"]
    row = manifest["first"]
    begin = start-wrapper[3]
    size = row["text_bytes"]
    need(n == wrapper[4] and begin > 0 and wrapper[3]+n == size, "bootstrap text range")
    code = elf[begin:begin+size]
    need(pin(code) == row["text_sha256"] and pin(elf) == row["executable_sha256"], "bootstrap bytes")
    exe = tmp/"bootstrap"
    exe.write_bytes(elf)
    return exe, code, dict(row, key="bootstrap")


def experiment(root, tmp, tools, config, seed, raw, q, selfhost, doc):
    units = programs(root)
    doc["subjects"] = {k:cycle.model(u) for k, u in units.items()}
    text = {k:machine_code(u) for k, u in units.items()}
    variant = {k:machine_code(units[k], edited=True) for k in ("edited", "compiler")}
    real = challenges.planner(root, cycle.link.prior.PART)
    images = doc["images"] = {}
    phases = doc["phases"] = []
    device = doc["device"] = {}
    start = raw["start.o"]
    runtime = raw["runtime.o"]
    with session(tools, config["device"], q.require_shell_v2_feature, tmp, device) as batch:
        def native(linker, inputs, *, scalar_mode=False, controls=False, fill=0):
            support = raw["scalar.o"] if scalar_mode else runtime
            checks, cases = {}, []
            for key, obj in inputs.items():
                alias = key if scalar_mode else ""
                wire = reference.request(start, support, obj, alias)
                expected, code, row = reference.expected(start, support, obj, alias)
                row.update(key=key, from_linker=linker[2]["key"], object_sha256=pin(obj),
                           request_sha256=pin(wire), scalar=scalar_mode)
                cases.append(Case(key, wire, expected, fill=fill))
                checks[key] = code, row
            if controls:
                cases += negative.cases(start, runtime, next(iter(inputs.values())))
            out = batch(linker, cases)
            built = {}
            for key, (code, row) in checks.items():
                need(key not in images and pin(out[key]) == row["executable_sha256"] and
                     out[key][row["text_offset"]:row["rx_bytes"]] == code, "exact native executable "+key)
                exe = tmp/key
                with exe.open("xb") as f:
                    f.write(out[key])
                images[key] = row
                built[key] = exe, code, row
            return built

        first = bootstrap(tmp, raw, seed)
        seed_objects = {k+"0":raw[k+".o"] for k in ROLES}
        active = native(first, seed_objects, controls=True)
        engines = [active[k+"0"] for k in ROLES]
        # Relink the bootstrap linker's input with the new native executable.
        repeated = native(engines[-1], {"relinked":raw["linker.o"]})
        need(repeated["relinked"][0].read_bytes() == engines[-1][0].read_bytes(), "standalone relink")
        engines[-1] = repeated["relinked"]
        sample = units["bytesum"]

        def generation(previous, names, edited=False, controls=False):
            read, compile, write, linker = previous
            rows = [Case(k, units[v].raw, units[v].packet) for k, v in names.items()]
            if controls:
                rows += challenges.bad_source(sample.raw)
            packets = batch(read, rows)
            refs = {k:(variant if edited else text)[v] for k, v in names.items()}
            rows = [Case(k, packets[k], refs[k], fill=165 if controls else 0) for k in names]
            if controls:
                rows += challenges.bad_packets(sample.packet)
            actual = batch(compile, rows)
            packaged = objects.package(batch, write, {k:actual[k] for k in names}, controls=controls)
            produced = native(linker, packaged, controls=controls, fill=165 if controls else 0)
            need(all(produced[k][1] == actual[k] for k in names), "preserved HIA text")
            phases.append(dict(previous=[img[2]["key"] for img in previous], assignments=names,
                               edited=edited, controls=controls))
            return produced

        for i in range(1, 4):
            subjects = {k+str(i):k for k in ROLES}
            if i == 1:
                subjects["edit1"] = "edited"
            produced = generation(engines, subjects, controls=(i == 3))
            if i == 1:
                modified = produced["edit1"]
            engines = [produced[k+str(i)] for k in ROLES]
        for k in ROLES:
            need((tmp/(k+"0")).read_bytes() != (tmp/(k+"1")).read_bytes() ==
                 (tmp/(k+"2")).read_bytes() == (tmp/(k+"3")).read_bytes(), "fixed point "+k)
        read, compile, write, linker = engines
        for index in (2, 3):
            key = "edit"+str(index)
            modified = generation((read, modified, write, linker), {key:"edited"}, edited=True)[key]
        correct = generation((read, modified, write, linker), {"restore":"compiler"}, edited=True)["restore"]
        final = generation((read, correct, write, linker), {"roundtrip":"compiler"})["roundtrip"]
        need((tmp/"edit1").read_bytes() != (tmp/"edit2").read_bytes() == (tmp/"edit3").read_bytes() !=
             (tmp/"compiler3").read_bytes() == (tmp/"roundtrip").read_bytes(), "edited and reverted fixed points")
        restored_input = batch(read, [Case("restored-source", units["compiler"].raw, units["compiler"].packet)])
        batch(final, [Case("restored-compiler", restored_input["restored-source"], text["compiler"])])
        subjects = (*scalar.WORDS, "partition", "bytesum", "controls", "selfhost")
        children = generation(engines, {k:k for k in subjects}, controls=True)
        batch(children["bytesum"], challenges.bytesums(units["compiler"].raw))
        challenges.exercise(batch, children["controls"])
        batch(children["partition"], real)
        doc["cross_check"] = challenges.cross(batch, children["selfhost"], units["selfhost"].raw, sample.raw,
                                              selfhost, PINS)
        obj = fixtures.objects(q, batch, children)
        scalar_programs = native(linker, obj, scalar_mode=True)
        doc["scalar"] = fixtures.exercise(q, batch, scalar_programs, device)
        need(set(images) | {"bootstrap"} == {run["key"] for run in device["runs"]}, "all outputs invoked")
    need(device["pin_rechecked"] and device["cleanup_confirmed"], "private device cleanup")
    need(all(pin((tmp/k).read_bytes()) == row["executable_sha256"] for k, row in images.items()) and
         pin(first[0].read_bytes()) == seed["files"]["first.elf"], "final file hashes")
    need(challenges.planner(root, cycle.link.prior.PART) == real and
         doc["subjects"] == {k:cycle.model(u) for k, u in programs(root).items()}, "input replay")


def main(root, manifest, seed_dir, output):
    need(not sys.flags.optimize and not output.exists() and not output.is_relative_to(root) and
         not output.is_relative_to(seed_dir), "private output path")
    output.mkdir(mode=0o700)
    sys.path.insert(0, str(root))
    seed, inputs = frozen(seed_dir)
    raw = manifest.read_bytes()
    config = json.loads(raw)
    tools = device_tools(config, seed)
    counts, git = process_audit(root, Path(tools["adb"]["resolved_binary"]))
    from tools import qualify_hia_android_arm64_scalar as q, qualify_hia_selfhost as selfhost
    need(evidence(root) == seed["inputs"], "frozen producer")
    support = {k:pin((HERE/k).read_bytes()) for k in ("qualify_static.py", "fixtures.py", "negative.py", "reference.py")}
    doc = dict(schema="hepta.hia.a64-static-replay.v1", commit=seed["commit"], predecessor=PREVIOUS,
               preparation=PREPARED, support=support, git_sha256=git, adb_sha256=tools["adb"]["sha256"])
    try:
        with tempfile.TemporaryDirectory(dir=output) as temp:
            experiment(root, Path(temp), tools, config, seed, inputs, q, selfhost, doc)
        need(frozen(seed_dir) == (seed, inputs) and evidence(root) == seed["inputs"] and
             raw == manifest.read_bytes() and tools == device_tools(config, seed) and
             all(pin((HERE/k).read_bytes()) == value for k, value in support.items()) and
             pin(Path(shutil.which("git")).resolve().read_bytes()) == git, "unchanged tools and inputs")
    except Exception as exc:
        doc["incomplete"] = type(exc).__name__
        (output/"incomplete.json").write_bytes(canonical(doc))
        raise
    doc["host_process_requests"] = dict(counts)
    result = canonical(doc)
    (output/"results.json").write_bytes(result)
    print("verified", len(result), pin(result), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "manifest", "seed", "output"):
        parser.add_argument("--"+name, type=Path, required=True)
    args = parser.parse_args()
    main(*(f.resolve() for f in (args.root, args.manifest, args.seed, args.output)))
