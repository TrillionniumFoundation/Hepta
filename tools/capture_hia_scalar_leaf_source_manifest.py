"""Capture the complete current leaf authority with the original Git observer.

The original descriptor reader, Git-blob comparison, manifest encoding and
terminal readback execute from their exact retained source. Only the explicit
authority selector changes. This development observation grants no cold,
installed Worker, delivery or retirement qualification.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import ModuleType

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from tools import hia_scalar_leaf_native_prepare as leaf

SELF = 'tools/capture_hia_scalar_leaf_source_manifest.py'
ORIGINAL = 'tools/capture_hia_native_source_manifest.py'
ORIGINAL_PIN = (13539, 'a05749148b044ba20a1fb8e7b495f72905f98f87af5583dc02dfff2371c3b189')
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE = leaf.PROFILE


def require(value, message):
    if not value:
        raise ValueError('current native source capture: ' + message)


def checked_source():
    require(Path(__file__).resolve(strict=True) == ROOT / SELF
            and (ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
            'executing source observer differs')
    leaf.source.loaded_functions(sys.modules[__name__], EXECUTED_SOURCE)
    require(leaf.ROOT == ROOT and PROFILE == leaf.PROFILE,
            'current source selector belongs to another checkout or profile')
    captured = leaf._capture()
    require(captured.take(SELF) == EXECUTED_SOURCE,
            'complete physical source observer differs')
    raw = captured.take(ORIGINAL)
    require((len(raw), sha256(raw).hexdigest()) == ORIGINAL_PIN,
            'complete original source observer differs')
    captured.verify()
    return raw


def selected_authority_paths(raw, profile):
    require(profile == PROFILE, 'explicit current leaf authority is required')
    require(leaf._authority(raw) == raw, 'complete physical authority differs')
    value = json.loads(raw, object_pairs_hook=leaf.source.unique)
    require(type(value) is dict and set(value) == {'schema', 'paths'}
            and value['schema'] == 'hepta.hia.native-source-authority.v1',
            'complete native authority schema differs')
    paths = value['paths']
    require(type(paths) is list and len(paths) == 1890
            and all(type(path) is str for path in paths)
            and paths == sorted(set(paths)), 'complete current authority domain differs')
    return paths


def capture_function():
    raw = checked_source()
    original = ModuleType('tools._original_leaf_input_capture')
    original.__dict__.update(__file__=str(ROOT / ORIGINAL), __package__='tools')
    exec(compile(raw, str(ROOT / ORIGINAL), 'exec', dont_inherit=True), vars(original))
    # The retained observer itself, including its descriptor class, is executed
    # from the complete pinned bytes in this new private namespace. No imported
    # callbacks or mutable copied globals supply its original implementation.
    # Its declared common-profile hook already records the selected identity.
    original.selected_authority_paths = selected_authority_paths
    original.COMMON_AUTHORITY_PROFILE = PROFILE
    return original.capture


def capture(source, expected_head, expected_tree, output, *, authority_profile):
    require(Path(source) == ROOT and authority_profile == PROFILE,
            'the executing checkout and its explicit current authority are required')
    checked_source()
    selection = leaf.preparation().capture_selection()
    try:
        report = capture_function()(source, expected_head, expected_tree, output,
                                    authority_profile=authority_profile)
    except BaseException as error:
        try:
            selection.verify()
            checked_source()
        except BaseException as changed:
            error.add_note('terminal source-selection readback failed: ' + repr(changed))
        raise
    selection.verify()
    checked_source()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--expected-head', required=True)
    parser.add_argument('--expected-tree', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--authority-profile', choices=(PROFILE,), required=True)
    arguments = parser.parse_args()
    capture(arguments.source, arguments.expected_head, arguments.expected_tree,
            arguments.output, authority_profile=arguments.authority_profile)


if __name__ == '__main__':
    main()
