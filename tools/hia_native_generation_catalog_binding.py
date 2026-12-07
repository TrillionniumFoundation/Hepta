"""Bind the actual generation catalog through its complete native root product.

The complete compiler/sidecar successor and its original controls stay retained.
This following relation changes seven comparison literals. It does not change any
source capture, native invocation, publication rule, protocol or graph budget.
This source author is outside installed execution and is not a release receipt.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_native_generation_composite_binding as prior
from tools import generate_hia_generation_identity_catalog as catalog

PROFILE_PATH = 'docs/HIA_NATIVE_GENERATION_CATALOG_BINDING_V1.json'
PROFILE_SHA256 = '05285b097d42c53d812a71e158fa2b14602b432747735554d5e2442a97a8c513'
STAGE = 'generation_root'
BOOT = prior.prior.prior.BOOT
ROLE_HANDLES = {'identity_catalog_source': 10, 'identity_catalog_flat': 22,
                'identity_catalog_json': 867, 'root_packet': 1255,
                'root_object': 1260, 'root_image': 1272}
LEGACY_FILES = {'docs/HIA_NATIVE_GENERATION_COMPOSITE_BINDING_V1.json': {'bytes': 13156,
                                                          'sha256': '588df388598bd732b4696583bf98342c3860c86d278bcc355091df4a49c108a8'},
 'tests/test_hia_native_generation_composite_binding.py': {'bytes': 13166,
                                                           'sha256': '5e18abb84f96d4316eb282daa30a86261f5eb8224bc23184e93f77129e73b078'},
 'tools/hia_native_generation_composite_binding.py': {'bytes': 13220,
                                                      'sha256': '812d278e5a8ccacd83d8ec7e7c485421fcc61807681150961771fae133bb43be'}}
require, pin = prior.require, prior.pin


def load_profile(root=ROOT):
    root = Path(root)
    previous = prior.load_profile(root)
    for relative, expected in LEGACY_FILES.items():
        require(pin((root/relative).read_bytes()) == expected,
                'complete prior composite author, control or profile changed: '+relative)
    raw = (root/PROFILE_PATH).read_bytes()
    require(sha256(raw).hexdigest() == PROFILE_SHA256,
            'unreviewed complete generation catalog profile')
    profile = json.loads(raw)
    require(profile['schema'] == 'hepta.hia.native-generation-catalog-binding.v1'
            and profile['stage'] == STAGE and profile['legacy_files'] == LEGACY_FILES
            and profile['whole_release_qualified'] is False
            and profile['same_installation_qualified'] is False
            and profile['native_protocol_changed'] is False
            and profile['budgets_changed'] is False
            and profile['component_constructed'] is True,
            'catalog binding profile domain differs')
    record = profile['graph']
    require(record['previous'] == previous['graphs'][STAGE]['current']
            and record['nodes'] == 1867 and record['published'] == 1
            and len(record['edits']) == 7 and len(record['identity_bindings']) == 12,
            'complete catalog successor graph relation differs')
    sidecar = previous['graphs']['generation_sidecar']['subjects']['sidecar_image']['current']
    require(profile['catalog']['sidecar'] == sidecar,
            'catalog id 5 does not select the actual retained sidecar')
    for relative, expected in profile['catalog']['current_files'].items():
        require(pin((root/relative).read_bytes()) == expected,
                'actual catalog source identity differs: '+relative)
    require(set(profile['catalog']['current_files']) == {catalog.CATALOG, catalog.SOURCE},
            'complete catalog source inventory differs')
    return profile


def _catalog_role(definitions, handle, operands):
    parent, ordinal, image = operands
    require((handle, image) in ((10, 0), (22, 1), (867, 0)), 'catalog source/image role differs')
    if image:
        _, operation, args, payload = definitions[parent]
        require(operation == 2 and len(args) == 1 and payload == b'',
                'catalog image no longer comes from the original compilation')
        parent = args[0]
    _, operation, args, payload = definitions[parent]
    tag = b'HIARAW01' if handle == 867 else b'HIANAM01'
    require(operation == 1 and args == (int.from_bytes(tag, 'little'),),
            'catalog source no longer comes from the original named capture')
    names = prior.prior.prior._capture_names(payload)
    expected = (0, ('HIA_GENERATION_IDENTITY_COMPONENT_CATALOG.json', catalog.CATALOG)) if handle == 867 else (6, ('unit-6.hepta', catalog.SOURCE))
    require(ordinal == expected[0] and names[ordinal] == expected[1],
            'catalog selector identifies another captured source')


def rewrite(raw, record, *, inverse=False):
    require(type(raw) is bytes and type(inverse) is bool, 'immutable complete catalog graph required')
    published, nodes = prior.prior.prior.parse_graph(raw)
    require(prior.prior.prior.encode_graph(published, nodes) == raw,
            'noncanonical catalog graph')
    require(published == record['published'] and len(nodes) == record['nodes'],
            'original catalog graph inventory differs')
    definitions, users = {}, {}
    for index, (operation, handle, args, payload) in enumerate(nodes):
        if handle:
            require(handle not in definitions, 'duplicate catalog graph handle')
            definitions[handle] = (index, operation, args, payload)
        for reference in prior.prior._operands(operation, args):
            if reference:
                require(reference in definitions and definitions[reference][0] < index,
                        'undefined or forward catalog graph handle')
                users.setdefault(reference, []).append(index)
    subjects = record['subjects']
    require(set(subjects) == set(ROLE_HANDLES), 'complete catalog object inventory differs')
    for role, subject in subjects.items():
        handle = subject['handle']
        require(handle == ROLE_HANDLES[role] and definitions.get(handle) == (
                    subject['producer_node'], subject['operation'], tuple(subject['args']),
                    bytes.fromhex(subject['payload_hex'])), 'catalog object producer or role differs')
        require(set(subject['previous']) == set(subject['current']) == {'bytes', 'sha256'},
                'complete catalog object identity required')
        if handle in (10, 22, 867):
            _catalog_role(definitions, handle, tuple(subject['args']))
    result, seen, changed, comparison_sites = list(nodes), set(), set(), 0
    actual_edits = []
    for binding in record['identity_bindings']:
        index, literal, role, field = (binding[key] for key in ('node', 'handle', 'role', 'field'))
        require(role in subjects and field in ('sha256', 'bytes')
                and (role, field) not in seen, 'duplicate or unknown catalog identity role')
        subject = subjects[role]
        require(binding['subject'] == subject['handle'], 'identity literal selects another catalog object')
        before = subject['previous'][field]
        after = subject['current'][field]
        old = bytes.fromhex(before) if field == 'sha256' else struct.pack('<Q', before)
        new = bytes.fromhex(after) if field == 'sha256' else struct.pack('<Q', after)
        require(len(old) == len(new) and binding['before_hex'] == old.hex()
                and binding['after_hex'] == new.hex() and binding['changed'] is (old != new),
                'catalog identity does not bind the complete actual transition')
        present, replacement = (new, old) if inverse else (old, new)
        require(definitions.get(literal) == (index, 12, (), present),
                'catalog identity literal differs')
        consumers = users.get(literal, [])
        require(consumers and consumers == binding['consumers'],
                'catalog identity has a missing, extra or non-comparison consumer')
        for consumer in consumers:
            operation, handle, args, payload = nodes[consumer]
            require(handle == 0 and index < consumer, 'original catalog comparison order differs')
            if operation == 8:
                require(payload == b'' and len(args) == 2 and args.count(literal) == 1,
                        'original catalog byte comparison required')
                other = args[1-args.index(literal)]
                definition = definitions.get(other)
                require(definition is not None and definition[1:] == (
                    13 if field == 'sha256' else 17, (subject['handle'],), b''),
                    'catalog digest/extent comparison identifies another object')
                require(definition[0] < consumer, 'original catalog view order differs')
            elif operation == 7:
                require(role == 'root_image' and field == 'sha256'
                        and args == (1272, 1274) and payload == b'hia-generation-component-root.so',
                        'only the original root publication may consume its digest')
            else:
                raise ValueError('catalog identity literal has a non-comparison consumer')
        if old != new:
            require(index not in changed, 'duplicate changed catalog literal')
            result[index] = (12, literal, (), replacement)
            changed.add(index)
            actual_edits.append(binding)
        seen.add((role, field))
        comparison_sites += len(consumers)
    require(seen == {(role, field) for role in subjects for field in ('sha256', 'bytes')}
            and actual_edits == record['edits'] and len(changed) == 7
            and comparison_sites == record['comparison_sites'],
            'complete catalog literal/comparison inventory differs')
    encoded = prior.prior.prior.encode_graph(published, result)
    require(len(encoded) == len(raw), 'catalog successor changed original byte budget')
    for index, (old, new) in enumerate(zip(nodes, result, strict=True)):
        require(old[:3] == new[:3] and (index in changed or old == new),
                'catalog successor changed an execution, capture, comparison or unrelated value')
    return encoded


def bind_graph(raw, *, root=ROOT):
    record = load_profile(root)['graph']
    require(type(raw) is bytes, 'complete immutable catalog graph required')
    if pin(raw) == record['current']:
        inverse_graph(raw, root=root)
        return raw
    require(pin(raw) == record['previous'], 'complete predecessor catalog graph differs')
    require(prior.bind_graph(raw, STAGE, root=root) == raw, 'predecessor is not the complete retained composite')
    current = rewrite(raw, record)
    require(pin(current) == record['current'] and rewrite(current, record, inverse=True) == raw,
            'complete catalog successor or inverse differs')
    return current


def inverse_graph(raw, *, root=ROOT):
    record = load_profile(root)['graph']
    require(type(raw) is bytes and pin(raw) == record['current'], 'complete current catalog graph differs')
    previous = rewrite(raw, record, inverse=True)
    require(pin(previous) == record['previous'] and rewrite(previous, record) == raw,
            'complete original catalog graph or forward replay differs')
    require(prior.bind_graph(previous, STAGE, root=root) == previous,
            'catalog inverse is not the exact retained composite graph')
    return previous


def prepare(root=ROOT, *, write=False):
    root = Path(root)
    profile = load_profile(root)
    baseline, _ = catalog.retained_inputs(root)
    current_catalog = catalog.parse((root/catalog.CATALOG).read_bytes())
    expected, expected_raw, expected_source = catalog.rebound(baseline, profile['catalog']['sidecar'])
    require(current_catalog == expected and (root/catalog.CATALOG).read_bytes() == expected_raw
            and (root/catalog.SOURCE).read_bytes() == expected_source,
            'catalog is not the exact five-constant source successor')
    composite = prior.load_profile(root)
    prepared = []
    for stage in prior.prior.STAGES:
        path = root/BOOT/('release_stage_'+stage+'.hiastd')
        before = path.read_bytes()
        selected = before
        if stage == STAGE and pin(selected) == profile['graph']['current']:
            selected = inverse_graph(selected, root=root)
        if stage in prior.STAGES and pin(selected) == composite['graphs'][stage]['current']:
            selected = prior.inverse_graph(selected, stage, root=root)
        selected = prior.prior.bind_graph(selected, stage, root=root)
        if stage in prior.STAGES:
            selected = prior.bind_graph(selected, stage, root=root)
        after = bind_graph(selected, root=root) if stage == STAGE else selected
        prepared.append((path, before, after))
    require(write or all(before == after for _, before, after in prepared),
            'retained graphs require explicit generation catalog binding')
    if write:
        for path, before, _ in prepared:
            require(path.read_bytes() == before, 'catalog binding input changed before publication')
        for path, before, after in prepared:
            if before != after:
                path.write_bytes(after)
    return {'schema': 'hepta.hia.generation-catalog-binding-preparation.v1',
            'source_builder_graphs': len(prepared), 'composite_graphs': 2,
            'retained_composite_edited_literals': 12, 'catalog_edited_literals': 7,
            'catalog_identity_bindings': 12, 'catalog_comparison_sites': profile['graph']['comparison_sites'],
            'profile_sha256': PROFILE_SHA256, 'all_current': True,
            'native_execution_claimed': False, 'whole_release_qualified': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    print(json.dumps(prepare(args.root, write=args.write), sort_keys=True))


if __name__ == '__main__':
    main()
