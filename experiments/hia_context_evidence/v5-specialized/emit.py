"""Generate only the four fixed ET_REL objects, or replay and compare. No target execution."""

import argparse
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from frozen import old, sources, dump, guard, sha, old_files  # noqa: E402

COMMIT, INTERFACES = old.COMMIT, old.INTERFACES

TREE = "d575e448f791cbcc9763efabc61051bbc4a50575"
INVENTORY = "a3bf4a400aa24c16c18a28a8d0a6bc3b28d27b84a433bc065cdf0754c38e81de"
HELPER = "24d88246cac15b63ec93203cf8789742cd801f7dc12c335aba81becddbbd1a87"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path, required=True)
    parser.add_argument("--emit", action="store_true")
    args = parser.parse_args()
    root = args.checkout.resolve(strict=True)
    guard(
        __debug__
        and sys.flags.isolated
        and sys.flags.no_site
        and sys.dont_write_bytecode,
        "use -I -S -B",
    )
    guard(
        not any(v and k.startswith(("HIA_", "HEPTA_")) for k, v in os.environ.items()),
        "selectors",
    )
    sys.pycache_prefix = os.devnull
    for key in list(os.environ):
        if key.startswith("GIT_"):
            del os.environ[key]
    os.environ.update(
        GIT_OPTIONAL_LOCKS="0",
        GIT_NO_LAZY_FETCH="1",
        GIT_ALLOW_PROTOCOL="",
        GIT_NO_REPLACE_OBJECTS="1",
        LC_ALL="C",
    )
    files = old_files
    helper = root / "tools/hia_core_source_identity.py"
    guard(
        helper.resolve() == helper and sha(helper.read_bytes()) == HELPER,
        "identity helper",
    )
    state = runpy.run_path(str(helper))["_source_state"]

    def check():
        s = state()
        listing = json.dumps(
            s["files"], sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode()
        guard(
            s["head"] == COMMIT
            and s["tree"] == TREE
            and not s["status"]
            and len(s["files"]) == 4611
            and sha(listing) == INVENTORY,
            "checkout",
        )

    check()
    sys.path.insert(0, str(root))
    from tools import hia_plan_text as tool

    guard(Path(tool.__file__) == root / "tools/hia_plan_text.py", "tool")
    try:
        tool.identity(sources["LOOP"].replace(b"effects(trap)", b"effects()"))
    except ValueError as exc:
        guard("E_HIA_EFFECT" in str(exc), "unexpected effect diagnostic")
    else:
        guard(False, "undeclared trap accepted")
    place = {
        "FOLD4": {
            "k": "r8",
            "total": "r9",
            "j": "r8",
            "sum": "r9",
            "more": "r8",
            "r": "r8",
            "base": "r9",
        },
        "FLOW": {"x": "r8", "step": "r9", "twice": "r8"},
        "LOOP": {
            "n": "r8",
            "wide": "r9",
            "next": "r8",
            "half": "r8",
            "limit": "r9",
            "out": "r8",
        },
    }
    objects = {}
    outputs = {}
    for case, name in INTERFACES.items():
        original = files["cases/" + case + "/source.hepta"]
        orig_program, _ = tool.identity(original)
        for method in ["base", "changed"]:
            op = files[f"cases/{case}/{method}.plan"]
            guard(
                tool.build(original, op)[0] == files[f"cases/{case}/{method}.o"],
                "original",
            )
        for method in ("pure", "special"):
            kind = "FOLD4" if case == "LOOP" and method == "pure" else case
            source = sources[kind]
            program, _ = tool.identity(source)
            guard(orig_program.sha256 != program.sha256, "Core expected to change")
            plan = tool.template(source)
            if not (case == "FLOW" and method == "pure"):
                plan = (
                    plan.replace(b"movabs", b"mov32_if_exact")
                    .replace(b"imm32", b"imm8_if_exact")
                    .replace(b"select branch", b"select cmov_scalar")
                )
                for value, reg in place[kind].items():
                    before = f"place {value} stack".encode()
                    guard(plan.count(before) == 1, "placement")
                    plan = plan.replace(before, f"place {value} {reg}".encode())
            obj, report = tool.build(source, plan)
            if case == "FLOW" and method == "pure":
                guard(
                    tool.emit_program_machine(program).object_bytes == obj,
                    "default mismatch",
                )
            guard(report["canonical_object_bytes_equal"], "machine emission replay")
            outputs[case + "." + method + ".o"] = obj
            outputs[case + "." + method + ".plan"] = plan
            text = old.text_section(obj, 1)[1]
            objects[method + "_" + name] = {
                "original_core": orig_program.sha256,
                "rewritten_core": program.sha256,
                "source": sha(source),
                "plan": sha(plan),
                "text_bytes": len(text),
                "object": sha(obj),
                "machine_plan_sha256": report["mapping"]["machine_plan_sha256"],
            }
    check()
    for filename, blob in outputs.items():
        target = HERE / "cases" / filename
        if args.emit:
            with target.open("xb") as f:
                f.write(blob)
        else:
            guard(target.read_bytes() == blob, "different regeneration")
    print(
        dump(
            {
                "commit": COMMIT,
                "inventory": INVENTORY,
                "tree": TREE,
                "objects": objects,
                "omitted_trap_control": "E_HIA_EFFECT",
            }
        ),
        end="",
    )


if __name__ == "__main__":
    main()
