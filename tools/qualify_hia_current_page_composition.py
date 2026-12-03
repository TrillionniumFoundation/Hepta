"""Run the complete original Page component observer on the explicit current paths.

Only the generated table and generated HIA policy paths differ. The original
commands, controls, terminal readback, 120-second work and 3-second cleanup
owners remain byte-for-byte in the retained source.
"""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = "tools/qualify_hia_native_page_composition.py"
ORIGINAL_SHA256 = "2204f0a6650af3682fc862b234077079b72ac4faad891ff40ccf697ac2f92b65"
SELF = "tools/qualify_hia_current_page_composition.py"
_REBINDS = (
    (b"        table = run.capture(generated / table_path)\n",
     b'        table = run.capture(generated / "examples/hia_bootstrap/artifact_page_manifest_current_tables.hiastd")\n'),
    (b'            "source_build_policy.hepta": generated / "examples/hia_bootstrap/source_artifact_page_manifest.hepta",\n',
     b'            "source_build_policy.hepta": generated / "examples/hia_bootstrap/source_artifact_page_manifest_current.hepta",\n'),
)
_EXECUTING = Path(__file__).read_bytes()


def prepare(root=ROOT):
    root = Path(root).resolve(strict=True)
    original = (root / ORIGINAL).read_bytes()
    if sha256(original).hexdigest() != ORIGINAL_SHA256:
        raise ValueError("complete original Page qualifier source differs")
    if (root / SELF).read_bytes() != _EXECUTING:
        raise ValueError("executing current Page qualifier differs")
    prepared = original
    for before, after in _REBINDS:
        if prepared.count(before) != 1 or after in prepared:
            raise ValueError("current Page path rebind is not unique")
        prepared = prepared.replace(before, after)
    inverse = prepared
    for before, after in reversed(_REBINDS):
        if inverse.count(after) != 1:
            raise ValueError("current Page path inverse is not unique")
        inverse = inverse.replace(after, before)
    if inverse != original:
        raise ValueError("current Page qualifier changed outside its two explicit paths")
    return original, prepared


def main():
    original, prepared = prepare()
    namespace = {"__name__": "hia_current_page_original_observer",
                 "__file__": str(ROOT / ORIGINAL)}
    exec(compile(prepared, str(ROOT / ORIGINAL), "exec"), namespace)
    original_qualify = namespace["qualify"]
    def qualify(args):
        result = original_qualify(args)
        after, _ = prepare()
        if after != original:
            raise ValueError("original Page qualifier changed during execution")
        relation = {
            "schema": "hepta.hia.current-page-observer-source-relation.v1",
            "scope": "ORIGINAL_COMPONENT_OBSERVER_WITH_TWO_CURRENT_PROFILE_PATHS",
            "original_sha256": ORIGINAL_SHA256,
            "prepared_sha256": sha256(prepared).hexdigest(),
            "exact_inverse": True,
            "original_work_seconds": 120,
            "original_cleanup_seconds": 3,
            "whole_delivery_qualified": False,
        }
        (args.output / "CURRENT-PAGE-SOURCE-RELATION.json").write_text(
            json.dumps(relation, sort_keys=True, indent=2) + "\n")
        return result
    namespace["qualify"] = qualify
    namespace["main"]()


if __name__ == "__main__":
    main()
