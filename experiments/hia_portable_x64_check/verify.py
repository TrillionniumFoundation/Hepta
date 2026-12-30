"""Verify supplied source, x64 object and matching final image. No emitter calls."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import z3

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiments.hia_portable_x64_check.machine import Rejected, interpret, require
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_safe_core_elf import SafeCoreELFRejected, _ELF
from hepta.hia_safe_core_leaf_elf import _bind_zero_import_scalar_artifact
from tools.qualify_hia_macos_arm64_scalar import fixtures


def digest(data):
    return sha256(data).hexdigest()


def corpus():
    rows = fixtures()
    encoded = json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()
    require(digest(encoded) == "8a294d4c31712be038a910896b4e53836df2db284ec88a81660410a8592b7f8c",
            "portable corpus drift")
    return rows


def reference(fn, arguments):
    """Evaluate the exact checked single-block Core function at its declared width."""
    width = {"u8": 8, "u32": 32, "u64": 64}[fn["returns"][0]]
    values = {p["name"]: z3.Extract(width - 1, 0, x) for p, x in zip(fn["params"], arguments)}
    block, = fn["blocks"]
    for ins in block["ops"]:
        dest, = ins["out"]
        kind = ins["op"]
        if kind == "const":
            value = z3.BitVecVal(ins["attrs"]["value"], width)
        else:
            left, right = (values[k] for k in ins["args"])
            if kind == "int.add.wrap":
                value = left + right
            elif kind == "int.sub.wrap":
                value = left - right
            elif kind == "int.mul.wrap":
                value = left * right
            else:
                raise Rejected("operation outside reference profile")
        values[dest["name"]] = value
    result, = block["term"]["values"]
    return z3.ZeroExt(64 - width, values[result])


def compare(row, raw, obj, image):
    # Accept only a member of the frozen workload, even for the in-memory API.
    name = row["name"]
    frozen = next((f for f in corpus() if f["name"] == name), None)
    require(frozen is not None, "unknown fixture")
    checked = assemble_program(raw)
    doc = checked.as_dict()
    require(doc == dict(frozen["document"], exports=[name]), "source fixture mismatch")
    bound = _bind_zero_import_scalar_artifact(
        obj, image, name, layout="experiment.portable-x64.scalar.v1", internal_prefix=True)
    fn, = doc["functions"]
    args, actual, stack = interpret(bound["text"], bound["entry"], len(fn["params"]))
    expected = reference(fn, args)
    details = {"name": name, "type": frozen["type"], "arity": len(args),
               "source_sha256": digest(raw), "core_sha256": checked.sha256,
               "binding": bound["binding"], "text_bytes": len(bound["text"]),
               "stack_bytes_below_entry_rsp": stack}
    return details, args, actual, expected, frozen["cases"]


def query(args, actual, expected, *, witness=None):
    require(z3.get_version_string() == "4.15.4", "expected Z3 4.15.4")
    # All bits of every entry register and the stack probe are unconstrained.
    solver = z3.SolverFor("QF_BV")
    solver.set(timeout=30000)
    solver.add(actual != expected)
    if witness is not None:
        require(len(args) == len(witness), "witness arity")
        solver.add(*(x == val for x, val in zip(args, witness)))
    smt = ("(set-logic QF_BV)\n" + solver.sexpr() + "(check-sat)\n").encode()
    outcome = solver.check()
    require(outcome in (z3.sat, z3.unsat), "unknown or timed out")
    report = {"counterexample": str(outcome), "query_sha256": digest(smt)}
    if outcome == z3.sat:
        model = solver.model()
        def number(expr):
            return model.eval(expr, model_completion=True).as_long()
        report.update(arguments=[number(x) for x in args], actual=number(actual),
                      expected=number(expected))
    return report, smt


def check_bytes(row, raw, obj, image, *, queries=None):
    details, args, actual, expected, cases = compare(row, raw, obj, image)
    proof, smt = query(args, actual, expected)
    require(proof["counterexample"] == "unsat", str(proof))
    for case in cases:
        subst = [(x, z3.BitVecVal(v, 64)) for x, v in zip(args, case["arguments"])]
        value = z3.simplify(z3.substitute(actual, *subst))
        require(z3.is_bv_value(value) and value.as_long() == case["expected"], "fixture result")
    if queries is not None:
        (queries / (row["name"] + ".unsat.smt2")).write_bytes(smt)
    return dict(details, **proof, cases=len(cases))


def change(data, kind, original, replacement):
    section = _ELF(data, kind).section(".text")
    old, new = bytes.fromhex(original), bytes.fromhex(replacement)
    require(len(old) == len(new) and section["data"].count(old) == 1, "control encoding")
    pos = section["offset"] + section["data"].index(old)
    return data[:pos] + new + data[pos + len(old):]


# Both artifacts are edited identically for the semantic controls. All still bind.
SEMANTIC = (
    ("u8_added", "48 25 ff000000 48 89 85 b0", "48 25 fe000000 48 89 85 b0", [1]),
    ("u32_multiplied", "48 b9 03", "48 b9 02", [0]),
    ("u64_subtracted", "48 29 c8", "48 01 c8", [0]),
    ("six_u64", "4c 89 c8", "4c 89 c0", [1, 2, 3, 4, 5, 6]),
    ("constant_u64", "48 b8 10", "48 b8 11", []),
)
STRUCTURAL = (
    ("u32_added", "0f af c1", "0f af c2", "unsupported arithmetic"),
    ("u32_added", "e8 5a ff ff ff", "e8 5b ff ff ff", "call target"),
    ("u32_added", "48 89 85 e0", "48 89 85 f8", "result pointer overwrite"),
    ("u32_added", "48 89 85 b0", "48 89 85 a8", "stack slot"),
    ("u32_added", "48 8b 85 c0 ff ff ff 89", "48 8b 85 b0 ff ff ff 89", "result reload"),
    ("u64_added", "48 8b 85 e0", "48 8b 85 d0", "uninitialized rax source"),
    ("six_u64", "48 8b 87 50", "48 8b 87 58", "input offset"),
)


def controls(products, queries):
    records = []
    for suffix, old, new, witness in SEMANTIC:
        row, raw, obj, so = products["hia_portable_" + suffix]
        _, args, actual, ref, _ = compare(row, raw, change(obj, 1, old, new), change(so, 3, old, new))
        report, smt = query(args, actual, ref, witness=witness)
        require(report["counterexample"] == "sat" and report["actual"] != report["expected"],
                "missed arithmetic change")
        records.append(dict(report, subject=suffix, before=old, after=new))
        if queries is not None:
            (queries / (suffix + ".sat.smt2")).write_bytes(smt)
    for suffix, old, new, reason in STRUCTURAL:
        row, raw, obj, so = products["hia_portable_" + suffix]
        try:
            compare(row, raw, change(obj, 1, old, new), change(so, 3, old, new))
        except Rejected as exc:
            require(str(exc) == reason, "wrong rejection")
        else:
            raise Rejected("missed structural change")
        records.append(dict(subject=suffix, before=old, after=new, rejected=reason))
    row, raw, obj, so = products["hia_portable_constant_u64"]
    try:
        compare(row, raw, obj, change(so, 3, "48 b8 10", "48 b8 11"))
    except SafeCoreELFRejected as exc:
        require("object and final text must match" in str(exc), "wrong ELF rejection")
    else:
        raise Rejected("missed linked-only change")
    records.append({"rejected": "changed final text only"})
    try:
        compare(row, raw.replace(b"18364758544493064720", b"18364758544493064721"), obj, so)
    except Rejected as exc:
        require(str(exc) == "source fixture mismatch", "wrong source rejection")
    else:
        raise Rejected("missed source change")
    records.append({"rejected": "changed source only"})
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("products", type=Path)
    parser.add_argument("--queries", type=Path)
    args = parser.parse_args()
    if args.queries:
        args.queries.mkdir(mode=0o700)
    products = {}
    images = []
    for row in corpus():
        def read(ext):
            path = args.products / (row["name"] + ext)
            require(path.is_file() and not path.is_symlink() and path.stat().st_size <= 1024 * 1024,
                    "expected ordinary bounded artifact")
            return path.read_bytes()
        values = (row, read(".hepta"), read(".o"), read(".so"))
        products[row["name"]] = values
        images.append(check_bytes(*values, queries=args.queries))
    report = {"schema": "experimental.hia.portable-x64-check.v1", "solver": z3.get_version_string(),
              "scope": "SysV x86-64 return register under the documented machine and stack model",
              "executed": False, "production_admission": False, "images": images,
              "controls": controls(products, args.queries)}
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
