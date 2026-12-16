"""Explicit current package inputs with separately named full source history.

The original package Selection, its fixture and cache remain unchanged.  This
selection owns the original physical Capture and offers a separate retained
base reader.  It grants source custody only, never native or installed status.
"""
from __future__ import annotations

import base64
from copy import deepcopy
import json
import os
from pathlib import Path
import re
import stat
import sys
import zlib

from tools import hia_build_profile_package_relation as data
from tools import hia_native_final_component_package as retained

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_build_profile_current_package.py'
AUTHOR = 'tools/generate_hia_build_profile_current_package.py'
TEST = 'tests/test_hia_build_profile_current_package.py'
DATA = 'tools/hia_build_profile_package_relation.py'
PROFILE = 'tests/fixtures/hia_build_profile_current_package_v1.json'
HISTORY = 'tests/fixtures/hia_build_profile_current_package_history_v1.json.gz'
SUPPORT = (SELF, AUTHOR, TEST, DATA, PROFILE, HISTORY)
GENERATED = (PROFILE, HISTORY)
PROFILE_PIN = {'bytes': 104647, 'sha256': '8b1563fdc809d7b65234d1df380d8580804680d0c5b56eb520e6dd486ffb83f8'}
SCHEMA = 'hepta.hia.build-profile-current-package.v1'
STATUS = 'SOURCE_HISTORY_ONLY_REQUIRES_FRESH_NATIVE_PRODUCTION'
EXECUTED_SOURCE = Path(__file__).read_bytes()
require, pin, canonical = retained.require, retained.pin, retained.canonical
native, lineage, custody = retained.native, retained.lineage, retained.custody
QUALIFICATION = dict(retained.QUALIFICATION)
QUALIFICATION['executed_python_code_attested'] = False


def reader_template(raw):
    result, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$', b'PROFILE_PIN = None', raw)
    require(count == 1, 'one complete current package profile binding required')
    return result


def bind_reader(template, profile_raw):
    """Replace only the unique None line with the canonical literal binding."""
    line = ('PROFILE_PIN = ' + repr(pin(profile_raw))).encode('ascii')
    result, count = re.subn(rb'(?m)^PROFILE_PIN = None$', lambda match: line, template)
    require(count == 1 and reader_template(result) == template,
            'current package pin binding changed another source statement')
    return result


def _index(record):
    require(type(record) is dict and set(record) == {'head', 'tree', 'commit_base64', 'entries'},
            'complete current source Git record differs')
    rows = {}
    for name, row in record['entries'].items():
        require(type(row) is dict and set(row) == {'blob', 'kind', 'mode'} and row['kind'] == 'blob',
                'current source Git entry differs')
        rows[name] = {'mode': row['mode'], 'git_blob': row['blob']}
    rows = data.checked_index(rows)
    require(data.git_tree(rows) == record['tree'], 'complete current Git tree differs')
    data.checked_commit(base64.b64decode(record['commit_base64'], validate=True),
                        record['head'], record['tree'])
    return rows


def _payload(packed, expected):
    require(pin(packed) == expected['compressed'], 'current source history bytes differ')
    raw = retained._inflate(packed, expected['raw'])
    value = json.loads(raw, object_pairs_hook=lineage._object)
    require(canonical(value) == raw and set(value) == {'schema', 'current_git', 'prior_buffers'}
            and value['schema'] == SCHEMA + '.history', 'current source history scope differs')
    return value


class CurrentCompositionSelection(retained.Selection):
    """A fresh explicit selector; never enters the historical public cache."""

    def __init__(self, root=ROOT, read=None):
        require(PROFILE_PIN is not None, 'current package source profile is not frozen')
        self._profile_raw = None
        self._history_raw = None
        self._new_namespaces = ()
        super().__init__(root, read)

    def take(self, name):
        raw = super().take(name)
        if name in SUPPORT:
            require(stat.S_IMODE(self.physical.files[self.root / name][1][2]) == 0o644,
                    'current package support mode differs')
        return raw

    def _load(self):
        require(type(self.physical) is retained.Capture,
                'current package requires the original complete physical capture owner')
        require(self.take(SELF) == EXECUTED_SOURCE,
                'executing current package selector differs from physical source')
        raw = self.take(PROFILE)
        require(pin(raw) == PROFILE_PIN, 'complete current package profile differs')
        value = json.loads(raw, object_pairs_hook=lineage._object)
        expected_fields = {'schema', 'status', 'qualification', 'reader_template', 'history',
                           'source_input', 'source_base', 'support', 'registration',
                           'initial_support', 'native_authority', 'cold_source_files'}
        require(set(value) == expected_fields and canonical(value) == raw
                and value['schema'] == SCHEMA and value['status'] == STATUS
                and value['qualification'] == QUALIFICATION
                and value['reader_template'] == pin(reader_template(EXECUTED_SOURCE))
                and value['source_base'] == {'head': data.RETAINED_BASE_HEAD,
                                             'tree': data.RETAINED_BASE_TREE},
                'current package profile changed its complete source scope')
        require(bind_reader(reader_template(EXECUTED_SOURCE), raw) == EXECUTED_SOURCE,
                'current package reader lacks the exact normal literal pin binding')
        require(set(value['support']) == set(SUPPORT) - {SELF, PROFILE, HISTORY},
                'current package support domain differs')
        for name, expected in value['support'].items():
            require(pin(self.take(name)) == expected, 'current package support changed: ' + name)
        packed = self.take(HISTORY)
        history = _payload(packed, value['history'])
        current = _index(history['current_git'])
        require({k: history['current_git'][k] for k in ('head', 'tree')} == value['source_input']
                and not set(GENERATED).intersection(current),
                'current package input source subject or generated domain differs')
        old_packed = self.take(retained.HISTORY)
        old_index, _ = data.retained_history(old_packed)
        old_raw = zlib.decompress(old_packed, 16 + zlib.MAX_WBITS)
        old_history = json.loads(old_raw, object_pairs_hook=lineage._object)
        domain = data.endpoint_domain(old_index, current)
        require(set(history['prior_buffers']) == set(domain['changed']) | set(domain['removed']),
                'complete current-to-retained source relation domain differs')
        prior = {}
        for name, row in history['prior_buffers'].items():
            require(type(row) is dict and set(row) == {'base64', 'bytes', 'sha256', 'git_blob'},
                    'retained source endpoint fields differ')
            before = base64.b64decode(row['base64'], validate=True)
            require(data.pin(before) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob')}
                    and row['git_blob'] == old_index[name]['git_blob'],
                    'complete retained source endpoint differs: ' + name)
            prior[name] = before
        self.profile, self.history = value, old_history
        self.base = {name: {'blob': row['git_blob'], 'kind': 'blob', 'mode': row['mode']}
                     for name, row in current.items()}
        self._current_index, self._retained_index = current, old_index
        self._prior_buffers, self._source_domain = prior, domain
        self.domains = {label: lineage.checked_git_index(row['git'])
                        for label, row in old_history['domains'].items()}
        require(set(self.domains) == {'final', 'public'}
                and old_history['domains']['final']['git']['head'] == retained.FINAL_BASE
                and old_history['domains']['public']['git']['head'] == retained.PUBLIC_BASE,
                'complete original historical domains differ')
        self._profile_raw, self._history_raw = raw, packed
        self._new_namespaces = tuple((module, custody._namespace(module))
                                     for module in (retained, data, sys.modules[__name__]))
        for name in current:
            self.base_read(name)
        require(set(value['registration']) == set(retained.REGISTRATION)
                and {name: pin(self.take(name)) for name in retained.REGISTRATION} == value['registration'],
                'current complete registration bytes differ')
        require(tuple(value['initial_support']) == retained._caller_initial_support(self),
                'current support differs from its complete physical initial declaration')
        self.verify()

    def base_read(self, name):
        """Read actual current bytes; only SELF has a named template comparison."""
        require(name in self.base, 'current package requested an undeclared source: ' + name)
        raw = self.take(name)
        comparison = reader_template(raw) if name == SELF else raw
        row = self._current_index[name]
        require(data.pin(comparison)['git_blob'] == row['git_blob']
                and stat.S_IMODE(self.physical.files[self.root / name][1][2])
                    == (0o755 if row['mode'] == '100755' else 0o644),
                'actual current source bytes or Git mode differ: ' + name)
        return raw

    def retained_base_read(self, name):
        """Return only the separately named d869 complete Git endpoint."""
        require(name in self._retained_index, 'retained base requested an undeclared path')
        if name in self._prior_buffers:
            raw = self._prior_buffers[name]
            if name in self._current_index:
                self.base_read(name)
            else:
                require(not os.path.lexists(self.root / name), 'removed source became physical')
        else:
            raw = self.base_read(name)
        require(data.pin(raw)['git_blob'] == self._retained_index[name]['git_blob'],
                'complete named retained base source differs')
        return raw

    def retained_read(self, label, name):
        require(label in self.domains and name in self.domains[label],
                'historical package reader requested an undeclared path')
        domain = self.history['domains'][label]
        if name in domain['absent']:
            require(not os.path.lexists(self.root / name), 'retired source became physical')
            row = domain['absent'][name]
            raw = base64.b64decode(row['base64'], validate=True)
            require(pin(raw) == {k: row[k] for k in ('bytes', 'sha256')}
                    and row['git_blob'] == self.domains[label][name]['blob'],
                    'complete absent historical source differs')
        else:
            actual = self.retained_base_read(name)
            row = domain['relations'].get(name)
            raw = retained.splices.project(actual, row, reverse=True) if row is not None else actual
            require(row is None or retained.splices.project(raw, row, reverse=False) == actual,
                    'complete named historical inverse and forward differ')
        require(lineage.git_hash('blob', raw) == self.domains[label][name]['blob'],
                'historical package complete Git endpoint differs')
        return raw

    def checked_current_sources(self, *, source_profile=None):
        for name in self.base:
            self.base_read(name)
        names = retained.manifest_names(self.take(retained.MANIFEST))
        inventory = lineage.literal_inventory(self.take(retained.INVENTORY), 'SOURCE_FILES')
        for name in (*retained.SIDECAR_SUPPORT, *retained.INTEGRATED_SUPPORT,
                     *retained.AUDIT_SUPPORT, *SUPPORT):
            require(names.count(name) == inventory.count(name) == 1,
                    'current package support absent or duplicated: ' + name)
        for name in names:
            require(name in self.base or name in GENERATED,
                    'current manifest includes an unbound source: ' + name)
            self.take(name)
        authority, cold = self.take(native.AUTHORITY), self.take(native.COLD_FILES)
        require(pin(authority) == self.profile['native_authority']
                and pin(cold) == self.profile['cold_source_files'],
                'current native authority/cold membership input differs')
        paths, cold_paths = json.loads(authority)['paths'], json.loads(cold)['files']
        domain_review = None
        if source_profile is None:
            require(len(paths) == len(set(paths)) == 1913
                    and len(cold_paths) == len(set(cold_paths)) == 1912
                    and set(paths) == set(cold_paths) | {native.CONTRACT}
                    and not set(SUPPORT).intersection(paths),
                    'current package changed the explicit 1913 native authority domain')
        else:
            if source_profile == 'native-budgeted-core-emit64-raw32-v1':
                from tools.hia_native_budgeted_core_optimized_package_domain import checked_catalogs
            elif source_profile == 'native-budgeted-core-native-pipeline-v1':
                from tools.hia_native_budgeted_core_pipeline_package_domain import checked_catalogs
            elif source_profile == 'private-header-core-native-pipeline-v1':
                from tools.hia_private_header_core_pipeline_package_domain import checked_catalogs
            elif source_profile == 'current-core-native-pipeline-v1':
                from tools.hia_current_core_pipeline_package_domain import checked_catalogs
            else:
                from tools.hia_current_core_package_domain import checked_catalogs
            domain_review = checked_catalogs(self, authority, cold, source_profile=source_profile)
        native_pins = {name: pin(self.base_read(name)) for name in paths}
        # These are the original complete fixed source-history endpoints.  No
        # current compiler, sidecar author replay or native product is inferred.
        sidecar = {}
        for name in retained.sidecar.NATIVE_PATHS:
            require(self.base_read(name) == self.retained_base_read(name),
                    'current sidecar body requires a new explicit native source relation')
            sidecar[name] = pin(self.retained_read('final', name))
        require(len(sidecar) == 5, 'complete five-source sidecar comparison domain differs')
        for label, row in self.history['domains'].items():
            for name in sorted(set(row['relations']) | set(row['absent'])):
                self.retained_read(label, name)
        self.verify()
        result = {'native_source_count': len(paths), 'cold_source_count': len(cold_paths),
                'native_sources_sha256': pin(canonical(native_pins))['sha256'],
                'manifest_source_count': len(names), 'construction_source_memberships': len(inventory),
                'current_input_source': self.profile['source_input'],
                'current_to_retained_counts': {k: len(v) for k, v in self._source_domain.items()},
                'five_sidecar_comparison_scope': 'FIXED_ORIGINAL_SOURCE_HISTORY_BYTES_ONLY',
                'five_sidecar_predecessors': sidecar,
                'qualification': dict(QUALIFICATION)}
        if domain_review is not None:
            result['explicit_native_source_profile'] = domain_review
        return result

    def verify(self):
        for module, expected in self._new_namespaces:
            require(sys.modules.get(module.__name__) is module,
                    'current package source relationship module changed')
            custody._verify_namespace(module, expected)
        if self._profile_raw is not None:
            require(canonical(self.profile) == self._profile_raw
                    and self.take(PROFILE) == self._profile_raw
                    and self.take(HISTORY) == self._history_raw,
                    'current package bound profile or complete history changed')
        super().verify()


# Only imports of this explicit module select the new class.  The old package
# module retains its own exact Selection/Capture guards and public cache.
Selection = CurrentCompositionSelection


def current_sdist_support(original, additional):
    selected = Selection(ROOT)
    try:
        from tests import hia_current_caller_input_profile as caller
        require(type(original) is tuple and original == retained._caller_initial_support(selected),
                'current support is not its complete physical initial declaration')
        require(type(additional) is tuple and len(additional) == len(set(additional)),
                'current additional support is noncanonical')
        current = tuple(name for name in original if name not in native.RETIRED) + additional
        resources = caller.resources(caller.roles(selected.base_read(caller.CONTRACT)))
        manifest = retained.manifest_names(selected.take(retained.MANIFEST))
        require(len(current) == len(set(current)) and not set(current).intersection(native.RETIRED)
                and set(current) | set(resources) == set(manifest),
                'current support/resources do not cover the exact actual manifest')
        return current
    finally:
        selected.verify()


def extend_caller_profile(base, read, extend_previous, *, source_profile=None):
    selected = Selection(ROOT, read)
    try:
        from tests import hia_current_caller_input_profile as caller
        raw = selected.take(caller.PROFILE)
        require(pin(raw) == caller.PROFILE_PIN and type(base) is dict and base == json.loads(raw)
                and callable(extend_previous), 'complete original caller fixture differs')
        current = selected.checked_current_sources(source_profile=source_profile)
        before = retained.manifest_names(selected.retained_read('public', retained.MANIFEST))
        after = retained.manifest_names(selected.take(retained.MANIFEST))
        require(set(before) - set(after) == set(native.RETIRED),
                'current package dropped an original public path outside the retired domain')
        initial = retained._caller_initial_support(selected)
        public_initial = retained._caller_initial_support(selected, label='public')
        require(set(public_initial) - set(initial) <= set(native.RETIRED),
                'current package initial support removed an original public declaration')
        resources = caller.resources(caller.roles(selected.base_read(caller.CONTRACT)))
        original = [name for name in initial if name not in native.RETIRED]
        additional = [name for name in after if name not in set(original) | set(resources)]
        require(len(original) == len(set(original))
                and set(after) == set(original) | set(additional) | set(resources),
                'current package support/resource partition differs from the actual manifest')
        result = deepcopy(base)
        result['original_sdist_support'], result['additional_sdist_support'] = original, additional
        result['current_manifest'] = pin(selected.take(retained.MANIFEST))
        result['current_contract'] = pin(selected.take(retained.public.AGENT_CONTRACT))
        result['current_resource_caller'] = pin(selected.take(caller.RESOURCE_CALLER))
        result['current_trace_sources'] = {name: pin(selected.take(name))
                                           for name in base['current_trace_sources']}
        result['original_caller_profile'] = deepcopy(base)
        result['retained_public_source_profile'] = selected.retained_public_profile()
        result['build_profile_current_package'] = {
            'profile': {'path': PROFILE, **PROFILE_PIN}, 'status': STATUS, 'current': current,
            'retired_current_paths': sorted(native.RETIRED),
            'historical_source_comparison_is_separately_named': True,
            'old_public_cache_used': False, 'qualification': dict(QUALIFICATION)}
        return result
    finally:
        selected.verify()


def original_public_caller_source(root, raw, read):
    selected = Selection(root, read)
    try:
        require(Path(root).absolute() == ROOT and raw == selected.take(retained.public.CALLER),
                'current CLI comparison is not its actual physical source')
        return selected.retained_read('public', retained.public.CALLER)
    finally:
        selected.verify()


def require_current_native_production(*args, **kwargs):
    retained.require_current_native_production(*args, **kwargs)
