"""Explicit hosted operator commands. No default Agent or Worker selection."""
from __future__ import annotations

import argparse
import json
import subprocess

from .hia_public_f0 import add_public_f0_commands, public_f0_command
from .hia_pair8_package import PACKAGE_ACTIONS, add_package_commands, package_command


ACTIONS = ("emit-public-f0", "recheck-public-f0", *PACKAGE_ACTIONS)


def add_bootstrap_commands(actions):
    add_public_f0_commands(actions)
    add_package_commands(actions)


def bootstrap_command(args):
    if args.hia_action in PACKAGE_ACTIONS:
        return package_command(args)
    return public_f0_command(args)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="hia --bootstrap", description=__doc__, allow_abbrev=False)
    add_bootstrap_commands(parser.add_subparsers(dest="hia_action", required=True))
    args = parser.parse_args(argv)
    try:
        result = bootstrap_command(args)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        code = "E_HIA_PAIR8_PACKAGE" if args.hia_action in PACKAGE_ACTIONS else "E_HIA_PUBLIC_F0"
        print(json.dumps({"ok": False, "code": code, "message": str(exc)[:1024]}))
        return 2
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0
