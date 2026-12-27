"""Run a narrow JSON selector compiled by B3. All inputs are fixed local fixtures."""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
from pathlib import Path
import platform
import struct
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[2])]
import cold_native as cold
from tools.qualify_hia_pair8_matrix import digest, require

FRONT = "examples/hia_bootstrap/assembly_core_frontend.hepta"
FRONT_SOURCE = "645052056e0678a871a88e35fe2423c7ab06530bb4a30e95668e7445fd08fc2e"
FRONT_IMAGE = "bf493b94b0ff3fe54757dd34632185a5675f8901a5d0b630dda67ac82aead323"
SELECTOR_SOURCE = "413af94bc959a9471d42618e776b47d0b8e134c6a797801514337c7dc66d7385"
SELECTOR_CORE = "e2ff3f0c7b8c5a07938732c6cd7d3131b57570a2728cf8bf70feed66ebd83887"
SELECTOR_IMAGE = "2ae34e6cfc1f8524be80b52895a9e54596f3b0d9037507d2c4cd429c65d18429"
SOURCE_BYTES = 117562
IMAGE_BYTES = 156024


def _flat(work, observer, image, source, cap, space, fill):
    cold._pin(observer, cold.OBSERVER_SHA, 1107, "observer")
    if type(image) is bytes and len(image) == 303074:
        cold._pin(image, FRONT_IMAGE, 303074, "assembly frontend")
        require(type(source) is bytes and 0 < len(source) <= 8192
                and (cap, space, fill) == (8192, 65536, 0), "frontend framing differs")
    else:
        cold._pin(image, cold.COMPILER_SHA, 628108, "B3")
        require(type(source) is bytes and (len(source), digest(source)) in
                ((225810, FRONT_SOURCE), (SOURCE_BYTES, SELECTOR_SOURCE))
                and cap == space == cold.LIMIT and fill in (0, 90), "unreviewed compiler input")
    wire = cold.frame(image, source, cap, space, fill)
    child = cold.execute(observer, wire, cwd=work, _sealed_stdin=len(wire) >= 65536)
    raw = child.stdout
    start = 24 + len(source)
    require(child.returncode == 0 and child.stderr == b"" and raw[:8] == b"HIAOBR02"
            and len(raw) == start + cap + space and raw[24:start] == source, "flat ABI response differs")
    size, = struct.unpack_from("<Q", raw, 8)
    require(0 < size <= cap and raw[start+size:start+cap] == b"\xa5" * (cap - size),
            "flat ABI failure or unexpected write")
    return raw[start:start+size]


def build(work, compiler, observer, source, frontend=False):
    cold._pin(compiler, cold.COMPILER_SHA, 628108, "B3")
    if frontend:
        cold._pin(source, FRONT_SOURCE, 225810, "frontend source")
    else:
        cold._pin(source, SELECTOR_SOURCE, SOURCE_BYTES, "selector source")
    first = _flat(work, observer, compiler, source, cold.LIMIT, cold.LIMIT, 0)
    second = _flat(work, observer, compiler, source, cold.LIMIT, cold.LIMIT, 90)
    require(first == second, "B3 scratch dependence")
    if frontend:
        cold._pin(first, FRONT_IMAGE, 303074, "assembly frontend")
    else:
        cold._pin(first, SELECTOR_IMAGE, IMAGE_BYTES, "selector ELF")
        cold.inspect_executable(first)
    return first


def frontend_json(work, observer, frontend, assembly):
    cold._pin(frontend, FRONT_IMAGE, 303074, "assembly frontend")
    return _flat(work, observer, frontend, assembly, 8192, 65536, 0)


def _execute(work, selector, wire, refused=False):
    cold._pin(selector, SELECTOR_IMAGE, IMAGE_BYTES, "selector ELF")
    require(type(wire) is bytes and len(wire) <= cold.LIMIT, "wire outside transport")
    child = cold.execute(selector, wire, cwd=work)
    if refused:
        require(child.returncode == 2 and child.stdout == child.stderr == b"", "missing native refusal")
    else:
        require(child.returncode == 0 and child.stderr == b"" and len(child.stdout) == 2,
                "native selector did not return one descriptor")
    return child.stdout


def select_checked(work, selector, wire, assembly):
    """Use the native descriptor only after rechecking JSON and original assembly."""
    descriptor = _execute(work, selector, wire)
    core, name, independently_derived = cold.request_for(wire)
    original = cold.assemble_program(assembly)
    require(core.canonical_bytes == original.canonical_bytes and core.input_sha256 == original.input_sha256
            and descriptor == independently_derived, "Core or descriptor disagreement")
    return core, name, descriptor


def renamed(op, reverse, names):
    module, fn, entry, x, y, cond, result = names
    first, second = (y, x) if reverse else (x, y)
    return (f"hia-asm.v2 hepta.hia.program.v9 {module}\nexports({fn})\n"
            f"fn {fn}({x}:u32,{y}:u32) -> (u32) effects() entry({entry})\n"
            f"block {entry}(*)\n  {cond}:bool = compare.{op}({x},{y})\n"
            f"  {result}:u32 = select({cond},{first},{second})\n  ret({result})\nend\n").encode()


def cases(base):
    names = [("sample_2", "score", "_entry", "first_0001", "first_0002", "compareFlag", "answer"),
             tuple("z" * 127 + suffix for suffix in "mnopqrs")]
    for r, op in enumerate(cold.RELATIONS):
        for d in (0, 1):
            source = base.replace(b"compare.lt", b"compare." + op.encode())
            if d:
                source = source.replace(b"select(lt,x,y)", b"select(lt,y,x)")
            for i, s in enumerate([source] + [renamed(op, d, n) for n in names]):
                yield i, bytes((r, d)), s


def edited(wire):
    """Mutate the actual unsorted frontend wire, including well-typed out-of-profile graphs."""
    doc = cold._decode(wire)
    fn = ("functions", 0)
    block = fn + ("blocks", 0)
    cmp = block + ("ops", 0)
    sel = block + ("ops", 1)
    changes = [
        ("schema", ("schema",), "hepta.hia.program.v8"),
        ("no-exports", ("exports",), []), ("export-name", ("exports",), ["other"]),
        ("multiple-exports", ("exports",), ["calculate", "calculate"]),
        ("reserved-module", ("module",), "__hia_symbol"), ("empty-name", ("module",), ""),
        ("bad-initial", ("module",), "0x"), ("bad-tail", ("module",), "a-b"),
        ("long-name", ("module",), "a" * 129),
        ("function", fn + ("name",), "callee"), ("return", fn + ("returns",), ["u64"]),
        ("extra-effects", fn + ("effects",), ["read"]), ("entry", fn + ("entry",), "other"),
        ("no-block", fn + ("blocks",), []), ("wrong-block", block + ("id",), "other"),
        ("formal-type", fn + ("params", 1, "type"), "u8"),
        ("block-param", block + ("params", 1, "name"), "x"),
        ("block-type", block + ("params", 1, "type"), "u64"),
        ("compare-op", cmp + ("op",), "compare.xx"), ("signed-op", cmp + ("op",), "compare.slt"),
        ("compare-bool", cmp + ("out", 0, "type"), "u32"),
        ("compare-alias", cmp + ("out", 0, "name"), "x"),
        ("compare-args", cmp + ("args",), ["y", "x"]),
        ("compare-repeat", cmp + ("args",), ["x", "x"]),
        ("compare-attrs", cmp + ("attrs",), {"value": 0}),
        ("select-op", sel + ("op",), "select2"), ("select-type", sel + ("out", 0, "type"), "u8"),
        ("select-duplicate", sel + ("out", 0, "name"), "lt"),
        ("missing-cond", sel + ("args",), ["flag", "x", "y"]),
        ("cond-type", sel + ("args",), ["x", "x", "y"]), ("select-short", sel + ("args",), ["lt", "x"]),
        ("select-repeat", sel + ("args",), ["lt", "y", "y"]),
        ("select-stale", sel + ("args",), ["lt", "x", "missing"]),
        ("select-attrs", sel + ("attrs",), {"mode": "wrap"}),
        ("term", block + ("term", "op"), "jump"),
        ("return-input", block + ("term", "values"), ["x"]),
        ("return-arity", block + ("term", "values"), ["result", "y"])]
    for label, path, value in changes:
        obj = deepcopy(doc)
        field = obj
        for key in path[:-1]:
            field = field[key]
        field[path[-1]] = value
        yield label, json.dumps(obj, separators=(",", ":")).encode()
    for key in ("abort", "_init", "__hia_reserved", "_ITM_deregisterTMCloneTable"):
        yield "reserved-" + key, wire.replace(b'"calculate"', json.dumps(key).encode())
    yield "alias-formals", wire.replace(b'"y"', b'"x"')
    yield "result-redefines-x", wire.replace(b'"result"', b'"x"')
    yield "flag-redefines-y", wire.replace(b'"lt"', b'"y"')
    yield "duplicate-key", wire.replace(b'"args":', b'"args":[],"args":', 1)
    yield "unknown-key", wire.replace(b'"op":', b'"custom":"x","op":', 1)
    yield "escapes", wire.replace(b'"x"', b'"\\u0078"')
    yield "junk", wire + b"false"
    yield "NUL", wire + b"\0"
    yield "non-ascii", wire.replace(b'"selectcost"', b'"\xff"')
    yield "trailing-comma", wire[:-1] + b",}"
    yield "bad-empty-attrs", wire.replace(b'"attrs":{}', b'"attrs":[]', 1)
    yield "over-budget", wire.ljust(8193)
    for pos in range(0, len(wire), 11):
        yield f"prefix-{pos}", wire[:pos]


def out_of_profile(base):
    """Valid v9 syntax which an assembly frontend can translate independently of this profile."""
    for label, before, after in (
            ("compare-swapped", b"compare.lt(x,y)", b"compare.lt(y,x)"),
            ("compare-repeated", b"compare.lt(x,y)", b"compare.lt(y,y)"),
            ("select-repeated", b"select(lt,x,y)", b"select(lt,x,x)"),
            ("select-unknown", b"select(lt,x,y)", b"select(stale,x,y)"),
            ("result-unselected", b"ret(result)", b"ret(y)"),
            ("wrong-export", b"exports(calculate)", b"exports(other)"),
            ("declared-effect", b"effects()", b"effects(read)"),
            ("wrong-block", b"block start(*)", b"block other(x:u32,y:u32)")):
        require(base.count(before) == 1, "negative fixture mismatch")
        yield label, base.replace(before, after)


def run(path, expected):
    require(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64 required")
    cold._standalone()
    sources, inputs, compiler, observer, files = cold._capture(path, expected)
    front = cold._read(cold.ROOT / FRONT, cold.LIMIT)
    src = cold._read(HERE / "pair_selector.hepta", cold.LIMIT)
    script = cold._read(Path(__file__), cold.LIMIT)
    require(digest(front.raw) == sources[FRONT] == FRONT_SOURCE and
            cold.assemble_program(src.raw).sha256 == SELECTOR_CORE, "selector or frontend source drift")
    rows, bad, bad_asm = [], {}, {}
    with TemporaryDirectory(prefix="hia-select-") as tmp:
        work = Path(tmp)
        frontend = build(work, compiler, observer, front.raw, frontend=True)
        selector = build(work, compiler, observer, src.raw)
        sample = None
        for variant, expected_descriptor, assembly in cases(files[cold.BASE]):
            wire = frontend_json(work, observer, frontend, assembly)
            if assembly == files[cold.BASE]:
                sample = wire
            core, name, actual = select_checked(work, selector, wire, assembly)
            require(actual == expected_descriptor, "descriptor differs from generated case")
            pretty = json.dumps(cold._decode(wire), sort_keys=True, indent=1).encode()
            for other in (core.canonical_bytes, pretty):
                checked, other_name, d = select_checked(work, selector, other, assembly)
                require((checked.sha256, other_name, d) == (core.sha256, name, actual),
                        "different key order changed result")
            rows.append({"assembly": digest(assembly), "frontend_json": digest(wire), "core": core.sha256,
                         "variant": variant, "descriptor": actual.hex()})
        require(sample is not None and len(rows) == 36 and len({r["core"] for r in rows}) == 36,
                "incomplete case inventory")
        for label, assembly in out_of_profile(files[cold.BASE]):
            wire = frontend_json(work, observer, frontend, assembly)
            _execute(work, selector, wire, refused=True)
            try:
                cold.request_for(wire)
            except ValueError:
                pass
            else:
                raise ValueError("host request check unexpectedly accepted " + label)
            bad_asm[label] = {"assembly": digest(assembly), "frontend_json": digest(wire)}
        for label, wire in edited(sample):
            require(label not in bad and wire != sample, "duplicate refusal label or unchanged sample")
            _execute(work, selector, wire, refused=True)
            bad[label] = digest(wire)
        padded = sample.ljust(8192)
        _, _, boundary = select_checked(work, selector, padded, files[cold.BASE])
        require(boundary == bytes([2, 0]), "wrong descriptor at size bound")
    cold._standalone()
    require(cold.current_sources() == sources and
            all(cold._read(x.path, len(x.raw)) == x for x in [*inputs, front, src, script]), "input drift")
    return {"schema": "hia.experiment.native-pair-selector.v1", "status": "PASS",
            "host": "Linux x86-64", "cold_sha256": expected, "nested_sha256": digest(inputs[1].raw),
            "cold_helper_sha256": digest(inputs[-1].raw), "source_manifest_sha256": cold._json_sha(sources),
            "script_sha256": digest(script.raw), "compiler_sha256": cold.COMPILER_SHA,
            "observer_sha256": cold.OBSERVER_SHA, "frontend_source_sha256": digest(front.raw),
            "frontend_image_sha256": digest(frontend), "selector_source_sha256": digest(src.raw),
            "selector_core_sha256": SELECTOR_CORE, "selector_image_sha256": digest(selector),
            "selector_image_bytes": len(selector), "compiler_workspace_fills": [0, 90],
            "frontend_calls": len(rows) + len(bad_asm), "canonical_and_pretty_calls": 2 * len(rows),
            "accepted_at_8192": True, "native_acceptances": len(rows) * 3 + 1,
            "native_refusals": len(bad) + len(bad_asm), "refused_sha256": bad,
            "refused_frontend_subjects": bad_asm, "subjects": rows,
            "host_rechecks": True, "native_selector_is_full_core_verifier": False,
            "leaf_encoders_invoked": False, "deployment_authority": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cold", type=Path, required=True)
    parser.add_argument("--cold-sha256", required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.cold, args.cold_sha256), sort_keys=True, indent=2))
