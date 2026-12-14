"""Select the reviewed word32 source for fresh original record bootstraps.

Only two callbacks change in a private original function scope. B0 retains
the hosted trust boundary; B1, B2 and nonzero-workspace B3 execute anew.
Component success cannot qualify complete cold execution or retirement.
"""
from __future__ import annotations
import argparse
import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import traceback
from types import FunctionType

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import qualify_hia_verified_record_bootstrap as original
from tools import qualify_hia_selfhost as selfhost
from tools import hia_native_encoder_source_successor as identity
from tools import hia_current_compiler_source_successor as compiler

SELF = 'tools/qualify_hia_current_verified_record_bootstrap.py'
PROFILE = 'word32-selfhost-record-bootstrap-v1'
ORIGINAL = 'tools/qualify_hia_verified_record_bootstrap.py'
ORIGINAL_PIN = {'bytes': 13378,
                'sha256': '065785d53b0994f794c1b2b76c2b402cf3699f342c3f8c4f08b672c0685adfa7'}
CURRENT_SOURCE = {'bytes': 475486,
                  'sha256': '0970f0d5fecf96f0e8fd206ff269202705760fcd8a484cde2776527b19435df2'}
CURRENT_COMPILER = {'bytes': 646696,
                    'sha256': '6a36d0579215aa5be10caa52c1de632589e5a25003d7ac58dea6936b60d8c2d3'}
EXECUTED_SOURCE = Path(__file__).read_bytes()
_ORIGINAL_SOURCE = Path(original.__file__).read_bytes()
_SELFHOST_SOURCE = Path(selfhost.__file__).read_bytes()
_ORIGINAL_BINDINGS = dict(vars(original))


def require(value, message):
    if not value:
        raise ValueError('current record bootstrap: ' + message)


def pin(raw):
    require(type(raw) is bytes, 'complete immutable source bytes required')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _literal_bindings(module, raw):
    for node in ast.parse(raw).body:
        if not isinstance(node, ast.Assign):
            continue
        try:
            expected = ast.literal_eval(node.value)
        except (ValueError, TypeError):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name):
                actual = vars(module).get(target.id)
                require(type(actual) is type(expected)
                        and json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True),
                        'loaded literal binding differs: ' + target.id)


def checked_loaded_sources():
    require(Path(__file__).resolve(strict=True) == ROOT / SELF
            and (ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
            'executing current entry source changed')
    require(Path(original.__file__).resolve(strict=True) == ROOT / ORIGINAL
            and (ROOT / ORIGINAL).read_bytes() == _ORIGINAL_SOURCE
            and pin(_ORIGINAL_SOURCE) == ORIGINAL_PIN,
            'complete original bootstrap source differs')
    require(Path(selfhost.__file__).resolve(strict=True) == ROOT / 'tools/qualify_hia_selfhost.py'
            and Path(selfhost.__file__).read_bytes() == _SELFHOST_SOURCE,
            'original seed or generation source changed')
    for module, raw in ((original, _ORIGINAL_SOURCE), (selfhost, _SELFHOST_SOURCE),
                        (sys.modules[__name__], EXECUTED_SOURCE)):
        identity.loaded_functions(module, raw)
        _literal_bindings(module, raw)
    require(set(vars(original)) == set(_ORIGINAL_BINDINGS)
            and all(vars(original)[name] is value for name, value in _ORIGINAL_BINDINGS.items()),
            'original bootstrap namespace changed')
    require(original.build_seed is selfhost.build_seed
            and original.compile_stage is selfhost.compile_stage
            and original.source_manifest is selfhost.source_manifest
            and original.SOURCE == selfhost.SOURCE == ROOT / compiler.SOURCE
            and original.ROOT == selfhost.ROOT == ROOT,
            'original bootstrap execution binding changed')


def current_compiler_binding(source):
    checked_loaded_sources()
    require(pin(source) == CURRENT_SOURCE, 'unreviewed complete current compiler source')
    compiler.checked_current_source(source)
    held = compiler.Capture(ROOT)
    try:
        generation = compiler.checked_generations(ROOT)
        require(generation['source'] == CURRENT_SOURCE
                and generation['compiler'] == CURRENT_COMPILER
                and generation['historical_qualification_reused'] is False
                and generation['full_cold_qualification'] is False
                and generation['whole_program_retirement'] is False,
                'current construction source or generation binding differs')
        return {
            'schema': 'hepta.verified-record-current-source-binding.v2',
            'source_profile': PROFILE,
            'source': {'path': compiler.SOURCE, **CURRENT_SOURCE},
            'construction': deepcopy(generation['construction']),
            'historical_expected_compiler': {
                'bytes': original.EXPECTED_BYTES, 'sha256': original.EXPECTED_SHA256},
            'retained_record_source': deepcopy(original.CURRENT_SOURCE),
            'retained_record_compiler': deepcopy(original.CURRENT_COMPILER),
            'expected_compiler': dict(CURRENT_COMPILER),
            'source_relation': held.record(),
            'historical_qualification_reused': False,
            'full_cold_qualification': False, 'whole_program_retirement': False,
        }
    finally:
        held.verify()


def manifest():
    checked_loaded_sources()
    held = compiler.Capture(ROOT)
    try:
        result = original.manifest()
        for name, row in held.record()['inputs'].items():
            require(name not in result or result[name] == row['sha256'],
                    'source manifests disagree: ' + name)
            result[name] = row['sha256']
        result[SELF] = pin(EXECUTED_SOURCE)['sha256']
        return result
    finally:
        held.verify()


def selected_bootstrap():
    checked_loaded_sources()
    scope = dict(vars(original), manifest=manifest,
                 current_compiler_binding=current_compiler_binding)
    require({name for name in scope if scope[name] is not vars(original)[name]}
            == {'manifest', 'current_compiler_binding'},
            'current selection replaced another original bootstrap binding')
    function = FunctionType(original.bootstrap.__code__, scope, original.bootstrap.__name__,
                            original.bootstrap.__defaults__, original.bootstrap.__closure__)
    function.__kwdefaults__ = original.bootstrap.__kwdefaults__
    require(function.__code__ is original.bootstrap.__code__
            and function.__globals__ is not vars(original),
            'original bootstrap code or private scope differs')
    return function


def bootstrap(output, *, source_profile):
    require(type(source_profile) is str and source_profile == PROFILE,
            'the explicit word32 record source profile is required')
    checked_loaded_sources()
    held = compiler.Capture(ROOT)
    result = selected_bootstrap()(Path(output))
    try:
        held.verify()
        checked_loaded_sources()
    except BaseException:
        # This path runs only after our original bootstrap returned from its
        # newly created output. A later source failure must revoke its pass.
        report_path = Path(output) / 'report.json'
        report = json.loads(report_path.read_bytes())
        require(report['source_binding']['source_profile'] == PROFILE,
                'current bootstrap output ownership differs')
        report.update(passed=False, current_source_selection_error=traceback.format_exc())
        original.save(report_path, report)
        raise
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-profile', required=True, choices=(PROFILE,))
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    bootstrap(args.output, source_profile=args.source_profile)


if __name__ == '__main__':
    main()
