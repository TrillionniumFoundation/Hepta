"""Keep the original setup, independent oracles and limits, then exercise the selected products."""
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from importlib import import_module
from tools.hia_filter_native_build import PROFILES
from tools.run_hia_unittest_gate import complete_result
from tools import build_hia_core_workspace_json_cli as subject

TARGETS = {
    'agent-slice': ('agent_slice_native', 'AgentSliceNativeTests'),
    'elf-linker': ('elf_linker', 'ElfLinkerNativeTests'),
    'agent-snapshot-json': ('agent_snapshot_json_native', 'AgentSnapshotJsonNativeTests'),
    'core-admission': ('core_admission_cli', 'CoreAdmissionCliNativeTests'),
    'core-workspace-facts': ('core_workspace_facts_native', 'CoreWorkspaceFactsNativeTests'),
    'core-workspace-json': ('core_workspace_json_cli', 'CoreWorkspaceJsonCliNativeTests'),
}

def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def main(work):
    record = work / 'builder/build.json'
    expected = pin(record)
    original = subject.build
    rows = json.loads(Path(__file__).with_name('original.json').read_bytes())
    names = {row['key']: row['module'] for row in rows}
    paths = {k: work / ('selected-' + names[k]) / p.name for k, p in PROFILES.items()}
    modules = {key: import_module('tests.test_hia_' + name) for key, (name, _) in TARGETS.items()}
    images = {k: pin(p) for k, p in paths.items()}
    counts = dict.fromkeys(paths, 0)
    api_builds = []
    ids = []

    def observe(event, args):
        if event == 'subprocess.Popen':
            _, argv, _, _ = args
            for name, path in paths.items():
                if str(path) in argv:
                    counts[name] += 1

    def selected(*args, **kwargs):
        with patch.object(subject, 'compile_stage', side_effect=AssertionError('host compilation')), \
                patch.object(subject, 'invoke', side_effect=AssertionError('host packing')), \
                patch('tools.qualify_hia_selfhost.compile_stage', side_effect=AssertionError('host frontend')):
            exe = original(*args, **kwargs, source_builder_manifest=record, source_builder_manifest_sha256=expected)
        if exe.read_bytes() != paths['core-workspace-json'].read_bytes():
            raise ValueError('public API received a different workspace product')
        api_builds.append(pin(exe))
        return exe

    def using(setup, current):
        def use_selected(cls):
            setup()
            if cls.executable.read_bytes() != current.read_bytes():
                raise ValueError('native product differs from independent test construction')
            cls.executable = current

        return classmethod(use_selected)

    class Result(unittest.TextTestResult):
        def startTest(self, test):
            ids.append(test.id())
            super().startTest(test)

    sys.addaudithook(observe)
    with ExitStack() as stack:
        for key, module in modules.items():
            cls = getattr(module, TARGETS[key][1])
            stack.enter_context(patch.object(cls, 'setUpClass', using(cls.setUpClass, paths[key])))
        stack.enter_context(patch.object(subject, 'build', selected))
        stack.enter_context(patch.dict(os.environ, {
            'HEPTA_HIA_CORE_ADMISSION_CLI_COLD_REPORT': str(work / 'cold1.json'),
            'HEPTA_HIA_CORE_MODULE_GRAPH_COLD_REPORT': str(work / 'cold1.json'),
        }))
        suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(m) for m in modules.values())
        total = suite.countTestCases()
        result = unittest.TextTestRunner(verbosity=2, resultclass=Result).run(suite)
    if (not complete_result(result, total) or len(set(ids)) != total
            or not all(counts.values()) or api_builds != [images['core-workspace-json']] or pin(record) != expected
            or any(pin(p) != images[k] for k, p in paths.items())):
        raise ValueError('consumer coverage, execution or custody')
    print(json.dumps({'schema': 'hepta.hia.native-filters-consumers.v1', 'status': 'PASS',
                      'direct_or_traced_starts': counts, 'product_sha256': images,
                      'selected_api_builds': len(api_builds), 'tests': sorted(ids), 'test_count': total,
                      'preserved_original_compiler_and_vm_checks': True}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
