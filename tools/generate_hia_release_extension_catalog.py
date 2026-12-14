"""Keep the current release catalog equal to the registered native DAGs.

The current twenty-six stage groups retain every complete row. Six independent
DAGs use stable identities 27 through 32 in actual execution order. Historical
fourteen-stage inputs remain a separate, explicit compatibility test domain.
This development author does not change the installed native release executor.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import struct

from tools.hia_native_release_dependencies import (
    TABLE, PROGRAMS, read_recipe, read_source_table, registered_dags,
    release_dependencies, check_source_files,
)

ROOT = Path(__file__).resolve().parents[1]
HISTORICAL_BASE_GROUPS = {
    'safe': (1,), 'constructor': (2,), 'core': (3,),
    'additional': tuple(range(4, 11)),
    'controller': (11,), 'runtime': (12,), 'future': (13,),
    'generation_lease': (14,),
}
BASE_GROUPS = {
    'safe': (1,), 'constructor': (2,), 'core': (3,),
    'additional': tuple(range(4, 11)),
    'controller': (11,), 'runtime': (12,), 'value': (13,),
    'value_extension': (14,), 'llvm_engine': (15,), 'llvm_budget': (16,),
    'llvm_public': (17,), 'proof': (18,), 'background_core': (19,),
    'background_rank': (20,), 'generation_sidecar': (21,),
    'generation_frontend': (22,), 'generation_prepare': (23,),
    'generation_root': (24,), 'service_slot_lease': (25,),
    'service_slot_lease_entry': (26,),
}
EXTENSION_STAGES = {
    'helper_extensions': 27, 'agent_helpers': 28, 'core_companions': 29,
    'ndu_evaluator': 30, 'carrier_policies': 31, 'worker_compat': 32,
    'collection': 33,
}
HISTORICAL_EXTENSION_STAGES = {name: number - 12
                               for name, number in EXTENSION_STAGES.items() if name != 'collection'}


# The wheel stage is admitted only as the complete current 28-DAG successor.
# Earlier current and historical profiles retain their exact registrations.
NATIVE_WHEEL_DAGS = (
    'safe', 'constructor', 'core', 'additional',
    'helper_extensions', 'agent_helpers', 'core_companions',
    'controller', 'runtime', 'value', 'value_extension', 'llvm_engine',
    'llvm_budget', 'llvm_public', 'proof', 'background_core', 'background_rank',
    'generation_sidecar', 'generation_frontend', 'generation_prepare',
    'generation_root', 'service_slot_lease', 'service_slot_lease_entry',
    'ndu_evaluator', 'carrier_policies', 'worker_compat', 'collection',
    'native_wheel',
)

# This successor adds a separately named service; the complete earlier release
# order and stage-11 fourteen-route product identities remain their own domain.
JOB_CONTROL_V1_DAGS = (*NATIVE_WHEEL_DAGS, 'job_control_v1')
TYPED_COORDINATOR_V6_DAGS = (*JOB_CONTROL_V1_DAGS, 'typed_coordinator_v6')
PUBLIC_SELFHOST_DAGS = (*TYPED_COORDINATOR_V6_DAGS, 'public_selfhost')


NATIVE_VALUE_DAGS = tuple(name for name in PUBLIC_SELFHOST_DAGS if name != 'worker_compat')
NATIVE_VALUE_EXTENSIONS = {
    'helper_extensions': 27, 'agent_helpers': 28, 'core_companions': 29,
    'ndu_evaluator': 30, 'carrier_policies': 31, 'collection': 32,
    'native_wheel': 33, 'job_control_v1': 34,
    'typed_coordinator_v6': 35, 'public_selfhost': 36,
}
NATIVE_VALUE_PREDECESSOR_SHA256 = 'cf2f4102190d7059288d3728cbd09bb06deb60ca891fb5ee78532483566f0a14'


NATIVE_SCALAR_WORKSPACE_DAGS = (*NATIVE_VALUE_DAGS, 'scalar_workspace')
NATIVE_SCALAR_WORKSPACE_EXTENSIONS = {**NATIVE_VALUE_EXTENSIONS, 'scalar_workspace': 37}

# The leaf producer is an additional complete product. Keep the existing
# 37-stage domain available for its retained source and caller controls.
NATIVE_SCALAR_LEAF_DAGS = (*NATIVE_SCALAR_WORKSPACE_DAGS, 'scalar_leaf')
NATIVE_SCALAR_LEAF_EXTENSIONS = {**NATIVE_SCALAR_WORKSPACE_EXTENSIONS, 'scalar_leaf': 38}

# These complete successors retain the earlier domains for their independent
# comparisons. A new product has its own ordered stage and source closure.
NATIVE_ARM64_SCALAR_DAGS = (*NATIVE_SCALAR_LEAF_DAGS, 'arm64_scalar')
NATIVE_ARM64_SCALAR_EXTENSIONS = {**NATIVE_SCALAR_LEAF_EXTENSIONS, 'arm64_scalar': 39}
NATIVE_KEYWORD_DAGS = (*NATIVE_ARM64_SCALAR_DAGS, 'keyword')
NATIVE_KEYWORD_EXTENSIONS = {**NATIVE_ARM64_SCALAR_EXTENSIONS, 'keyword': 40}
NATIVE_WORKER_COMPILER_DAGS = (*NATIVE_KEYWORD_DAGS, 'worker_compiler')
NATIVE_WORKER_COMPILER_EXTENSIONS = {**NATIVE_KEYWORD_EXTENSIONS, 'worker_compiler': 41}

# Each merged component has a separately named publication domain. Earlier
# domains retain their complete registration and do not inherit qualification.
NATIVE_BORROWED_WORKSPACE_DAGS = (*NATIVE_WORKER_COMPILER_DAGS, 'borrowed_workspace')
NATIVE_BORROWED_WORKSPACE_EXTENSIONS = {**NATIVE_WORKER_COMPILER_EXTENSIONS, 'borrowed_workspace': 42}
NATIVE_BOUND_COMPILER_DAGS = (*NATIVE_BORROWED_WORKSPACE_DAGS, 'worker_compiler_bound')
NATIVE_BOUND_COMPILER_EXTENSIONS = {**NATIVE_BORROWED_WORKSPACE_EXTENSIONS, 'worker_compiler_bound': 43}
NATIVE_COMPILER_RECEIPT_DAGS = (*NATIVE_BOUND_COMPILER_DAGS, 'worker_compiler_report')
NATIVE_COMPILER_RECEIPT_EXTENSIONS = {**NATIVE_BOUND_COMPILER_EXTENSIONS, 'worker_compiler_report': 44}
NATIVE_SCALAR_HELPER_WORKSPACE_DAGS = (*NATIVE_COMPILER_RECEIPT_DAGS, 'scalar_helper_workspace')
NATIVE_SCALAR_HELPER_WORKSPACE_EXTENSIONS = {**NATIVE_COMPILER_RECEIPT_EXTENSIONS, 'scalar_helper_workspace': 45}
NATIVE_ENUM_WORKSPACE_DAGS = (*NATIVE_SCALAR_HELPER_WORKSPACE_DAGS, 'enum_workspace')
NATIVE_ENUM_WORKSPACE_EXTENSIONS = {**NATIVE_SCALAR_HELPER_WORKSPACE_EXTENSIONS, 'enum_workspace': 46}


def catalog_layout(names):
    """Choose one complete base domain; retired recipes cannot mix with it."""
    if tuple(names) == NATIVE_ENUM_WORKSPACE_DAGS:
        return BASE_GROUPS, NATIVE_ENUM_WORKSPACE_EXTENSIONS, 'current-native-enum-workspace-forty-six'
    if tuple(names) == NATIVE_SCALAR_HELPER_WORKSPACE_DAGS:
        return BASE_GROUPS, NATIVE_SCALAR_HELPER_WORKSPACE_EXTENSIONS, 'current-native-scalar-helper-forty-five'
    if tuple(names) == NATIVE_COMPILER_RECEIPT_DAGS:
        return BASE_GROUPS, NATIVE_COMPILER_RECEIPT_EXTENSIONS, 'current-native-compiler-receipts-forty-four'
    if tuple(names) == NATIVE_BOUND_COMPILER_DAGS:
        return BASE_GROUPS, NATIVE_BOUND_COMPILER_EXTENSIONS, 'current-native-bound-compiler-forty-three'
    if tuple(names) == NATIVE_BORROWED_WORKSPACE_DAGS:
        return BASE_GROUPS, NATIVE_BORROWED_WORKSPACE_EXTENSIONS, 'current-native-borrowed-workspace-forty-two'
    if tuple(names) == NATIVE_WORKER_COMPILER_DAGS:
        return BASE_GROUPS, NATIVE_WORKER_COMPILER_EXTENSIONS, 'current-native-worker-compiler-forty-one'
    if tuple(names) == NATIVE_KEYWORD_DAGS:
        return BASE_GROUPS, NATIVE_KEYWORD_EXTENSIONS, 'current-native-keyword-forty'
    if tuple(names) == NATIVE_ARM64_SCALAR_DAGS:
        return BASE_GROUPS, NATIVE_ARM64_SCALAR_EXTENSIONS, 'current-native-arm64-thirty-nine'
    if tuple(names) == NATIVE_SCALAR_LEAF_DAGS:
        return BASE_GROUPS, NATIVE_SCALAR_LEAF_EXTENSIONS, 'current-native-scalar-leaf-thirty-eight'
    if tuple(names) == NATIVE_SCALAR_WORKSPACE_DAGS:
        return BASE_GROUPS, NATIVE_SCALAR_WORKSPACE_EXTENSIONS, 'current-native-scalar-workspace-thirty-seven'
    if tuple(names) == NATIVE_VALUE_DAGS:
        return BASE_GROUPS, NATIVE_VALUE_EXTENSIONS, 'current-native-values-thirty-six'
    retired = {'future', 'generation_lease'}
    if retired.intersection(names):
        if (set(BASE_GROUPS) - set(HISTORICAL_BASE_GROUPS)).intersection(names):
            raise ValueError('retired release DAG cannot enter the current catalog')
        base, extensions, profile = (
            HISTORICAL_BASE_GROUPS, HISTORICAL_EXTENSION_STAGES, 'historical-fourteen')
    elif 'native_wheel' in names:
        if tuple(names) not in (NATIVE_WHEEL_DAGS, JOB_CONTROL_V1_DAGS,
                               TYPED_COORDINATOR_V6_DAGS, PUBLIC_SELFHOST_DAGS):
            raise ValueError('native wheel requires the complete registered release DAG order')
        if tuple(names) == PUBLIC_SELFHOST_DAGS:
            base, extensions, profile = (
                BASE_GROUPS, {**EXTENSION_STAGES, 'native_wheel': 34,
                              'job_control_v1': 35, 'typed_coordinator_v6': 36,
                              'public_selfhost': 37},
                'current-native-public-selfhost-thirty-seven')
        elif tuple(names) == TYPED_COORDINATOR_V6_DAGS:
            base, extensions, profile = (
                BASE_GROUPS, {**EXTENSION_STAGES, 'native_wheel': 34,
                              'job_control_v1': 35, 'typed_coordinator_v6': 36},
                'current-native-typed-coordinator-thirty-six')
        elif tuple(names) == JOB_CONTROL_V1_DAGS:
            base, extensions, profile = (
                BASE_GROUPS, {**EXTENSION_STAGES, 'native_wheel': 34, 'job_control_v1': 35},
                'current-native-job-control-thirty-five')
        else:
            base, extensions, profile = (
                BASE_GROUPS, {**EXTENSION_STAGES, 'native_wheel': 34},
                'current-native-wheel-thirty-four')
    else:
        base, extensions, profile = BASE_GROUPS, EXTENSION_STAGES, 'current-twenty-six'
    if tuple(name for name in names if name in base) != tuple(base):
        raise ValueError('original release DAG order changed')
    extra_names = tuple(name for name in names if name not in base)
    if extra_names != tuple(name for name in extensions if name in extra_names):
        raise ValueError('unrecognized or reordered extension release DAG')
    return base, extensions, profile


# These exact capabilities are supplied by the cold release request before any
# registered DAG executes. release_owner.dag_import resolves runner and capture
# from the existing cold base product table, before registered publications.
INITIAL_PRODUCTS = frozenset(('hia-source-build', 'hia-elf-link', 'selfhost.image.bin',
                              'hia-subprocess', 'hia-source-capture',
                              'hia-release-cold-report.json'))
PREFIX = 'native-release-dag-'


def catalog_marker(name):
    # The existing wheel stage author uses this explicit wire spelling.
    return PREFIX + ('native-wheel' if name == 'native_wheel' else name)


def imports(raw):
    """Read import records only after the whole recipe passed its decoder."""
    read_recipe(raw)
    cursor, found = 24, []
    for _ in range(struct.unpack_from('<Q', raw, 8)[0]):
        op, identity, argc, size = struct.unpack_from('<4Q', raw, cursor)
        cursor += 32 + argc * 8
        payload = raw[cursor:cursor + size]
        cursor += size
        if op == 11:
            if argc or not payload:
                raise ValueError('invalid extension product import')
            name = payload.decode('ascii')
            if name not in found:
                found.append(name)
    return tuple(found)


def generated_table(root=ROOT, *, source_table=None):
    root = Path(root)
    before = (root / TABLE).read_bytes() if source_table is None else source_table
    read_source_table(before)
    names = registered_dags(root)
    base, extension_numbers, profile = catalog_layout(names)
    base_numbers = tuple(number for groups in base.values() for number in groups)
    grouped = defaultdict(list)
    for line in before.decode('ascii').splitlines()[1:]:
        grouped[int(line.split('\t')[1])].append(line)
    if not set(base_numbers) <= set(grouped):
        raise ValueError('original release stage group missing')
    extra_names = tuple(name for name in names if name not in base)
    marker_names = {catalog_marker(name): name for name in extra_names}
    native_values = profile == 'current-native-values-thirty-six'
    exact_predecessor = native_values and sha256(before).hexdigest() == NATIVE_VALUE_PREDECESSOR_SHA256
    if exact_predecessor:
        audit = json.loads((root / 'docs/HIA_CORE_NATIVE_RETIREMENT.json').read_bytes())
        predecessor = audit['original_source_table']
        if (predecessor['utf8'].encode('ascii') != before
                or predecessor['sha256'] != NATIVE_VALUE_PREDECESSOR_SHA256
                or predecessor['bytes'] != len(before)):
            raise ValueError('native retirement requires the complete exact predecessor table')
    for number, rows in grouped.items():
        if number in base_numbers:
            continue
        markers = [row.split('\t')[2] for row in rows if row.startswith('stage\t')]
        if exact_predecessor and number == 32 and markers == [catalog_marker('worker_compat')]:
            continue
        if len(markers) != 1 or markers[0] not in marker_names:
            raise ValueError('unrecognized stage must not be discarded')
        name = marker_names[markers[0]]
        expected = extension_numbers[name]
        if exact_predecessor and expected >= 32:
            expected += 1
        if number != expected:
            raise ValueError('extension stage identity changed: ' + name)
    records, publications, producers, stages = [], [], {}, {}
    for name in names:
        path = PROGRAMS + 'release_stage_' + name + '.hiastd'
        raw = (root / path).read_bytes()
        decoded = read_recipe(raw)
        if name in base:
            selected = [row for number in base[name] for row in grouped[number]]
            actual = [row.split('\t')[2] for row in selected if row.startswith('output\t')]
            if actual != decoded['publications']:
                raise ValueError('original stage publications differ from their actual DAG: ' + name)
        else:
            number = extension_numbers[name]
            stages[name] = number
            selected = [f'stage\t{number}\t{catalog_marker(name)}']
            for product in imports(raw):
                producer = producers.get(product, 0 if product in INITIAL_PRODUCTS else None)
                if producer is None:
                    raise ValueError('extension imports a product not yet published: ' + product)
                selected.append(f'need\t{number}\t{producer}\t{product}')
            selected.extend(f'resource\t{number}\t{source}'
                            for source in sorted(set(decoded['sources']) | {path}))
            selected.extend(f'output\t{number}\t{product}'
                            for product in decoded['publications'])
            selected.append(f'framing\t{number}\t0\tHIASTD01\tsource-bound-native-release-dag')
        records.extend(selected)
        for row in selected:
            columns = row.split('\t')
            if columns[0] == 'output':
                if columns[2] in producers:
                    raise ValueError('duplicate current publication')
                producers[columns[2]] = int(columns[1])
                publications.append(columns[2])
    maximum = max(int(row.split('\t')[1]) for row in records)
    header = f'stage\t{maximum}\t{len(publications)}'
    result = ('\n'.join([header, *records]) + '\n').encode('ascii')
    if len(result) > 262144:
        raise ValueError('current catalog exceeds the original table byte budget')
    checked = read_source_table(result)
    if checked['publications'] != publications:
        raise ValueError('current catalog publication order differs')
    # Compare every original group's complete rows, including their order.
    for number in base_numbers:
        if [row for row in records if int(row.split('\t')[1]) == number] != grouped[number]:
            raise ValueError('an original stage row changed')
    return result, {'registered_dags': list(names), 'extension_stages': stages,
                    'stages': maximum, 'publications': len(publications),
                    'catalog_profile': profile,
                    'preserved_stage_groups': list(base_numbers),
                    'original_fourteen_groups_unchanged': profile == 'historical-fourteen',
                    'input_sha256': sha256(before).hexdigest(),
                    'output_sha256': sha256(result).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    raw, report = generated_table(args.source)
    path = args.source / TABLE
    if args.check:
        if path.read_bytes() != raw:
            raise SystemExit('current release extension catalog differs')
    else:
        path.write_bytes(raw)
    dependencies = release_dependencies(args.source)
    check_source_files(args.source, dependencies['required_sources'])
    report.update(required_sources=len(dependencies['required_sources']),
                  catalog_closed=True, native_execution_qualified=False)
    print(json.dumps(report, sort_keys=True))


if __name__ == '__main__':
    main()
