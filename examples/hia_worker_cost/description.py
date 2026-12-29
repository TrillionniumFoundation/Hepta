"""Measure actual selected JSON descriptions and a comparison on the same installation.

No Worker journal or target code is run. Timed calls do not include invocation
profiling. A separate pair of calls counts returned Worker source snapshots.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from read_snapshots import admit, digest, measure, profile, require


def reference(producer, paired):
    """Model whichever implementation is absent in the selected checkout."""
    selected = producer.json_composition

    def check():
        require(selected is producer.json_composition
                and selected.core_selection is producer.composition
                and selected.module_selection is producer.module_selection,
                "private JSON composition child selection changed")
        producer.check_selection()

    check()
    value = profile.module.SelfhostProducer.description(producer)
    module = producer.module_selection._identity_fields()
    core = producer.composition._identity_fields(module)
    value.update(module_installation=module, native_core_installation=core)
    if paired:
        value["native_json_installation"] = deepcopy({
            "schema": profile.SCHEMA, "profile": profile.PROFILE,
            "manifest_sha256": selected.sha256,
            "source_map_sha256": selected.value["source_map_sha256"],
            "qualification": "development", "scope": profile.scope(),
            "native_core_installation": core,
            "private_json_owner_descriptor_sha256":
                selected.value["files"]["private-json-owners.json"]["sha256"],
            "owner_binding": selected.owner_identities(),
        })
        check()
    else:
        check()
        value["native_json_installation"] = selected.identity()
    return value


def count_reads(call, snapshots, check):
    code = profile.module._read.__code__
    sources = {x.path for x in snapshots}
    counts = {"snapshots": 0, "bytes": 0}

    def count(frame, event, result):
        if (event == "return" and frame.f_code is code and result is not None
                and result.path in sources):
            counts["snapshots"] += 1
            counts["bytes"] += len(result.raw)

    require(sys.getprofile() is None, "standalone interpreter required")
    sys.setprofile(count)
    try:
        value = call()
    finally:
        sys.setprofile(None)
    check(value)
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cold", required=True, type=Path)
    parser.add_argument("--cold-pin", required=True)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--manifest-pin", required=True)
    args = parser.parse_args()
    evidence, snapshots = admit(args.cold, args.cold_pin)
    selected = profile.module_compiler_v9_generation_json_scope
    with selected(args.manifest.resolve(strict=True), args.manifest_pin) as p:
        require(p.module_selection.checkout["head"] == evidence["head"], "checkout differs")
        baseline = p.module_selection.baseline
        require(baseline.value["files"]["cold-report.json"]["sha256"] == args.cold_pin
                and baseline.value["files"]["cold-compiler.image.bin"]["sha256"]
                == evidence["b3_sha256"], "M0 cold report or B3 differs")
        evidence["manifest_sha256"] = args.manifest_pin
        evidence["description_script_sha256"] = digest(Path(__file__).read_bytes())
        expected = profile.wire(p.description())

        def check(value):
            require(profile.wire(value) == expected, "canonical description bytes differ")

        paired = hasattr(p.json_composition, "_identity_fields")
        calls = {
            "nested": (lambda: reference(p, False)) if paired else p.description,
            "paired": p.description if paired else (lambda: reference(p, True)),
        }
        evidence["actual_public_method"] = "paired" if paired else "nested"
        evidence["description_sha256"] = digest(expected)
        evidence["timings"] = measure(calls, 4, check)
        evidence["untimed_source_reads"] = {
            k: count_reads(call, snapshots, check) for k, call in calls.items()
        }
    require(profile.module.capture_sources()[1] == snapshots, "source roster changed")
    print(json.dumps(evidence, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
