"""Freeze the sidecar successor from its complete native construction record."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_current_generation_sidecar_binding as current
from tools.generate_hia_current_compiler_source_successor import git_blob
from tools.generate_hia_current_ndu_compiler_binding import relation


def create(construction):
    construction = Path(construction).absolute()
    report_raw = (ROOT / current.OBSERVATION).read_bytes()
    report = json.loads(report_raw, object_pairs_hook=current.compiler._unique)
    current.require(current.canonical(report) == report_raw and report['passed'] is True
                    and (construction / 'report.json').read_bytes() == report_raw,
                    'complete successful native sidecar observation is absent')
    original, oid = git_blob(current.BASE, current.GRAPH)
    toolchain = current.previous.load_profile(ROOT)
    before = current.previous.bind_graph(original, current.STAGE, profile=toolchain)
    after = (construction / 'candidate' / Path(current.GRAPH).name).read_bytes()
    current.require(current.previous.retained_graph(before, current.STAGE, profile=toolchain) == original
                    and (ROOT / current.GRAPH).read_bytes() in (before, after),
                    'physical sidecar differs from the explicit complete endpoints')
    first = (construction / 'products' / ('1-' + current.ARTIFACT)).read_bytes()
    second = (construction / 'products' / ('2-' + current.ARTIFACT)).read_bytes()
    current.require(first == second and current.pin(first) == report['products'][current.ARTIFACT],
                    'actual sidecar product files differ from complete native observation')
    prefix = report['executing_source_root'] + '/'
    captures = {name[len(prefix):]: {key: value[key] for key in ('bytes', 'sha256')}
                for name, value in report['input_captures'].items() if name.startswith(prefix)}
    own = (ROOT / current.SELF).read_bytes()
    result = {'schema': 'hepta.hia.current-generation-sidecar-binding.v1', 'profile': current.PROFILE_NAME,
        'base_commit': current.BASE, 'graph_nodes': 1250, 'graph_comparisons': 392, 'publications': 1,
        'native_authority_paths_added': [], 'compiler_profile': current.previous.PROFILE_PIN,
        'observation': current.pin(report_raw), 'native_call_count': len(report['native_calls']),
        'relation': relation(before, after, graph=True),
        'git_previous_blob': {'commit': current.BASE, 'oid': oid, **current.pin(original)},
        'literal_edits': report['discovery']['literal_edits'], 'subjects': report['discovery']['subjects'],
        'explicit_identity_targets': report['explicit_identity_targets'], 'products': report['products'],
        'physical_source_captures': captures,
        'executed_sources': {name: row['source'] for name, row in report['executed_sources'].items()},
        'retained_inputs': {}, 'reader_template': current.pin(current.template(own)),
        **{name: False for name in current.FALSE_CLAIMS}}
    retained = {*report['executed_sources'], current.OBSERVER, current.observer.ORIGINAL,
        current.previous.SELF, current.previous.PROFILE,
        'tools/hia_native_toolchain_binding.py', 'tools/hia_audit_package_successor.py',
        current.observer.proof.SELF, current.compiler.SELF}
    for name in sorted(retained):
        result['retained_inputs'][name] = current.pin((ROOT / name).read_bytes())
    current.require(current.forward(before, profile=result) == after
                    and current.predecessor(after, profile=result) == before,
                    'complete generated sidecar relation differs')
    current.checked_observation(lambda name: (ROOT / name).read_bytes(), result)
    return result, own


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--construction', type=Path, required=True)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    value, own = create(args.construction)
    raw = current.canonical(value)
    identity = current.pin(raw)
    if args.write:
        selected, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$',
                                 ('PROFILE_PIN = ' + repr(identity)).encode(), own)
        current.require(count == 1 and current.template(selected) == current.template(own),
                        'sidecar profile source selection differs')
        (ROOT / current.PROFILE).write_bytes(raw)
        (ROOT / current.SELF).write_bytes(selected)
    else:
        current.require((ROOT / current.PROFILE).read_bytes() == raw and current.PROFILE_PIN == identity,
                        'current sidecar profile requires explicit regeneration')
    print(json.dumps({'profile': current.PROFILE, **identity,
        'changed_sidecar_literals': len(value['literal_edits']), 'native_call_count': value['native_call_count'],
        'whole_release_qualified': False}, sort_keys=True))


if __name__ == '__main__':
    from tools import generate_hia_current_generation_sidecar_binding as executing
    executing.main()
