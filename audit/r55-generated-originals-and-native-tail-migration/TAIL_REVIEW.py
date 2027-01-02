#!/usr/bin/env python3
"""Independent byte, AST, and original-control review; no project execution."""
import ast
import base64
import importlib.util
import json
import lzma
import pathlib
import re
import time
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('original_metadata_reader', HERE / 'REVIEW.py')
support = importlib.util.module_from_spec(spec)
spec.loader.exec_module(support)
pin, require, verify_pin, tree_hash = support.pin, support.require, support.verify_pin, support.tree_hash
BASE = pathlib.Path('/tmp/hia-direct-compiler-tail-a79e-r1')
ORIGINALS = pathlib.Path('/tmp/hia-direct-compiler-tail-originals-a79e-r1')

def dump(node):
    return ast.dump(node, include_attributes=False)

def test_methods(text):
    return {klass.name + '.' + method.name: dump(method)
            for klass in ast.parse(text).body if isinstance(klass, ast.ClassDef)
            for method in klass.body if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)) and method.name.startswith('test_')}

def main():
    started = time.monotonic()
    raw = (BASE / 'FINAL_CANDIDATE.json').read_bytes()
    require(pin(raw) == {'bytes': 5026321, 'sha256': '15a9d9c706c639acac06a44431ddc562021d3261d30b209b55d801a99ab3d92d', 'git_blob': '20ad081e1e1b21834ff1cb8f4ddb1a91a213646b'}, 'complete candidate differs')
    candidate = json.loads(raw)
    archive = ORIGINALS / 'HIA_Direct_Compiler_Tail_Originals_R1.zip'
    verify_pin(archive.read_bytes(), candidate['complete_originals']['private_complete_zip'], 'complete originals ZIP')
    index = candidate['complete_originals']['index']['files']
    require(len(index) == 126 and len({x['path'] for x in index}) == 126, 'original domain')
    public_index = {x['path']: x for x in index if x['public'] is True}
    private_index = {x['path']: x for x in index if x['public'] is False}
    require(len(public_index) == 122 and len(private_index) == 4, 'public/private original domain')
    require(all(x.endswith('.request.json') for x in private_index), 'private owner request scope')
    packed = (ORIGINALS / 'PUBLIC_ORIGINALS.xz').read_bytes()
    require(pin(packed) == {'bytes': 2355996, 'sha256': 'de329892bd15b08b8d502544de572a144fdc074fb9e5c1f65a9094ebee44594f', 'git_blob': '04b1baa29f36a58c7acd3ddb34320a4cc29d5929'}, 'public packed originals')
    payload = lzma.decompress(packed)
    require(pin(payload) == {'bytes': 61428871, 'sha256': '25a97c3eca2d3465c28d92ea409efed2461361e5e6384eb262c4ea71398939d8', 'git_blob': '6c40e391a9f9b38d5258df132bb86290a7ad09a1'}, 'complete public payload')
    public_files = json.loads(payload)['files']
    require(len(public_files) == len({x['path'] for x in public_files}) == 122, 'public body domain')
    body_map = {x['path']: x for x in public_files}
    require(set(body_map) == set(public_index), 'public body membership')
    with zipfile.ZipFile(archive) as z:
        require(len(z.namelist()) == len(set(z.namelist())) == 126 and set(z.namelist()) == {x['path'] for x in index}, 'ZIP original membership')
        require(z.testzip() is None, 'ZIP CRC')
        for row in index:
            data = z.read(row['path'])
            verify_pin(data, row, row['path'])
            require(type(row['mode']) is int and (z.getinfo(row['path']).external_attr >> 16) & 0o777 == row['mode'] & 0o777, 'ZIP original mode')
            if row['public']:
                require(body_map[row['path']]['utf8'].encode() == data, 'public/full exact body: ' + row['path'])
        for row in candidate['key_originals']:
            require(row['utf8'].encode() == z.read(row['path']), 'key original body')
            verify_pin(row['utf8'].encode(), row, row['path'])

        def read(name):
            return json.loads(z.read(name))

        controls = []
        selected = candidate['component']['selected_natural_ids']
        require(len(selected) == len(set(selected)) == 9, 'selected controls')
        for label, expected_failures in [('before', 38), ('after', 0)]:
            prefix = 'component-r1/run-' + label + '/'
            report = read(prefix + 'REPORT.json')
            require(report['tests'] == {'errors': 0, 'failures': expected_failures, 'run': 9, 'skips': 0, 'successful': label == 'after'}, 'actual test outcome')
            starts = [x['id'] for x in report['events'] if x['event'] == 'start']
            stops = [x['id'] for x in report['events'] if x['event'] == 'stop']
            require(starts == stops == selected, 'actual selected natural IDs/order')
            subtests = [x for x in report['events'] if x['event'] == 'subtest']
            require(len(subtests) == 54 and sum(x['ok'] is False for x in subtests) == expected_failures, 'actual subcase domain')
            require(all(type(x['ok']) is bool for x in subtests), 'subcase strict status')
            successes = [x['id'] for x in report['events'] if x['event'] == 'success']
            require(all(x in successes for x in selected if x.rsplit('.', 1)[1].startswith('test_object_')), 'old deadline controls')
            if label == 'after':
                require(successes == selected, 'all selected controls passed')
            require(report['bookends_equal'] is True and report['mapped_files_equal'] is True and report['loaded_existing_equal'] is True, 'reported bookends')
            before = read(prefix + 'BEFORE.json')
            after = read(prefix + 'AFTER.json')
            require(set(before) == {'git', 'inputs', 'python', 'source'} and before == after, 'complete actual control bookends')
            require(read(prefix + 'MAPPED_FILES_BEFORE.json') == read(prefix + 'MAPPED_FILES_AFTER.json'), 'mapped file domain')
            lb, la = read(prefix + 'LOADED_BEFORE.json'), read(prefix + 'LOADED_AFTER.json')
            require(all(k in la and lb[k] == la[k] for k in lb) and len(set(la) - set(lb)) == 20, 'loaded file domain')
            require(report['subprocess_attempts'] == [] and report['external_codegen_executed'] is False and report['native_executor_qualified'] is False and report['original_native_ci_inherited'] is False, 'qualification scope')
            owner = read('component-r1/' + label + '-OUTER.json')
            require(owner['qualification_seconds'] == 180 and owner['cleanup_seconds'] == 3 and owner['returncode'] == (1 if label == 'before' else 0), 'actual original owner result/budget')
            require(owner['timed_out'] is False and owner['exit_observed_before_deadline'] is True and owner['event_overflow'] is False, 'original owner completion')
            cleanup = owner['cleanup']
            require(cleanup['complete'] is True and cleanup['observed_echild'] is True and cleanup['leader_reaped'] is True and cleanup['deadline_exceeded'] is False and cleanup['remaining_direct_children'] == [] and cleanup['errors'] == [], 'owner cleanup')
            require(report['source_head'] == '52abf18337fa6650d2d9303e1ed0f7a3b9aab21d' and report['source_tree_is_dirty'] is True, 'diagnostic source scope')
            controls.append({'label': label, 'tests': report['tests'], 'subcases': 54, 'subcase_failures': expected_failures, 'elapsed_seconds': report['elapsed_seconds'], 'original_budget_seconds': 180, 'cleanup_seconds': 3, 'full_source_git_inputs_python_bookends_equal': True, 'loaded_additions': 20, 'echild': True})
        discovery = read('component-r1/run-after/DISCOVERY.json')
        require(discovery['discovered'] == candidate['original_gate']['module_natural_ids'] and len(discovery['discovered']) == 31, 'full actual discovery')

    deltas = candidate['source_delta']['files']
    require([x['path'] for x in deltas] == ['hepta/hia_program_native.py', 'tests/test_hia_program_native.py'], 'source delta scope')
    delta_report = []
    for item in deltas:
        before, after = item['before']['utf8'], item['after']['utf8']
        verify_pin(before.encode(), item['before'], item['path'] + ' before')
        verify_pin(after.encode(), item['after'], item['path'] + ' after')
        value = before
        for span in item['spans']:
            require(value.count(span['before_utf8']) == 1, 'unique forward span')
            value = value.replace(span['before_utf8'], span['after_utf8'], 1)
        require(value == after, 'forward source reconstruction')
        for span in reversed(item['spans']):
            require(value.count(span['after_utf8']) == 1, 'unique reverse span')
            value = value.replace(span['after_utf8'], span['before_utf8'], 1)
        require(value == before, 'reverse source reconstruction')
        delta_report.append({'path': item['path'], 'before': pin(before.encode()), 'after': pin(after.encode()), 'reversible_spans': len(item['spans'])})
    original_defs = {x.name: dump(x) for x in ast.parse(deltas[0]['before']['utf8']).body if isinstance(x, (ast.FunctionDef, ast.ClassDef))}
    changed_defs = {x.name: dump(x) for x in ast.parse(deltas[0]['after']['utf8']).body if isinstance(x, (ast.FunctionDef, ast.ClassDef))}
    require(set(original_defs) == set(changed_defs) and len(original_defs) == 27, 'production definition domain')
    require([k for k in original_defs if original_defs[k] != changed_defs[k]] == ['compile_program_machine'], 'production AST change scope')
    original_tests, changed_tests = test_methods(deltas[1]['before']['utf8']), test_methods(deltas[1]['after']['utf8'])
    require(len(original_tests) == 26 and len(changed_tests) == 31 and all(changed_tests.get(k) == v for k, v in original_tests.items()), 'preserved complete old test ASTs')
    require(sorted('tests.test_hia_program_native.' + name for name in changed_tests) == discovery['discovered'], 'AST/natural discovery correspondence')
    binding = candidate['complete_source_binding']
    require(binding['source_parent'] == '1337716066e554d695eae8027691028d0b4f8ddf' and binding['source_parent_tree'] == '787057c02a72c3534f6d97626b0cac57fcfd595c', 'actual source parent')
    require(tree_hash(binding['parent_rows']) == binding['source_parent_tree'], 'actual full parent tree')
    require(tree_hash(binding['proposed_rows']) == binding['proposed_tree'] == 'a64e919833bcc9b50960448a10fdff839e5d6dbe', 'actual proposed two-leaf tree')
    rows = {x['path']: dict(x) for x in binding['parent_rows']}
    require(len(rows) == 7511, 'parent domain')
    for item in deltas:
        verify_pin(item['before']['utf8'].encode(), rows[item['path']], 'actual parent leaf')
        rows[item['path']] = {'path': item['path'], 'mode': rows[item['path']]['mode'], **pin(item['after']['utf8'].encode())}
    require(sorted(rows.values(), key=lambda x: x['path']) == binding['proposed_rows'], 'only two approved leaf changes')
    plan = json.loads(pathlib.Path('/tmp/hia-52ab-migration-successor-design-a79e-r1/UNBOUND_PLAN.json').read_bytes())
    workflow = plan['workflow']
    verify_pin(workflow['before_utf8'].encode(), rows[workflow['path']], 'workflow actual before')
    after = workflow['after_utf8'].encode()
    require(pin(after)['git_blob'] == '102e7731a1d9907ee012961c11c922d2bd0288b9' and len(after) == 141372, 'actual workflow after leaf')
    insertion = '      - name: Explicit version migration behavior and canonical entry controls\n        run: python -B tools/run_hia_unittest_gate.py tests.test_hia_core_upgrade\n'
    require(workflow['after_utf8'].count(insertion) == 1 and workflow['after_utf8'].replace(insertion, '', 1) == workflow['before_utf8'], 'workflow exact two-line addition')
    require(len(plan['new_source_domain']['static_expected_natural_ids']) == 51, 'migration discovery domain')
    rows[workflow['path']] = {'path': workflow['path'], 'mode': rows[workflow['path']]['mode'], **pin(after)}
    combined = sorted(rows.values(), key=lambda x: x['path'])
    combined_tree = tree_hash(combined)
    proposal = {'schema': 'hia.core.combined-source-proposal.v1', 'source_parent': binding['source_parent'], 'source_parent_tree': binding['source_parent_tree'], 'source_only': True, 'derived_refresh_pending': True, 'source_qualification_inherited': False, 'files': len(combined), 'bytes': sum(x['bytes'] for x in combined), 'tree': combined_tree, 'changed_paths': sorted([x['path'] for x in deltas] + [workflow['path']]), 'rows': combined}
    target = HERE / 'COMBINED_SOURCE_PROPOSAL.json'
    require(not target.exists(), 'proposal output already exists')
    target.write_text(json.dumps(proposal, sort_keys=True, indent=2) + '\n')
    review = {'schema': 'hia.root.compile-tail-review.v1', 'status': 'PASS', 'complete_candidate': pin(raw), 'complete_originals': 126, 'public_originals': 122, 'private_owner_requests': 4, 'all_original_raw_pins_and_crc_passed': True, 'public_payload_exact_to_originals': True, 'source_delta': delta_report, 'old_production_definitions_unchanged': 26, 'old_tests_unchanged': 26, 'new_tests': 5, 'actual_full_discovery': 31, 'controls': controls, 'diagnostic_python': '3.12.16', 'diagnostic_head': candidate['component']['ordinary_git_head'], 'actual_final_parent': binding['source_parent'], 'combined_tree': combined_tree, 'combined_files': len(combined), 'combined_bytes': proposal['bytes'], 'combined_changed_paths': proposal['changed_paths'], 'prepared_helper_change_scope': candidate['preparation_provenance'], 'native_qualified': False, 'formal_qualified': False, 'release_qualified': False, 'project_executions_by_reader': 0, 'native_executions_by_reader': 0, 'smt_executions_by_reader': 0, 'elapsed_seconds': time.monotonic() - started}
    review['metadata_reader_corrections'] = ['R1 treated the archive index integer permission field as an octal string; R2 compares the original integer mode directly. No project code or evidence was changed.']
    target = HERE / 'TAIL_REVIEW.json'
    require(not target.exists(), 'review output already exists')
    target.write_text(json.dumps(review, sort_keys=True, indent=2) + '\n')
    print(json.dumps({'status': 'PASS', 'review': str(target), 'review_pin': pin(target.read_bytes()), 'tree': combined_tree, 'files': proposal['files'], 'bytes': proposal['bytes'], 'changed_paths': proposal['changed_paths'], 'elapsed_seconds': review['elapsed_seconds'], 'project_executions': 0}))

if __name__ == '__main__':
    main()
