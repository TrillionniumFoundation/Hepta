"""Observe the new native domain with the unchanged Git/descriptor reader.

Every original Git HEAD/tree, clean status, file mode, blob hash, descriptor and
terminal readback assertion runs. This transfers no historical qualification.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
from pathlib import Path
import sys
from types import ModuleType

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_native_continuation_source as source_inputs

SELF = 'tools/capture_hia_native_continuation_source_manifest.py'
ORIGINAL = 'tools/capture_hia_native_source_manifest.py'
ORIGINAL_PIN = (13539, 'a05749148b044ba20a1fb8e7b495f72905f98f87af5583dc02dfff2371c3b189')
PROFILE = source_inputs.PROFILE
EXECUTED_SOURCE = Path(__file__).read_bytes()
require = source_inputs.require


def original_observer(held):
    require(type(held) is source_inputs.SourceInputs and held.root == ROOT,
            'explicit current native inputs are required')
    require(held.capture.read(SELF) == EXECUTED_SOURCE
            and Path(__file__).read_bytes() == EXECUTED_SOURCE,
            'executing current native observer changed')
    source_inputs.identity.loaded_functions(sys.modules[__name__], EXECUTED_SOURCE)
    raw = held.current(ORIGINAL)
    require((len(raw), sha256(raw).hexdigest()) == ORIGINAL_PIN,
            'complete original Git/descriptor observer changed')
    original = ModuleType('tools._native_continuation_original_observer')
    original.__dict__.update(__file__=str(ROOT / ORIGINAL), __package__='tools')
    exec(compile(raw, str(ROOT / ORIGINAL), 'exec', dont_inherit=True), vars(original))

    def selected_authority_paths(raw, profile):
        require(profile == PROFILE == source_inputs.PROFILE
                and raw == held.current(source_inputs.AUTHORITY),
                'complete current native authority differs')
        paths, cold = source_inputs.complete_native(raw, held.current(source_inputs.COLD))
        require(paths == held.spec['native']['authority_paths']
                and cold == held.spec['native']['cold_paths'],
                'complete current native source membership differs')
        held.verify()
        return paths

    original.selected_authority_paths = selected_authority_paths
    original.COMMON_AUTHORITY_PROFILE = PROFILE
    held.verify()
    return original.capture


def capture(source, expected_head, expected_tree, output, *, authority_profile):
    require(Path(source) == ROOT and authority_profile == PROFILE,
            'actual executing checkout and explicit native profile required')
    held = source_inputs.SourceInputs(ROOT)
    try:
        report = original_observer(held)(source, expected_head, expected_tree, output,
                                         authority_profile=authority_profile)
    finally:
        held.verify()
    require(report['authority_profile']['paths'] == len(held.spec['native']['authority_paths'])
            and report['whole_cold_qualified'] is False
            and report['production_authority_granted'] is False,
            'source observer changed its authority or qualification domain')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--expected-head', required=True)
    parser.add_argument('--expected-tree', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--authority-profile', choices=(PROFILE,), required=True)
    arguments = parser.parse_args()
    capture(arguments.source, arguments.expected_head, arguments.expected_tree,
            arguments.output, authority_profile=arguments.authority_profile)
