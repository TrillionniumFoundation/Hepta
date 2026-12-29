# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare public limits, an isolated research instance and self-hosted readers."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from importlib import import_module, util
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

SOURCES = {
    "bootstrap": "9d5a31d5eb35850e6c88e8b4e304a57b0fa7a43d6ebc5b642cd29016b4e609e6",
    "compiler": "cd4157658e06ba0677c3b375f84d7558a3d265b7f38f37c6e51145e8b71613e6",
    "wide": "79220cbdbeaef0bbbbbce91c23ca6b0403d3a4688e93cd4415047a9e1d2eb064",
    "full": "d905493762243253d28c1d6222875a9a3a92cf60bddfbb151b7078f89941e7c2",
}
RAW = {
    "bootstrap": "a2cafb17ac2aea80c3e11e06584b0bfe5fedee9c569aea98530bdaabe39faa39",
    "compiler": "8ae091d99c979bd324c2298d30c1c0724ab9de97ffcf484b5a9f1c8c1440ccbe",
    "wide": "a9cea43fefba1f3e0d0c638946893be21fab94f9d02dc9f6a8810b4f9b472373",
    "full": "56286ec29ddb7412b6b06fb78e9967c2abb5201949eeba9e4d228cc04a59b622",
}
TOOLS = {
    "seed": "daa38b02d656505708dda2635e9f74fd20e448b81044fa35ea16dd4ebc47912d",
    "compiler": "6395ba79d3da5bebf3975076a7ffd8f3529c21f406866534e5de2fc0c230d14b",
    "wide": "b625f2e0a12b7907b1051745951a836f3099fb78624b1aa4a10e45456b9894e9",
    "full": "98404c4af865c1d4bff01f780be6023087496db651c4fb5a38dc1f3f701b1905",
}
READER_SOURCE = "84549adc7bd1c014fa6804c3847b6028707ce31df3ba89f8465588e4111a14e9"
READER_LARGE = "47b14e00555023dce5f58fd2c9869172e6d07dc545b1c1e227cf507abfe0c425"
READER_SMALL = "3cd5157130f591dd3aa82e409a3e0d40532470ddfe76d7d3aee33a4116bb4cdd"
TEXT_LIMITS = dict(MAX_SOURCE_BYTES=4194304, MAX_LINES=98304, MAX_FUNCTIONS=1024,
                   MAX_BLOCKS=12288, MAX_OPERATIONS=61440)
CORE_LIMITS = dict(MAX_NODES=1048576)
HEADER = b"hia-asm.v1 hepta.hia.program.v9 selfhost_exec\n"
SPACE = (b" "*8191 + b"\n")*101


def need(ok, where):
    if not ok:
        raise ValueError(where)


def digest(data):
    return sha256(data).hexdigest()


def info(data):
    return dict(bytes=len(data), sha256=digest(data))


def compact(doc):
    return json.dumps(doc, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()


def limits(a, h):
    return {"assembly": {k: getattr(a, k) for k in (*TEXT_LIMITS, "MAX_LINE_BYTES", "MAX_LIST_ITEMS",
                                                    "MAX_ATTRIBUTE_NODES", "MAX_ATTRIBUTE_DEPTH")},
            "core": {k: getattr(h, k) for k in (*CORE_LIMITS, "MAX_BYTES", "MAX_FUNCTIONS", "MAX_BLOCKS",
                                                 "MAX_DEPTH")}}


def host():
    sys.path.insert(0, str(Path.cwd()))
    from hepta import hia_agent_assembly as assembly, hia_program as core
    return assembly, core


def study():
    # This module graph is private to a separate worker. The imported hepta.*
    # objects remain at their published settings even in this process.
    alias = "_full_self_study"
    spec = util.spec_from_file_location(alias, (Path("hepta")/"__init__.py").resolve())
    pkg = util.module_from_spec(spec)
    sys.modules[alias] = pkg
    spec.loader.exec_module(pkg)
    a = import_module(alias+".hia_agent_assembly")
    h = import_module(alias+".hia_program")
    need(a.verify_program is h.verify_program, "private assembly must use private Core")
    for module, changes in ((a, TEXT_LIMITS), (h, CORE_LIMITS)):
        for key, value in changes.items():
            need(value > getattr(module, key), key)
            setattr(module, key, value)
    return a, h


def refusal(fn, value, exception, code):
    try:
        fn(value)
    except exception as exc:
        need(exc.code == code, str(exc))
        return dict(code=exc.code, message=str(exc), line=getattr(exc, "line", None))
    raise ValueError("expected a limit refusal")


def compare_nodes(actual, expected, counts, path="$", depth=0):
    need(type(actual) is type(expected), ("node type", path))
    counts["nodes"] += 1
    counts["max_depth"] = max(depth, counts["max_depth"])
    if type(actual) is dict:
        need(actual.keys() == expected.keys(), ("fields", path))
        counts["object_fields"] += len(actual)
        for key in actual:
            compare_nodes(actual[key], expected[key], counts, path+"."+key, depth+1)
    elif type(actual) is list:
        need(len(actual) == len(expected), ("length", path))
        counts["array_elements"] += len(actual)
        for i, (x, y) in enumerate(zip(actual, expected, strict=True)):
            compare_nodes(x, y, counts, f"{path}[{i}]", depth+1)
    else:
        need(actual == expected, ("value", path))


def inspect_pair(name, work):
    a, h = host()
    public = limits(a, h)
    source, wire = [(work/(name+suffix)).read_bytes() for suffix in (".hepta", ".json")]
    need(digest(source) == SOURCES[name] and digest(wire) == RAW[name], "input pair")
    public_text = refusal(a.assemble_program, source, a.HIAAssemblyRejected, "E_HIA_ASSEMBLY_LIMIT")
    public_json = refusal(h.verify_program, wire, h.HIAProgramRejected, "E_HIA_LIMIT")
    asm, core = study()
    need(asm is not a and core is not h, "public namespace")
    single = {}
    for key, value in TEXT_LIMITS.items():
        # Hold all other syntax limits at their study values. The front-end
        # parser is run only to record which specific inventory would refuse.
        setattr(asm, key, getattr(a, key))
        try:
            single[key] = refusal(asm._parse_assembly_document, source, asm.HIAAssemblyRejected,
                                  "E_HIA_ASSEMBLY_LIMIT")
        finally:
            setattr(asm, key, value)
    checked = asm.assemble_program(source)
    from_wire = core.verify_program(wire)
    need(checked.canonical_bytes == from_wire.canonical_bytes, "verified canonical bytes")
    canonical = checked.canonical_bytes
    need(wire != canonical, "reader key order unexpectedly changed")
    raw_doc, canonical_doc = json.loads(wire), json.loads(canonical)
    need(json.dumps(raw_doc, ensure_ascii=False, separators=(",", ":")).encode() == wire,
         "reader has noncompact/duplicate fields")
    need(compact(raw_doc) == canonical, "canonical order")
    counts = Counter()
    compare_nodes(raw_doc, canonical_doc, counts)
    counts2 = Counter()
    compare_nodes(asm._parse_assembly_document(source), raw_doc, counts2)
    need(counts == counts2, "structural counts")
    need(asm._render_assembly_document(raw_doc).encode() == source, "HIA round trip")
    public_object = refusal(h.verify_program, raw_doc, h.HIAProgramRejected, "E_HIA_LIMIT")
    functions = raw_doc["functions"]
    blocks = [b for f in functions for b in f["blocks"]]
    inventory = dict(counts, physical_lines=len(source.splitlines()),
                     line_budget_items=len(source.split(b"\n")), line_bytes_max=max(map(len, source.splitlines())),
                     functions=len(functions), blocks=len(blocks),
                     max_blocks_per_function=max(len(f["blocks"]) for f in functions),
                     operations=sum(len(b["ops"]) for b in blocks), terminators=len(blocks),
                     calls=sum(i["op"] == "call" for b in blocks for i in b["ops"]))
    need(len(functions) == (952 if name == "full" else 951), "function count")
    need(limits(a, h) == public, "public limits changed")
    return dict(source=info(source), ordered_reader_json=info(wire), canonical_core=info(canonical),
                function_rows=[[f["name"], digest(compact(f))] for f in functions],
                public_refusals=dict(source=public_text, json=public_json, object=public_object),
                one_public_syntax_limit_at_a_time=single, inventory=inventory,
                study=dict(source_verified=True, reader_verified=True, canonical_bytes_equal=True,
                           exact_node_types_values_and_array_order=True, reader_renders_original_source=True),
                study_limits=limits(asm, core))


def inspect_reader(work):
    a, h = host()
    before = limits(a, h)
    asm, _ = study()
    reader = (work/"reader.hepta").read_bytes()
    need(digest(reader) == READER_SOURCE, "reader text")
    normal = a.assemble_program(reader).canonical_bytes
    expanded = asm.assemble_program(reader+SPACE).canonical_bytes
    need(normal == expanded and limits(a, h) == before, "format variation")
    return dict(original=info(reader), extra_spaces=info(reader+SPACE),
                source_verified_with_public_limits=True, extra_spaces_study_same_core=True,
                canonical_core=info(normal))


def check_worker(mode, work):
    result = subprocess.run([sys.executable, "-IB", str(Path(__file__).resolve()), "--worker", mode,
                             "--files", str(work)], env={"PATH": os.environ["PATH"]}, capture_output=True,
                            timeout=400)
    need(result.returncode == 0, (mode, result.stderr.decode("utf-8", "replace")[-1500:]))
    return json.loads(result.stdout)


def invoke(tool, data, folder):
    p = subprocess.run([tool], input=data, cwd=folder, capture_output=True, timeout=180, env={"PATH": ""})
    need(not p.stderr, ("stderr", tool.name, p.returncode))
    return p.returncode, p.stdout


def make_reader(task, tools, reader, samples, work):
    name, variant, wide = task
    directory = work/(name+"_"+variant)
    directory.mkdir()
    payload = reader + (SPACE if variant == "spaces" else b"")
    code, executable = invoke(tools[name], payload, directory)
    need(code == 0 and digest(executable) == (READER_LARGE if wide else READER_SMALL),
         ("reader image", task, code, info(executable)))
    path = directory/"reader"
    path.write_bytes(executable)
    path.chmod(0o500)
    outcomes = {}
    for key, source in samples.items():
        rc, wire = invoke(path, source, directory)
        if wide:
            need(rc == 0 and digest(wire) == RAW[key], ("reader result", task, key, rc, info(wire)))
            output = work/(key+".json")
            if name == "seed":
                output.write_bytes(wire)
            else:
                need(output.read_bytes() == wire, (name, key, "byte mismatch"))
        else:
            need(rc == 3 and not wire, ("expected narrow startup refusal", task, key, rc))
        outcomes[key] = dict(exit=rc, bytes=len(wire), ordered_json_sha256=digest(wire) if wire else None)
    return dict(tool=name, input=variant, reader=info(executable), outputs=outcomes)


def make_full(tool, source, work):
    code, image = invoke(tool, source, work)
    need(code == 0 and digest(image) == TOOLS["full"], "explicit profile image")
    path = work/"profile"
    path.write_bytes(image)
    path.chmod(0o500)
    return path


def compare_programs(results):
    fn = {name: row.pop("function_rows") for name, row in results.items()}
    changed = [i for i, (a, b) in enumerate(zip(fn["compiler"], fn["wide"], strict=True)) if a != b]
    need(changed == [210] and fn["wide"][210][0] == fn["compiler"][210][0] == "modulem0_f107",
         "unexpected startup difference")
    need(fn["full"][0][0] == "full_profile" and fn["full"][1:] == fn["wide"], "full profile prefix")
    return dict(changed_index=210, changed_name="modulem0_f107", unchanged_count=950,
                changed_function_sha256={name: fn[name][210][1] for name in ("compiler", "wide")},
                extra_entry=fn["full"][0][0], extra_entry_sha256=fn["full"][0][1],
                remaining_function_hashes_match_wide=True)


def audit(args, work):
    a, h = host()
    public = limits(a, h)
    stage = args.stage.resolve()
    tools = {"seed": stage/"seed", "compiler": stage/"second"/"compiler", "wide": stage/"second"/"wide"}
    for name, path in tools.items():
        need(digest(path.read_bytes()) == TOOLS[name], name)
    samples = {k: (stage/(k+".hepta")).read_bytes() for k in ("bootstrap", "compiler", "wide")}
    prefix = args.full.read_bytes()
    wide = samples["wide"]
    samples["full"] = prefix if prefix.startswith(HEADER) else HEADER+prefix+wide[len(HEADER):]
    need(samples["full"].endswith(wide[len(HEADER):]), "explicit profile suffix")
    for k, source in samples.items():
        need(digest(source) == SOURCES[k], k)
        (work/(k+".hepta")).write_bytes(source)
    reader = None
    for name in ("compiler", "wide", "full"):
        source = samples[name]
        p = source.index(b"fn p0(")
        q = source.index(b"fn f0(", p)
        current = HEADER+source[p:q]
        need(digest(current) == READER_SOURCE and (reader is None or current == reader), "reader extraction")
        reader = current
    (work/"reader.hepta").write_bytes(reader)
    with ThreadPoolExecutor(max_workers=3) as pool:
        reader_check = pool.submit(check_worker, "reader", work)
        profile = pool.submit(make_full, tools["wide"], samples["full"], work)
        seed = make_reader(("seed", "raw", True), tools, reader, samples, work)
        tools["full"] = profile.result()
        jobs = {k: pool.submit(check_worker, k, work) for k in ("compiler", "wide", "full")}
        controls = [("compiler", "raw", False), ("wide", "raw", False),
                    ("compiler", "spaces", False), ("wide", "spaces", True), ("full", "raw", True)]
        variants = [pool.submit(make_reader, t, tools, reader, samples, work) for t in controls]
        if args.archive:
            for k in ("compiler", "wide"):
                need((args.archive/(k+".json")).read_bytes() == (work/(k+".json")).read_bytes(), k)
        bdata = samples["bootstrap"]
        bwire = (work/"bootstrap.json").read_bytes()
        bcore = a.assemble_program(bdata).canonical_bytes
        need(h.verify_program(bwire).canonical_bytes == bcore, "public bootstrap pair")
        need(a._render_assembly_document(json.loads(bwire)).encode() == bdata, "bootstrap rendering")
        results = {k: job.result() for k, job in jobs.items()}
        matrix = [seed, *[job.result() for job in variants]]
        reader_evidence = reader_check.result()
    need(limits(a, h) == public, "published limits changed")
    if args.profile_output:
        for k in ("compiler", "wide"):
            ordered = (work/(k+".json")).read_bytes()
            sorted_wire = (args.profile_output/(k+".sorted")).read_bytes()
            need((args.profile_output/(k+".ordered")).read_bytes() == ordered, (k, "ordered"))
            need(info(sorted_wire) == results[k]["canonical_core"] and sorted_wire == compact(json.loads(ordered)),
                 (k, "sorted"))
    relation = compare_programs(results)
    return dict(schema="hepta.full_self_check.v1",
                scope="hosted front end, isolated limit study and fixed reader round trips",
                tools_sha256=TOOLS, public_limits=public, published_limits_unchanged=True,
                reader_source=reader_evidence, readers=matrix, research=results, program_relation=relation,
                public_bootstrap=dict(source=info(bdata), ordered_reader_json=info(bwire), canonical_core=info(bcore),
                                      source_and_wire_publicly_verified=True, reader_renders_original_source=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, help="completed source-only bootstrap directory")
    parser.add_argument("--full", type=Path, help="full.hia.inc or complete full.hepta")
    parser.add_argument("--archive", type=Path, help="optional archived compiler.json and wide.json for comparison")
    parser.add_argument("--profile-output", type=Path, help="optional full-profile .ordered and .sorted directory")
    parser.add_argument("--scratch", type=Path, help="temporary build parent with executable files enabled")
    parser.add_argument("--worker", choices=("reader", "compiler", "wide", "full"), help=argparse.SUPPRESS)
    parser.add_argument("--files", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    need(not any(k.startswith("HEPTA_") for k in os.environ), "use a clean Python reference environment")
    if args.worker:
        need(args.files is not None, "worker files required")
        report = inspect_reader(args.files) if args.worker == "reader" else inspect_pair(args.worker, args.files)
    else:
        if not args.stage or not args.full:
            parser.error("supply --stage and --full")
        with TemporaryDirectory(prefix="hia_self_", dir=args.scratch) as folder:
            report = audit(args, Path(folder).resolve())
    print(json.dumps(report, indent=2, sort_keys=True))
