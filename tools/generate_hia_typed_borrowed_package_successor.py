"""Bind the exact typed/borrowed package sources while native production is pending.

This author never writes a native contract and cannot seal native qualification.
The finite relation domain is declared by the reader, not inferred from whatever
checkout-only observers happen to have changed since the predecessor commit.
"""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools import hia_typed_borrowed_package_successor as successor
from tools.generate_hia_f7_package_successor import relation
from tests.hia_current_caller_input_profile import Capture


def git_bytes(name):
    return subprocess.check_output(
        ["git", "--no-replace-objects", "show", successor.BASE_COMMIT + ":" + name],
        cwd=ROOT, timeout=30)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--register", action="store_true")
    args = parser.parse_args()
    previous = {}

    def old(name):
        if name not in previous:
            previous[name] = git_bytes(name)
        return previous[name]

    successor.previous.profile(old)
    expected = successor.compose_registration(old)
    expected[successor.CLASSIFIER] = successor.compose_classifier(old(successor.CLASSIFIER))
    actual = {name: (ROOT / name).read_bytes() for name in expected}
    successor.require(actual == expected or all(actual[name] == old(name) for name in actual),
                      "typed/borrowed registration found mixed or unreviewed source edits")
    if args.register:
        for name, raw in expected.items():
            if actual[name] != raw:
                (ROOT / name).write_bytes(raw)
    else:
        successor.require(actual == expected, "typed/borrowed source registration is pending")

    capture = Capture(ROOT)
    rows = {name: relation(name, old(name), capture.read(name))
            for name in successor.RELATION_PATHS}

    def retained(name):
        raw = capture.read(name)
        return successor.roundtrip(raw, rows[name]) if name in rows else raw

    successor.previous.profile(retained)
    selected = {
        "schema": successor.SCHEMA, "status": successor.STATUS,
        "base_commit": successor.BASE_COMMIT,
        "predecessor_profile": {"path": successor.previous.PROFILE, **successor.previous.PROFILE_PIN},
        "additional_sdist_support": list(successor.ADDITIONAL_SUPPORT),
        "source_relations": rows,
        "support_source_pins": {name: successor.pin(capture.read(name))
            for name in successor.ADDITIONAL_SUPPORT if name not in (successor.SELF, successor.PROFILE)},
        "native_state": successor.native_state(capture.read, retained),
        "package_only_hia_sources": list(successor.DEVELOPMENT_ADDITIONS),
        "checkout_only_sources_read": [],
        "physical_capture_rewritten": False, "native_execution_claimed": False,
        "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
    }
    successor.require(not set(capture.rows).intersection(successor.CHECKOUT_ONLY),
                      "checkout-only observer leaked into pending package capture")
    raw = successor.canonical(selected)
    helper = capture.read(successor.SELF)
    rendered, count = re.subn(rb"(?m)^PROFILE_PIN = [^\n]+$",
        ("PROFILE_PIN = " + repr(successor.pin(raw))).encode(), helper)
    successor.require(count == 1, "one complete typed/borrowed profile binding required")
    capture.verify()
    if args.register:
        (ROOT / successor.PROFILE).write_bytes(raw)
        (ROOT / successor.SELF).write_bytes(rendered)
    else:
        successor.require((ROOT / successor.PROFILE).read_bytes() == raw and helper == rendered,
                          "pending typed/borrowed source profile is not reproducible")
    print(json.dumps({"status": successor.STATUS, "relations": len(rows),
        "additional_support": len(successor.ADDITIONAL_SUPPORT),
        "native_authority_count": 1924, "cold_source_count": 1923,
        "physical_sources": len(capture.rows), "native_contract_written": False,
        "native_execution_claimed": False, "whole_cold_qualified": False,
        "whole_native_delivery_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
