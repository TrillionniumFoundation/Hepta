"""Current package custody with two separately named complete source histories.

The public package's 1,934-source reader remains unchanged. Its original input
buffers are reconstructed only in an explicit historical reader. Current
captures retain physical bytes and descriptors in the 1,878-source retirement
domain. This source selection admits no producer or installed qualification.
"""
from __future__ import annotations

import base64
import ast
from copy import deepcopy
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import zlib

from tools import hia_audit_package_successor as splices
from tools import hia_native_final_consumer_successor as lineage
from tools import hia_native_final_source_profile as native
from tools import hia_native_package_cli_history as custody
from tools import hia_package_resource_closure_successor as public
from tools import hia_sidecar_callback_release_binding as sidecar

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_native_final_component_package.py'
AUTHOR = 'tools/generate_hia_native_final_component_package.py'
TEST = 'tests/test_hia_native_final_component_package.py'
DOCUMENT = 'docs/HIA_NATIVE_FINAL_COMPONENT_PACKAGE.md'
PROFILE = 'tests/fixtures/hia_native_final_component_package_v1.json'
HISTORY = 'tests/fixtures/hia_native_final_component_package_history_v1.json.gz'
PROFILE_PIN = {'bytes': 1849, 'sha256': 'bf4da3f081a71581c844f204f6c6de95513ec0bb8ed725fd3193219b46ee5283'}
SCHEMA = 'hepta.hia.native-final-component-package-source-selection.v1'
STATUS = 'SOURCE_HISTORY_ONLY_REQUIRES_FRESH_NATIVE_PRODUCTION'
FINAL_BASE = '4683e562c075475934c3b5f108e0a1cbb65a7e5e'
PUBLIC_BASE = '6beb470418ef5ee36453563dddaf215a35d040b0'
SIDECAR_BASE = '7398481c451c32e43258cdb0d68b89fb9958477a'
MANIFEST, INVENTORY = 'MANIFEST.in', 'tools/hia_selfhost_contract.py'
REGISTRATION = (MANIFEST, INVENTORY)
AUDIT_SUPPORT = (SELF, AUTHOR, TEST, DOCUMENT, PROFILE, HISTORY)
INTEGRATED_SUPPORT = (
    'docs/HIA_PREPARE_COMPILER_ADMISSION.md',
    'docs/evidence/hia-prepare-compiler-admission-20261211/component-report.json',
    'docs/evidence/hia-prepare-compiler-admission-20261211/source-tests.log',
    'tests/test_hia_current_ndu_release_binding.py',
    'tests/test_hia_current_prepare_compiler_binding.py',
    'tests/test_hia_current_sidecar_release_binding.py',
    'tests/test_hia_prepare_compiler_admission.py',
    'tools/generate_hia_prepare_compiler_admission.py',
    'tools/hia_current_prepare_compiler_binding.py',
    'tools/qualify_hia_prepare_compiler_admission.py',
    'tests/hia_native_final_resource_binding_scope.py',
    'tests/test_hia_native_final_resource_bindings.py',
)
SIDECAR_SUPPORT = (
    'docs/HIA_SIDECAR_CALLBACK_NATIVE_20261210.json',
    'docs/HIA_SIDECAR_CALLBACK_NATIVE_20261210.md',
    'docs/hia_sidecar_callback_evidence/capture-release-predecessor.py.txt',
    'docs/hia_sidecar_callback_evidence/compile-native-components.py.txt',
    'docs/hia_sidecar_callback_evidence/compile-native-transport-controls.py.txt',
    'docs/hia_sidecar_callback_evidence/complete-controls.json',
    'docs/hia_sidecar_callback_evidence/construct-final-native-stage21.py.txt',
    'docs/hia_sidecar_callback_evidence/construct-native-stage21.py.txt',
    'docs/hia_sidecar_callback_evidence/final-native-construction.json.gz',
    'docs/hia_sidecar_callback_evidence/final-terminal-jobs.json',
    'docs/hia_sidecar_callback_evidence/native-construction.json.gz',
    'docs/hia_sidecar_callback_evidence/policy-observations.json.gz',
    'docs/hia_sidecar_callback_evidence/transport-observations.json.gz',
    'tests/fixtures/hia_sidecar_callback_predecessor.json',
    'tests/fixtures/hia_sidecar_callback_release_predecessor.json',
    'tests/test_hia_sidecar_callback_policy.py',
    'tests/test_hia_sidecar_callback_release_binding.py',
    'tests/test_hia_sidecar_callback_transport.py',
    'tools/generate_hia_sidecar_callback_policy.py',
    'tools/hia_sidecar_callback_release_binding.py',
)
QUALIFICATION = {
    'physical_current_capture_rewritten': False,
    'historical_qualification_transferred': False,
    'native_production_record_relabelled': False,
    'native_execution_claimed': False,
    'whole_cold_qualified': False,
    'whole_native_delivery_qualified': False,
    'python_installation_authorized_by_native_contract': False,
}
MAX_BYTES = 64 << 20
EXECUTED_SOURCE = Path(__file__).read_bytes()
require, pin, canonical = lineage.require, lineage.pin, lineage.canonical
MODULES = (splices, lineage, native, custody, public, sidecar)


def reader_template(raw):
    result, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$', b'PROFILE_PIN = None', raw)
    require(count == 1, 'one complete component package profile binding required')
    return result


def manifest_names(raw):
    lines = raw.decode('utf-8').splitlines()
    require(all(not line.strip() or line.startswith('#') or line.startswith('include ')
                for line in lines), 'component manifest has an undeclared directive')
    names = [line[8:] for line in lines if line.startswith('include ')]
    require(len(names) == len(set(names)), 'component manifest duplicates a member')
    for name in names:
        lineage.relative(name)
    return tuple(names)


def compose_registration(before):
    """Append only missing named support; retain all existing statements."""
    require(set(before) == set(REGISTRATION), 'component registration domain differs')
    manifest = before[MANIFEST]
    names = manifest_names(manifest)
    require(manifest.endswith(b'\n'), 'component manifest lacks its terminal newline')
    additional = tuple(name for name in (*AUDIT_SUPPORT, *INTEGRATED_SUPPORT) if name not in names)
    manifest += b''.join(('include ' + name + '\n').encode() for name in additional)
    inventory = before[INVENTORY]
    sources = lineage.literal_inventory(inventory, 'SOURCE_FILES')
    additional = tuple(name for name in (*AUDIT_SUPPORT, *INTEGRATED_SUPPORT) if name not in sources)
    inventory = lineage._tuple_delta(inventory, 'SOURCE_FILES', removed=(), additions=additional)
    return {MANIFEST: manifest, INVENTORY: inventory}


def _inflate(packed, expected):
    length = expected['bytes']
    require(type(length) is int and 0 < length <= MAX_BYTES,
            'component history exceeds its complete-source bound')
    decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
    raw = decoder.decompress(packed, length + 1)
    require(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
            and pin(raw) == expected, 'component history is changed or truncated')
    return raw


class Capture(custody._Capture):
    """Capture the full Git domain, including named executable source files.

    The old package capture remains 0644-only. This separate current capture
    binds nine descriptor fields and checks each declared Git mode in base_read.
    """

    def take(self, name):
        name = lineage.relative(name)
        path = self.root / name
        self._parents(path.parent)
        before = path.lstat()
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_uid == os.geteuid()
                and stat.S_IMODE(before.st_mode) in (0o644, 0o755)
                and 0 <= before.st_size <= MAX_BYTES,
                'component input is not a bounded owned single-link Git file: ' + name)
        raw = lineage._capture_source_bytes(path, before=before, follow_symlinks=False)
        stamp = tuple(getattr(before, field) for field in
                      ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink',
                       'st_size', 'st_mtime_ns', 'st_ctime_ns'))
        self._parents(path.parent)
        observation = (pin(raw), stamp)
        require(self.files.setdefault(path, observation) == observation,
                'complete physical component input changed: ' + name)
        return raw

    def verify(self):
        for path, expected in tuple(self.parents.items()):
            require(custody._directory(path) == expected,
                    'component physical source directory changed: ' + str(path))
        for path, expected in tuple(self.files.items()):
            raw = self.take(path.relative_to(self.root).as_posix())
            require(pin(raw) == expected[0],
                    'complete component terminal bytes changed: ' + str(path))
        for path, expected in tuple(self.parents.items()):
            require(custody._directory(path) == expected,
                    'component source directory changed during terminal readback')


class Selection:
    """Own actual descriptors and separate public/final predecessor buffers."""

    def __init__(self, root=ROOT, read=None):
        self.root = Path(root).absolute()
        self.physical = Capture(self.root)
        self.callback = read
        self.namespaces = [(module, custody._namespace(module)) for module in MODULES]
        self.profile = None
        self.history = None
        self.base = {}
        self.domains = {}
        self.registration_before = {}
        self.retained_buffers = {}
        self._load()

    def take(self, name):
        raw = self.physical.take(lineage.relative(name))
        if name in AUDIT_SUPPORT:
            require(stat.S_IMODE(self.physical.files[self.root / name][1][2]) == 0o644,
                    'component observer support must retain its canonical source mode')
        require(self.callback is None or self.callback(name) == raw,
                'component callback differs from actual physical bytes: ' + name)
        return raw

    def _load(self):
        require(self.take(SELF) == EXECUTED_SOURCE,
                'executing current component package reader differs')
        raw = self.take(PROFILE)
        require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN,
                'complete current component package profile differs')
        value = json.loads(raw, object_pairs_hook=lineage._object)
        require(canonical(value) == raw and value['schema'] == SCHEMA
                and value['status'] == STATUS and value['qualification'] == QUALIFICATION
                and value['final_base'] == FINAL_BASE and value['public_base'] == PUBLIC_BASE
                and value['sidecar_base'] == SIDECAR_BASE
                and value['reader_template'] == pin(reader_template(EXECUTED_SOURCE)),
                'component package selection changed its scope or reader')
        require(set(value['audit_support']) == set(AUDIT_SUPPORT) - {SELF, PROFILE, HISTORY},
                'complete component audit support domain differs')
        for name, expected in value['audit_support'].items():
            require(pin(self.take(name)) == expected, 'component audit support changed: ' + name)
        packed = self.take(HISTORY)
        require(pin(packed) == value['history']['compressed'], 'complete component archive differs')
        payload = _inflate(packed, value['history']['raw'])
        history = json.loads(payload, object_pairs_hook=lineage._object)
        require(canonical(history) == payload and history['schema'] == SCHEMA + '.history',
                'complete component history is noncanonical')
        base = lineage.checked_git_index(history['source_base_git'])
        require({key: history['source_base_git'][key] for key in ('head', 'tree')}
                == value['source_base'], 'complete component source base differs')
        require(set(history['domains']) == {'final', 'public'},
                'exactly two separately named historical domains required')
        domains = {}
        for label, expected_head in (('final', FINAL_BASE), ('public', PUBLIC_BASE)):
            domain = history['domains'][label]
            old = lineage.checked_git_index(domain['git'])
            require(domain['git']['head'] == expected_head,
                    'complete historical component head differs: ' + label)
            changed = {name for name in set(old) & set(base)
                       if old[name] != base[name] and name not in AUDIT_SUPPORT}
            require(set(domain['relations']) == changed
                    and set(domain['absent']) == set(old) - set(base),
                    'complete historical component relation domain differs: ' + label)
            for name, row in domain['relations'].items():
                require(row['path'] == name, 'component source relation path differs')
            domains[label] = old
        require(not history['domains']['final']['absent']
                and set(history['domains']['public']['absent']) == set(native.RETIRED),
                'component history changed the exact native retirement domain')
        require(set(history['registration']) == set(REGISTRATION),
                'complete component registration relation domain differs')
        registration = {}
        for name, row in history['registration'].items():
            require(row['path'] == name, 'component registration relation path differs')
            actual = self.take(name)
            before = splices.project(actual, row, reverse=True)
            require(splices.project(before, row, reverse=False) == actual
                    and lineage.git_hash('blob', before) == base[name]['blob'],
                    'complete component registration inverse or forward replay differs')
            registration[name] = before
        require(compose_registration(registration) == {name: self.take(name) for name in REGISTRATION},
                'component registration changed another source statement')
        self.profile, self.history, self.base = value, history, base
        self.domains, self.registration_before = domains, registration
        self.verify()

    def base_read(self, name):
        require(name in self.base, 'component base requested an undeclared path: ' + name)
        raw = self.take(name)
        if name in self.registration_before:
            relation = self.history['registration'][name]
            before = splices.project(raw, relation, reverse=True)
            require(before == self.registration_before[name]
                    and splices.project(before, relation, reverse=False) == raw,
                    'component registration changed after capture')
            raw = before
        if name not in AUDIT_SUPPORT:
            require(lineage.git_hash('blob', raw) == self.base[name]['blob'],
                    'actual source differs from its complete component Git endpoint: ' + name)
            require(stat.S_IMODE(self.physical.files[self.root / name][1][2])
                    == (0o755 if self.base[name]['mode'] == '100755' else 0o644),
                    'actual component source executable mode differs: ' + name)
        return raw

    def retained_read(self, label, name):
        require(label in self.domains and name in self.domains[label],
                'historical component reader requested an undeclared source')
        domain = self.history['domains'][label]
        old = self.domains[label][name]
        if name in domain['absent']:
            require(not os.path.lexists(self.root / name),
                    'retired historical source became physical: ' + name)
            row = domain['absent'][name]
            raw = base64.b64decode(row['base64'], validate=True)
            require(set(row) == {'base64', 'bytes', 'sha256', 'git_blob'}
                    and pin(raw) == {key: row[key] for key in ('bytes', 'sha256')}
                    and row['git_blob'] == old['blob'], 'complete retired component buffer differs')
        else:
            actual = self.base_read(name)
            row = domain['relations'].get(name)
            cached = self.retained_buffers.get((label, name))
            if cached is None:
                raw = splices.project(actual, row, reverse=True) if row is not None else actual
                require(row is None or splices.project(raw, row, reverse=False) == actual,
                        'complete historical component forward replay differs: ' + name)
            else:
                raw = cached
                require((row is None and raw == actual)
                        or (row is not None and pin(actual) == row['after']
                            and pin(raw) == row['before']),
                        'cached complete historical component endpoints changed: ' + name)
        require(lineage.git_hash('blob', raw) == old['blob'],
                'complete historical component Git blob differs: ' + name)
        key = (label, name)
        require(self.retained_buffers.setdefault(key, raw) == raw,
                'complete historical component buffer changed')
        return self.retained_buffers[key]

    def reader(self, label):
        require(label in self.domains, 'unknown complete historical component domain')
        return lambda name: self.retained_read(label, name)

    def checked_current_sources(self):
        for name in self.base:
            if name not in AUDIT_SUPPORT:
                self.base_read(name)
        names = manifest_names(self.take(MANIFEST))
        inventory = lineage.literal_inventory(self.take(INVENTORY), 'SOURCE_FILES')
        for name in (*SIDECAR_SUPPORT, *INTEGRATED_SUPPORT, *AUDIT_SUPPORT):
            require(names.count(name) == inventory.count(name) == 1,
                    'component support absent or duplicated in package/construction: ' + name)
            self.take(name)
        for name in names:
            require(name in self.base or name in AUDIT_SUPPORT,
                    'current package includes an unbound source: ' + name)
            self.take(name)
        native.checked_document(self.take(native.DOCUMENT))
        authority = self.take(native.AUTHORITY)
        cold = self.take(native.COLD_FILES)
        native.inverse_authority(authority)
        native.inverse_cold(cold)
        paths, cold_paths = json.loads(authority)['paths'], json.loads(cold)['files']
        require(len(paths) == len(set(paths)) == native.SOURCE_COUNT
                and len(cold_paths) == len(set(cold_paths)) == native.SOURCE_COUNT - 1
                and set(paths) == set(cold_paths) | {native.CONTRACT}
                and not set((*SIDECAR_SUPPORT, *INTEGRATED_SUPPORT, *AUDIT_SUPPORT)).intersection(paths),
                'component support changed the current native source domain')
        native_pins = {name: pin(self.take(name)) for name in paths}
        previous = sidecar.predecessors(self.take, self.root)
        require(set(previous) == set(sidecar.NATIVE_PATHS)
                and all(previous[name] == self.retained_read('final', name) for name in previous),
                'five complete sidecar predecessors differ from the final source base')
        historical = {}
        for label, domain in self.history['domains'].items():
            for name in sorted(set(domain['relations']) | set(domain['absent'])):
                self.retained_read(label, name)
            historical[label] = {'complete_relations': len(domain['relations']),
                                 'absent_historical_sources': len(domain['absent'])}
        self.verify()
        return {
            'native_source_count': len(paths),
            'cold_source_count': len(cold_paths),
            'native_sources_sha256': pin(canonical(native_pins))['sha256'],
            'manifest_source_count': len(names),
            'construction_source_memberships': len(inventory),
            'sidecar_support_count': len(SIDECAR_SUPPORT),
            'integrated_component_support_count': len(INTEGRATED_SUPPORT),
            'additional_audit_support_count': len(AUDIT_SUPPORT),
            'sidecar_complete_predecessors': len(previous),
            'complete_historical_domains': historical,
            'physical_manifest': pin(self.take(MANIFEST)),
            'physical_inventory': pin(self.take(INVENTORY)),
        }

    def retained_public_profile(self):
        value = public.profile(self.reader('public'))
        require(value['native_state']['authority_count'] == 1934
                and value['native_state']['cold_source_count'] == 1933
                and value['whole_cold_qualified'] is False
                and value['whole_native_delivery_qualified'] is False,
                'unchanged public reader selected another historical domain')
        self.verify()
        return value

    def verify(self):
        for module, expected in self.namespaces:
            require(sys.modules.get(module.__name__) is module,
                    'component source relationship module was replaced')
            custody._verify_namespace(module, expected)
        require(all(not os.path.lexists(self.root / name) for name in native.RETIRED),
                'retired native source became part of the current physical tree')
        self.physical.verify()

    @contextmanager
    def historical_fixture(self, label):
        """Publish an explicitly historical source tree on independent inodes."""
        require(label in self.domains, 'unknown historical fixture selection')
        with tempfile.TemporaryDirectory(prefix='hia-' + label + '-component-history-') as directory:
            root = Path(directory) / 'historical-source'
            root.mkdir(mode=0o700)
            for name, row in self.domains[label].items():
                target = root / name
                target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                target.write_bytes(self.retained_read(label, name))
                target.chmod(0o755 if row['mode'] == '100755' else 0o644)
            observed = Capture(root)
            for name, row in self.domains[label].items():
                require(lineage.git_hash('blob', observed.take(name)) == row['blob'],
                        'materialized complete historical component source differs')
            self.verify()
            try:
                yield root
            finally:
                observed.verify()
                self.verify()


def profile(root=ROOT, *, read=None):
    selected = Selection(root, read)
    try:
        current = selected.checked_current_sources()
        historical = selected.retained_public_profile()
        return {
            'schema': SCHEMA,
            'status': STATUS,
            'source_base': selected.profile['source_base'],
            'current': current,
            'retained_public_profile': historical,
            'retained_public_profile_pin': dict(public.PROFILE_PIN),
            'historical_domains': {
                label: {'head': row['git']['head'], 'tree': row['git']['tree'],
                        'complete_relations': len(row['relations']),
                        'absent_historical_sources': len(row['absent'])}
                for label, row in selected.history['domains'].items()
            },
            'qualification': dict(QUALIFICATION),
            'observed_current_sources': len(selected.physical.files),
        }
    finally:
        selected.verify()


_CALLER_PUBLIC_CACHE = None


def _source_epoch(selected):
    """Bind reuse to complete bytes, nine file fields and every parent identity."""
    require(type(selected) is Selection and type(selected.physical) is Capture,
            'caller source reuse requires its complete physical capture owner')
    require(set(selected.physical.files)
            == {selected.root / name for name in set(selected.base) | set(AUDIT_SUPPORT)},
            'caller source reuse requires the entire declared physical source domain')
    selected.verify()
    files = tuple(sorted((str(path), value[0]['bytes'], value[0]['sha256'], value[1])
                         for path, value in selected.physical.files.items()))
    parents = tuple(sorted((str(path), value) for path, value in selected.physical.parents.items()))
    return (str(selected.root), pin(EXECUTED_SOURCE)['sha256'],
            PROFILE_PIN['sha256'], files, parents)


def _caller_public_profile(selected):
    """Evaluate each unchanged source closure once per identical complete epoch."""
    global _CALLER_PUBLIC_CACHE
    epoch = _source_epoch(selected)
    cached = _CALLER_PUBLIC_CACHE
    if cached is not None and cached[0] == epoch:
        for module, snapshot in cached[2]:
            require(sys.modules.get(module.__name__) is module,
                    'cached public source module identity changed')
            custody._verify_namespace(module, snapshot)
        value = json.loads(cached[1])
        require(pin(canonical(value)) == public.PROFILE_PIN,
                'cached complete public profile differs')
        selected.verify()
        return value, True
    value = selected.retained_public_profile()
    require(_source_epoch(selected) == epoch,
            'public source evaluation changed its complete capture domain')
    encoded = canonical(value)
    require(pin(encoded) == public.PROFILE_PIN,
            'original public source evaluation returned another complete profile')
    _CALLER_PUBLIC_CACHE = (epoch, encoded, tuple(selected.namespaces))
    return value, False


def _caller_authoring_renames(selected, base, public_names):
    """Replay the earlier audit's exact renames before the native retirement."""
    raw = selected.retained_read('public', splices.PROFILE)
    require(pin(raw) == splices.PROFILE_PIN,
            'complete original authoring rename profile differs')
    audit = json.loads(raw, object_pairs_hook=lineage._object)
    require(audit['schema'] == 'hepta.hia.audit-package-source-successor.v1'
            and audit['base_commit'] == '7dffa867f8fa6cea68ecc1eafb373196850c0468'
            and audit['native_source_identity_changed'] is False
            and audit['native_execution_claimed'] is False
            and audit['whole_native_delivery_qualified'] is False,
            'original authoring rename scope differs')
    fields = ('original_sdist_support', 'additional_sdist_support')
    support = {field: list(base[field]) for field in fields}
    before, after = set(), set()
    for row in audit['source_renames']:
        old, new = row['before'], row['after']
        lineage.relative(old)
        lineage.relative(new)
        require(old != new and old not in before and new not in after
                and sum(support[field].count(old) for field in fields) == 1
                and all(new not in support[field] for field in fields)
                and old not in public_names and new in public_names,
                'original authoring rename is not an exact public package member')
        require(pin(selected.retained_read('public', new)) == row['unchanged_bytes']
                and pin(selected.base_read(new)) == row['unchanged_bytes'],
                'renamed authoring source changed its complete bytes')
        for field in fields:
            support[field] = [new if name == old else name for name in support[field]]
        before.add(old)
        after.add(new)
    require((set(base[fields[0]]) | set(base[fields[1]])) - set(public_names) == before,
            'caller support differs before the declared native retirement')
    return support, deepcopy(audit['source_renames'])


def _caller_initial_support(selected, *, label=None):
    """Read the entire initial tuple and its named construction tuple inputs."""
    read = selected.take if label is None else selected.reader(label)
    caller = 'tests/test_hia_agent_installed_resources.py'
    declarations = [node for node in ast.parse(read(caller)).body
                    if isinstance(node, ast.Assign)
                    and any(isinstance(target, ast.Name) and target.id == 'SDIST_SUPPORT_FILES'
                            for target in node.targets)]
    require(len(declarations) >= 2 and isinstance(declarations[0].value, ast.Tuple),
            'caller complete initial support tuple declaration differs')
    inventory = read(INVENTORY)
    names = []
    for item in declarations[0].value.elts:
        if isinstance(item, ast.Starred) and isinstance(item.value, ast.Name):
            names.extend(lineage.literal_inventory(inventory, item.value.id))
        else:
            require(isinstance(item, ast.Constant) and type(item.value) is str,
                    'caller initial support contains an executable member')
            names.append(lineage.relative(item.value))
    require(ast.dump(declarations[1].value, include_attributes=False)
            == ast.dump(ast.parse('tuple(dict.fromkeys(SDIST_SUPPORT_FILES))', mode='eval').body,
                        include_attributes=False),
            'caller initial support changed its exact duplicate normalization')
    return tuple(dict.fromkeys(names))


def extend_caller_profile(base, read, extend_previous):
    """Check the complete old closure and derive a distinct current caller view."""
    selected = Selection(ROOT, read)
    try:
        from tests import hia_current_caller_input_profile as caller
        fixture = selected.take(caller.PROFILE)
        require(pin(fixture) == caller.PROFILE_PIN and type(base) is dict
                and base == json.loads(fixture) and callable(extend_previous),
                'complete original caller fixture differs')
        current = selected.checked_current_sources()
        before = manifest_names(selected.retained_read('public', MANIFEST))
        after = manifest_names(selected.take(MANIFEST))
        retired = set(before) - set(after)
        require(retired == set(native.RETIRED),
                'current caller manifest changed the complete declared retirement domain')
        support, renames = _caller_authoring_renames(selected, base, before)
        require((set(support['original_sdist_support']) | set(support['additional_sdist_support']))
                - set(after) <= retired,
                'current caller dropped original support outside the retirement domain')
        initial = _caller_initial_support(selected)
        public_initial = _caller_initial_support(selected, label='public')
        require(initial == public_initial
                and set(support['original_sdist_support']) <= set(initial)
                and set(initial) - set(after) <= retired,
                'current caller initial support changed outside its complete public declaration')
        result = deepcopy(base)
        result['original_sdist_support'] = [name for name in initial
                                            if name not in retired]
        result['additional_sdist_support'] = [name for name in support['additional_sdist_support']
                                              if name not in retired and name not in initial]
        resources = caller.resources(caller.roles(selected.take(caller.CONTRACT)))
        existing = (set(result['original_sdist_support'])
                    | set(result['additional_sdist_support']) | set(resources))
        result['additional_sdist_support'] += [name for name in after if name not in existing]
        require(len(result['additional_sdist_support'])
                == len(set(result['additional_sdist_support']))
                and set(after) == (set(resources) | set(result['original_sdist_support'])
                                   | set(result['additional_sdist_support'])),
                'current caller inventory does not cover the complete actual manifest')
        result['current_manifest'] = pin(selected.take(MANIFEST))
        result['current_contract'] = pin(selected.take(public.AGENT_CONTRACT))
        result['current_resource_caller'] = pin(selected.take('tests/test_hia_agent_installed_resources.py'))
        result['current_trace_sources'] = {
            name: pin(selected.take(name)) for name in base['current_trace_sources']}
        historical, reused = _caller_public_profile(selected)
        result['original_caller_profile'] = deepcopy(base)
        result['retained_public_source_profile'] = historical
        result['native_final_component_package'] = {
            'profile': {'path': PROFILE, **PROFILE_PIN}, 'status': STATUS,
            'current': current, 'retired_current_paths': sorted(retired),
            'prior_audit_authoring_renames': renames,
            'prior_public_initial_support_additions': sorted(set(initial)
                - set(support['original_sdist_support'])),
            'prior_additional_support_now_in_initial_tuple': sorted(set(initial)
                & set(support['additional_sdist_support'])),
            'additional_current_manifest_paths': [name for name in after if name not in set(before)],
            'unchanged_public_profile_reused_in_identical_physical_epoch': reused,
            'old_extended_current_record_execution_claimed': False,
            'qualification': dict(QUALIFICATION),
        }
        return result
    finally:
        selected.verify()


def current_sdist_support(original, additional):
    """Select actual support without changing the original caller's test bodies."""
    selected = Selection(ROOT)
    try:
        from tests import hia_current_caller_input_profile as caller
        raw = selected.base_read(caller.PROFILE)
        require(pin(raw) == caller.PROFILE_PIN,
                'complete original caller support profile differs')
        base = json.loads(raw)
        require(type(original) is tuple and original == _caller_initial_support(selected),
                'current caller initial support is not its complete physical declaration')
        require(type(additional) is tuple and len(additional) == len(set(additional)),
                'current caller additional support is noncanonical')
        current = tuple(name for name in original if name not in native.RETIRED) + additional
        manifest = manifest_names(selected.take(MANIFEST))
        declarations = caller.roles(selected.base_read(caller.CONTRACT))
        resources = caller.resources(declarations)
        require(len(current) == len(set(current))
                and not set(current).intersection(native.RETIRED)
                and set(current) | set(resources) == set(manifest),
                'current caller support and actual resources do not cover the complete manifest')
        selected.verify()
        return current
    finally:
        selected.verify()


def original_public_caller_source(root, raw, read):
    """Return only the named complete historical comparison; captures stay actual."""
    selected = Selection(root, read)
    try:
        require(Path(root).absolute() == ROOT and raw == selected.take(public.CALLER),
                'CLI caller comparison is not its actual current source')
        return selected.retained_read('public', public.CALLER)
    finally:
        selected.verify()


def require_current_native_production(*args, **kwargs):
    raise ValueError('E_HIA_COMPONENT_NATIVE_PRODUCTION_HOLD: complete source history '
                     'does not admit a fresh current-source native producer or installation')


if __name__ == '__main__':
    print(json.dumps(profile(), sort_keys=True))
