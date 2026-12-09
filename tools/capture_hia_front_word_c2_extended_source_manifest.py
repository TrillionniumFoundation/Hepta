"""Capture every committed source of the exact 1918-entry extended authority."""
import argparse
import json
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import capture_hia_front_word_c2_service_source_manifest as prior
from tools import hia_front_word_c2_extended_profile as current

PROFILE = current.AUTHORITY_PROFILE


def selected_authority_paths(raw, profile):
    current.require(profile == PROFILE, "extended capture requires explicit authority selection")
    parent = current.inverse_authority(raw)
    previous = prior.selected_authority_paths(parent, prior.PROFILE)
    paths = json.loads(raw)["paths"]
    current.require(paths == sorted([*previous, *current.ADDITIONS]) and len(paths) == 1918,
                    "complete extended capture domain differs")
    return paths


def capture_function():
    # Preserve every original descriptor, Git-blob and terminal-custody check.
    return current.retained_function(prior, "capture_function", current.PRIOR_CAPTURE_PIN,
                                     {"PROFILE": PROFILE, "selected_authority_paths": selected_authority_paths})()


def capture(source, expected_head, expected_tree, output, *, authority_profile):
    current.require(authority_profile == PROFILE, "extended capture requires explicit authority selection")
    return capture_function()(source, expected_head, expected_tree, output, authority_profile=authority_profile)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--expected-tree", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--authority-profile", choices=(PROFILE,), required=True)
    arguments = parser.parse_args()
    capture(arguments.source, arguments.expected_head, arguments.expected_tree, arguments.output,
            authority_profile=arguments.authority_profile)


if __name__ == "__main__":
    main()
