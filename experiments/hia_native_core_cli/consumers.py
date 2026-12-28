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
from tests import test_hia_core_json_cli as cli, test_hia_program_selfhost as api
from tools import build_hia_core_json_cli as subject
from tools.run_hia_unittest_gate import complete_result


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def main(work):
    record = work / 'builder/build.json'
    expected = pin(record)
    original = subject.build
    paths = {profile: work / ('selected-' + profile) / 'hia-core-json' for profile in ('flat', 'elf', 'exec')}
    images = {k: pin(p) for k, p in paths.items()}
    counts = dict.fromkeys(paths, 0)
    api_builds = []
    ids = []
    setup = cli.CoreJsonCliNativeTests.setUpClass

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
        if (exe.read_bytes() != paths['elf'].read_bytes()
                or (exe.parent / 'compiler-manifest.json').read_bytes() !=
                (paths['elf'].parent / 'compiler-manifest.json').read_bytes()):
            raise ValueError('public API received a different selected compiler')
        api_builds.append(pin(exe))
        return exe

    def use_selected(cls):
        setup()
        for old, current in zip(cls.executables, paths.values(), strict=True):
            if old.read_bytes() != current.read_bytes():
                raise ValueError('native product differs from the independent test construction')
        cls.executables = list(paths.values())

    class Result(unittest.TextTestResult):
        def startTest(self, test):
            ids.append(test.id())
            super().startTest(test)

    sys.addaudithook(observe)
    with ExitStack() as stack:
        stack.enter_context(patch.object(cli.CoreJsonCliNativeTests, 'setUpClass', classmethod(use_selected)))
        stack.enter_context(patch.object(subject, 'build', selected))
        stack.enter_context(patch.dict(os.environ, {'HEPTA_HIA_SOURCE_BUILD_COLD_REPORT': str(work / 'cold1.json')}))
        suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(m) for m in (cli, api))
        total = suite.countTestCases()
        result = unittest.TextTestRunner(verbosity=2, resultclass=Result).run(suite)
    if (not complete_result(result, total) or len(set(ids)) != total
            or not all(counts.values()) or api_builds != [images['elf']] or pin(record) != expected
            or any(pin(p) != images[k] for k, p in paths.items())):
        raise ValueError('consumer coverage, execution or custody')
    print(json.dumps({'schema': 'hepta.hia.native-core-cli-consumers.v1', 'status': 'PASS',
                      'direct_or_traced_starts': counts, 'product_sha256': images,
                      'selected_api_builds': len(api_builds), 'tests': sorted(ids), 'test_count': total,
                      'preserved_original_compiler_and_vm_checks': True}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
