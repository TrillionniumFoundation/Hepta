"""Replay the original native consumer methods against fresh selected deliveries."""
from contextlib import ExitStack
from functools import partial
import json
import os
from pathlib import Path
import shutil
import sys
import unittest
from unittest.mock import patch

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import ORIGINAL, PROFILES, inputs, need, read, pin
from tests import (test_hia_core_patch_cli as patch_cli, test_hia_core_patch_result_cli as result_cli,
                   test_hia_core_patch_native as patch_native, test_hia_core_workspace_materialize_native as workspace)


def main(work):
    compiler, cold, options = inputs(work)
    wheels = {}
    records = {}

    def product(kind, name, copy):
        root = work / ('selected-' + kind)
        target = copy / Path(name).name
        shutil.copyfile(root / name, target)
        need(pin(target) == ORIGINAL[kind][name]['sha256'], 'selected product ' + name)
        return target

    class PatchConsumer(patch_native.CorePatchNativeTests):
        kind = 'patch'

        @classmethod
        def setUpClass(cls):
            super().setUpClass()
            # Preserve the original setup and use copies for the test's destructive controls.
            root = cls.folder / 'selected'
            root.mkdir(mode=0o700)
            cls.manifest = product(cls.kind, 'manifest.json', root)
            cls.admission_manifest = product(cls.kind, 'admission-manifest.json', root)
            for manifest, key, image_type in ((cls.manifest, 'native', type(cls.native)),
                                               (cls.admission_manifest, 'admission', type(cls.admission))):
                data = read(manifest)
                image = product(cls.kind, data['image_path'], root)
                need(pin(image) == data['image_sha256'] and data['compiler_sha256'] == pin(compiler), 'image')
                setattr(cls, key, image_type(image.read_bytes(), pin(image)))
            receipts = read(work / ('selected-' + cls.kind) / 'build.json')['native_compile_receipts']
            cls.receipt, cls.admission_receipt = receipts['patch'], receipts['admission']

        @classmethod
        def tearDownClass(cls):
            try:
                wheel, = (cls.folder / 'wheels').glob('*.whl')
                wheels[cls.kind] = pin(wheel)
                shutil.copyfile(wheel, work / (cls.kind + '.whl'))
            finally:
                super().tearDownClass()

    class ResultConsumer(PatchConsumer):
        kind = 'patch_result'

    class WorkspaceConsumer(workspace.CoreWorkspaceMaterializerNativeTests):
        @classmethod
        def setUpClass(cls):
            super().setUpClass()
            root = cls.folder / 'selected'
            root.mkdir(mode=0o700)
            cls.executable = product('workspace', 'hia-workspace-elf', root)
            cls.executable.chmod(0o700)
            cls.manifest = product('workspace', 'materializer/manifest.json', root)
            data = read(cls.manifest)
            image = product('workspace', 'materializer/' + data['image_path'], root)
            cls.native = type(cls.native)(image.read_bytes(), pin(image))

    with ExitStack() as stack:
        for key in ('PATCH', 'PATCH_CLI', 'PATCH_RESULT_CLI'):
            stack.enter_context(patch.dict(os.environ, {'HEPTA_HIA_CORE_' + key + '_COLD_REPORT': str(cold)}))
        for module in (patch_cli, result_cli):
            stack.enter_context(patch.object(module, 'build', partial(module.build, **options)))
        for tests, count in ((patch_cli.CorePatchCliNativeTests, 8), (result_cli.CorePatchResultCliNativeTests, 10),
                             (WorkspaceConsumer, 8), (PatchConsumer, 13), (ResultConsumer, 13)):
            suite = unittest.defaultTestLoader.loadTestsFromTestCase(tests)
            ids = sorted(t._testMethodName for t in suite)
            outcome = unittest.TextTestRunner(verbosity=2).run(suite)
            need(outcome.wasSuccessful() and not outcome.skipped and not outcome.expectedFailures
                 and outcome.testsRun == len(set(ids)) == count, 'consumer ' + tests.__name__)
            records[tests.__name__] = ids
    need(len(wheels) == 2, 'wheel tests missing')
    print(json.dumps({'schema': 'hepta.hia.native-core-pair-consumers.v1', 'status': 'PASS',
                      'selected_replays': sum(map(len, records.values())), 'methods': records,
                      'wheels': wheels, 'source_builder_manifest_sha256': options['source_builder_manifest_sha256'],
                      'production_activated': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
