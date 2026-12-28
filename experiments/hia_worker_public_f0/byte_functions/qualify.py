"""Qualify the bounded one-function HIA byte front end on Linux x86-64."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys
import tempfile

HERE = Path(__file__).resolve().parent
NATIVE = "76dd0b2db6cff81837522578535e312039747eb08e76650f5d82e80fff1a98d0"
SOURCES = {
    "entry.hepta.inc": "f7c6b5ac96f18503c691cfb8b4e51523d82fd8e70970837048cd6b0459de9841",
    "policy.hepta.inc": "7b1819072afebafc3c7132a308054f130b87bc519e7855df554af516556de9f4",
    "loop.hepta.inc": "eea7ad51c33c8ba2b8aa73a81d6f0ee4f9b093e582ca3b7a5c53c9b1231e0aae",
    "join.hepta": "8e0c90c37b1a6a12deea1ba49e19ba2b14b5983c8929bef0658abd1079f37291",
}
BUNDLE = "ad2518b15afe4ebe699940f994c1fe32d1ca23f85de3d731afe1ab51a7b6c1c1"
PROGRAM = "a387e6c765bcb7a1067ab8b2d7dbffc55e28244c144cf4ea7069e04bbb4c4134"
PROGRAM_CORE = "0a732019c56188aece124e8b398401b787d66fd69be0a117075b12f5acb208cc"
JOINER = "e15e4372403f6fcb3cb0712cdecabbe277829db8014046d33369290b589f2c58"
FRONT = "1b97884270d01ed3e9155c2be142666e9c84e809e0c954f63d444e24cfc37ae8"
PROBE = "5e7a657b9f0e2ef6bca85a3c9cd21c01816c39646cd0f3547a5ec57265ff5dcc"
ADMISSION = "1c306778d03dac0e21b5027864b55d908126b7c9dcb152e5be2ac37d7062869b"
COMPILER = "09d08d6b22ab3882c73b0ee651dfde23a075337a4b29c9f5894f805dd60608cf"
CORPUS = "3261576c66242a08dcad32b4d96455e1d7395f8798fb3f0ecd538b773595b366"
MATRIX = "c1fb8fb6ca9f06c8f8d9fda1a916ed5883709b876ae3b58d38f3058b31bff4fb"


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(raw):
    return sha256(raw).hexdigest()


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def inputs():
    files = {key: (HERE / key).read_bytes() for key in SOURCES}
    require({k: digest(raw) for k, raw in files.items()} == SOURCES, "changed front end source")
    return files


def corpus():
    examples = {p.stem: p.read_bytes() for p in sorted((HERE / "examples").glob("*.hepta"))}
    require(digest(compact({k: digest(raw) for k, raw in examples.items()})) == CORPUS,
            "changed reviewed examples")
    return examples


def check_filter(raw, image):
    from tools.generate_hia_native_filter import template
    head, hole = template(output_bytes=64 << 20, workspace_bytes=32 << 20)
    check = bytearray(head + raw)
    for at in (96, 104):
        struct.pack_into("<Q", check, at, len(check))
    struct.pack_into("<i", check, hole, len(head) - hole - 4)
    require(image == check, "adapter reference mismatch")


def check_layout(parts, image):
    from tools.generate_hia_core_workspace_pipeline import template
    header, holes = template()
    check = bytearray(header + b"".join(parts))
    for at in (96, 104):
        struct.pack_into("<Q", check, at, len(check))
    start = len(header)
    for key, part in zip(("workspace", "admission", "frontend", "compiler"), parts):
        hole = holes[key]
        struct.pack_into("<i", check, hole, start - hole - 4)
        start += len(part)
    # The existing template checks profile 1 (ET_REL). The HIA packer selects 2 (ET_EXEC).
    for at in (526, 713):
        require(check[at] == 1, "unexpected reference profile")
        check[at] = 2
    require(image == check, "pipeline reference mismatch")


def bootstrap(work, call, n, old, verifier, prior, seed, roster, sources, composer_source, *, test):
    from hepta.hia_agent_assembly import assemble_program
    from tools.generate_hia_core_admission_cli import MAGIC as FILTER
    from tools.generate_hia_core_workspace_pipeline import MAGIC as PIPE
    composer = call(seed, old.SEED, composer_source)
    selected, trace = n.assemble_tools(work, composer, roster, prior["source_sha256"], controls=False)
    joiner = call(seed, old.SEED, sources["join.hepta"])
    bundle = (sources["entry.hepta.inc"] + selected["assembly_core_frontend"]
              + sources["policy.hepta.inc"])
    require(digest(bundle) == BUNDLE, "front end bundle")
    source = call(joiner, JOINER, bundle)
    require(digest(source) == PROGRAM and assemble_program(source).sha256 == PROGRAM_CORE,
            "composed source or checked Core")
    if test:
        for pos in (0, len(bundle) // 2, len(bundle) - 1):
            changed = bytearray(bundle)
            changed[pos] ^= 1
            call(joiner, JOINER, bytes(changed), refusal=True)
        call(joiner, JOINER, bundle[:-1], refusal=True)
        call(joiner, JOINER, bundle + b"\n", refusal=True)
    front = call(seed, old.SEED, source)
    require(digest(front) == FRONT, "wrong compiled front end")
    pins = {**verifier.FLAT, **verifier.EXTRA, **old.IMAGES}
    images = {}
    for key in ("adapter", "exec_packer", *verifier.COMPONENTS):
        image = call(seed, old.SEED, selected[key])
        require(digest(image) == pins[key], "wrong compiled component " + key)
        images[key] = image

    def wrap(code, pin):
        frame = struct.pack("<QQ", FILTER, len(code)) + code
        image = call(images["adapter"], pins["adapter"], frame)
        require(digest(image) == pin, "wrong executable adapter output")
        check_filter(code, image)
        return image

    packer = wrap(images["exec_packer"], old.PROGRAMS["exec_packer"])
    probe = wrap(front, PROBE)
    admit = wrap(images["core_admission"], ADMISSION)
    parts = [front, *(images[key] for key in verifier.COMPONENTS)]
    frame = struct.pack("<6Q", PIPE, *map(len, parts), 2) + b"".join(parts)
    compiler = call(packer, old.PROGRAMS["exec_packer"], frame)
    require(digest(compiler) == COMPILER, "wrong pipeline")
    check_layout(parts, compiler)
    record = {"source_frames_sha256": digest(compact(trace)), "seed_sha256": old.SEED,
              "composer_sha256": n.COMPOSER, "joiner_sha256": JOINER, "bundle_sha256": BUNDLE,
              "frontend_source_sha256": PROGRAM, "frontend_core_sha256": PROGRAM_CORE,
              "frontend_sha256": FRONT, "probe_sha256": PROBE, "admission_sha256": ADMISSION,
              "components_sha256": {key: digest(image) for key, image in images.items()},
              "packer_sha256": old.PROGRAMS["exec_packer"], "compiler_sha256": COMPILER,
              "compiler_bytes": len(compiler)}
    return (compiler, probe, admit), record


def reference_wire(combined):
    """Serialize this one-block profile independently in HIA parser field order."""
    def fields(item, names):
        keys = names.split()
        require(sorted(item) == sorted(keys), "unexpected Core fields")
        return {k: item[k] for k in keys}

    entry, leaf = combined["functions"]
    record = fields(leaf, "name params returns effects entry blocks")
    block, = record["blocks"]
    ordered = fields(block, "id params ops term")
    ordered["ops"] = [fields(op, "out op args attrs") for op in block["ops"]]
    ordered["term"] = fields(block["term"], "op values")
    record["blocks"] = [ordered]
    prefix = b'{"schema":"hepta.hia.program.v9","module":"selfhost_exec","functions":[' + compact(entry) + b","
    require(len(prefix) == 2554, "changed invocation prefix")
    return prefix + json.dumps(record, separators=(",", ":")).encode() + b"]}"


def compile_one(call, programs, raw, wrapper):
    from hepta.hia_agent_assembly import assemble_program
    from tools.qualify_hia_selfhost_cli import inspect_executable
    compiler, probe, admission = programs
    # The candidate consumes the original text, with no host-generated entry point or Core.
    image = call(compiler, COMPILER, raw)
    inspect_executable(image)
    # Independent checks on the already emitted product and the intermediate data.
    wire = call(probe, PROBE, raw)
    require(call(admission, ADMISSION, wire) == b"", "admission response")
    original = assemble_program(raw)
    control = assemble_program(wrapper + raw.split(b"\n", 1)[1])
    combined = control.as_dict()
    require(wire == reference_wire(combined) and compact(json.loads(wire)) == compact(combined)
            and combined["functions"][1:] == original.as_dict()["functions"],
            "changed function or wrapper")
    row = [digest(raw), original.sha256, digest(wire), control.sha256, digest(image), len(image)]
    return row, image, original, combined


def interpreter(program):
    from hepta.hia_program import execute_program
    out = bytearray()
    for x in range(256):
        result = execute_program(program, "transform", [x])
        require(result["status"] == "returned" and len(result["values"]) == 1
                and type(result["values"][0]) is int, "Core interpreter refusal")
        out.append(result["values"][0])
    return bytes(out)


def independent_examples():
    def chain(x):
        y = 73
        for _ in range(5):
            y = (((y * x - x) ^ x) + x) % 256
        return ((y * x - x) ^ x) % 256

    return {
        "identity": lambda x: x, "add_97": lambda x: (x + 97) % 256,
        "add_98": lambda x: (x + 98) % 256, "complement": lambda x: 255 - x,
        "half_mask": lambda x: 160 + x % 16, "parabola": lambda x: x * (x - 13) % 256,
        "square": lambda x: x ** 2 % 256, "affine_xor": lambda x: ((17 * x) ^ (x + 75)) % 256,
        "outside": lambda x: x if 33 <= x <= 126 else 46,
        "inside": lambda x: bytes([x]).lower()[0], "replace_zero": lambda x: x or 255,
        "swap255": lambda x: x if x != 255 else 0, "bool_const": lambda x: (x - 5) % 256,
        "name_limit": lambda x: x ^ 71, "max_chain": chain,
        "toggle_case": lambda x: bytes([x]).swapcase()[0], "clip": lambda x: min(170, max(x, 80)),
        "mix": lambda x: (((x ^ 195) * 7 + x % 8) ^ x) % 256,
    }


def controls(examples):
    raw = examples["add_97"]
    identity = examples["identity"]
    header, end = identity.split(b"  ret")
    def body(*lines):
        return header + b"".join(b"  " + line + b"\n" for line in lines) + b"  ret" + end
    chain = examples["max_chain"]
    profile = {
        "wrong_module": raw.replace(b"byte_map", b"some_map"),
        "extra_function": identity + raw.split(b"\n", 1)[1],
        "effect": raw.replace(b"effects()", b"effects(read)"),
        "arity_four": body(b"y:u8 = bit.xor(x,x,x,x)"),
        "unknown_op": body(b"y:u8 = opaque(x)"),
        "other_width": body(b'y:u16 = const() {"value":0}'),
        "negative": raw.replace(b":97}", b":-1}"),
        "overflow": raw.replace(b":97}", b":256}"),
        "leading_zero": raw.replace(b":97}", b":01}"),
        "float": raw.replace(b":97}", b":0.5}"),
        "bad_bool": body(b'y:bool = const() {"value":True}'),
        "unclosed": raw[:-1],
        "null": raw.replace(b"x,n", b"x,\x00"),
        "trailing": raw + b"\n",
        "forbidden_call": body(b'y:u8 = call(x) {"function":"transform"}'),
        "buffer": body(b"y:u8 = buffer.load(x,x)"),
        "indirect_control": body(b"jump start(x)"),
        "unapproved_arithmetic": body(b"y:u8 = int.div(x,x)"),
        "oversize": identity.ljust(4097, b" "),
        "too_many_ops": chain.replace(b"  ret(a23)", b"  a24:u8 = bit.not(a23)\n  ret(a24)"),
        "long_name": body(b"a" * 25 + b":u8 = bit.not(x)"),
        "invalid_name": body(b"1a:u8 = bit.not(x)"),
        "missing_ret": header + b"end\n",
        "bad_comma": raw.replace(b"x,n", b"x, n"),
        "extra_attribute": raw.replace(b":97}", b':97,"mode":"wrap"}'),
    }
    typed = {
        "undefined_value": raw.replace(b"(x,n)", b"(x,u)"),
        "duplicate_name": raw.replace(b"y:u8", b"n:u8").replace(b"ret(y)", b"ret(n)"),
        "result_type": body(b"y:bool = bit.not(x)"),
        "type_of_argument": body(b"y:bool = bool.not(x)"),
        "type_of_return": body(b"y:bool = compare.eq(x,x)").replace(b"ret(x)", b"ret(y)"),
        "too_few": body(b"y:u8 = int.add.wrap(x)"),
        "too_many": body(b"y:u8 = bit.not(x,x)"),
        "bool_in_u8": body(b'y:u8 = const() {"value":true}'),
        "u8_in_bool": body(b'y:bool = const() {"value":1}'),
        "undefined_return": identity.replace(b"ret(x)", b"ret(y)"),
        "duplicate_argument": body(b"x:u8 = bit.not(x)"),
        "wrong_select": body(b"y:u8 = select(x,x,x)"),
    }
    return profile, typed


def negatives(call, programs, examples):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import HIAProgramRejected
    compiler, probe, admission = programs
    profile, typed = controls(examples)
    for raw in profile.values():
        call(probe, PROBE, raw, refusal=True)
        call(compiler, COMPILER, raw, refusal=True)
    for raw in typed.values():
        wire = call(probe, PROBE, raw)
        require(bool(wire), "expected untyped wire")
        call(admission, ADMISSION, wire, refusal=True)
        call(compiler, COMPILER, raw, refusal=True)
        try:
            assemble_program(raw)
        except HIAProgramRejected:
            continue
        raise ValueError("independent Core accepted a negative example")
    return {"front_end": {k: digest(v) for k, v in profile.items()},
            "core": {k: digest(v) for k, v in typed.items()}}


def qualify(call, programs, wrapper, seed, old):
    from hepta.hia_agent_assembly import render_assembly
    examples = corpus()
    independent = independent_examples()
    require(independent.keys() == examples.keys(), "missing independent implementations")
    matrix, images, runs = {}, {}, {}
    for key, raw in examples.items():
        row, image, original, combined = compile_one(call, programs, raw, wrapper)
        # Reference route only. The existing seed receives normalized, wrapped reference text.
        control = call(seed, old.SEED, render_assembly(combined).encode())
        require(image == control, "different ELF from reference " + key)
        expect = bytes(map(independent[key], range(256)))
        require(interpreter(original) == expect, "Core semantics mismatch " + key)
        matrix[key] = row
        images[key] = image
    require(digest(compact(matrix)) == MATRIX, "unapproved complete source/Core/ELF matrix")
    refusals = negatives(call, programs, examples)
    # Only the fixed, reviewed matrix may reach the native observation step.
    domain = bytes(range(256))
    for key, image in images.items():
        expect = bytes(map(independent[key], domain))
        pin = matrix[key][4]
        direct = call(image, pin, domain)
        reverse = call(image, pin, domain[::-1])
        require(direct == expect and reverse == expect[::-1], "native mismatch " + key)
        call(image, pin, domain[:-1], refusal=True)
        call(image, pin, domain + b"\0", refusal=True)
        runs[key] = [digest(direct), digest(reverse)]
    require(examples == corpus(), "examples changed")
    return {"corpus_sha256": CORPUS, "matrix_sha256": MATRIX,
            "matrix_columns": ["source_sha256", "core_sha256", "wire_sha256",
                               "wrapped_core_sha256", "elf_sha256", "elf_bytes"],
            "matrix": matrix, "outputs_forward_reverse_sha256": runs,
            "distinct_elf_count": len(set(images.values())),
            "distinct_outputs": len({value[0] for value in runs.values()}),
            "programs": len(images), "different_elf_sizes": len(set(map(len, images.values()))),
            "domain_pairs": len(images) * 256, "native_values_checked": len(images) * 512,
            "refused": refusals, "wrong_lengths": 2 * len(images), "join_refusals": 5}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=HERE.parents[2])
    parser.add_argument("--seed", type=Path, required=True)
    parser.add_argument("--approve-compiler-selftest", action="store_true", required=True)
    parser.add_argument("--check-stdin", action="store_true",
                        help="Compile one bounded byte_map from stdin. Return digests only. Never run its ELF.")
    args = parser.parse_args()
    os.umask(0o077)
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use -I -B")
    require(not any(key.startswith("HEPTA_") for key in os.environ), "clear HEPTA_* for independent checks")
    raw = None
    if args.check_stdin:
        raw = sys.stdin.buffer.read(4097)
        require(119 <= len(raw) <= 4096, "expected one bounded byte_map")
    root = args.root.resolve(strict=True)
    upstream = root / "experiments/hia_worker_public_f0/native_source"
    require(digest((upstream / "native.py").read_bytes()) == NATIVE, "changed native-source driver")
    sys.path.insert(0, str(upstream))
    import native as n
    require(n.HERE == upstream, "wrong upstream driver")
    old, verifier, prior = n.setup(root)
    from hepta.hia_program_selfhost import _read
    require(args.seed.resolve(strict=True) == args.seed, "need canonical absolute retained seed")
    original = _read(args.seed, 1 << 20)
    old.validate_seed(original.raw, root)
    driver = digest(Path(__file__).read_bytes())
    roster = n.materials(root, verifier)
    sources = inputs()
    composer = (upstream / "compose.hepta").read_bytes()
    require(digest(composer) == n.SOURCES["compose.hepta"], "changed native composer")
    with tempfile.TemporaryDirectory(prefix="hia-byte-map-") as work:
        def call(*args, **kwargs):
            return n.call(work, *args, **kwargs)

        programs, chain = bootstrap(work, call, n, old, verifier, prior, original.raw, roster,
                                    sources, composer, test=not args.check_stdin)
        result = {"status": "PASS", "driver_sha256": driver, "native_driver_sha256": NATIVE,
                  "host_orchestration": True, "whole_language": False, "semantic_proof": False,
                  "release_qualified": False, "execution_authority": False,
                  "inputs": SOURCES, "bootstrap": chain}
        if args.check_stdin:
            row, _, checked, _ = compile_one(call, programs, raw, sources["loop.hepta.inc"])
            result.update(schema="hia.public-f0.byte-map-check.v1", target_executed=False,
                          source_sha256=row[0], core_sha256=row[1], wire_sha256=row[2],
                          wrapped_core_sha256=row[3], elf_sha256=row[4], elf_bytes=row[5],
                          vm_domain_sha256=digest(interpreter(checked)))
        else:
            evidence = qualify(call, programs, sources["loop.hepta.inc"], original.raw, old)
            result.update(schema="hia.public-f0.byte-functions.v1", qualification=evidence)
    require(roster == n.materials(root, verifier) and sources == inputs()
            and original == _read(args.seed, 1 << 20) and driver == digest(Path(__file__).read_bytes())
            and composer == (upstream / "compose.hepta").read_bytes()
            and digest((upstream / "native.py").read_bytes()) == NATIVE, "changed bootstrap materials")
    print(compact(result).decode())


if __name__ == "__main__":
    try:
        main()
    except ValueError as exc:
        print("qualification rejected - " + str(exc), file=sys.stderr)
        raise SystemExit(2)
