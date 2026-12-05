"""Exact resource history and independent current hosted-reference inventory.

The old 261+29 domain is immutable historical evidence. Current source-owned
NDU products have their own fixed contracts; no old scalar implementation is
restored, and an archive never supplies its own expected resource inventory.
"""
from hashlib import sha256
import ast
import json
from pathlib import Path
import stat

PATH = 'tests/test_hia_agent_installed_resources.py'
FIXTURE = 'tests/fixtures/hia_installed_resource_successors.json'
FIXTURE_SHA256 = '1e67761e9fe72cdb4dba0c725de8b40ca980712406170d07a44358cf24b0319a'
CURRENT_FIXTURE = 'tests/fixtures/hia_installed_resource_successors_v2.json'
CURRENT_FIXTURE_SHA256 = '12f8de1c75026713cd2b4a2d46c972a5c3dee4fecb7192c220bf3506f505f2da'
COMPONENT_PATH = 'tests/hia_component_authoring_history.py'
COMPONENT_FIXTURE = 'tests/fixtures/hia_installed_resource_component_history_v1.json'
COMPONENT_FIXTURE_SHA256 = 'f52cf21fb923e7f19ba71fa4a0f41a0783e3d69c18eb2cbc438081872bd65c83'
ROOT = Path(__file__).resolve().parents[1]

# A separate current source layer; the v1/v2 fixtures above stay immutable.
SUPPORT_SOURCE_READER = 'tools/hia_source_support_history.py'
SUPPORT_SOURCE_READER_PIN = {'bytes': 4598, 'sha256': '6a7d5dab2faeba880fc4be117f16526007c36f44cbb832ac8c430eebfadd803f'}
COMPONENT_SOURCE_SUCCESSOR = {'current': {'bytes': 12682,
             'sha256': 'e0651abfe42ecb7ace1279e05fe9e02462dc0a6ae38c792bfd7d5028da13ff73'},
 'original': {'bytes': 10831,
              'sha256': 'e4703b2a97603421dfbd1f4e4a7c95f92e1b60d3b4665dfcae78edddb06b460b'},
 'splices': [{'after': "PROOF_SOURCE_READER_PIN = {'bytes': 4000, 'sha256': "
                       "'96cbd4f82fd93212e7dd726aaecb575c0390b4223b2a86e8cefc9b6ede5f92b7'}\n"
                       "SUPPORT_SOURCE_READER_PIN = {'bytes': 4598, 'sha256': "
                       "'6a7d5dab2faeba880fc4be117f16526007c36f44cbb832ac8c430eebfadd803f'}\n"
                       '\n'
                       '\n',
              'before': '',
              'offset': 4914},
             {'after': '    # These additive current layers retain the complete older '
                       'authorities.\n'
                       '    # The outer capture still holds physical bytes; only this named view '
                       'is old.\n'
                       "    if name == 'tests/test_hia_agent_native_proof_contract.py':\n"
                       '        from tools import hia_agent_proof_source_history as proof\n'
                       '        if _pin(raw) == proof.CURRENT:\n'
                       '            helper = take(root / proof.SELF)\n'
                       '            if _pin(helper) != PROOF_SOURCE_READER_PIN:\n'
                       "                raise ValueError('proof caller source-history reader "
                       "differs')\n"
                       '            proof.verify_executed_source(helper)\n'
                       '            if take(root / name) != raw:\n'
                       "                raise ValueError('proof caller argument differs from its "
                       "captured source')\n"
                       '            raw, _ = proof.predecessor(raw)\n'
                       "    if name == 'tests/test_hia_agent_installed_resources.py':\n"
                       '        from tools import hia_source_support_history as support\n'
                       "        if _pin(raw) == support.RELATION['current']:\n"
                       '            helper = take(root / support.SELF)\n'
                       '            if _pin(helper) != SUPPORT_SOURCE_READER_PIN:\n'
                       "                raise ValueError('support registration source-history "
                       "reader differs')\n"
                       '            support.verify_executed_source(helper)\n'
                       '            physical, prior = raw, support.predecessor(raw)\n'
                       '            outer_take = take\n'
                       '            def prior_take(path):\n'
                       '                observed = outer_take(path)\n'
                       '                if Path(path) == root / name:\n'
                       '                    if observed != physical:\n'
                       "                        raise ValueError('support registration physical "
                       "source changed')\n"
                       '                    return prior\n'
                       '                return observed\n'
                       '            raw, take = prior, prior_take\n',
              'before': '',
              'offset': 5049}]}


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('resource history requires immutable complete bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


class _Capture:
    def __init__(self, root, take):
        self.root, self.take, self.files = Path(root), take, {}

    def read(self, name):
        path = self.root / name
        raw = self.take(path)
        pin(raw)
        if path in self.files and self.files[path] != raw:
            raise ValueError('installed resource source changed between captures')
        self.files[path] = raw
        return raw

    def verify(self):
        if any(self.take(path) != raw for path, raw in self.files.items()):
            raise ValueError('installed resource source changed at terminal readback')


def _parse(raw):
    if sha256(raw).hexdigest() != FIXTURE_SHA256:
        raise ValueError('complete original installed-resource history differs')
    value = json.loads(raw)
    names = value['legacy_domain']['names']
    added = value['reviewed_additional']['names']
    if (value['path'] != PATH
            or value['schema'] != 'hepta.hia.installed-resource-successors.v1'
            or len(names) != 261 or names != sorted(set(names))
            or len(added) != 29 or added != sorted(set(added))
            or set(names) & set(added)):
        raise ValueError('the original complete 261+29 domain differs')
    return value


def _current(raw):
    if sha256(raw).hexdigest() != CURRENT_FIXTURE_SHA256:
        raise ValueError('complete current installed-resource history differs')
    value = json.loads(raw)
    if (value['schema'] != 'hepta.hia.installed-resource-successors.v2'
            or value['path'] != PATH
            or value['original_fixture_sha256'] != FIXTURE_SHA256
            or value['archive_used_to_derive_inventory'] is not False
            or value['historical_identity_is_current_identity'] is not False):
        raise ValueError('current installed-resource history scope differs')
    for key in ('baseline', 'complete'):
        names = value['inventory'][key]['names']
        if (len(names) != value['inventory'][key]['count']
                or names != sorted(set(names))):
            raise ValueError('current explicit installed-resource domain differs')
    return value


def records(root=None, *, take=Path.read_bytes):
    capture = _Capture(ROOT if root is None else root, take)
    try:
        return _parse(capture.read(FIXTURE))
    finally:
        capture.verify()


def _current_with_support(capture, supplied=None):
    """Compose the explicit addition with immutable v2 whole-source endpoints."""
    value = _current(capture.read(CURRENT_FIXTURE))
    physical = capture.read(PATH)
    from tools import hia_source_support_history as support
    if (supplied is not None and pin(supplied) == support.RELATION['current']
            and physical != supplied):
        raise ValueError('support registration caller differs from its physical source')
    if pin(physical) != support.RELATION['current']:
        return value
    helper = capture.read(SUPPORT_SOURCE_READER)
    if pin(helper) != SUPPORT_SOURCE_READER_PIN:
        raise ValueError('complete support registration reader differs')
    support.verify_executed_source(helper)
    retained = support.predecessor(physical)
    for key in ('current_caller_relation', 'binding_caller_relation'):
        record = value[key]
        original = _reverse(retained, record)
        value[key] = support.extend_record(physical, retained, original, record)
        if _reverse(physical, value[key]) != original:
            raise ValueError('support registration composed inverse changed an old endpoint')
    value['support_registration_successor'] = {
        'reader': {'path': SUPPORT_SOURCE_READER, **SUPPORT_SOURCE_READER_PIN},
        'retained_current': dict(support.RELATION['original']),
        'physical_current': dict(support.RELATION['current']),
        'additional_support': list(support.ADDITIONAL_SUPPORT),
        'original_fixed_fixtures_modified': False,
        'historical_projection_is_physical_source': False,
    }
    return value


def current_records(root=None, *, take=Path.read_bytes):
    capture = _Capture(ROOT if root is None else root, take)
    try:
        return _current_with_support(capture)
    finally:
        capture.verify()


def _reverse(data, record):
    if pin(data) != record['current']:
        raise ValueError('installed-resource successor is not the complete reviewed file')
    original = bytearray()
    end = 0
    for change in record['splices']:
        start = change['offset']
        before, after = change['before'].encode(), change['after'].encode()
        current = end + start - len(original) if type(start) is int else -1
        if (type(start) is not int or start < len(original)
                or current < end or before == after
                or data[current:current + len(after)] != after):
            raise ValueError('installed-resource successor differs at its reviewed splice')
        original.extend(data[end:current])
        original.extend(before)
        end = current + len(after)
    original.extend(data[end:])
    original = bytes(original)
    if pin(original) != record['original']:
        raise ValueError('complete prior installed-resource test differs')
    forward = original
    for change in reversed(record['splices']):
        at = change['offset']
        before, after = change['before'].encode(), change['after'].encode()
        if forward[at:at + len(before)] != before:
            raise ValueError('installed-resource forward splice differs')
        forward = forward[:at] + after + forward[at + len(before):]
    if forward != data:
        raise ValueError('complete installed-resource forward replay differs')
    return original


def current_predecessor(name, data, *, root=None, take=Path.read_bytes):
    """Return only the exact new caller to its existing current history chain."""
    if name != PATH:
        return data
    capture = _Capture(ROOT if root is None else root, take)
    try:
        value = _current_with_support(capture, data)
        relation = value['current_caller_relation']
        if pin(data) != relation['current']:
            return data
        if capture.read(PATH) != data:
            raise ValueError('installed caller argument differs from its physical source')
        return _reverse(data, relation)
    finally:
        capture.verify()


def binding_predecessor(name, data, *, root=None, take=Path.read_bytes):
    """Replay the exact prior observation; retain and reread all physical inputs."""
    if name != PATH:
        return data
    capture = _Capture(ROOT if root is None else root, take)
    try:
        value = _current_with_support(capture, data)
        relation, review = value['binding_caller_relation'], value['binding_review']
        if (review['schema'] != 'hepta.hia.installed-resource-binding-successor.v1'
                or review['historical_projection_is_physical_source'] is not False
                or relation['original'] != {
                    'bytes': 100284,
                    'sha256': 'dc2e2675f879617d927fcd62fa9ec7231213ae9fe9220f1d2df609a9c68d94a3'}
                or review['helper']['path'] != 'tests/hia_native_resource_bindings.py'):
            raise ValueError('installed resource binding history scope differs')
        if pin(data) != relation['current']:
            return data
        if capture.read(PATH) != data:
            raise ValueError('binding caller argument differs from its physical source')
        if pin(capture.read(review['helper']['path'])) != review['helper']['pin']:
            raise ValueError('complete native resource observation helper differs')
        return _reverse(data, relation)
    finally:
        capture.verify()


def component_authoring_predecessor(name, data, *, root=None, take=Path.read_bytes):
    """Project only the exact extended component reader for its older QA domain."""
    if name != COMPONENT_PATH:
        return data
    capture = _Capture(ROOT if root is None else root, take)
    try:
        frozen = capture.read(COMPONENT_FIXTURE)
        if sha256(frozen).hexdigest() != COMPONENT_FIXTURE_SHA256:
            raise ValueError('complete component reader source history differs')
        value = json.loads(frozen)
        if (value['schema'] != 'hepta.hia.installed-resource-component-history.v1'
                or value['path'] != COMPONENT_PATH
                or value['original_fixed_fixtures_modified'] is not False
                or value['historical_projection_is_physical_source'] is not False
                or value['relation']['original'] != {
                    'bytes': 8216,
                    'sha256': '123e60ae86247238f758979f0022aefbbe584835afad19a43e9410f9c7b371f3'}):
            raise ValueError('component reader source-history scope differs')
        physical = data
        if pin(data) == COMPONENT_SOURCE_SUCCESSOR['current']:
            data = _reverse(data, COMPONENT_SOURCE_SUCCESSOR)
        if pin(data) != value['relation']['current']:
            return physical
        if capture.read(COMPONENT_PATH) != physical:
            raise ValueError('component reader differs from its physical captured source')
        return _reverse(data, value['relation'])
    finally:
        capture.verify()


def reference_source(name, data, *, root=None, take=Path.read_bytes):
    """Replay the immutable v1 history for historical observations only."""
    if name != PATH:
        return data
    fixture = records(root, take=take)
    if pin(data) not in [row['current'] for row in fixture['relations']]:
        return data
    for row in reversed(fixture['relations']):
        if pin(data) == row['current']:
            data = _reverse(data, row)
    if pin(data) != fixture['reference_current']:
        raise ValueError('historical installed resource source did not reach its predecessor')
    return data


def historical_source(data, *, root=None, take=Path.read_bytes):
    """Reconstruct the complete reviewed 494 source without executing it."""
    value = current_records(root, take=take)
    baseline = _reverse(data, value['current_caller_relation'])
    return _reverse(baseline, value['historical_to_baseline_relation'])


def _literal(capture, name, symbol):
    tree = ast.parse(capture.read(name))
    nodes = [node for node in tree.body if isinstance(node, ast.Assign)
             and any(isinstance(target, ast.Name) and target.id == symbol
                     for target in node.targets)]
    if len(nodes) != 1:
        raise ValueError('one reviewed resource declaration is required: ' + symbol)
    return ast.literal_eval(nodes[0].value)


def _function(capture, name, symbol, namespace):
    tree = ast.parse(capture.read(name))
    nodes = [node for node in tree.body if isinstance(node, ast.FunctionDef)
             and node.name == symbol]
    if len(nodes) != 1:
        raise ValueError('one explicit source packaging hook is required: ' + symbol)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), name, 'exec'), namespace)
    return namespace[symbol]


def _word_inventory_successor(capture, value):
    review = value['word_inventory_successor']
    resource = 'examples/hia_bootstrap/service_bootstrap_word.hepta'
    if (review['schema'] != 'hepta.hia.installed-word-resource-successor.v1'
            or review['path'] != 'hepta/hia_agent_contract.py'
            or review['resource'] != resource
            or review['archive_used_to_derive_inventory'] is not False):
        raise ValueError('Word resource source successor differs')
    current = capture.read(review['path'])
    previous = _reverse(current, review['producer_relation'])
    if pin(previous) != {
            'bytes': 36639,
            'sha256': 'dc57d5fd034cc8e76dbb63078f6e4ebfa1180ca6ba751cc56bdce30b9465e20c'}:
        raise ValueError('complete previous Agent resource producer differs')
    native = _literal(capture, review['path'], 'NATIVE_SOURCE_FILES')
    if (len(native) != 246 or len(set(native)) != 246 or resource not in native
            or 'examples/hia_bootstrap/service_bootstrap.hepta' not in native):
        raise ValueError('complete native resource successor domain differs')
    for key, size in (('baseline', 406), ('complete', 493)):
        prior = review['previous_inventory'][key]
        names = prior['names']
        if (prior['count'] != size or len(names) != size or names != sorted(set(names))
                or resource in names
                or value['inventory'][key]['names'] != sorted([*names, resource])
                or value['inventory'][key]['count'] != size + 1):
            raise ValueError('complete prior and current Word resource inventory differs')


def reviewed_inventory(root, current_expected, *, take=Path.read_bytes):
    """Derive and verify current data names from independently frozen producers."""
    capture = _Capture(root, take)
    try:
        original = _parse(capture.read(FIXTURE))
        value = _current(capture.read(CURRENT_FIXTURE))
        _word_inventory_successor(capture, value)
        domain = value['inventory']
        baseline = set(domain['baseline']['names'])
        if set(current_expected) != baseline:
            raise ValueError('the complete current baseline resource domain differs')
        if not set(original['legacy_domain']['names']) <= baseline:
            raise ValueError('the complete original 261-resource domain was not retained')
        nominal = tuple(domain['nominal_sources'])
        if (_literal(capture, 'hepta/hia_nominal_program_native.py', 'PACKAGE_RESOURCES')
                != nominal or len(nominal) != 10
                or list(nominal) != original['reviewed_additional']['nominal']):
            raise ValueError('the complete original ten nominal resources differ')
        namespace = {'ast': ast, 'Path': Path, 'ROOT': Path(root)}
        nominal_hook = _function(capture, 'setup.py', 'nominal_program_resources', namespace)
        if nominal_hook(()) != nominal:
            raise ValueError('actual nominal packaging source hook changed its domain')
        boundary = tuple(domain['nominal_byte_sources'])
        if (_literal(capture, 'setup.py', 'NOMINAL_BYTE_BOUNDARY_RESOURCES') != boundary
                or _literal(capture, 'setup.py', 'CARRIER_POLICY_RESOURCES')
                    != tuple(domain['carrier_sources'])
                or not set(domain['carrier_sources']) <= baseline):
            raise ValueError('current nominal byte or carrier source declaration differs')
        contracts = tuple((row['path'], row['sha256']) for row in domain['ndu_contracts'])
        if _literal(capture, 'tools/hia_ndu_package.py', 'CONTRACTS') != contracts:
            raise ValueError('fixed NDU package contract declarations differ')
        pins = {}
        captured_ndu = {}
        for name, expected in contracts:
            raw = capture.read(name)
            if sha256(raw).hexdigest() != expected:
                raise ValueError('fixed NDU package contract bytes differ')
            captured_ndu[name] = raw
            for source, digest in json.loads(raw)['source_files'].items():
                if source in pins and pins[source] != digest:
                    raise ValueError('fixed NDU contracts disagree on a source')
                pins[source] = digest
        if len(pins) != 89:
            raise ValueError('the complete fixed 89-file NDU implementation domain differs')
        pins.update(contracts)
        if len(pins) != 91 or pins != domain['ndu_fixed_sources']:
            raise ValueError('the independently reviewed 91-file NDU custody domain differs')
        for name, expected in pins.items():
            raw = capture.read(name)
            if sha256(raw).hexdigest() != expected:
                raise ValueError('native NDU package source differs: ' + name)
            captured_ndu[name] = raw
        existing = {'hepta/_data/' + name: raw for name, raw in captured_ndu.items()
                    if name in baseline}
        namespace = {'sha256': sha256, 'json': json, 'CONTRACTS': contracts}
        source_hook = _function(capture, 'tools/hia_ndu_package.py', 'source_members', namespace)
        staged = source_hook(captured_ndu, existing)
        expected_staged = {'hepta/_data/' + name: raw for name, raw in captured_ndu.items()
                           if name not in baseline}
        if staged != expected_staged:
            raise ValueError('actual NDU source hook changed the independently declared domain')
        policy = domain['ndu_host_source']
        policy_raw = capture.read(policy)
        host_hook = _function(capture, 'tools/hia_ndu_package.py', 'host_source_members', {})
        if host_hook({policy: policy_raw}, {policy: policy_raw}) != {
                'hepta/_data/' + policy: policy_raw}:
            raise ValueError('actual NDU policy self-source hook differs')
        sources = tuple(dict.fromkeys((*nominal, *boundary, *sorted(pins), policy)))
        manifest = json.loads(capture.read('docs/HIA_SELFHOST_CORE_SUPPORT.json'))['source_identity']['files']
        for name in sources:
            raw = capture.read(name)
            if name != policy and sha256(raw).hexdigest() != manifest.get(name):
                raise ValueError('reviewed source is outside the exact native closure: ' + name)
        images = tuple(domain['assembly_resources'])
        symbols = ('ASSEMBLY_RENDER_RESOURCE', 'ASSEMBLY_SYNTAX_RESOURCE',
                   'ASSEMBLY_DIAGNOSTIC_RESOURCE', 'ASSEMBLY_CANONICAL_RESOURCE',
                   'ASSEMBLY_CORE_JSON_RESOURCE')
        if (len(images) != 5 or list(images[:3]) != original['reviewed_additional']['assembly']
                or any(_literal(capture, 'hepta/hia_default_native.py', symbol) != '_data/' + resource
                       for symbol, resource in zip(symbols, images))):
            raise ValueError('original and extended assembly declarations differ')
        if _literal(capture, 'tools/hia_ndu_package.py', 'MEMBERS') != tuple(
                tuple(row) for row in domain['ndu_native_members']):
            raise ValueError('the exact eight native NDU product declarations differ')
        expected = baseline | set(sources) | set(images)
        if expected != set(domain['complete']['names']):
            raise ValueError('the complete independently declared resource inventory differs')
        return sources, images, expected
    finally:
        capture.verify()


def assembly_identity(archive, root=None):
    """Keep original slots 15..17 and require both current slots 18..19."""
    resources = current_records(root)['inventory']['assembly_resources']
    values = json.loads(archive.read('hepta/_data/native/default/full_cost/pin.json'))
    if type(values) is not list or len(values) != 20:
        raise ValueError('complete current cold reference pin domain differs')
    for index, resource in enumerate(resources, 15):
        raw = archive.read('hepta/_data/' + resource)
        if not raw or sha256(raw).hexdigest() != values[index]:
            raise ValueError('installed assembly resource differs from its exact native pin')


def _ndu_member_metadata(info, mode):
    if info.create_system != 3 or info.external_attr != (stat.S_IFREG | mode) << 16:
        raise ValueError('native NDU member is not the exact regular-file mode')


def ndu_identity(archive, installed, root=None):
    """Read every current NDU product and its installed copy in full."""
    root = ROOT if root is None else Path(root)
    capture = _Capture(root, Path.read_bytes)
    try:
        domain = _current(capture.read(CURRENT_FIXTURE))['inventory']
        contracts = []
        for row in domain['ndu_contracts']:
            raw = capture.read(row['path'])
            if sha256(raw).hexdigest() != row['sha256']:
                raise ValueError('NDU product identity contract differs')
            contracts.append((raw, json.loads(raw)))
        evaluator, rank = contracts[0][1], contracts[1][1]
        expected = {
            'evaluator': {'bytes': evaluator['binary_bytes'], 'sha256': evaluator['binary_sha256']},
            'evaluator-contract': pin(contracts[0][0]),
            'rank-contract': pin(contracts[1][0]),
            **{role: {'bytes': row['bytes'], 'sha256': row['sha256']}
               for role, row in rank['products'].items()},
        }
        members = domain['ndu_native_members']
        names = archive.namelist()
        required = {'hepta/' + row[2] for row in members}
        if (len(names) != len(set(names))
                or {name for name in names if name.startswith('hepta/_hia_ndu_')} != required):
            raise ValueError('complete native NDU product inventory differs')
        for role, product, resource, mode in members:
            name = 'hepta/' + resource
            raw = archive.read(name)
            _ndu_member_metadata(archive.getinfo(name), mode)
            if (pin(raw) != expected[role]
                    or (Path(installed) / name).read_bytes() != raw):
                raise ValueError('native NDU product, mode or installed identity differs: ' + role)
            if role in rank['products'] and rank['products'][role]['resource'] != resource:
                raise ValueError('native NDU rank product resource differs')
    finally:
        capture.verify()
