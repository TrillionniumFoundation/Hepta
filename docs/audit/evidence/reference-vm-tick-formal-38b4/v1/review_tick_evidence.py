"""Read retained tick proof evidence as data, with no proof/product execution.

The original five Lean attempts remain authoritative. This reader checks their
complete outputs, source/import copies, owner records and tool manifests, then
re-reads every consumed ordinary file. No project or checker code is imported.
It is an audit reader, not a proved source parser or native-refinement theorem.
"""
import argparse
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import time
import traceback

FIELDS = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_uid', 'st_gid',
          'st_size', 'st_mtime_ns', 'st_ctime_ns')
TOOL = Path('/tmp/hia-emitter-lean419-001/lean-4.19.0-linux')
ATTEMPTS = ('contract001', 'source001', 'tick001', 'tick002', 'memory001')
MODULES = ('HiaReferenceTickContract', 'HiaReferenceTickSource',
           'HiaReferenceTick', 'HiaReferenceTickMemory')
ACCEPTED = {'HiaReferenceTickContract': 'contract001',
            'HiaReferenceTickSource': 'source001',
            'HiaReferenceTick': 'tick002', 'HiaReferenceTickMemory': 'memory001'}
ALLOWED_AXIOMS = {'propext', 'Classical.choice', 'Quot.sound'}
CANDIDATE = '87218f9b3833de3ace1f6dbd36f798fb3fcdfa8d'
PARENT = '352d4edc034859c31fc18eb33c47b36e7d79ee65'
PINS = {
    ('parent', 'examples/hia_bootstrap/cold_reference_word/owned_reference.hepta'): '12f85a8f0e116956876244387427faa49390a04f',
    ('parent', 'examples/hia_bootstrap/cold_reference_word/cold_export_reference_vm.hepta'): '8ddc30f0d80eab1f351060bda898a8eea977552f',
    ('candidate', 'examples/hia_bootstrap/cold_reference_tick/owned_reference.hepta'): '6c440061b602bfa681bd5ee347b418f328cdceaf',
    ('candidate', 'examples/hia_bootstrap/cold_reference_tick/cold_export_reference_vm.hepta'): '6d3ba22988718ad4383ce4640e62516bf7be0ffd',
    ('candidate', 'tools/hia_reference_tick_access.py'): 'c98217b279f632c1abe23793aeb7d1bf7ee8a0b4',
    ('candidate', 'hepta/hia_program_runtime.py'): '54a54bc2268877202063c9a063c7ede7f116dba7',
    ('candidate', 'hepta/hia_opcodes.py'): 'd707bf40cd234920954d5adf9fa1ec8069e8c731',
}


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def require(value, message):
    if not value:
        raise ValueError(message)


def matching(actual, expected, physical=False):
    keys = ('bytes', 'sha256', 'git_blob') + (('physical',) if physical else ())
    require(all(actual[key] == expected[key] for key in keys), 'complete input observation mismatch')


def functions(raw):
    found = re.findall(r'^(fn (f[0-9]+)\(.*?^end\n)', raw.decode(), re.M | re.S)
    require([name for _, name in found] == ['f' + str(i) for i in range(86)], '86-function structure differs')
    return {name: body for body, name in found}


def alpha_block(body):
    head, *rows = body.splitlines()
    match = re.fullmatch(r'block b\d+\((.*)\)', head)
    require(match is not None, 'missing block header')
    names, types = zip(*(part.split(':') for part in match[1].split(',')), strict=True)
    renamed = {name: 'p' + str(index) for index, name in enumerate(names)}
    result = []
    for row in rows:
        left = re.match(r'  (\w+):\w+ = ', row)
        if left:
            require(left[1] not in renamed, 'duplicate SSA output')
            renamed[left[1]] = 'r' + str(len(renamed) - len(names))
        result.append(re.sub(r'\bv[0-9]+\b', lambda m: renamed[m[0]], row))
    return list(types), result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence-root', type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = args.evidence_root.resolve(strict=True)
    output = args.output.absolute()
    require(not output.exists(), 'reader output already exists; retain attempts separately')
    output.mkdir(parents=True, mode=0o700)
    before, links = {}, {}
    started = time.monotonic_ns()

    def take(path):
        path = Path(path)
        require(path.is_absolute() and all(not p.is_symlink() for p in (path, *path.parents)),
                'nonordinary path: ' + str(path))
        first = path.lstat()
        require(stat.S_ISREG(first.st_mode) and first.st_nlink == 1, 'nonordinary file: ' + str(path))
        raw = path.read_bytes()
        last = path.lstat()
        physical = [getattr(last, field) for field in FIELDS]
        require([getattr(first, field) for field in FIELDS] == physical and len(raw) == last.st_size,
                'input changed during read: ' + str(path))
        row = {**pin(raw), 'physical': physical}
        require(str(path) not in before or before[str(path)] == row, 'input changed across reads')
        before[str(path)] = row
        return raw, row

    def read_json(path):
        return json.loads(take(path)[0])

    take(Path(__file__).resolve())
    original_binding = read_json(root / 'SOURCE_BINDING.json')
    require(original_binding['passed'] and original_binding['inputs_unchanged'], 'binding did not pass')
    require(original_binding['candidate'] == CANDIDATE and original_binding['parent'] == PARENT,
            'source identities differ')
    require(original_binding['complete_input_graph_before'] == original_binding['complete_input_graph_after'],
            'binding inputs changed')
    for path, expected in original_binding['complete_input_graph_before'].items():
        matching(take(Path(path))[1], expected, physical=True)

    originals = read_json(root / 'PUBLIC_SOURCES_RAW.json')
    source_inputs = {}
    for record in originals:
        key = record['revision'], record['path']
        response = record['response']
        require(not response['isError'] and key in PINS and key not in source_inputs, 'source response differs')
        body = response['structuredContent']
        require(body['encoding'] == 'utf-8', 'source encoding differs')
        raw = body['content'].encode()
        require(pin(raw)['git_blob'] == body['sha'] == PINS[key], 'source body hash differs')
        require(record['ref'] == (PARENT if key[0] == 'parent' else CANDIDATE), 'source ref differs')
        require(take(root / 'inputs' / key[0] / key[1])[0] == raw, 'local complete source differs')
        source_inputs[key] = raw
    require(set(source_inputs) == set(PINS), 'complete public source set differs')
    candidate_commit = json.loads(read_json(root / 'PUBLIC_CANDIDATE_COMMIT.json')['structuredContent']['content'])
    require(candidate_commit['sha'] == CANDIDATE and [p['sha'] for p in candidate_commit['parents']] == [PARENT],
            'candidate commit parent differs')
    for old_path, new_path in (
        ('examples/hia_bootstrap/cold_reference_word/owned_reference.hepta',
         'examples/hia_bootstrap/cold_reference_tick/owned_reference.hepta'),
        ('examples/hia_bootstrap/cold_reference_word/cold_export_reference_vm.hepta',
         'examples/hia_bootstrap/cold_reference_tick/cold_export_reference_vm.hepta')):
        old = source_inputs['parent', old_path]
        new = source_inputs['candidate', new_path]
        old_functions, new_functions = functions(old), functions(new)
        require([name for name in old_functions if old_functions[name] != new_functions[name]] == ['f37'],
                'more than f37 changed')
        require(old.decode().split('\n', 1)[1].replace(old_functions['f37'], '<tick>') ==
                new.decode().split('\n', 1)[1].replace(new_functions['f37'], '<tick>'),
                'nonfunction source changed')
        for name in ('f37', 'f81', 'f82', 'f83', 'f84'):
            row = original_binding['complete_function_sources'][name]
            require(row['parent'] == old_functions[name] and row['candidate'] == new_functions[name],
                    'complete helper body binding differs')
            matching(pin(row['parent'].encode()), row['parent_pin'])
            matching(pin(row['candidate'].encode()), row['candidate_pin'])
        old_block = old_functions['f37'].split('\n', 1)[1].removesuffix('end\n')
        candidate_fallback = re.search(r'^block b4\(.*?\n(?=end\n)', new_functions['f37'], re.M | re.S)
        require(candidate_fallback is not None and alpha_block(old_block) == alpha_block(candidate_fallback[0]),
                'complete original fallback differs after alpha rename')

    source_modules = {}
    for module in MODULES:
        raw, record = take(root / 'source/formal' / (module + '.lean'))
        text = raw.decode()
        require(not re.search(r'\b(sorry|admit|axiom|native_decide|unsafe)\b', text), 'excluded proof construct')
        source_modules[module] = {'pin': {k: record[k] for k in ('bytes', 'sha256', 'git_blob')},
                                  'imports': re.findall(r'^import (\w+)\s*$', text, re.M),
                                  'theorems': re.findall(r'^theorem (\w+)\b', text, re.M)}
    matching(source_modules['HiaReferenceTickSource']['pin'], original_binding['generated_lean_source'])
    matching(source_modules['HiaReferenceTickContract']['pin'], original_binding['explicit_opcode_contract'])

    attempts, dependencies = [], []
    checker_base = None
    checker_links = None
    working_files = 0
    final_module_pins = {}
    for name in ATTEMPTS:
        folder = root / 'attempts' / name
        result = read_json(folder / 'RESULT.json')
        require(result['attempt'] == name and result['module'] in MODULES, 'attempt identity differs')
        require(result['budget_seconds'] == 60 and result['cleanup_seconds'] == 3,
                'mathematical check bounds changed')
        require(result['hia_or_native_target_executed'] is False, 'unexpected product claim')
        for field in ('actual_working_inputs_observed_before', 'checker_before_after_equal',
                      'working_inputs_before_after_equal', 'source_unchanged', 'checked_imports_unchanged',
                      'owner_source_unchanged', 'runner_unchanged', 'tool_symlinks_unchanged'):
            require(result[field] is True, 'missing actual before/after observation: ' + field)
        for first, last in (('source_before', 'source_after'), ('checked_imports_before', 'checked_imports_after'),
                            ('owner_source_before', 'owner_source_after'), ('runner_before', 'runner_after'),
                            ('tool_symlinks_before', 'tool_symlinks_after')):
            require(result[first] == result[last], 'original observation maps differ')
        checker = read_json(folder / 'CHECKER_BEFORE.json')
        require(checker == read_json(folder / 'CHECKER_AFTER.json') and len(checker) == 809,
                'full checker manifest differs')
        require(sum(row['bytes'] for row in checker.values()) == 1112172193, 'checker byte total differs')
        if checker_base is None:
            checker_base, checker_links = checker, result['tool_symlinks_before']
        require(checker_base == checker and checker_links == result['tool_symlinks_before'],
                'checker differs between attempts')
        work_before = read_json(folder / 'WORK_INPUTS_BEFORE.json')
        require(work_before == read_json(folder / 'WORK_INPUTS_AFTER.json'), 'actual working copies changed')
        all_inputs = {**result['source_before'], **result['checked_imports_before']}
        require(set(work_before) == set(all_inputs), 'working copy input inventory differs')
        work = Path(result['work_directory'])
        require(work == Path('/tmp/hia-reference-tick-proof-001') / name, 'original work path differs')
        for filename, observed in work_before.items():
            raw, current = take(work / filename)
            matching(current, observed, physical=True)
            matching(current, all_inputs[filename])
            if filename.endswith('.olean'):
                matching(take(Path(all_inputs[filename]['path']))[1], all_inputs[filename], physical=True)
        working_files += len(work_before)
        matching(take(root / 'check_math_module.py')[1], result['runner_before'], physical=True)
        owner_source = root.parent / 'platform-f127-formal-001/pinned-source/tools/hia_selfhost_process_owner.py'
        matching(take(owner_source)[1], result['owner_source_before'], physical=True)
        require(result['owner_source_before']['git_blob'] == '6f600ab75894859b9840c0311cc8891a67b6c53a',
                'original mathematical process owner differs')
        owner_raw, owner_pin = take(folder / 'OWNER.json')
        owner = json.loads(owner_raw)
        returned = result['owner']
        require(all(returned[key] == value for key, value in owner.items()), 'owner result mismatch')
        require(set(returned) - set(owner) == {'receipt_sha256', 'supervisor_returncode'},
                'owner returned fields differ')
        require(returned['receipt_sha256'] == owner_pin['sha256'], 'owner receipt hash differs')
        request_raw, request_pin = take(folder / 'OWNER.json.request.json')
        request = json.loads(request_raw)
        require(owner['request_sha256'] == request_pin['sha256'], 'owner request hash differs')
        require(request['command'] == result['command'] == [str(TOOL / 'bin/lean'), '-o',
                str(work / (result['module'] + '.olean')), str(work / (result['module'] + '.lean'))],
                'original math command differs')
        require(request['qualification_seconds'] == 60 and request['cleanup_seconds'] == 3,
                'owner bounds differ')
        require(request['env'] == {'PATH': '/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C', 'LEAN_PATH': str(work)},
                'original mathematical execution environment differs')
        for suffix in ('OWNER.json.stdout.log', 'OWNER.json.stderr.log'):
            take(folder / suffix)
        stdout, stdout_pin = take(folder / 'stdout.txt')
        stderr, stderr_pin = take(folder / 'stderr.txt')
        require(owner['cleanup']['complete'] and owner['cleanup']['leader_reaped'] and
                owner['cleanup']['observed_echild'] and not owner['cleanup']['remaining_direct_children'],
                'original mathematical cleanup incomplete')
        require(owner['historical_descendant_inventory_complete'] is False,
                'do not broaden historical descendant observation')
        require(not owner['timed_out'] and owner['exit_observed_before_deadline'], 'mathematical deadline exceeded')
        accepted = name != 'tick001'
        require(result['passed'] == accepted and owner['returncode'] == (0 if accepted else 1),
                'success/failure record changed')
        if accepted:
            require(owner['status'] == 'OWNED_PROCESS_COMPLETED' and not result['excluded_axioms_present'],
                    'accepted math check has missing proof')
            require(stderr == b'', 'accepted mathematical stderr differs')
            module = result['module']
            matching(work_before[module + '.lean'], source_modules[module]['pin'])
            matching(take(work / (module + '.olean'))[1], result['output_module'], physical=True)
            final_module_pins[module] = {k: result['output_module'][k] for k in ('bytes', 'sha256', 'git_blob')}
            theorem_names = source_modules[module]['theorems']
            printed_names = re.findall(r'^#print axioms (\w+)\s*$', take(work / (module + '.lean'))[0].decode(), re.M)
            require(printed_names == theorem_names, 'not every named theorem has an axiom report')
            found = []
            for line in stdout.decode().splitlines():
                match = re.fullmatch(r"'HiaReferenceTick\.(\w+)' (?:depends on axioms: \[(.*)\]|does not depend on any axioms)", line)
                if match:
                    ax = [] if match[2] is None or not match[2] else match[2].split(', ')
                    require(set(ax) <= ALLOWED_AXIOMS, 'unapproved theorem dependency')
                    found.append(match[1])
                    dependencies.append({'theorem': 'HiaReferenceTick.' + match[1], 'module': module,
                                         'attempt': name, 'axioms': ax})
            require(found == theorem_names, 'complete successful theorem printout differs')
        else:
            require(owner['status'] == 'QUALIFICATION_FAILED' and result['excluded_axioms_present'] == ['sorryAx']
                    and b'error: unsolved goals' in stdout and 'output_module' not in result,
                    'original failed proof attempt not retained exactly')
        attempts.append({'attempt': name, 'module': result['module'], 'passed': accepted,
            'result_pin': pin(take(folder / 'RESULT.json')[0]), 'owner_pin': owner_pin,
            'request_pin': request_pin, 'stdout_pin': stdout_pin, 'stderr_pin': stderr_pin,
            'source_pin': {k: work_before[result['module'] + '.lean'][k] for k in ('bytes', 'sha256', 'git_blob')},
            'returncode': owner['returncode'], 'bounds': {'work_seconds': 60, 'cleanup_seconds': 3},
            'cleanup_complete': True, 'cleanup_observed_echild': True,
            'historical_descendant_inventory_complete': False,
            'working_input_files': len(work_before), 'working_inputs_unchanged': True,
            'checker_files': len(checker), 'checker_bytes': sum(row['bytes'] for row in checker.values()),
            'tool_symlink_count': len(checker_links), 'source_imports_owner_reader_unchanged': True,
            'excluded_axioms_present': result['excluded_axioms_present']})

    require(len(dependencies) == 39 and len({row['theorem'] for row in dependencies}) == 39,
            '39 theorem dependency rows required')
    require(set(final_module_pins) == set(MODULES), 'four successful mathematical modules required')
    original_tick = take(Path('/tmp/hia-reference-tick-proof-001/tick001/HiaReferenceTick.lean'))[0]
    corrected_tick = take(root / 'source/formal/HiaReferenceTick.lean')[0]
    correction = ''.join(difflib.unified_diff(original_tick.decode().splitlines(True), corrected_tick.decode().splitlines(True),
                                            fromfile='tick001', tofile='tick002')).encode()
    require(take(root / 'TICK_V2.diff')[0] == correction, 'retained proof correction diff differs')
    require(take(root / 'attempts/tick001/checked-source/HiaReferenceTick.lean')[0] == original_tick,
            'retained failed source snapshot differs')
    require(len(checker_links) == 12, 'twelve checker symlinks required')
    for relative, expected in checker_links.items():
        path = TOOL / relative
        first = path.lstat()
        target = os.readlink(path)
        resolved = path.resolve(strict=True)
        last = path.lstat()
        row = {'target': target, 'resolved': resolved.relative_to(TOOL).as_posix(),
               'physical': [getattr(last, field) for field in FIELDS]}
        require([getattr(first, field) for field in FIELDS] == row['physical'] and row == expected,
                'current checker symlink differs')
        require(resolved.is_relative_to(TOOL), 'checker symlink escapes original tool root')
        links[str(path)] = row
    for relative, expected in checker_base.items():
        path = TOOL / relative
        resolved = path.resolve(strict=True) if path.is_symlink() else path
        matching(take(resolved)[1], expected, physical=True)

    frozen = dict(before)
    for path in frozen:
        take(Path(path))
    require(before == frozen, 'reader consumed file changed')
    for path, expected in links.items():
        p = Path(path)
        require({'target': os.readlink(p), 'resolved': p.resolve(strict=True).relative_to(TOOL).as_posix(),
                 'physical': [getattr(p.lstat(), field) for field in FIELDS]} == expected,
                'checker symlink changed after read')
    summary = {
        'schema': 'hepta.reference-tick-retained-proof-readback.v1', 'passed': True,
        'candidate': CANDIDATE, 'parent': PARENT,
        'candidate_profiles': 2, 'functions_per_profile': 86, 'unchanged_functions_per_profile': 85,
        'changed_function': 'f37', 'unchanged_helpers': ['f81', 'f82', 'f83', 'f84'],
        'complete_actual_source_files': len(source_inputs), 'complete_actual_source_bytes': sum(map(len, source_inputs.values())),
        'full_fallback_alpha_equivalence_rechecked': True,
        'proof_modules': source_modules, 'output_modules': final_module_pins,
        'theorems': len(dependencies), 'allowed_foundational_axioms': sorted(ALLOWED_AXIOMS),
        'original_attempts': attempts, 'attempt_count': 5, 'successful_attempts': 4, 'failed_attempts': 1,
        'attempt_failure_retained': 'tick001: unsolved goals; sorryAx output is rejected, no olean retained',
        'copied_input_observations': working_files, 'checker_manifest_files': len(checker_base),
        'checker_manifest_bytes': sum(row['bytes'] for row in checker_base.values()),
        'checker_symlinks': len(checker_links), 'checker_current_bodies_read_in_full': True,
        'current_input_files': len(before), 'current_input_bytes': sum(row['bytes'] for row in before.values()),
        'current_inputs_unchanged': True, 'source_binding_pin': pin(take(root / 'SOURCE_BINDING.json')[0]),
        'no_new_math_checks': True, 'new_native_calls': 0, 'project_code_imported': False,
        'scope': 'conditional source-local shared-memory equivalence; arbitrary retained slow helper effects',
        'proof_parser_and_opcode_bridge_formally_verified': False,
        'whole_vm_native_refinement': False, 'evaluator_fuel_or_machine_budget_equivalence': False,
        'historical_vm72_missing_terminal_observations_repaired': False,
        'elapsed_ns': time.monotonic_ns() - started,
    }
    (output / 'SUMMARY.json').write_bytes(encoded(summary))
    (output / 'THEOREMS.json').write_bytes(encoded(dependencies))
    (output / 'LOCAL_COMPLETE_INPUTS.json').write_bytes(encoded({'before': before, 'after': dict(before), 'symlinks': links}))
    print(json.dumps({key: summary[key] for key in ('passed', 'theorems', 'attempt_count', 'successful_attempts',
        'failed_attempts', 'current_input_files', 'current_input_bytes', 'elapsed_ns', 'new_native_calls')}, sort_keys=True))


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        if '--output' in sys.argv:
            target = Path(sys.argv[sys.argv.index('--output') + 1]).absolute()
            if target.is_dir() and not (target / 'FAILURE.json').exists():
                (target / 'FAILURE.json').write_bytes(encoded({
                    'schema': 'hepta.reference-tick-data-reader-failure.v1',
                    'passed': False, 'error': traceback.format_exc(),
                    'new_math_checks': 0, 'new_native_calls': 0,
                    'reader_pin': pin(Path(__file__).read_bytes())}))
        raise
