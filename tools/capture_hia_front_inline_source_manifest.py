"""Capture the explicit 1910-file current authority with complete prior custody."""
from pathlib import Path
import argparse
import ast
import json
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import capture_hia_native_source_manifest as original
from tools import capture_hia_reference_word_source_manifest as reference
from tools import hia_front_inline_cold_profile as current

PROFILE = "inline-read-1910"
REFERENCE_CAPTURE_PIN = (3396, "851d008b16584b1539c550af9da581281bfd075b60cb9e18af9386ccb4071470")

def selected_authority_paths(raw, profile):
    current.require(profile == PROFILE, "frontend capture requires explicit authority selection")
    parent = current.inverse_authority(raw)
    current.require(raw == current.compose_authority(parent), "frontend capture requires the complete canonical extension")
    current.require(current.pin(Path(reference.__file__).read_bytes()) == REFERENCE_CAPTURE_PIN,
                    "complete prior guarded reference capture changed")
    old_paths = reference.selected_authority_paths(parent, reference.PROFILE)
    paths = json.loads(raw, object_pairs_hook=original.unique)["paths"]
    current.require(paths == sorted([*old_paths, *current.EXTRA_SOURCES]) and len(paths) == 1910,
                    "frontend source domain differs from the exact extension")
    return paths

def capture_function():
    raw = Path(original.__file__).read_bytes()
    current.require(current.pin(raw) == reference.CAPTURE_PIN, "complete original source capture tool changed")
    tree = ast.parse(raw)
    functions = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "capture"]
    current.require(len(functions) == 1, "original capture function inventory differs")
    module = ast.fix_missing_locations(ast.Module(body=functions, type_ignores=[]))
    scope = dict(vars(original))
    scope["selected_authority_paths"] = selected_authority_paths
    scope["COMMON_AUTHORITY_PROFILE"] = PROFILE
    exec(compile(module, "<fixed-inline-read-source-capture>", "exec"), scope)
    return scope["capture"]

def capture(source, expected_head, expected_tree, output, *, authority_profile):
    current.require(authority_profile == PROFILE, "frontend capture requires explicit authority selection")
    return capture_function()(source, expected_head, expected_tree, output, authority_profile=authority_profile)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--expected-tree", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--authority-profile", choices=(PROFILE,), required=True)
    args = parser.parse_args()
    capture(args.source, args.expected_head, args.expected_tree, args.output, authority_profile=args.authority_profile)

if __name__ == "__main__":
    main()
