import time
STARTED = time.monotonic()
from COMMON import *
import sys
import traceback

OUT = ROOT / 'maintenance'
REPORT = {'schema': 'hepta.audit.cloud143-source-maintenance.v1',
          'status': 'FAIL', 'budget_seconds': 1800,
          'profile': 'github-ubuntu24-x64-python31410-private-venv.v1',
          'native_execution_qualified': False, 'formal_qualified': False,
          'release_qualified': False, 'source_ref_moved': False,
          'historical_h4021_status': 'UNKNOWN', 'full_refresh_passed': False,
          'related_controls_passed': False, 'cli_source_controls_passed': False,
          'cli_module_discovery_complete': False, 'cli_native_execution_qualified': False,
          'proof_source_controls_passed': False,
          'source_map_source_controls_passed': False,
          'source_map_module_discovery_complete': False,
          'source_map_native_execution_qualified': False,
          'json_spans_source_controls_passed': False,
          'json_spans_module_discovery_complete': False,
          'json_spans_native_execution_qualified': False,
          'optimized_direct_module_discovery_complete': False,
          'optimized_direct_module_tests_executed': False,
          'optimized_direct_native_execution_qualified': False,
          'migration_source_controls_passed': False,
          'migration_native_execution_qualified': False,
          'program_native_module_discovery_complete': False,
          'program_native_module_tests_executed': False,
          'program_native_execution_qualified': False,
          'capacity_dag_source_controls_passed': False,
          'capacity_dag_native_execution_qualified': False,
          'commands': [], 'closure_failures': []}
BEFORE = {}
HELD = {}
MAPPED = None
CONTROL_BEFORE = None
GENERATED_BEFORE = {}
REFRESH = None


def remaining():
    value = 1800 - (time.monotonic() - STARTED)
    if value <= 0:
        raise TimeoutError('original 1800 second source maintenance deadline')
    return value


DISCOVERY_CODE = """import json,unittest
names=json.loads(__import__('sys').argv[1])
suite=unittest.defaultTestLoader.loadTestsFromNames(names)
def ids(node):
 if isinstance(node,unittest.TestSuite):
  return [name for child in node for name in ids(child)]
 return [node.id()]
found=ids(suite)
assert found and len(found)==suite.countTestCases() and len(found)==len(set(found))
assert all('_FailedTest' not in name for name in found)
print(json.dumps({'selectors':names,'count':len(found),'ids':found},sort_keys=True,indent=2))
"""


def capacity_dag_source_domain(inputs):
    fixed = [
        ('capacity-build-source-full', 'tests.test_hia_build_profiles', 18),
        ('capacity-contract-source-full', 'tests.test_hia_selfhost_contract.SelfhostContractTests', 31),
        ('dag-replay-source-full', 'tests.test_hia_lean_module_replay', 140)]
    selectors = inputs['capacity_dag_source_selectors']
    expected = inputs['capacity_dag_expected_source_ids']
    groups = inputs['capacity_dag_source_groups']
    require(selectors == [selector for _, selector, _ in fixed]
            and type(inputs['capacity_dag_controls_seconds']) is int
            and inputs['capacity_dag_controls_seconds'] == 180
            and type(inputs['capacity_dag_expected_source_count']) is int
            and inputs['capacity_dag_expected_source_count'] == 189
            and inputs['capacity_dag_native_execution_qualified'] is False
            and type(groups) is list and len(groups) == len(fixed)
            and type(expected) is list and len(expected) == 189
            and all(type(name) is str and '_FailedTest' not in name for name in expected)
            and len(set(expected)) == 189,
            'complete capacity and DAG source selector or natural domain differs')
    joined = []
    for group, (label, selector, count) in zip(groups, fixed):
        require(type(group) is dict and set(group) == {'label', 'selector', 'count', 'ids'}
                and group['label'] == label and group['selector'] == selector
                and type(group['count']) is int and group['count'] == count
                and type(group['ids']) is list and len(group['ids']) == count
                and all(type(name) is str and '_FailedTest' not in name
                        and name.startswith(selector + '.') for name in group['ids'])
                and len(set(group['ids'])) == count and group['ids'] == sorted(group['ids']),
                'complete capacity and DAG source group differs: ' + label)
        joined.extend(group['ids'])
    require(joined == expected, 'capacity and DAG natural group order differs')
    return {'selectors': selectors, 'count': 189, 'ids': expected, 'groups': groups}


try:
    REPORT['python'] = preload_tool_modules()
    prep = json.loads((ROOT / 'prepare/REPORT.json').read_bytes())
    require(prep['status'] == 'PASS' and prep['closure_failures'] == [],
            'normal source preparation did not pass')
    BEFORE = capture_domains()
    REPORT['before'] = save_domains(OUT, 'BEFORE', BEFORE)
    for name, value in BEFORE.items():
        require(value == json.loads((ROOT / 'prepare' / (name + '_AFTER.json')).read_bytes()),
                'prepare/maintenance physical boundary differs: ' + name)
    HELD = held_inputs()
    save(OUT / 'INPUTS_BEFORE.json', HELD)
    sys.path.insert(0, str(SOURCE))
    from tools import refresh_hia_derived as REFRESH
    original_commands = list(REFRESH.maintenance_commands())
    ensure_original_sequence(original_commands)
    require({k: pin(SOURCE / 'tools/refresh_hia_derived.py')[k]
             for k in ('bytes', 'sha256', 'git_blob')} == INPUT['author_source'],
            'actual original author source differs')
    save(OUT / 'ORIGINAL_COMMANDS.json', original_commands)
    MAPPED = mapping_snapshot(OUT, 'BEFORE')
    # Retain exact before bytes for the later generated delta; these reads do
    # not replace either source bookend or the original authors' reads.
    for row in BEFORE['source']:
        if row['kind'] == 'file' and REFRESH.generated(row['path']):
            path = SOURCE / row['path']
            raw = path.read_bytes()
            require(len(raw) == row['bytes'] and hashlib.sha256(raw).hexdigest() == row['sha256']
                    and pin(path) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob', 'native9')},
                    'generated before bytes differ: ' + row['path'])
            GENERATED_BEFORE[row['path']] = raw
    args = [str(PYTHON), '-B', 'tools/refresh_hia_derived.py', '--write',
            '--report', str(OUT / 'REFRESH_REPORT.json')]
    run_recorded(args, output=OUT, label='refresh', remaining=remaining,
                 records=REPORT['commands'])
    result = json.loads((OUT / 'REFRESH_REPORT.json').read_bytes())
    REPORT['refresh_report'] = pin(OUT / 'REFRESH_REPORT.json')
    REPORT['completed_stages'] = len(result.get('author_records', []))
    require(result['status'] == 'CURRENT'
            and len(result['author_records']) == len(original_commands) == 143,
            'complete original maintenance did not finish CURRENT')
    for (label, arguments), actual in zip(original_commands, result['author_records']):
        require(actual['stage'] == label and actual['arguments'] == list(arguments)
                and actual['returncode'] == 0, 'original author result differs: ' + label)
    REPORT['full_refresh_passed'] = True
    CONTROL_BEFORE = capture(SOURCE)
    save(OUT / 'CONTROLS_SOURCE_BEFORE.json', CONTROL_BEFORE)
    selectors = INPUT['related_selectors']
    require(selectors == ['tests.test_hia_derived_refresh',
                          'tests.test_hia_construction_refresh',
                          'tests.test_hia_current_native_source_authority',
                          'tests.test_hia_integrated_workflow'], 'four original selectors differ')
    require(INPUT['related_controls_seconds'] == 180, 'original related gate budget differs')
    for label, args in (
        ('related-discovery', [str(PYTHON), '-B', '-c', DISCOVERY_CODE, json.dumps(selectors)]),
        ('related-full', [str(PYTHON), '-B', 'tools/run_hia_unittest_gate.py', *selectors])):
        run_recorded(args, output=OUT, label=label, remaining=remaining,
                     maximum=180, records=REPORT['commands'])
    discovery = json.loads((OUT / 'related-discovery.stdout').read_bytes())
    REPORT['related_natural_count'] = discovery['count']
    REPORT['related_natural_ids'] = pin(OUT / 'related-discovery.stdout')
    REPORT['related_controls_passed'] = True
    cli_source = INPUT['cli_source_selectors']
    cli_module = INPUT['cli_module_selectors']
    require(cli_source == ['tests.test_hia_cli_native.CliSourceTests']
            and cli_module == ['tests.test_hia_cli_native']
            and INPUT['cli_controls_seconds'] == 180
            and INPUT['cli_native_execution_qualified'] is False,
            'explicit CLI source/discovery scope differs')
    for label, args in (
        ('cli-source-discovery', [str(PYTHON), '-B', '-c', DISCOVERY_CODE, json.dumps(cli_source)]),
        ('cli-source-full', [str(PYTHON), '-B', 'tools/run_hia_unittest_gate.py', *cli_source]),
        ('cli-module-discovery', [str(PYTHON), '-B', '-c', DISCOVERY_CODE, json.dumps(cli_module)])):
        run_recorded(args, output=OUT, label=label, remaining=remaining,
                     maximum=180, records=REPORT['commands'])
    cli_discovery = json.loads((OUT / 'cli-source-discovery.stdout').read_bytes())
    module_discovery = json.loads((OUT / 'cli-module-discovery.stdout').read_bytes())
    expected_source = INPUT['cli_expected_source_ids']
    expected_native = INPUT['cli_expected_native_ids']
    expected_module = INPUT['cli_expected_module_ids']
    require(cli_discovery == {'selectors': cli_source, 'count': 28, 'ids': expected_source}
            and len(expected_source) == len(set(expected_source)) == 28
            and all(name.startswith(cli_source[0] + '.') for name in expected_source),
            'complete CLI source natural discovery differs')
    require(module_discovery == {'selectors': cli_module, 'count': 69, 'ids': expected_module}
            and len(expected_module) == len(set(expected_module)) == 69
            and len(expected_native) == len(set(expected_native)) == 41
            and all(name.startswith(cli_module[0] + '.CliNativeTests.') for name in expected_native)
            and [name for name in expected_module if name.startswith(cli_source[0] + '.')] == expected_source
            and [name for name in expected_module if name.startswith(cli_module[0] + '.CliNativeTests.')] == expected_native
            and set(expected_module) == set(expected_source) | set(expected_native),
            'complete CLI module discovery or source/native partition differs')
    REPORT.update(cli_source_controls_passed=True, cli_module_discovery_complete=True,
                  cli_source_natural_count=28, cli_module_natural_count=69,
                  cli_native_discovered_count=41,
                  cli_source_natural_ids=pin(OUT / 'cli-source-discovery.stdout'),
                  cli_module_natural_ids=pin(OUT / 'cli-module-discovery.stdout'))
    proof_selectors = INPUT['proof_source_selectors']
    expected_proof = INPUT['proof_expected_source_ids']
    require(proof_selectors == ['tests.test_hia_optimization_scalar_agent',
                                'tests.test_hia_optimization_resource_agent']
            and INPUT['proof_controls_seconds'] == 180
            and type(INPUT['proof_expected_source_count']) is int
            and INPUT['proof_expected_source_count'] == 24
            and type(expected_proof) is list
            and len(expected_proof) == len(set(expected_proof)) == 24
            and all(type(name) is str and '_FailedTest' not in name
                    and any(name.startswith(selector + '.') for selector in proof_selectors)
                    for name in expected_proof)
            and all(any(name.startswith(selector + '.') for name in expected_proof)
                    for selector in proof_selectors),
            'complete proof source selector/expected domain differs')
    for label, args in (
        ('proof-source-discovery', [str(PYTHON), '-B', '-c', DISCOVERY_CODE,
                                    json.dumps(proof_selectors)]),
        ('proof-source-full', [str(PYTHON), '-B', 'tools/run_hia_unittest_gate.py',
                               *proof_selectors])):
        run_recorded(args, output=OUT, label=label, remaining=remaining,
                     maximum=180, records=REPORT['commands'])
    proof_discovery = json.loads((OUT / 'proof-source-discovery.stdout').read_bytes())
    require(proof_discovery == {'selectors': proof_selectors,
                                'count': 24, 'ids': expected_proof}
            and type(proof_discovery['count']) is int,
            'complete proof source natural discovery differs')
    REPORT.update(proof_source_controls_passed=True,
                  proof_source_natural_count=24,
                  proof_source_natural_ids=pin(OUT / 'proof-source-discovery.stdout'))
    source_map_source = INPUT['source_map_source_selectors']
    source_map_module = INPUT['source_map_module_selectors']
    source_map_native = INPUT['source_map_native_selectors']
    expected_map_source = INPUT['source_map_expected_source_ids']
    expected_map_native = INPUT['source_map_expected_native_ids']
    expected_map_module = INPUT['source_map_expected_module_ids']
    require(source_map_source == [
                'tests.test_hia_complete_source_map.AgentCompleteSourceMapTests',
                'tests.test_hia_complete_source_map.CompleteSourceMapAssemblyTests',
                'tests.test_hia_complete_source_map.CompleteSourceMapSelectionTests',
                'tests.test_hia_complete_source_map.CompleteSourceMapTests',
                'tests.test_hia_module_source_map.ModuleSourceMapSourceTests']
            and source_map_module == ['tests.test_hia_complete_source_map',
                                      'tests.test_hia_module_source_map']
            and source_map_native == ['tests.test_hia_module_source_map.ModuleSourceMapNativeTests']
            and INPUT['source_map_controls_seconds'] == 180
            and INPUT['source_map_native_execution_qualified'] is False,
            'complete source-map source/native selector scope differs')
    for names, count, selectors in (
            (expected_map_source, 69, source_map_source),
            (expected_map_native, 22, source_map_native),
            (expected_map_module, 91, source_map_module)):
        require(type(names) is list and len(names) == len(set(names)) == count
                and all(type(name) is str and '_FailedTest' not in name
                        and any(name.startswith(selector + '.') for selector in selectors)
                        for name in names)
                and all(any(name.startswith(selector + '.') for name in names)
                        for selector in selectors),
                'source-map complete expected natural domain differs')
    require(set(expected_map_source).isdisjoint(expected_map_native)
            and set(expected_map_module) == set(expected_map_source) | set(expected_map_native)
            and [name for name in expected_map_module if name in set(expected_map_source)] == expected_map_source
            and [name for name in expected_map_module if name in set(expected_map_native)] == expected_map_native,
            'source-map complete natural partition or order differs')
    for label, args in (
        ('source-map-source-discovery', [str(PYTHON), '-B', '-c', DISCOVERY_CODE,
                                         json.dumps(source_map_source)]),
        ('source-map-source-full', [str(PYTHON), '-B', 'tools/run_hia_unittest_gate.py',
                                    *source_map_source]),
        ('source-map-module-discovery', [str(PYTHON), '-B', '-c', DISCOVERY_CODE,
                                         json.dumps(source_map_module)])):
        run_recorded(args, output=OUT, label=label, remaining=remaining,
                     maximum=180, records=REPORT['commands'])
    source_map_discovery = json.loads((OUT / 'source-map-source-discovery.stdout').read_bytes())
    source_map_module_discovery = json.loads((OUT / 'source-map-module-discovery.stdout').read_bytes())
    require(source_map_discovery == {'selectors': source_map_source,
                                      'count': 69, 'ids': expected_map_source}
            and type(source_map_discovery['count']) is int
            and source_map_module_discovery == {'selectors': source_map_module,
                                                'count': 91, 'ids': expected_map_module}
            and type(source_map_module_discovery['count']) is int,
            'actual complete source-map natural discovery differs')
    REPORT.update(source_map_source_controls_passed=True,
                  source_map_module_discovery_complete=True,
                  source_map_source_natural_count=69, source_map_module_natural_count=91,
                  source_map_native_discovered_count=22,
                  source_map_source_natural_ids=pin(OUT / 'source-map-source-discovery.stdout'),
                  source_map_module_natural_ids=pin(OUT / 'source-map-module-discovery.stdout'))
    json_spans_source = INPUT['json_spans_source_selectors']
    json_spans_module = INPUT['json_spans_module_selectors']
    json_spans_native = INPUT['json_spans_native_selectors']
    expected_json_source = INPUT['json_spans_expected_source_ids']
    expected_json_native = INPUT['json_spans_expected_native_ids']
    expected_json_module = INPUT['json_spans_expected_module_ids']
    require(json_spans_source == [
                'tests.test_hia_json_source_spans.JsonPositionsTests',
                'tests.test_hia_json_source_spans.CompositeOriginalTextTests']
            and json_spans_module == ['tests.test_hia_json_source_spans']
            and json_spans_native == ['tests.test_hia_json_source_spans.ModuleOriginalTextTests']
            and INPUT['json_spans_controls_seconds'] == 180
            and INPUT['json_spans_native_execution_qualified'] is False,
            'complete json-spans source/native selector scope differs')
    for names, count, selectors in (
            (expected_json_source, 11, json_spans_source),
            (expected_json_native, 3, json_spans_native),
            (expected_json_module, 14, json_spans_module)):
        require(type(names) is list and len(names) == len(set(names)) == count
                and all(type(name) is str and '_FailedTest' not in name
                        and any(name.startswith(selector + '.') for selector in selectors)
                        for name in names)
                and all(any(name.startswith(selector + '.') for name in names)
                        for selector in selectors),
                'json-spans complete expected natural domain differs')
    require(set(expected_json_source).isdisjoint(expected_json_native)
            and set(expected_json_module) == set(expected_json_source) | set(expected_json_native)
            and [name for selector in json_spans_source for name in expected_json_module
                 if name.startswith(selector + '.')] == expected_json_source
            and [name for name in expected_json_module if name in set(expected_json_native)] == expected_json_native,
            'json-spans complete natural partition or order differs')
    for label, args in (
        ('json-spans-source-discovery', [str(PYTHON), '-B', '-c', DISCOVERY_CODE,
                                         json.dumps(json_spans_source)]),
        ('json-spans-source-full', [str(PYTHON), '-B', 'tools/run_hia_unittest_gate.py',
                                    *json_spans_source]),
        ('json-spans-module-discovery', [str(PYTHON), '-B', '-c', DISCOVERY_CODE,
                                         json.dumps(json_spans_module)])):
        run_recorded(args, output=OUT, label=label, remaining=remaining,
                     maximum=180, records=REPORT['commands'])
    json_spans_discovery = json.loads((OUT / 'json-spans-source-discovery.stdout').read_bytes())
    json_spans_module_discovery = json.loads((OUT / 'json-spans-module-discovery.stdout').read_bytes())
    require(json_spans_discovery == {'selectors': json_spans_source,
                                      'count': 11, 'ids': expected_json_source}
            and type(json_spans_discovery['count']) is int
            and json_spans_module_discovery == {'selectors': json_spans_module,
                                                'count': 14, 'ids': expected_json_module}
            and type(json_spans_module_discovery['count']) is int,
            'actual complete json-spans natural discovery differs')
    REPORT.update(json_spans_source_controls_passed=True,
                  json_spans_module_discovery_complete=True,
                  json_spans_source_natural_count=11, json_spans_module_natural_count=14,
                  json_spans_native_discovered_count=3,
                  json_spans_source_natural_ids=pin(OUT / 'json-spans-source-discovery.stdout'),
                  json_spans_module_natural_ids=pin(OUT / 'json-spans-module-discovery.stdout'))
    optimized_module = INPUT['optimized_direct_module_selectors']
    optimized_source = INPUT['optimized_direct_source_selectors']
    optimized_native = INPUT['optimized_direct_native_selectors']
    expected_optimized_module = INPUT['optimized_direct_expected_module_ids']
    expected_optimized_source = INPUT['optimized_direct_expected_source_ids']
    expected_optimized_native = INPUT['optimized_direct_expected_native_ids']
    require(optimized_module == ['tests.test_hia_optimization_scalar_cfg']
            and optimized_source == ['tests.test_hia_optimization_scalar_cfg.ModernScalarOptimizationTests']
            and optimized_native == [
                'tests.test_hia_optimization_scalar_cfg.OptimizedDirectBuildTests',
                'tests.test_hia_optimization_scalar_cfg.OptimizedDirectScalarCallBuildTests',
                'tests.test_hia_optimization_scalar_cfg.OptimizedDirectWord64CallBuildTests']
            and type(INPUT['optimized_direct_discovery_seconds']) is int
            and INPUT['optimized_direct_discovery_seconds'] == 180
            and INPUT['optimized_direct_module_tests_executed'] is False
            and INPUT['optimized_direct_native_execution_qualified'] is False,
            'optimized-direct complete module discovery scope differs')
    for names, count, selectors in (
            (expected_optimized_source, 13, optimized_source),
            (expected_optimized_native, 31, optimized_native),
            (expected_optimized_module, 44, optimized_module)):
        require(type(names) is list and all(type(name) is str for name in names)
                and len(names) == len(set(names)) == count
                and all('_FailedTest' not in name
                        and any(name.startswith(selector + '.') for selector in selectors)
                        for name in names)
                and all(any(name.startswith(selector + '.') for name in names)
                        for selector in selectors),
                'optimized-direct complete expected natural domain differs')
    require(set(expected_optimized_source).isdisjoint(expected_optimized_native)
            and set(expected_optimized_module) == set(expected_optimized_source) | set(expected_optimized_native)
            and expected_optimized_module == sorted(expected_optimized_module)
            and [name for name in expected_optimized_module if name in set(expected_optimized_source)]
                == expected_optimized_source
            and [name for name in expected_optimized_module if name in set(expected_optimized_native)]
                == expected_optimized_native
            and [sum(name.startswith(selector + '.') for name in expected_optimized_native)
                 for selector in optimized_native] == [14, 8, 9]
            and INPUT['optimized_direct_new_regression_id']
                == 'tests.test_hia_optimization_scalar_cfg.OptimizedDirectBuildTests.'
                   'test_actual_post_close_publication_changes_keep_their_full_identity'
            and INPUT['optimized_direct_new_regression_id'] in expected_optimized_native,
            'optimized-direct expected partition, order, or new native regression differs')
    # Natural discovery imports the complete module without running its tests.
    # Its full regression execution remains in the existing native CI gate.
    run_recorded([str(PYTHON), '-B', '-c', DISCOVERY_CODE, json.dumps(optimized_module)],
                 output=OUT, label='optimized-direct-module-discovery', remaining=remaining,
                 maximum=180, records=REPORT['commands'])
    optimized_discovery = json.loads((OUT / 'optimized-direct-module-discovery.stdout').read_bytes())
    require(optimized_discovery == {'selectors': optimized_module,
                                    'count': 44, 'ids': expected_optimized_module}
            and type(optimized_discovery['count']) is int,
            'actual optimized-direct complete natural discovery differs')
    REPORT.update(optimized_direct_module_discovery_complete=True,
                  optimized_direct_module_natural_count=44,
                  optimized_direct_source_discovered_count=13,
                  optimized_direct_native_discovered_count=31,
                  optimized_direct_module_natural_ids=pin(OUT / 'optimized-direct-module-discovery.stdout'))
    migration_selectors = INPUT['migration_source_selectors']
    expected_migration = INPUT['migration_expected_source_ids']
    migration_classes = [
        ('MigrationBehaviorEntryTests', 4),
        ('MigrationBehaviorRelationTests', 18),
        ('ModernMigrationBehaviorTests', 20),
        ('ModernMigrationEntryTests', 3),
        ('UpgradeTests', 6)]
    require(migration_selectors == ['tests.test_hia_core_upgrade']
            and type(INPUT['migration_controls_seconds']) is int
            and INPUT['migration_controls_seconds'] == 180
            and type(INPUT['migration_expected_source_count']) is int
            and INPUT['migration_expected_source_count'] == 51
            and INPUT['migration_native_execution_qualified'] is False
            and type(expected_migration) is list
            and len(expected_migration) == len(set(expected_migration)) == 51
            and all(type(name) is str and '_FailedTest' not in name
                    and name.startswith('tests.test_hia_core_upgrade.')
                    for name in expected_migration)
            and expected_migration == sorted(expected_migration)
            and [sum(name.startswith('tests.test_hia_core_upgrade.' + cls + '.')
                     for name in expected_migration) for cls, _ in migration_classes]
                == [count for _, count in migration_classes],
            'complete migration source selector or natural domain differs')
    for label, args in (
        ('migration-source-discovery', [str(PYTHON), '-B', '-c', DISCOVERY_CODE,
                                        json.dumps(migration_selectors)]),
        ('migration-source-full', [str(PYTHON), '-B', 'tools/run_hia_unittest_gate.py',
                                   *migration_selectors])):
        run_recorded(args, output=OUT, label=label, remaining=remaining,
                     maximum=180, records=REPORT['commands'])
    migration_discovery = json.loads((OUT / 'migration-source-discovery.stdout').read_bytes())
    require(migration_discovery == {'selectors': migration_selectors,
                                    'count': 51, 'ids': expected_migration}
            and type(migration_discovery['count']) is int,
            'actual complete migration natural discovery differs')
    REPORT.update(migration_source_controls_passed=True,
                  migration_source_natural_count=51,
                  migration_source_natural_ids=pin(OUT / 'migration-source-discovery.stdout'))

    program_module = INPUT['program_native_module_selectors']
    expected_program = INPUT['program_native_expected_module_ids']
    expected_new_program = INPUT['program_native_new_regression_ids']
    program_classes = [('DirectExecutionTests', 11), ('DirectObjectTests', 18),
                       ('DirectSystemLinkerTests', 2)]
    require(program_module == ['tests.test_hia_program_native']
            and type(INPUT['program_native_discovery_seconds']) is int
            and INPUT['program_native_discovery_seconds'] == 180
            and INPUT['program_native_module_tests_executed'] is False
            and INPUT['program_native_execution_qualified'] is False
            and type(expected_program) is list
            and all(type(name) is str and '_FailedTest' not in name
                    and name.startswith('tests.test_hia_program_native.') for name in expected_program)
            and len(expected_program) == len(set(expected_program)) == 31
            and expected_program == sorted(expected_program)
            and [sum(name.startswith('tests.test_hia_program_native.' + cls + '.')
                     for name in expected_program) for cls, _ in program_classes]
                == [count for _, count in program_classes]
            and expected_new_program == [
        'tests.test_hia_program_native.DirectObjectTests.test_actual_cleanup_error_preserves_failure_and_closes_publication_fd',
        'tests.test_hia_program_native.DirectObjectTests.test_actual_post_close_changes_are_not_withdrawn_as_our_output',
        'tests.test_hia_program_native.DirectObjectTests.test_actual_receipt_and_cleanup_deadlines_cover_v8_v9_outputs',
        'tests.test_hia_program_native.DirectObjectTests.test_actual_selected_native_tail_has_no_hosted_withdrawal_fallback',
        'tests.test_hia_program_native.DirectObjectTests.test_actual_staged_withdrawal_refusal_is_not_retried_after_cleanup']
            and all(name in expected_program for name in expected_new_program),
            'complete low-level native module discovery scope or new regressions differ')
    run_recorded([str(PYTHON), '-B', '-c', DISCOVERY_CODE, json.dumps(program_module)],
                 output=OUT, label='program-native-module-discovery', remaining=remaining,
                 maximum=180, records=REPORT['commands'])
    program_discovery = json.loads((OUT / 'program-native-module-discovery.stdout').read_bytes())
    require(program_discovery == {'selectors': program_module, 'count': 31, 'ids': expected_program}
            and type(program_discovery['count']) is int,
            'actual low-level native complete module discovery differs')
    REPORT.update(program_native_module_discovery_complete=True,
                  program_native_module_natural_count=31,
                  program_native_module_natural_ids=pin(OUT / 'program-native-module-discovery.stdout'))
    capacity_dag = capacity_dag_source_domain(INPUT)
    run_recorded([str(PYTHON), '-B', '-c', DISCOVERY_CODE, json.dumps(capacity_dag['selectors'])],
                 output=OUT, label='capacity-dag-source-discovery', remaining=remaining,
                 maximum=180, records=REPORT['commands'])
    capacity_dag_discovery = json.loads((OUT / 'capacity-dag-source-discovery.stdout').read_bytes())
    require(capacity_dag_discovery == {'selectors': capacity_dag['selectors'],
                                     'count': 189, 'ids': capacity_dag['ids']}
            and type(capacity_dag_discovery['count']) is int,
            'actual complete capacity and DAG source natural discovery differs')
    for capacity_dag_group in capacity_dag['groups']:
        run_recorded([str(PYTHON), '-B', 'tools/run_hia_unittest_gate.py', capacity_dag_group['selector']],
                     output=OUT, label=capacity_dag_group['label'], remaining=remaining,
                     maximum=180, records=REPORT['commands'])
    REPORT.update(capacity_dag_source_controls_passed=True,
                  capacity_dag_native_execution_qualified=False,
                  capacity_dag_source_natural_count=189,
                  capacity_dag_source_group_counts=[18, 31, 140],
                  capacity_dag_source_selectors=capacity_dag['selectors'],
                  capacity_dag_source_natural_ids=pin(OUT / 'capacity-dag-source-discovery.stdout'))
    REPORT['status'] = 'PASS'
except BaseException as error:
    REPORT.update(error=repr(error), traceback=traceback.format_exc())
    traceback.print_exc()
finally:
    AFTER = {}
    if BEFORE:
        try:
            AFTER = capture_domains()
            REPORT['after'] = save_domains(OUT, 'AFTER', AFTER)
            for name in ('python_prefix', 'python_base'):
                if AFTER[name] != BEFORE[name]:
                    REPORT['closure_failures'].append(name + ' changed')
            if CONTROL_BEFORE is not None and AFTER['source'] != CONTROL_BEFORE:
                REPORT['closure_failures'].append('related controls changed complete source or Git identity')
        except BaseException as error:
            REPORT['closure_failures'].append('final domains: ' + repr(error))
    try:
        if 'source' in AFTER:
            first = {row['path']: row for row in BEFORE['source']}
            last = {row['path']: row for row in AFTER['source']}
            require(set(first) == set(last), 'complete source/Git path domain changed')
            payload, rewritten, changed_directories = [], [], []
            for name, row in last.items():
                if row == first[name]:
                    continue
                if row['kind'] == 'directory':
                    require(first[name]['kind'] == 'directory', 'source directory kind changed')
                    require(name != '.git' and not name.startswith('.git/'),
                            'Git directory metadata changed: ' + name)
                    changed_directories.append(name)
                    continue
                require(REFRESH is not None and row['kind'] == first[name]['kind'] == 'file'
                        and REFRESH.generated(name), 'undeclared source mutation: ' + name)
                require(row['native9']['st_mode'] == first[name]['native9']['st_mode']
                        and row['native9']['st_nlink'] == 1, 'generated output mode/link differs: ' + name)
                rewritten.append(name)
                if (row['git_blob'], row['sha256'], row['bytes']) != (
                        first[name]['git_blob'], first[name]['sha256'], first[name]['bytes']):
                    raw = read_generated_after(SOURCE / name, row)
                    payload.append({'path': name,
                                    'mode': '100755' if row['native9']['st_mode'] & 0o111 else '100644',
                                    'before_utf8': GENERATED_BEFORE[name].decode('utf-8'),
                                    'after_utf8': raw.decode('utf-8'),
                                    'before': {k: first[name][k] for k in ('bytes', 'sha256', 'git_blob')},
                                    'after': {k: row[k] for k in ('bytes', 'sha256', 'git_blob')}})
            admit_directory_rewrites(first, last, changed_directories, rewritten)
            rows = source_rows(AFTER['source'])
            require(len(rows) == INPUT['expected_full_source_files'], 'final source count differs')
            computed, trees = tree_for(rows)
            save(OUT / 'GENERATED_FILES.json', payload)
            save(OUT / 'GENERATED_SOURCE_ROWS.json', rows)
            save(OUT / 'GENERATED_SOURCE_TREES.json', trees)
            extras = set(INPUT['automation_paths'])
            project = [row for row in rows if row['path'] not in extras]
            save(OUT / 'GENERATED_PROJECT_ROWS.json', project)
            REPORT.update(candidate_tree=computed, generated_project_tree=tree_for(project)[0],
                          source_files=len(rows), source_bytes=sum(r['bytes'] for r in rows),
                          rewritten_outputs=rewritten, changed_outputs=[r['path'] for r in payload],
                          generated_files=pin(OUT / 'GENERATED_FILES.json'),
                          generated_source_rows=pin(OUT / 'GENERATED_SOURCE_ROWS.json'),
                          generated_source_trees=pin(OUT / 'GENERATED_SOURCE_TREES.json'))
            delivery_source = capture(SOURCE)
            REPORT['source_delivery_after'] = save(OUT / 'SOURCE_DELIVERY_AFTER.json', delivery_source)
            require(delivery_source == AFTER['source'],
                    'complete source/Git changed while consuming and retaining generated output')
    except BaseException as error:
        REPORT['closure_failures'].append('final source relation: ' + repr(error))
    if MAPPED is not None:
        try:
            if mapping_snapshot(OUT, 'AFTER') != MAPPED:
                REPORT['closure_failures'].append('Python file mappings changed')
        except BaseException as error:
            REPORT['closure_failures'].append('final mappings: ' + repr(error))
    close_held(HELD, REPORT['closure_failures'])
    try:
        save(OUT / 'INPUTS_AFTER.json', {name: pin(name) for name in HELD})
    except BaseException as error:
        REPORT['closure_failures'].append('held final observation: ' + repr(error))

raise SystemExit(finish_report(OUT, REPORT, STARTED, 1800))
