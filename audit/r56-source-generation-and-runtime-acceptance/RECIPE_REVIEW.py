#!/usr/bin/env python3
"""Read the bound source recipe and all three original metadata runs."""
import ast
import base64
import importlib.util
import io
import json
import pathlib
import re
import time
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('original_metadata_reader', HERE / 'REVIEW.py')
support = importlib.util.module_from_spec(spec)
spec.loader.exec_module(support)
pin, require, verify_pin, tree_hash = support.pin, support.require, support.verify_pin, support.tree_hash
SEALED = pathlib.Path('/tmp/hia-core133-migration-native-tail-successor-a79e-r1/sealed-r2')

def main():
    started = time.monotonic()
    raw = (SEALED / 'FINAL_RECIPE_CARRIER.json').read_bytes()
    require(pin(raw) == {'bytes': 4779680, 'sha256': '126be7904c6f4edac8c366ca40ff8e7fe3a8aaf8bd814cebfa7c745bdca5b16d', 'git_blob': '9ed3c2843cf118071e3909003ddb19a4f303790d'}, 'final recipe original differs')
    recipe = json.loads(raw)
    capsule_raw = (SEALED / 'METADATA_PUBLIC_CAPSULE.json').read_bytes()
    require(pin(capsule_raw) == {'bytes': 880647, 'sha256': '8497d9f5330256efc27ed09199bbfa061704617669eb1ccc3acec77786adf4fc', 'git_blob': '58c3f98b573eb9f9ea487914fd6a652d43625bf1'}, 'metadata capsule differs')
    capsule = json.loads(capsule_raw)
    require(recipe['source_parent'] == '3da514fc5f8ff1a148b28257b89a077733a732db' and recipe['source_parent_tree'] == '888f9c35c465c496c39acea1b43e7be8b4ddb3e6', 'actual source binding')
    require(recipe['proposed_commit_parents'] == [recipe['source_parent']], 'new seed parent')
    require(recipe['candidate_tree'] == '3aeb5c77969fef93ba55d86017acbf416576e0ff', 'new source tree')
    require(tree_hash(recipe['parent_source_rows']) == recipe['source_parent_tree'], 'complete actual parent tree')
    rows = {x['path']: dict(x) for x in recipe['parent_source_rows']}
    require(len(rows) == 7511 and len(recipe['files']) == 9, 'complete source domain')
    changed, span_count = [], 0
    for file in recipe['files']:
        before, after = file['before_utf8'].encode(), file['after_utf8'].encode()
        verify_pin(before, file['before'], file['path'] + ' before')
        verify_pin(before, rows[file['path']], file['path'] + ' actual parent')
        verify_pin(after, file['after'], file['path'] + ' after')
        value = before
        for span in file['spans']:
            old, new, offset = span['before'].encode(), span['after'].encode(), span['offset']
            require(value[offset:offset+len(old)] == old, 'ordered forward byte span')
            value = value[:offset] + new + value[offset+len(old):]
        require(value == after, 'complete forward reconstruction')
        for span in reversed(file['spans']):
            old, new, offset = span['before'].encode(), span['after'].encode(), span['offset']
            require(value[offset:offset+len(new)] == new, 'ordered reverse byte span')
            value = value[:offset] + old + value[offset+len(new):]
        require(value == before, 'complete reverse reconstruction')
        span_count += len(file['spans'])
        if before != after:
            changed.append(file['path'])
        rows[file['path']] = {'path': file['path'], 'mode': file['mode'], **pin(after)}
        if file['path'].endswith('.py'):
            ast.parse(after)
    require(changed == recipe['changed_files'] and len(changed) == 6 and span_count == 23, 'recipe change scope')
    candidate_rows = sorted(rows.values(), key=lambda x: x['path'])
    require(candidate_rows == recipe['candidate_source_rows'] and tree_hash(candidate_rows) == recipe['candidate_tree'], 'complete candidate tree')
    require(sum(x['bytes'] for x in candidate_rows) == recipe['source_bytes'] == 303951107 and recipe['source_files'] == 7511, 'candidate bytes/files')
    file_map = {x['path']: x for x in recipe['files']}
    project = [x for x in candidate_rows if x['path'] not in file_map]
    require(len(project) == recipe['project']['files'] == 7502 and sum(x['bytes'] for x in project) == recipe['project']['bytes'] == 303668968 and tree_hash(project) == recipe['project']['tree'] == '51018bc5dea2f796d4b1a5ec1d0feefb7c035717', 'project source scope')
    for name in ['COMMON.py', 'ORIGINAL_OWNER.py', 'MAINTENANCE_OWNER.py']:
        file = file_map['.github/hia-cloud143/' + name]
        require(file['before_utf8'] == file['after_utf8'], 'unchanged original owner/common')
    inputs = json.loads(file_map['.github/hia-cloud143/INPUT.json']['after_utf8'])
    frozen = json.loads(pathlib.Path('/tmp/hia-52ab-first-generation-originals-recovered-a79e-r1/FROZEN_INPUT.json').read_bytes())
    require(inputs['source_parent'] == recipe['source_parent'] and inputs['source_parent_tree'] == recipe['source_parent_tree'], 'input source identity')
    require(inputs['expected_parents'] == [recipe['source_parent']], 'new seed exact sole source parent')
    require(inputs['branch'] == recipe['proposed_branch'] == 'codex/hia-native-tail-migration-cloud143-generation-a79e-r1', 'exact new generation ref')
    require(inputs['expected_commands'] == frozen['expected_commands'] and len(inputs['expected_commands']) == 143 and inputs['fixed_distributions'] == frozen['fixed_distributions'], 'original authors and tools')
    for key in ['prepare_seconds', 'maintenance_seconds', 'cleanup_seconds', 'whole_seconds', 'git_object_publication_seconds', 'github_job_minutes']:
        require(type(inputs[key]) is int and inputs[key] == frozen[key], 'original unchanged budget: ' + key)
    require(len(inputs['reviewed_source_pins']) == 23, 'complete reviewed pin domain')
    for row in inputs['reviewed_source_pins']:
        require(row == rows[row['path']], 'actual reviewed source pin')
    require(inputs['migration_source_selectors'] == ['tests.test_hia_core_upgrade'] and inputs['migration_expected_source_count'] == 51 and len(set(inputs['migration_expected_source_ids'])) == 51, 'migration full source scope')
    require(inputs['program_native_module_selectors'] == ['tests.test_hia_program_native'] and len(inputs['program_native_expected_module_ids']) == len(set(inputs['program_native_expected_module_ids'])) == 31 and len(inputs['program_native_new_regression_ids']) == 5, 'complete native discovery')
    require(inputs['program_native_module_tests_executed'] is False and inputs['program_native_execution_qualified'] is False and inputs['migration_native_execution_qualified'] is False, 'execution scope boundaries')
    require(recipe['original_record_prefix'] == 15 and recipe['combined_records'] == 18 and recipe['appended_records'] == ['migration-source-discovery', 'migration-source-full', 'program-native-module-discovery'], 'original record prefix and new explicit records')
    archive = base64.b64decode(capsule['original_archive']['base64'], validate=True)
    verify_pin(archive, capsule['original_archive'], 'complete metadata ZIP')
    require(archive == (SEALED / capsule['original_archive']['filename']).read_bytes(), 'saved ZIP exact roundtrip')
    rounds = []
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        require(z.testzip() is None and len(z.namelist()) == len(set(z.namelist())) == len(capsule['index']) == 102, 'metadata ZIP domain/CRC')
        require(set(z.namelist()) == {x['path'] for x in capsule['index']}, 'metadata index domain')
        for item in capsule['index']:
            verify_pin(z.read(item['path']), item, item['path'])
        for file in recipe['files']:
            for when in ['before', 'after']:
                require(z.read('shared-recipe/' + when + '/' + file['path']) == file[when + '_utf8'].encode(), 'shared recipe original exact')
        original_count, original_bytes = 0, 0
        for number, errors, failures, state in [(1, 2, 0, 'FAIL'), (2, 0, 2, 'FAIL'), (3, 0, 0, 'PASS')]:
            prefix = 'round' + str(number) + '/originals/'
            def read(name):
                return json.loads(z.read(prefix + name))
            report, final, owner = read('REPORT.json'), read('FINAL.json'), read('owner.json')
            ids = read('NATURAL_IDS.json')
            require(len(ids) == len(set(ids)) == report['tests_run'] == 11 and ids == report['natural_ids'], 'metadata natural IDs')
            require(report['status'] == final['status'] == state and report['errors'] == errors and report['failures'] == failures and report['skips'] == report['unexpected_successes'] == report['expected_failures'] == 0, 'preserved original metadata outcome')
            require(report['budget_seconds'] == final['qualification_seconds'] == owner['qualification_seconds'] == 180 and final['cleanup_seconds'] == owner['cleanup_seconds'] == 3 and final['outer_observation_seconds'] == 210 and final['elapsed_seconds'] < 210, 'original metadata budgets')
            require(report['closure_failures'] == final['closure_failures'] == [] and owner['timed_out'] is False and owner['exit_observed_before_deadline'] is True, 'metadata original completion')
            cleanup = owner['cleanup']
            require(cleanup['complete'] is True and cleanup['observed_echild'] is True and cleanup['leader_reaped'] is True and cleanup['deadline_exceeded'] is False and cleanup['errors'] == [] and cleanup['remaining_direct_children'] == [], 'metadata owner ECHILD')
            for base in ['FILES', 'TOOLS', 'OUTER_FILES']:
                require(z.read(prefix + base + '_BEFORE.json') == z.read(prefix + base + '_AFTER.json'), 'complete raw metadata bookends')
            require(len(read('FILES_BEFORE.json')) == 25 and len(read('TOOLS_BEFORE.json')['files']) == 92, 'physical file/tool domain')
            for flag in ['project_executions', 'SMT_executions', 'native_executions', 'network_operations', 'tree_commit_ref_writes']:
                require(type(report[flag]) is int and report[flag] == final[flag] == 0, 'metadata execution boundary')
            for when in ['before', 'after']:
                verify_pin(z.read(prefix + 'FILES_' + when.upper() + '.json'), report['files_' + when], 'file bookend report pin')
                verify_pin(z.read(prefix + 'TOOLS_' + when.upper() + '.json'), report['tools_' + when], 'tool bookend report pin')
            members = [name for name in z.namelist() if name.startswith(prefix)]
            require(len(members) == 17, 'complete original run file domain')
            original_count += len(members)
            original_bytes += sum(len(z.read(name)) for name in members)
            if number == 3:
                log = z.read(prefix + 'stderr.bin').decode()
                executed = re.findall(r'^\w+ \(([^\n]+)\) \.\.\. ok$', log, re.M)
                require(executed == ids and re.search(r'\nRan 11 tests in [0-9.]+s\n\nOK\n?$', log), 'actual final full metadata gate output')
                require(owner['returncode'] == 0, 'final original owner return')
            else:
                require(owner['returncode'] != 0, 'preserved original failing owner return')
            rounds.append({'round': number, 'status': state, 'tests': 11, 'errors': errors, 'failures': failures, 'elapsed_seconds': final['elapsed_seconds'], 'raw_bookends_equal': True, 'echild': True})
    require(original_count == 51 and original_bytes == 971785, 'complete original run bytes')
    result = {'schema': 'hia.root.bound-recipe-and-metadata-review.v1', 'status': 'PASS', 'source_parent': recipe['source_parent'], 'source_parent_tree': recipe['source_parent_tree'], 'candidate_tree': recipe['candidate_tree'], 'source_files': 7511, 'source_bytes': 303951107, 'project': recipe['project'], 'recipe_files': 9, 'changed_files': changed, 'reversible_byte_spans': span_count, 'source_pins': 23, 'original_authors': 143, 'original_record_prefix': 15, 'complete_records': 18, 'migration_source_methods': 51, 'program_native_discovery_only': 31, 'metadata_capsule': pin(capsule_raw), 'metadata_archive': pin(archive), 'metadata_members': 102, 'original_run_files': original_count, 'original_run_bytes': original_bytes, 'rounds': rounds, 'final_metadata_gate': '11/11 PASS', 'reader_project_executions': 0, 'reader_SMT_executions': 0, 'reader_native_executions': 0, 'reader_elapsed_seconds': time.monotonic() - started, 'source_only': True, 'qualification_inherited': False, 'generation_dispatch_authorized_by_user_task': True}
    result['reader_corrections'] = ['R1 misread INPUT.expected_parents as the source parent ancestry; PREPARE_CHILD explicitly applies this field to the new seed commit. R2 checks the seed sole parent 3da. The actual source 3da ancestry to 133 was independently read from Git before this review; recipe and project bytes were unchanged.']
    target = HERE / 'RECIPE_REVIEW.json'
    require(not target.exists(), 'reader result already exists')
    target.write_text(json.dumps(result, sort_keys=True, indent=2) + '\n')
    print(json.dumps({'status': 'PASS', 'review': str(target), 'pin': pin(target.read_bytes()), 'candidate_tree': recipe['candidate_tree'], 'metadata_rounds': rounds, 'reader_project_executions': 0, 'reader_elapsed_seconds': result['reader_elapsed_seconds']}))

if __name__ == '__main__':
    main()
