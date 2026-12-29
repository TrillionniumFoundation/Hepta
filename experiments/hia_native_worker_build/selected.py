"""Replay unchanged native behavior tests with the optional HIA build route."""
from contextlib import ExitStack
from importlib import import_module
import json
import os
from pathlib import Path
import shutil
import sys
import unittest
from unittest.mock import patch

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import BUILDERS, need, read, inputs, pin
from tools import build_hia_json_preflight

GROUPS = {
    'transition': ('owned_lease_transition_native.TransitionNativeTests',),
    'worker': ('worker_report_native.WorkerReportNativeTests', 'json_wire_native.WireNativeTests',
               'json_wire_entry.EntryNativeTests', 'json_wire_cache.WireCacheNativeTests'),
    'effects': ('execution_budget_native.ExecutionBudgetNativeTests',
                'retirement_state_native.RetirementStateNativeTests'),
    'ledger': ('slot_ledger_native.SlotLedgerNativeTests', 'slot_result_native.SlotResultNativeTests'),
    'agent': ('agent_identity_native.AgentIdentityNativeTests', 'agent_data_json_native.AgentDataJsonNativeTests',
              'agent_binary64_native.AgentBinary64NativeTests', 'agent_binary64_format_native.AgentBinary64FormatNativeTests'),
    'integration': ('slot_ledger_native_integration.SlotLedgerNativeIntegrationTests',),
}


def main(work, group):
    compiler, cold, options = inputs(work)
    calls, nested, legacy = [], [], []
    names = ['tests.test_hia_' + name for name in GROUPS[group]]

    def select(build, role):
        def run(*args, **kwargs):
            manifest = build(*args, **kwargs, **options)
            selected = work / ('selected-' + role)
            need(manifest.read_bytes() == (selected / 'manifest.json').read_bytes()
                 and (manifest.parent / 'build.json').read_bytes() == (selected / 'build.json').read_bytes(),
                 'unexpected HIA fixture selection ' + role)
            calls.append(role)
            return manifest
        return run

    candidate = build_hia_json_preflight.build

    def build_candidate(*args, **kwargs):
        manifest = candidate(*args, **kwargs, **options)
        receipt = read(manifest.parent / 'native-source-builder/receipt.json')
        need(receipt['source_builder_manifest_sha256'] == options['source_builder_manifest_sha256']
             and not receipt['python_compile_or_manifest_fallback'], 'candidate handoff')
        nested.append(receipt['candidate'])
        return manifest

    def install(cls, role, field='manifest'):
        # Keep the independent B1/B2 and VM witness. Require its executable image to agree
        # before loading the actual cold-selected product into this temporary fixture.
        target = getattr(cls, field)
        path = BUILDERS[role].build(cls.folder / ('selected-' + role), compiler, cold)
        old, new = read(target), read(path)
        raw = (path.parent / new['image_path']).read_bytes()
        need(raw == (target.parent / old['image_path']).read_bytes()
             and {**old, 'image_path': new['image_path']} == new, 'B2 fixture differs ' + role)
        shutil.copyfile(path.parent / new['image_path'], target.parent / new['image_path'])
        shutil.copyfile(path, target)
        if field == 'manifest':
            cls.native = type(cls.native)(raw, new['image_sha256'])
        legacy.append(role)

    def setup(original, role):
        def run(cls):
            original(cls)
            install(cls, role)
            if role == 'agent_binary64':
                install(cls, 'agent_data_json', 'data_manifest')
        return classmethod(run)

    with ExitStack() as stack:
        for name, builder in BUILDERS.items():
            stack.enter_context(patch.object(builder, 'build', select(builder.build, name)))
        stack.enter_context(patch.object(build_hia_json_preflight, 'build', build_candidate))
        if group == 'transition':
            role = 'owned_lease_transition'
            manifest = BUILDERS[role].build(work / 'transition-replay', compiler, cold)
            # The fixture reads its manifest once at import, before any test setup.
            stack.enter_context(patch.dict(os.environ, {
                'HEPTA_OWNED_LEASE_TEST_TRANSITION_MANIFEST': str(manifest)}))
        if group == 'agent':
            for name in names:
                module, attr = name.rsplit('.', 1)
                cls = getattr(import_module(module), attr)
                role = module.split('test_hia_')[1].removesuffix('_native')
                stack.enter_context(patch.object(cls, 'setUpClass', setup(cls.setUpClass.__func__, role)))
        suite = unittest.defaultTestLoader.loadTestsFromNames(names)
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        need(result.wasSuccessful() and result.testsRun > 0 and not result.skipped
             and not result.expectedFailures and not result.unexpectedSuccesses, 'incomplete replay')
    need(calls, 'selection was not exercised')
    print(json.dumps({'schema': 'hepta.hia.native-worker-replay.v1', 'status': 'PASS',
                      'group': group, 'tests': result.testsRun, 'selected': calls,
                      'candidate_roles': nested, 'independent_fixture_matches': legacy,
                      'cold_report_sha256': pin(cold), 'production_activated': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True), sys.argv[2])
