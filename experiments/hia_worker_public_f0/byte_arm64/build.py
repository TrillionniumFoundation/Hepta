"""Reverify an exact pure byte graph under both Core schemas before A64 emission."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from link import need, digest, relocate
from emulate import observe


def qualify(root, out):
    base = root / "experiments/hia_worker_public_f0"
    sys.path.insert(0, str(base/"byte_graphs"))
    import graphs as g

    q, model, n, legacy = g.setup(root)
    n.setup(root)
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
    roster = json.loads((base/"byte_machine/proof.json").read_bytes())
    cases = {**g.examples(q), **q.corpus()}
    need(cases.keys() == roster["cases"].keys() and len(cases) == 28, "wrong cases")
    reports, images = {}, {}
    for name, source in sorted(cases.items()):
        program = assemble_program(source)
        raw = program.as_dict()
        need(program.sha256 == roster["cases"][name]["core"] and raw["schema"] == "hepta.hia.program.v9"
             and set(raw) == {"schema", "module", "functions"}, "original graph")
        limits = model.bounds(program)
        expected, ticks = model.domain(program, limits)
        need(digest(expected) == roster["cases"][name]["outputs"], "different x86 evidence")
        older = verify_program(dict(raw, schema="hepta.hia.program.v8", exports=["transform"]))
        need(older.as_dict()["functions"] == raw["functions"]
             and older.scalar_entrypoints == {"transform"}
             and model.bounds(older) == limits and model.domain(older, limits) == (expected,ticks),
             "different Core results")
        issued = emit_program_aarch64_direct(older)
        need(issued.exports == ("transform",) and issued.core_sha256 == older.sha256, "A64 entry")
        image, calls = relocate(issued.object_bytes, issued.text_bytes, limits["functions"], limits["call_sites"])
        for short in (False, True):
            observe(image, expected, calls, short)
        reports[name] = dict(source=digest(source), v9=program.sha256, v8=older.sha256, ticks=ticks,
                             text=digest(issued.text_bytes), object=digest(issued.object_bytes),
                             elf=digest(image), size=len(image), calls=len(calls), outputs=digest(expected))
        images[name] = image
    if out is not None:
        out.mkdir(mode=0o700)
        for name, image in images.items():
            with (out / (name+".elf")).open("xb") as f:
                f.write(image)
    return dict(schema="hia.finite-byte.linux-a64.v1", cases=reports, different_images=len(set(images.values())),
                graph_inputs=256 * len(images), runs_per_image=2, target_execution=False, release_authority=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", required=True, type=Path)
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    print(json.dumps(qualify(args.root.resolve(strict=True), args.output), sort_keys=True, indent=2))
