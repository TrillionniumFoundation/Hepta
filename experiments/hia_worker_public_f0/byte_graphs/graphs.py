"""Build and qualify bounded multi-function HIA programs from unmodified HIA v2 text."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys
import tempfile

HERE = Path(__file__).resolve().parent
UPSTREAM = "814fed93b3c6b68cac73467ac890dab075ef70527b2a5e579b8849b667cf8572"
LEGACY = "c331b6222141a063a42bfb55546bc14574969d7f25a3a834887a6e9a4a7801a5"
MODEL = "671c4cd5823a6f050954ddc6d18ec3b13c731e94ea38b9ef89797134aa0a86e2"
SOURCES = {
    "graph.hepta.inc": "cf062e20df90b3ae8c23c3724f9d104d44696445ed7527046b2cefbb538c2b50",
    "join.hepta": "bd90c7cc7bb8f7d0a3e8168b1ee44267114972719a7cba18de6e9d57be5a55e1",
}
BUNDLE = "fb56b8b9efbae545eb5f4a78117c5afa9a6c78ffc565a06374ee38138be7135a"
PROGRAM = "de5fbfa099716069bd186d03e7107c47a394e416f0d8f662d16fc5a969b03338"
CORE = "491b4ba221f2c46c441ad1b4de538cd571f97963fc41ea2d7fc26c172c1225fa"
JOINER = "c08eab2f90a95f19169a0ea4c915485f4dfccbca8e39c461b4b0771e4f613cd8"
FRONT = "ebf7483f861bd5e8985894c0f08f23b9013b95d06ae2e3bd2864443953ba5842"
PROBE = "17b1590f094dd1b1984e9ce8ff04e0a291adc05368ea16ed9bbf793be79910de"
COMPILER = "90e7fe81bbb89bd05eacf0acad6d0e182be8ce6d5b0a8a0f8d7eb979240e1e60"
CORPUS = "2051306382ba1e9e38a81a62a94ab26ed0232f44fee22e9c79402c5110da4ac4"
MATRIX = "999fac0da9471856f75ae3dbe2d661488b9db18c75164f5853698bc7fabb1bc2"


def digest(raw):
    return sha256(raw).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def checked_file(path, pin):
    raw = path.read_bytes()
    require(digest(raw) == pin, "different file " + path.name)
    return raw


def setup(root):
    base = root / "experiments/hia_worker_public_f0"
    previous = base / "byte_functions"
    checked_file(previous / "qualify.py", UPSTREAM)
    checked_file(HERE / "graph_model.py", MODEL)
    legacy = json.loads(checked_file(previous / "qualification.json", LEGACY))
    sys.path[:0] = [str(previous), str(HERE)]
    import qualify as q
    import graph_model as model
    require(q.HERE == previous and Path(model.__file__).resolve() == HERE / "graph_model.py",
            "wrong source directory")
    native = base / "native_source"
    checked_file(native / "native.py", q.NATIVE)
    sys.path.insert(0, str(native))
    import native as n
    require(n.HERE == native, "wrong native composer driver")
    return q, model, n, legacy


def examples(q):
    cases = {p.stem: p.read_bytes() for p in sorted((HERE / "examples").glob("*.hepta"))}
    require(digest(q.compact({k: digest(v) for k, v in cases.items()})) == CORPUS,
            "changed examples")
    return cases


def sources(root, q, n, v):
    checked_file(q.HERE / "qualify.py", UPSTREAM)
    checked_file(q.HERE / "qualification.json", LEGACY)
    checked_file(HERE / "graph_model.py", MODEL)
    checked_file(n.HERE / "native.py", q.NATIVE)
    composer = checked_file(n.HERE / "compose.hepta", n.SOURCES["compose.hepta"])
    graph = {key: checked_file(HERE / key, pin) for key, pin in SOURCES.items()}
    return q.inputs(), graph, composer, n.materials(root, v)


def build(work, call, q, n, seed, old, v, previous, material, run_controls):
    from hepta.hia_agent_assembly import assemble_program
    from tools.generate_hia_core_admission_cli import MAGIC as FILTER
    from tools.generate_hia_core_workspace_pipeline import MAGIC as PIPE
    prior, graph, composer_source, roster = material
    composer = call(seed, old.SEED, composer_source)
    files, _ = n.assemble_tools(work, composer, roster, previous["source_sha256"], controls=False)
    joiner = call(seed, old.SEED, graph["join.hepta"])
    parts = [prior["entry.hepta.inc"], files["assembly_core_frontend"],
             prior["policy.hepta.inc"], graph["graph.hepta.inc"]]
    bundle = b"".join(parts)
    require(digest(bundle) == BUNDLE, "changed four-part input")
    source = call(joiner, JOINER, bundle)
    require(digest(source) == PROGRAM and assemble_program(source).sha256 == CORE,
            "joined HIA or checked front end differs")
    if run_controls:
        offset = 0
        for part in parts:
            changed = bytearray(bundle)
            changed[offset + len(part) // 2] ^= 1
            call(joiner, JOINER, bytes(changed), refusal=True)
            offset += len(part)
        call(joiner, JOINER, bundle[:-1], refusal=True)
        call(joiner, JOINER, bundle + b"\n", refusal=True)
    front = call(seed, old.SEED, source)
    require(digest(front) == FRONT, "different compiled front end")
    pins = {**v.FLAT, **v.EXTRA, **old.IMAGES}
    bodies = {}
    for key in ("adapter", "exec_packer", *v.COMPONENTS):
        body = call(seed, old.SEED, files[key])
        require(digest(body) == pins[key], "changed support program " + key)
        bodies[key] = body

    def wrap(body, pin):
        frame = struct.pack("<QQ", FILTER, len(body)) + body
        output = call(bodies["adapter"], pins["adapter"], frame)
        require(digest(output) == pin, "different adapter output")
        q.check_filter(body, output)
        return output

    packer = wrap(bodies["exec_packer"], old.PROGRAMS["exec_packer"])
    probe = wrap(front, PROBE)
    admission = wrap(bodies["core_admission"], q.ADMISSION)
    stages = [front, *(bodies[k] for k in v.COMPONENTS)]
    frame = struct.pack("<6Q", PIPE, *map(len, stages), 2) + b"".join(stages)
    app = call(packer, old.PROGRAMS["exec_packer"], frame)
    require(digest(app) == COMPILER, "wrong pipeline")
    q.check_layout(stages, app)
    return (app, probe, admission), {
        "seed_sha256": old.SEED, "joiner_sha256": JOINER, "bundle_sha256": BUNDLE,
        "frontend_source_sha256": PROGRAM, "frontend_core_sha256": CORE,
        "frontend_sha256": FRONT, "probe_sha256": PROBE, "admission_sha256": q.ADMISSION,
        "components_sha256": {k: digest(v) for k, v in bodies.items()},
        "compiler_bytes": len(app), "compiler_sha256": COMPILER,
    }


def compile_one(call, q, model, programs, wrapper, raw):
    from hepta.hia_agent_assembly import assemble_program
    from tools.qualify_hia_selfhost_cli import inspect_executable
    app, probe, admission = programs
    # The candidate receives exactly the supplied bytes. Only the checks below use a host-built reference.
    image = call(app, COMPILER, raw)
    inspect_executable(image)
    wire = call(probe, PROBE, raw)
    require(call(admission, q.ADMISSION, wire) == b"", "unexpected Core result")
    original = assemble_program(raw)
    control = assemble_program(wrapper + raw.split(b"\n", 1)[1])
    graph = control.as_dict()
    require(wire == model.reference_wire(graph) and q.compact(json.loads(wire)) == q.compact(graph)
            and graph["functions"][1:] == original.as_dict()["functions"], "graph mismatch")
    limits = model.bounds(original)
    values, ticks = model.domain(original, limits)
    row = [digest(raw), original.sha256, digest(wire), control.sha256, digest(image), len(image)]
    return row, image, graph, limits, ticks, values


def reject(call, q, programs, profile, typed):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import HIAProgramRejected
    app, probe, admission = programs
    for raw in profile.values():
        call(probe, PROBE, raw, refusal=True)
        call(app, COMPILER, raw, refusal=True)
    for raw in typed.values():
        wire = call(probe, PROBE, raw)
        call(admission, q.ADMISSION, wire, refusal=True)
        call(app, COMPILER, raw, refusal=True)
        try:
            assemble_program(raw)
        except HIAProgramRejected:
            continue
        raise ValueError("independent checker accepted typed negative")
    return {"profile": {k: digest(v) for k, v in profile.items()},
            "core": {k: digest(v) for k, v in typed.items()}}


def qualify(call, q, model, programs, wrapper, old, seed, legacy):
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    from hepta.hia_static_budget import HIAStaticBudgetRejected, analyze_static_budget
    new, prior = examples(q), q.corpus()
    cases = {**new, **prior}
    formulas = {**model.functions(), **q.independent_examples()}
    require(len(cases) == len(new) + len(prior) and formulas.keys() == cases.keys(), "case overlap or omission")
    rows, images, bounds, vm_ticks = {}, {}, {}, {}
    for name, raw in cases.items():
        row, image, graph, limits, ticks, vm = compile_one(call, q, model, programs, wrapper, raw)
        require(vm == bytes(map(formulas[name], range(256))), "math/VM mismatch " + name)
        require(image == call(seed, old.SEED, render_assembly(graph).encode()),
                "reference route mismatch " + name)
        rows[name], images[name] = row, image
        bounds[name], vm_ticks[name] = limits, ticks
    new_rows = {name: rows[name] for name in new}
    old_rows = {name: rows[name] for name in prior}
    require(digest(q.compact(new_rows)) == MATRIX and digest(q.compact(old_rows)) == q.MATRIX
            and old_rows == legacy["qualification"]["matrix"], "unapproved source/Core/ELF")
    profile, typed = model.controls(new)
    refused = reject(call, q, programs, profile, typed)
    old_profile, old_types = q.controls(prior)
    # Multiple functions are now legal. The older duplicate transform must fail Core admission.
    old_types["extra_function"] = old_profile.pop("extra_function")
    prior_refused = reject(call, q, programs, old_profile, old_types)
    cycle_checks = ("self_call", "mutual_recursion", "late_cycle", "self_jump", "two_block_cycle")
    for name in cycle_checks:
        checked = assemble_program(profile[name])
        try:
            analyze_static_budget(checked, **model.LIMITS)
        except HIAStaticBudgetRejected as exc:
            require("E_HIA_BUDGET_UNBOUNDED" in str(exc), "unexpected static rejection " + str(exc))
            continue
        raise ValueError("cycle admitted by independent graph analyzer")
    # A backward edge can also be acyclic. Forward-only syntax is deliberately stricter.
    reordered = analyze_static_budget(assemble_program(profile["backward_jump"]), **model.LIMITS)
    require(reordered["functions"][0]["max_vm_ticks"] == 15, "acyclic reordered control")
    # Only run targets after both complete inventories have matched the pinned matrices.
    domain = bytes(range(256))
    outputs = {}
    for name, image in images.items():
        pin = rows[name][4]
        expect = bytes(map(formulas[name], domain))
        up = call(image, pin, domain)
        down = call(image, pin, domain[::-1])
        require(up == expect and down == expect[::-1], "wrong native result " + name)
        call(image, pin, domain[:-1], refusal=True)
        call(image, pin, domain + b"\0", refusal=True)
        outputs[name] = [digest(up), digest(down)]
    require({k: outputs[k] for k in prior} == legacy["qualification"]["outputs_forward_reverse_sha256"],
            "prior behavior mismatch")
    require(new == examples(q) and prior == q.corpus(), "case drift")
    return {"new_matrix": new_rows, "matrix_columns": legacy["qualification"]["matrix_columns"],
            "new_matrix_sha256": MATRIX, "legacy_matrix_sha256": q.MATRIX,
            "new_programs": len(new), "legacy_programs": len(prior),
            "different_images": len(set(images.values())), "new_domain_pairs": len(new) * 256,
            "all_domain_pairs": len(cases) * 256, "native_values": len(cases) * 512,
            "outputs_forward_reverse_sha256": {k: outputs[k] for k in new},
            "bounds": {k: bounds[k] for k in new}, "vm_ticks_min_max": {k: vm_ticks[k] for k in new},
            "cyclic_core_refused_by_budget": list(cycle_checks), "refused": refused,
            "bounded_backward_edge_refused_by_profile": "backward_jump",
            "legacy_refused": prior_refused, "join_refusals": 6, "wrong_lengths": len(cases) * 2}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=HERE.parents[2])
    parser.add_argument("--seed", type=Path, required=True)
    parser.add_argument("--approve-compiler-selftest", action="store_true", required=True)
    parser.add_argument("--check-stdin", action="store_true", help="Inspect one source, never execute or return its ELF.")
    args = parser.parse_args()
    os.umask(0o077)
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use -I -B")
    require(not any(key.startswith("HEPTA_") for key in os.environ), "clear HEPTA_* for independent checks")
    raw = None
    if args.check_stdin:
        raw = sys.stdin.buffer.read(4097)
        require(119 <= len(raw) <= 4096, "expected one bounded byte_map")
    root = args.root.resolve(strict=True)
    q, model, n, legacy = setup(root)
    old, v, previous = n.setup(root)
    from hepta.hia_program_selfhost import _read
    require(args.seed.resolve(strict=True) == args.seed, "need a canonical absolute retained seed")
    seed = _read(args.seed, 1 << 20)
    old.validate_seed(seed.raw, root)
    driver = digest(Path(__file__).read_bytes())
    material = sources(root, q, n, v)
    wrapper = material[0]["loop.hepta.inc"]
    with tempfile.TemporaryDirectory(prefix="hia-byte-graph-") as work:
        def call(*args, **kwargs):
            return n.call(work, *args, **kwargs)

        programs, chain = build(work, call, q, n, seed.raw, old, v, previous, material, not args.check_stdin)
        require(chain["components_sha256"] == legacy["bootstrap"]["components_sha256"], "different support")
        report = {"status": "PASS", "bootstrap": chain, "sources": SOURCES, "driver_sha256": driver,
                  "model_sha256": MODEL, "legacy_report_sha256": LEGACY, "host_orchestration": True,
                  "whole_language": False, "semantic_proof": False, "execution_authority": False,
                  "release_qualified": False, "vm_limits": model.LIMITS}
        if args.check_stdin:
            row, _, _, bounds, ticks, values = compile_one(call, q, model, programs, wrapper, raw)
            report.update(schema="hia.public-f0.byte-graph-check.v1", target_executed=False, bounds=bounds,
                          source_sha256=row[0], core_sha256=row[1], wire_sha256=row[2],
                          wrapped_core_sha256=row[3], elf_sha256=row[4], elf_bytes=row[5],
                          vm_ticks_min_max=ticks, vm_domain_sha256=digest(values))
        else:
            data = qualify(call, q, model, programs, wrapper, old, seed.raw, legacy)
            report.update(schema="hia.public-f0.byte-graphs.v1", qualification=data)
    require(material == sources(root, q, n, v) and seed == _read(args.seed, 1 << 20)
            and driver == digest(Path(__file__).read_bytes()), "changed materials")
    print(q.compact(report).decode())


if __name__ == "__main__":
    try:
        main()
    except ValueError as exc:
        print("qualification rejected - " + str(exc), file=sys.stderr)
        raise SystemExit(2)
