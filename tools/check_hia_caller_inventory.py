"""Load caller inventories before native gates; this is not native qualification."""
from __future__ import annotations

import argparse
import ast
from contextlib import contextmanager
import hashlib
import importlib
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

QUALIFIERS = tuple('tools.qualify_hia_' + name + '_callers' for name in (
    'machine_object', 'byte_wrapper', 'core_emitter', 'core_lowering',
    'machine_state', 'machine_instructions'))
DENOMINATORS = {
    'component': 'component_denominator',
    'original-machine': 'original_machine_denominator',
    'original-core': 'original_core_denominator',
    'original-callers': 'guarded_original_caller_denominator',
}


def source_pins():
    return {
        str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
        for directory in ('hepta', 'tests', 'tools')
        for path in sorted((ROOT / directory).rglob('*.py'))
    }


@contextmanager
def forbid_test_execution(attempts):
    def forbidden(*args, **kwargs):
        attempts.append('unittest execution attempted during loader-only preflight')
        raise RuntimeError(attempts[-1])

    with (patch.object(unittest.TestCase, 'run', forbidden),
          patch.object(unittest.TestCase, 'debug', forbidden),
          patch.object(unittest.TestSuite, 'run', forbidden),
          patch.object(unittest.TestSuite, 'debug', forbidden),
          patch.object(unittest.TextTestRunner, 'run', forbidden)):
        yield


def declared_groups(module):
    """Read existing group tuples and report denominators without running main."""
    tree = ast.parse(Path(module.__file__).read_text())
    mains = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main']
    if len(mains) != 1:
        raise ValueError('expected exactly one qualifier main declaration')
    loops = [n for n in ast.walk(mains[0])
             if isinstance(n, ast.For) and isinstance(n.iter, ast.Tuple)
             and n.iter.elts and isinstance(n.iter.elts[0], ast.Tuple)
             and n.iter.elts[0].elts and isinstance(n.iter.elts[0].elts[0], ast.Constant)
             and n.iter.elts[0].elts[0].value == 'component']
    if len(loops) != 1:
        raise ValueError('expected exactly one caller-group declaration')
    denominators = {}
    for node in ast.walk(mains[0]):
        if isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values):
                if isinstance(key, ast.Constant) and key.value in DENOMINATORS.values():
                    if key.value in denominators:
                        raise ValueError('duplicate report denominator: ' + key.value)
                    denominators[key.value] = ast.literal_eval(value)
    groups = []
    for row in loops[0].iter.elts:
        if not isinstance(row, ast.Tuple) or len(row.elts) not in (4, 5):
            raise ValueError('unsupported caller-group declaration')
        label, names, count = row.elts[:3]
        label, count = ast.literal_eval(label), ast.literal_eval(count)
        if not isinstance(names, ast.Name) or label not in DENOMINATORS:
            raise ValueError('unsupported caller-group fields')
        modules = getattr(module, names.id)
        if (type(count) is not int or count <= 0
                or not isinstance(modules, (tuple, list)) or not modules
                or not all(isinstance(name, str) for name in modules)):
            raise ValueError('invalid caller-group modules or count')
        frozen = None
        if len(row.elts) == 5:
            node = row.elts[3]
            frozen = getattr(module, node.id) if isinstance(node, ast.Name) else ast.literal_eval(node)
        groups.append(dict(qualifier=module.__name__, label=label, modules=list(modules),
                           expected_methods=count, report_denominator=denominators[DENOMINATORS[label]],
                           frozen_ids=None if frozen is None else list(frozen),
                           declaration_line=row.lineno))
    labels = (['component', 'original-machine', 'original-core']
              if hasattr(module, 'ORIGINAL_IDS') else ['component', 'original-callers'])
    if [row['label'] for row in groups] != labels:
        raise ValueError('caller-group labels/order differ from qualifier family')
    return groups


def compare_loaded_group(declaration, loaded_ids, loader_errors, frozen_ids=None):
    row = dict(declaration, loaded_ids=list(loaded_ids), loader_errors=list(loader_errors))
    frozen = declaration['frozen_ids'] if frozen_ids is None else frozen_ids
    row['frozen_ids'] = None if frozen is None else list(frozen)
    diagnostics = []
    count = declaration['expected_methods']
    if loader_errors:
        diagnostics.append('unittest loader errors')
    if len(loaded_ids) != count:
        diagnostics.append('loaded count differs from qualifier declaration')
    if len(set(loaded_ids)) != len(loaded_ids):
        diagnostics.append('duplicate loaded test IDs')
    if (type(declaration['report_denominator']) is not int
            or declaration['report_denominator'] != count):
        diagnostics.append('report denominator differs from group declaration')
    if frozen is not None:
        if len(set(frozen)) != len(frozen):
            diagnostics.append('duplicate frozen test IDs')
        if list(loaded_ids) != list(frozen):
            diagnostics.append('loaded IDs differ from frozen IDs/order')
    row['diagnostics'] = diagnostics
    row['inventory_matches'] = not diagnostics
    return row


def check_inventory():
    report = dict(schema='hepta.hia.caller-inventory-preflight.v1', scope='LOADER_ONLY',
                  status='FAIL', tests_executed=0, native_executed=False,
                  native_qualification_established=False, execution_guard_attempts=[], groups=[],
                  source_pin_scope='all Python files under hepta, tests, and tools',
                  source_before=source_pins())
    try:
        # Loading must not select an inherited installed native owner.
        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith('HEPTA_')}
        with (forbid_test_execution(report['execution_guard_attempts']),
              patch.dict(os.environ, environment, clear=True)):
            qualifiers = [importlib.import_module(name) for name in QUALIFIERS]
            original_ids = list(qualifiers[0].ORIGINAL_IDS)
            for qualifier in qualifiers:
                for declaration in declared_groups(qualifier):
                    loader = unittest.TestLoader()
                    suite = loader.loadTestsFromNames(declaration['modules'])
                    loaded = [test.id() for test in qualifier.flatten(suite)]
                    frozen = (original_ids if declaration['label'] == 'original-callers'
                              else declaration['frozen_ids'])
                    report['groups'].append(compare_loaded_group(
                        declaration, loaded, loader.errors, frozen))
        if report['groups'] and all(row['inventory_matches'] for row in report['groups']):
            report['status'] = 'PASS'
    except Exception as exc:
        report['exception'] = f'{type(exc).__name__}: {exc}'
    report['source_after'] = source_pins()
    report['source_stable'] = report['source_before'] == report['source_after']
    if not report['source_stable'] or report['execution_guard_attempts']:
        report['status'] = 'FAIL'
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, help='Write the complete loader-only JSON receipt.')
    args = parser.parse_args()
    report = check_inventory()
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
    print(json.dumps({key: report[key] for key in (
        'schema', 'scope', 'status', 'tests_executed', 'native_executed', 'source_stable')}
        | {'groups': len(report['groups']), 'exception': report.get('exception'),
           'mismatches': [dict(qualifier=row['qualifier'], label=row['label'],
                               diagnostics=row['diagnostics'])
                          for row in report['groups'] if not row['inventory_matches']]}))
    return 0 if report['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
