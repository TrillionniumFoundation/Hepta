"""One-time seed preparation. This is the only step that invokes Clang or LLD."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from base import HERE, INPUTS, PREVIOUS, canonical, cycle, evidence, need, pin, programs, seed_bytes
import link


def source(scalar):
    held = link.observer()
    old = b"code((u64)f0 - OFFSET, BYTES);"
    new = (b"extern const byte __hia_begin[], __hia_end[]; "
           b"code((u64)__hia_begin, (u64)__hia_end - (u64)__hia_begin);")
    need(held.count(old) == 1, "observer location")
    held = held.replace(old, new)
    if scalar:
        held = held[:held.index(b"static int intact(")]
        held = held.replace(b"static byte original[MAX], input[MAX+64], output[MAX+64], workspace[MAX+64];", b"")
        held = held[:held.index(b"static int same(")] + held[held.index(b"static char mappings"):]
        held += (HERE/"scalar_entry.c").read_bytes()
    return held


def prepare(root, manifest, output):
    need(not output.exists() and not output.is_relative_to(root), "new external seed directory")
    output.mkdir(mode=0o700)
    sys.path.insert(0, str(root))
    from tools.qualify_hia_android_arm64_scalar import pinned_tools, elf_function
    before = evidence(root)
    units = programs(root)
    config = json.loads(manifest.read_bytes())
    tools = pinned_tools(config)
    records, commands, observers = {}, [], {}
    with tempfile.TemporaryDirectory(dir=output) as stage:
        work = Path(stage)
        link.initialize(root, work, tools)
        # One executable for booting the very first Android linker.
        first = link.build(root, work, tools, elf_function, "seed", units["linker"].raw)
        (output/"first.elf").write_bytes(first[0].read_bytes())
        (output/"start.o").write_bytes((work/"start.o").read_bytes())
        (output/"linker.o").write_bytes((work/"seed/program.o").read_bytes())
        records["linker"] = first[2]["hosted_seed"]
        for name in ("reader", "compiler", "writer"):
            image, record, row = link.prior.direct(units[name].raw, output/(name+".o"))
            row["exports"] = [s["name"] for s in record["symbols"] if s["global"]]
            records[name] = row
        for name in ("runtime", "scalar"):
            raw = source(name == "scalar")
            observers[name] = pin(raw)
            (work/(name+".c")).write_bytes(raw)
            defs = ["-Df0=__hia_scalar"] if name == "scalar" else []
            command = [*link.prior.CFLAGS, *defs, "-c", name+".c", "-o", name+".o"]
            subprocess.run([tools["clang"]["invocation_path"], *command], cwd=work, check=True, timeout=35)
            commands.append(command)
            (output/(name+".o")).write_bytes((work/(name+".o")).read_bytes())
        bootstrap = first[2]
    for k, row in records.items():
        need(row["object_sha256"] == pin((output/(k+".o")).read_bytes()), "object custody")
    need(evidence(root) == before and pinned_tools(config) == tools, "fixed inputs")
    report = dict(schema="hepta.hia.a64-static-preparation.v1", predecessor=PREVIOUS,
                  commit=cycle.link.prior.COMMIT, inputs=before, objects=records,
                  tools={k:v["sha256"] for k, v in tools.items() if k != "adb"},
                  observers=observers, runtime_commands=commands, first=bootstrap,
                  files={k:pin((output/k).read_bytes()) for k in INPUTS})
    seed_bytes(output, report)
    data = canonical(report)
    (output/"prepared.json").write_bytes(data)
    print("prepared", len(data), pin(data))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("root", "manifest", "output"):
        parser.add_argument("--"+arg, type=Path, required=True)
    args = parser.parse_args()
    prepare(*(f.resolve() for f in (args.root, args.manifest, args.output)))
