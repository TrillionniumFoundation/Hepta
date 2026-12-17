#!/usr/bin/env python3
"""Generate one explicit installed Agent wire contract and its fixed profile.

The ordinary source build defaults to agent-extended-v1. Native-default release
builders must explicitly request native-c703-v1 before capturing source inputs.
This switch is a build input, never a Worker flag, tool field or environment key.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[1]
PROFILES = {
    "agent-extended-v1": (
        "generate_hia_agent_native_contract_extended.py",
        "8e361973661b31913d3b87654e011b156cdd8f03c69d45599be96c075f760aab",
    ),
    "native-c703-v1": (
        "generate_hia_agent_native_contract_c703.py",
        "ed63a83ce3e177018e7fba1a442a1cd31c2edb9b7f0b47ebe5ea18c4ccfa6974",
    ),
}


def _require_uncaptured_process():
    if "hepta.hia_agent_contract_profile" in sys.modules:
        raise ValueError("contract generation requires a fresh authoring process before Agent capture")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contract-profile", choices=tuple(PROFILES),
                        default="agent-extended-v1")
    parser.add_argument("--runtime-checkout", type=Path)
    args = parser.parse_args(argv)
    _require_uncaptured_process()
    filename, expected = PROFILES[args.contract_profile]
    program = ROOT / "tools" / filename
    original_argv = sys.argv
    try:
        sys.argv = [str(program)]
        if args.runtime_checkout is not None:
            sys.argv += ["--runtime-checkout", str(args.runtime_checkout)]
        runpy.run_path(str(program), run_name="__main__")
    finally:
        sys.argv = original_argv
    _require_uncaptured_process()
    catalogue = (ROOT / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes()
    if sha256(catalogue).hexdigest() != expected:
        raise ValueError("generated catalogue differs from its closed contract profile")
    profile = {
        "schema": "hepta.hia.agent.installed-contract-profile.v1",
        "profile": args.contract_profile,
        "catalog_sha256": expected,
    }
    encoded = (json.dumps(profile, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":")) + "\n").encode("utf-8")
    (ROOT / "docs/HIA_AGENT_NATIVE_CONTRACT_PROFILE.json").write_bytes(encoded)
    print(json.dumps({"installed_contract_profile": args.contract_profile,
                      "catalog_sha256": expected,
                      "profile_sha256": sha256(encoded).hexdigest(),
                      "runtime_qualification_transferred": False}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
