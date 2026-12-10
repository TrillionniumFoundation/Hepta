"""Compose exact COMMON/operator declarations over the retained typed sources.

The complete 142625-byte metadata recovers the complete 141140-byte operator
declaration, whose existing inverse recovers the original u64 declaration.
The original 17-file receipt remains byte identical. New operator and C author
files have their own explicit physical inventory; no historical input domain
is extended. This development selection grants no native qualification.
"""
from __future__ import annotations

import argparse
import ast
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace

from tools import hia_borrowed_u64_operator_profile as operator
from tools import hia_borrowed_u64_preparation_receipt as receipt
from tools import hia_typed_current_source_profile as typed

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_common_operator_successor.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE = 'typed-current-common-operator-workspace-1924-v1'
METADATA = operator.retained.METADATA
CURRENT_METADATA = (142625, '03dbb90872448479c3fcb53ef9eb29348253e9d6ff4bd22dfc59922c71c86c8c')
OPERATOR_SOURCE = (2596, '4af43e56be5d86a8188653e840bc52bd01ffcfba7b0748e2e928b35f3380385d')
RETAINED_RECEIPT = (5404, '5306dbdad0c28c1bf8a64fbf75d10f9929e8a2c93a93b0dbf8ed19d1892f7775')
RECEIPT_PATH = 'tools/hia_borrowed_u64_preparation_receipt.py'
TYPED_SOURCE = (6370, 'ecb57fa01c3020ffe6b0539a7189e1bff6786aba5007ea4a0b16ef01fb9af0c8')
SERVICE_SOURCE = (5679, '5fe851e4d62c8821f4310f7c21edaa7a31ef4e9291108130c0f89acbb4780093')
require, pin = operator.retained.require, operator.retained.pin
SERVICE = typed.current.service
SOURCES = (SELF, RECEIPT_PATH, 'tools/hia_borrowed_u64_operator_profile.py',
           'tools/hia_borrowed_u64_cold_profile.py',
           'tools/hia_typed_current_source_profile.py',
           'tools/hia_current_native_source_profile.py',
           'tools/hia_front_word_c2_service_profile.py', METADATA, typed.AUTHORITY)


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def metadata_operator(raw):
    """Recover every operator byte, only from the exact reviewed successor."""
    require(pin(raw) == CURRENT_METADATA, 'unreviewed complete COMMON/operator metadata')
    current = json.loads(raw)
    require(encoded(current) == raw and 'native_static_elf_linker' in current,
            'complete canonical COMMON/operator metadata required')
    common = current.pop('native_static_elf_linker')
    previous = encoded(current)
    require(pin(previous) == operator.OPERATOR_METADATA,
            'complete COMMON/operator metadata inverse differs')
    operator.metadata_retained(previous)
    require(encoded(dict(current, native_static_elf_linker=common)) == raw,
            'complete COMMON/operator metadata forward replay differs')
    return previous


def metadata_predecessor(raw):
    return operator.metadata_predecessor(metadata_operator(raw))


def checked_receipt(raw):
    """Require the entire unchanged original 17-file receipt source."""
    require(type(raw) is bytes and pin(raw) == RETAINED_RECEIPT,
            'complete original preparation receipt differs')
    return raw


def receipt_function(name, *, sources):
    """Select one unchanged original body with an explicit source inventory."""
    require(type(sources) is tuple and len(sources) == len(set(sources))
            and all(type(value) is str for value in sources),
            'explicit unique preparation source inventory required')
    path = Path(receipt.__file__)
    require(path.resolve(strict=True) == ROOT / RECEIPT_PATH,
            'preparation receipt imported another physical file')
    raw = path.read_bytes()
    checked_receipt(raw)
    nodes = [node for node in ast.parse(raw).body
             if isinstance(node, ast.FunctionDef) and node.name == name]
    require(len(nodes) == 1, 'original preparation receipt function inventory differs')
    scope = dict(vars(receipt), SOURCES=sources)
    exec(compile(ast.Module(body=nodes, type_ignores=[]),
                 '<common-operator-original-receipt-' + name + '>', 'exec'), scope)
    require(path.read_bytes() == raw, 'physical preparation receipt changed during selection')
    return scope[name]


@contextmanager
def custody(root=ROOT, *, sources=SOURCES):
    root = Path(root).resolve(strict=True)
    require(root == ROOT, 'COMMON/operator selection requires its executing source checkout')
    read = receipt_function('read_source', sources=tuple(sources))
    captured = {name: read(root, name) for name in sources}
    try:
        require(captured.get(SELF, (EXECUTED_SOURCE,))[0] == EXECUTED_SOURCE,
                'COMMON/operator selector differs from its executing source')
        yield captured
    finally:
        for name, row in captured.items():
            require(read(root, name) == row,
                    'COMMON/operator source changed during selection: ' + name)


def _checked_authors(rows):
    expected = {
        'tools/hia_borrowed_u64_operator_profile.py': OPERATOR_SOURCE,
        'tools/hia_borrowed_u64_cold_profile.py': operator.RETAINED_SOURCE,
        'tools/hia_typed_current_source_profile.py': TYPED_SOURCE,
        'tools/hia_current_native_source_profile.py': typed.CURRENT_PROFILE_PIN,
        'tools/hia_front_word_c2_service_profile.py': SERVICE_SOURCE,
    }
    for name, wanted in expected.items():
        require(pin(rows[name][0]) == wanted, 'complete construction author differs: ' + name)
    checked_receipt(rows[RECEIPT_PATH][0])
    metadata_predecessor(rows[METADATA][0])
    typed.inverse_authority(rows[typed.AUTHORITY][0])


def _graph_scope():
    scope = operator._selected()
    scope['metadata_predecessor'] = metadata_predecessor
    return scope


def graph(root=ROOT, *, entry=True):
    with custody(root) as rows:
        _checked_authors(rows)
        return _graph_scope()['graph'](root, entry=entry)


def construction_function():
    borrowed = SimpleNamespace(__file__=operator.retained.__file__,
        PROFILE=operator.retained.PROFILE, graph=graph)
    factory = SERVICE.retained_function(typed.current, 'construction_function',
        typed.CURRENT_PROFILE_PIN, {'borrowed': borrowed,
                                  'compose_authority': typed.compose_authority})
    return factory()


def generate(root=ROOT, entry=True):
    with custody(root) as rows:
        _checked_authors(rows)
        selected = SERVICE.retained_function(typed, 'generate', TYPED_SOURCE,
            {'construction_function': construction_function})
        result = selected(root, entry=entry)
        result['common_operator_workspace_profile'] = PROFILE
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    if args.write:
        result = generate(args.source)
        stages, maximum = len(result['stages']), result['maximum_stage_imports']
    else:
        build = graph(args.source)
        for stage in build.stages:
            path = args.source / build.plan_prefix / (f'{stage.index:02d}-{stage.name}.hiacases')
            require(path.read_bytes() == stage.p.pack(), 'complete retained construction plan differs')
        stages, maximum = len(build.stages), max(len(stage.bindings) for stage in build.stages)
    require(stages == 7 and maximum <= 64, 'original construction topology or imports differ')
    print(json.dumps({'profile': PROFILE, 'stages': stages,
        'maximum_stage_imports': maximum, 'whole_cold_qualified': False,
        'whole_native_delivery_qualified': False}, sort_keys=True))


if __name__ == '__main__':
    main()
