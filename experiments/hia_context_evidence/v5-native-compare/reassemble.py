"""Optional clean-checkout cross-check of explicit and implicit HIA plans. No target execution."""

import argparse
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compare import COMMIT, INTERFACES, dump, frozen, guard, mappings, sha  # noqa: E402

TREE = "d575e448f791cbcc9763efabc61051bbc4a50575"
INVENTORY = "a3bf4a400aa24c16c18a28a8d0a6bc3b28d27b84a433bc065cdf0754c38e81de"
HELPER = "24d88246cac15b63ec93203cf8789742cd801f7dc12c335aba81becddbbd1a87"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path, required=True)
    root = parser.parse_args().checkout.resolve(strict=True)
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
    files = frozen()
    maps = mappings(files)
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
    results = {}
    for case, name in INTERFACES.items():
        prefix = "cases/" + case + "/"
        source = files[prefix + "source.hepta"]
        base = files[prefix + "base.o"]
        guard(tool.template(source) == files[prefix + "base.plan"], "template")
        program, _ = tool.identity(source)
        implicit = tool.emit_program_machine(program)
        row = {
            "core_sha256": program.sha256,
            "without_plan_sha256": sha(implicit.object_bytes),
            "without_plan_same_text_as_template": implicit.text_bytes
            == maps["base_" + name][1],
            "without_plan_same_object_as_template": implicit.object_bytes == base,
        }
        for method in ("base", "changed"):
            original = maps[method + "_" + name][0]["identity"]
            obj, report = tool.build(source, files[prefix + method + ".plan"])
            guard(
                obj == files[prefix + method + ".o"]
                and program.sha256 == original["core_sha256"]
                and report["canonical_object_bytes_equal"]
                and report["mapping"]["machine_plan_sha256"]
                == original["machine_plan_sha256"],
                "object replay",
            )
            row[method + "_sha256"] = sha(obj)
        results[case] = row
    check()
    print(
        dump(
            {"commit": COMMIT, "inventory": INVENTORY, "objects": results, "tree": TREE}
        ),
        end="",
    )


if __name__ == "__main__":
    main()
