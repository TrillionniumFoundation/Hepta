"""Real Android A64 HIA self-generation. No change to an installed profile."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(PROJECT)]
import author
from packet import admit, need, pin
from oracle import reference
from device import session, Case
import reader
import link
import scalar
import objects
import challenges
from pins import PINS

PREVIOUS = "23e4b1893ed6591ec8092ce323c302327b78c8d49916e2359ccd6c11935c485c"
SEEDS = ("initial-reader", "seed", "initial-writer")
ROLES = ("reader", "compiler", "writer")


def sources(root):
    prior = link.prior
    raw = (link.PRIOR/"results.json").read_bytes()
    need(pin(raw) == PREVIOUS and prior.source_check(root) == json.loads(raw)["sources"], "prior tools")
    extra = ["tools/generate_hia_selfhost.py", "tools/android_arm64_scalar_observer.c",
             "hepta/hia_android_arm64_scalar.py", "hepta/hia_arm64_scalar_lowering_native.py",
             "hepta/hia_arm64_scalar.py", "hepta/hia_program_runtime.py", "hepta/hia_machine_aarch64_direct.py",
             "hepta/hia_machine_aarch64_elf.py", *[prior.SRC+n+".hepta" for n in scalar.WORDS]]
    held = {}
    for name in extra:
        data = (root/name).read_bytes()
        need(data == (PROJECT/name).read_bytes() == subprocess.check_output(
            ["git", "-C", root, "show", prior.COMMIT+":"+name], timeout=20), "historical source "+name)
        held[name] = pin(data)
    for name in ("author.py", "reader.py", "packet.py", "device.py", "observe.c", "oracle.py", "objects.py",
                 "scalar.py", "link.py", "challenges.py", "run.py", "compiler.hepta", "reader.hepta", "writer.hepta"):
        held[name] = pin((HERE/name).read_bytes())
    return held


def programs(root):
    src = root/link.prior.SRC
    raw = {name:(src/(name+".hepta")).read_bytes() for name in (*scalar.WORDS, "selfhost", "bytesum")}
    raw["partition"] = (link.prior.PART/"partition.hepta").read_bytes()
    raw["controls"] = challenges.program()
    generated = (reader.assembly(), author.source(), objects.private(raw["arm64_object_container"]))
    for role, data in zip(ROLES, generated):
        raw[role] = (HERE/(role+".hepta")).read_bytes()
        need(data == raw[role], "checked-in HIA source "+role)
    raw["edited"] = author.source(edited=True)
    before = b'{"value":'+str(author.MOVE).encode()+b'}'
    after = b'{"value":'+str(author.OTHER).encode()+b'}'
    need(raw["compiler"].count(before) == 1 and raw["compiler"].replace(before, after) == raw["edited"],
         "single instruction-selection source edit")
    return {k:admit(v) for k, v in raw.items()}


def model(unit):
    fs = unit.doc["functions"]
    blocks = [b for f in fs for b in f["blocks"]]
    ops = [o for b in blocks for o in b["ops"]]
    return dict(source_bytes=len(unit.raw), source_sha256=pin(unit.raw), core_sha256=unit.core,
                functions=len(fs), blocks=len(blocks), operations=len(ops), packet_bytes=len(unit.packet),
                packet_sha256=pin(unit.packet), rows=unit.rows, vocabulary=sorted({o["op"] for o in ops}))


def experiment(root, tmp, tools, q, selfhost, config, doc):
    units = programs(root)
    doc["programs"] = {k:model(u) for k, u in units.items()}
    records = doc["images"] = {}
    checks = doc["checks"] = {}
    history = doc["generations"] = []
    link.initialize(root, tmp, tools)
    replay = {}

    def build(key, raw, expected=None, obj=None):
        need(key not in records, "unique stage "+key)
        replay[key] = (raw, expected, obj)
        image = link.build(root, tmp, tools, q.elf_function, key, raw, expected, obj)
        records[key] = image[2]
        return image

    active = [build(name, units[k].raw) for name, k in zip(SEEDS, ROLES)]
    print("three explicit direct seeds", flush=True)
    sample = units["bytesum"]
    planner = challenges.planner(root, link.prior.PART)
    expected = {k:reference(u) for k, u in units.items()}
    changed = {k:reference(units[k], edited=True) for k in ("edited", "compiler")}
    need(len({pin(expected["compiler"]), pin(expected["edited"]), pin(changed["edited"]),
              pin(changed["compiler"])}) == 4, "distinct producer and source variants")
    with session(tools, config["device"], q.require_shell_v2_feature, tmp, doc["android"]) as batch:
        def generation(previous, assignments, edit=False, controls=False):
            scan, compiler, writer = previous
            held = {k:units[v] for k, v in assignments.items()}
            labels = list(held)
            front = [Case(k, u.raw, u.packet) for k, u in held.items()]
            if controls:
                front += challenges.bad_source(sample.raw)
            packets = batch(scan, front)
            machine = {k:(changed if edit else expected)[v] for k, v in assignments.items()}
            produce = [Case(k, packets[k], machine[k], fill=0xa5 if controls else 0) for k in labels]
            if controls:
                produce += challenges.bad_packets(sample.packet)
            texts = batch(compiler, produce)
            built = objects.package(batch, writer, {k:texts[k] for k in labels}, controls=controls)
            history.append(dict(reader=scan[2]["key"], compiler=compiler[2]["key"], writer=writer[2]["key"],
                                subjects=assignments, edited=edit, controls=controls))
            return {k:build(k, texts[k], machine[k], built[k]) for k in labels}

        for i in range(1, 4):
            programs_for_round = {k+str(i):k for k in ROLES}
            if i == 1:
                programs_for_round["edit1"] = "edited"
            images = generation(active, programs_for_round, controls=(i == 3))
            active = [images[k+str(i)] for k in ROLES]
            if i == 1:
                edited = images["edit1"]
        for k in ROLES:
            rows = [records[k+str(n)] for n in range(1, 4)]
            for field in ("text_sha256", "object_sha256", "executable_sha256"):
                need(len({r[field] for r in rows}) == 1, "fixed point "+k+" "+field)
            need(rows[0]["text_sha256"] != records[SEEDS[ROLES.index(k)]]["text_sha256"], "distinct seed "+k)
        for n in (2, 3):
            key = "edit"+str(n)
            edited = generation((active[0], edited, active[2]), {key:"edited"}, edit=True)[key]
        corrected = generation((active[0], edited, active[2]), {"restored":"compiler"}, edit=True)["restored"]
        ordinary = generation((active[0], corrected, active[2]), {"roundtrip":"compiler"})["roundtrip"]
        for field in ("text_sha256", "object_sha256", "executable_sha256"):
            need(records["edit1"][field] != records["edit2"][field] == records["edit3"][field] and
                 records["compiler1"][field] == ordinary[2][field] != records["edit3"][field],
                 "edited and restored fixed points "+field)
        subjects = (*scalar.WORDS, "bytesum", "controls", "partition", "selfhost")
        children = generation(active, {k:k for k in subjects}, controls=True)
        batch(children["bytesum"], challenges.bytesums(units["compiler"].raw))
        challenges.exercise(batch, children["controls"])
        batch(children["partition"], planner)
        checks["x86_compiler_object"] = challenges.cross(batch, children["selfhost"], units["selfhost"].raw,
                                                        sample.raw, selfhost, PINS)
        checks["scalar_build"] = scalar.run(root, tmp, tools, q, batch, children)
    need(doc["android"]["cleanup_confirmed"] and doc["android"]["pin_rechecked"], "device cleanup")
    second = tmp/"replay"
    second.mkdir(mode=0o700)
    link.initialize(root, second, tools)
    for key, (raw, check, obj) in replay.items():
        image = link.build(root, second, tools, q.elf_function, key, raw, check, obj)
        need(image[2] == records[key] and (tmp/key/"native").read_bytes() == image[0].read_bytes() and
             (tmp/key/"program.o").read_bytes() == (second/key/"program.o").read_bytes(), "relink "+key)
    checks["relink"] = True
    need({k:model(u) for k, u in programs(root).items()} == doc["programs"] and
         challenges.planner(root, link.prior.PART) == planner, "inputs after run")


def main(root, manifest, output):
    need(not sys.flags.optimize and not output.exists() and not output.is_relative_to(root), "private run")
    output.mkdir(mode=0o700)
    sys.path.insert(0, str(root))
    before = sources(root)
    from tools import qualify_hia_android_arm64_scalar as q, qualify_hia_selfhost as selfhost
    raw = manifest.read_bytes()
    config = json.loads(raw)
    tools = q.pinned_tools(config)
    doc = dict(schema="hepta.hia.private-android-a64-self.v1", commit=link.prior.COMMIT, tree=link.prior.TREE,
               sources=before, predecessor=PREVIOUS, tools={k:v["sha256"] for k, v in tools.items()}, android={})
    try:
        with tempfile.TemporaryDirectory(dir=output) as temp:
            experiment(root, Path(temp), tools, q, selfhost, config, doc)
        need(sources(root) == before and manifest.read_bytes() == raw and
             q.pinned_tools(config) == tools, "final custody")
    except Exception as exc:
        doc["incomplete"] = type(exc).__name__
        (output/"incomplete.json").write_text(json.dumps(doc, sort_keys=True))
        raise
    raw = (json.dumps(doc, separators=(",", ":"), sort_keys=True)+"\n").encode()
    (output/"results.json").write_bytes(raw)
    print("verified results.json", len(raw), pin(raw), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("root", "manifest", "output"):
        parser.add_argument("--"+k, type=Path, required=True)
    args = parser.parse_args()
    main(*(f.resolve() for f in (args.root, args.manifest, args.output)))
