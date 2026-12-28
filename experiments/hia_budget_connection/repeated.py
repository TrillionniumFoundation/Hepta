"""Repeat the original lock test and compare both producers against the historical bytes."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import sqlite3
import sys
import unittest
from unittest.mock import patch

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from experiments.hia_native_worker_build.audit import inputs, pin, need, read, ORIGINAL
from tools import build_hia_execution_budget as owner


def main(work):
    compiler, cold, options = inputs(work)
    from tests.test_hia_execution_budget_native import ExecutionBudgetNativeTests as Case
    method = 'test_actual_dedicated_transaction_cannot_capture_ordinary_writer'
    build = owner.build
    rows = []
    for selected in (False, True):
        reference = work / ('selected-execution_budget' if selected else 'ordinary-execution_budget')
        calls = []

        def observed(output, supplied_compiler, report):
            need(supplied_compiler == compiler and report == cold, 'unexpected cold fixture')
            manifest = build(output, compiler, cold, **(options if selected else {}))
            for key, identity in ORIGINAL['execution_budget'].items():
                need(pin(output / key) == identity['sha256'] and (output / key).read_bytes() == (reference / key).read_bytes(),
                     'changed product')
            record = read(output / 'build.json')
            if selected:
                need((output / 'build.json').read_bytes() == (reference / 'build.json').read_bytes(),
                     'changed native build record')
            else:
                # The original compiler includes volatile durations and absolute output paths.
                # Validate both before comparing every deterministic field.
                expected = read(reference / 'build.json')
                for item, directory in ((record, output), (expected, reference)):
                    receipt = item['native_compile_receipt']
                    wall, duration = receipt.pop('wall_elapsed_ns'), receipt.pop('native_elapsed_ns')
                    image = Path(receipt.pop('produced_image'))
                    need(type(wall) is type(duration) is int and wall >= duration > 0
                         and image == directory / item['manifest']['image_path']
                         and pin(image) == receipt['produced_sha256'], 'ordinary compile observations')
                need(record == expected, 'changed ordinary build record')
            need(('native_build_receipt' in record) == selected, 'unexpected builder')
            calls.append(pin(manifest))
            return manifest

        with ExitStack() as stack:
            stack.enter_context(patch.dict(os.environ, {'HEPTA_HIA_EXECUTION_BUDGET_COLD_REPORT': str(cold)}))
            stack.enter_context(patch.object(owner, 'build', observed))
            suite = unittest.TestSuite(Case(method) for _ in range(8))
            result = unittest.TextTestRunner(verbosity=2).run(suite)
            need(result.testsRun == 8 and result.wasSuccessful() and not result.skipped and not result.expectedFailures
                 and not result.unexpectedSuccesses and len(calls) == 1, 'ordinary writer did not finish')
        rows.append({'source_builder_selected': selected, 'tests': result.testsRun, 'manifest_sha256': calls[0]})
    print(json.dumps({'schema': 'hepta.hia.budget-connection-contention.v1', 'status': 'PASS',
                      'python': sys.version.split()[0], 'sqlite': sqlite3.sqlite_version,
                      'cold_report_sha256': pin(cold), 'method': method, 'observations': rows},
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
