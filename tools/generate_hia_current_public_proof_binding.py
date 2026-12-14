"""Freeze complete current proof consumer relations from Git and native evidence."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_current_public_proof_binding as current
from tools.generate_hia_current_compiler_source_successor import git_blob
from tools.generate_hia_current_ndu_compiler_binding import relation


def create():
    read = lambda name: (ROOT / name).read_bytes()
    report, declaration, ndu_record = (json.loads(read(name)) for name in
        (current.OBSERVATION, current.DECLARATION, current.ndu.OBSERVATION))
    compiler_profile = current.previous.load_profile(ROOT)
    before, git = {}, {}
    for name in current.PATHS:
        raw, oid = git_blob(current.BASE, name)
        git[name] = {'commit': current.BASE, 'blob': oid, **current.pin(raw)}
        stage = next((stage for stage in current.STAGES if current.previous.graph_path(stage) == name), None)
        before[name] = (current.previous.bind_graph(raw, stage, profile=compiler_profile)
                        if stage is not None else raw)
    old_metadata = json.loads(before[current.METADATA])
    historical = json.loads(read(current.constructors.proof.METADATA))['native_construction']['report']
    actual = declaration['native_construction']['report']
    result = {'schema': 'hepta.hia.current-public-proof-binding.v1',
        'profile': current.PROFILE_NAME, 'base_commit': current.BASE,
        'compiler_profile': current.previous.PROFILE_PIN, 'ndu_profile': current.ndu.PROFILE_PIN,
        'observation': current.pin(read(current.OBSERVATION)), 'calls': current.pin(read(current.CALLS)),
        'declaration': current.pin(read(current.DECLARATION)),
        'executed_sources': {name: row['source'] for name, row in report['executed_sources'].items()},
        'previous_products': old_metadata['current_products'], 'current_products': report['products'],
        'relations': {}, 'git_previous_blobs': git, 'retained_inputs': {},
        'native_authority_paths_added': [], 'source_binding_only': True,
        'factory_tool_roles': ['normalizer', 'scalar-proof', 'retained-object-builder'],
        'retained_object_builder': {'bytes': 3819682, 'sha256': current.RETAINED_FACTORY_BUILDER},
        'proof_graph_nodes': 943, 'proof_publications': 4,
        'background_rank_graph_nodes': 954, 'background_rank_publications': 2,
        **{name: False for name in current.FALSE_CLAIMS}}
    result['actual_proof_source_reads'] = sorted(name for name in actual['source_files']
        if any(path.endswith('/' + name) for path in report['captured_inputs']))
    result['retained_nonexecuted_proof_declarations'] = sorted(
        set(actual['source_files']) - set(result['actual_proof_source_reads']))
    for label, source in (('previous', historical), ('current', actual)):
        result[label + '_proof_sources'] = {name: {'source': source['source_files'][name],
                                                 'image': source['images'][name]}
                                           for name in current.ndu.SOURCES}
    metadata = current.metadata_forward(before[current.METADATA], report, declaration, ndu_record)
    result['relations'][current.METADATA] = relation(before[current.METADATA], metadata)
    outputs = {current.METADATA: metadata}
    for name in current.PATHS[1:]:
        outputs[name] = current.transform(name, before[name], result)
        result['relations'][name] = relation(before[name], outputs[name], graph=name in (current.PROOF, current.BACKGROUND))
    result['proof_literal_edits'] = current.proof_graph(before[current.PROOF], result)[1]
    result['background_rank_literal_edits'] = [939, 942]
    retained = {*report['executed_sources'], *actual['source_files'],
        current.OBSERVER, current.previous.SELF, current.previous.PROFILE,
        current.ndu.SELF, current.ndu.PROFILE, current.ndu.OBSERVATION, current.ndu.CALLS,
        current.constructors.SELF, current.constructors.SOURCE_PROFILE,
        current.constructors.proof.SELF, current.constructors.proof.METADATA,
        current.constructors.proof.OLD_METADATA, current.catalogs.SELF,
        current.catalogs.AUTHOR, current.consumer.SELF,
        'tools/hia_native_toolchain_binding.py', 'tools/hia_audit_package_successor.py',
        'tools/generate_hia_generation_runtime_public_factory.py',
        'tools/generate_hia_native_runtime_resource_catalog.py'}
    current.require(not(set(current.PATHS) & retained), 'mutable proof consumer is also a retained input')
    for name in sorted(retained):
        result['retained_inputs'][name] = current.pin(read(name))
    own = read(current.SELF)
    result['reader_template'] = current.pin(current.template(own))
    for name, after in outputs.items():
        current.require(read(name) in (before[name], after), 'physical proof consumer differs from both complete endpoints: ' + name)
        current.require(current.forward(name, before[name], profile=result) == after
                        and current.predecessor(name, after, profile=result) == before[name],
                        'complete typed proof consumer inverse differs: ' + name)
    current.checked_observation(read, result)
    return result, own


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    value, own = create()
    raw = current.canonical(value)
    identity = current.pin(raw)
    if args.write:
        selected, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$', ('PROFILE_PIN = ' + repr(identity)).encode(), own)
        current.require(count == 1 and current.template(selected) == current.template(own), 'explicit proof profile source selection differs')
        (ROOT / current.PROFILE).write_bytes(raw)
        (ROOT / current.SELF).write_bytes(selected)
    else:
        current.require((ROOT / current.PROFILE).read_bytes() == raw and current.PROFILE_PIN == identity,
                        'current proof profile requires explicit regeneration')
    print(json.dumps({'profile': current.PROFILE, **identity, 'complete_relations': 6,
                      'proof_literal_edits': len(value['proof_literal_edits']),
                      'native_authority_paths_added': [], 'whole_release_qualified': False}, sort_keys=True))


if __name__ == '__main__':
    main()
