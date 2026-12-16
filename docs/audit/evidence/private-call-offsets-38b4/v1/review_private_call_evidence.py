"""Read the retained private-call bridge; never execute project/checker code.

Complete original packet/object/image bytes, source/call associations, framing
records and four original Lean attempts are read as data. All consumed ordinary
files are re-read before returning. Decoder and compiler preservation remain
explicit premises; this reader does not turn those premises into theorems.
"""
import argparse
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys
import time
import traceback

FIELDS = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_uid', 'st_gid',
          'st_size', 'st_mtime_ns', 'st_ctime_ns')
TOOL = Path('/tmp/hia-emitter-lean419-001/lean-4.19.0-linux')
WORK = Path('/tmp/hia-private-call-proof-001')
ATTEMPTS = ('data001', 'data002', 'locations001', 'locations002')
MODULES = ('HiaPrivateCallData', 'HiaPrivateCallLocations')
ACCEPTED = {'HiaPrivateCallData': 'data002', 'HiaPrivateCallLocations': 'locations002'}
ALLOWED_AXIOMS = {'propext', 'Classical.choice', 'Quot.sound'}
NEW_STARTS = {'f32': 79075, 'f33': 79681, 'f34': 106778, 'f116': 220539}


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
    require(all(actual[key] == expected[key] for key in keys), 'complete observation mismatch')


def functions(raw):
    found = re.findall(r'^(fn (f[0-9]+)\(.*?^end\n)', raw.decode(), re.M | re.S)
    require(len(found) == len({name for _, name in found}), 'duplicate source function')
    return {name: body.encode() for body, name in found}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence-root', type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = args.evidence_root.resolve(strict=True)
    base = root.parent / 'platform-private-offset-001'
    output = args.output.absolute()
    require(not output.exists(), 'reader output exists; preserve previous attempts')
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
                'file changed during read: ' + str(path))
        record = {**pin(raw), 'physical': physical}
        require(str(path) not in before or before[str(path)] == record, 'file changed between reads')
        before[str(path)] = record
        return raw, record

    def read_json(path):
        return json.loads(take(path)[0])

    take(Path(__file__).resolve())
    binding = read_json(root / 'RESULT.json')
    original_inputs = read_json(root / 'LOCAL_INPUTS.json')
    require(binding['passed'] and binding['current_inputs_unchanged'], 'source binding failed')
    require(original_inputs['before'] == original_inputs['after'], 'derivation inputs changed')
    original_data_path = root / 'attempts/data001/checked-source/HiaPrivateCallData.lean'
    for path, expected in original_inputs['before'].items():
        if path == str(root / 'source/formal/HiaPrivateCallData.lean'):
            # This historical source was subsequently amended by the recorded
            # four-line decidability instance. Never relabel it as unchanged.
            matching(take(original_data_path)[1], expected)
        else:
            matching(take(Path(path))[1], expected, physical=True)
    require(binding['generated_lean_data_has_been_checked'] is False,
            'do not rewrite the historical pre-check generation record')
    prior = read_json(base / 'attempt001/RESULT.json')
    packet = take(base / 'recovered/actual/inline8724/02-frontend1/output.bin')[0]
    assembly = take(base / 'recovered/actual/inline8724/02-frontend1/packet-assembly.hepta')[0]
    obj = take(base / 'recovered/actual/inline8724/04-object1/output.bin')[0]
    image = take(base / 'recovered/actual/inline8724/06-inspect/linked-image.elf')[0]
    for raw, key in ((packet, 'packet_pin'), (obj, 'object_pin'), (image, 'linked_elf_pin')):
        matching(pin(raw), binding[key])
        matching(pin(raw), prior[key])
    require(packet.endswith(assembly), 'complete packet assembly differs')
    source = functions(assembly)
    order = list(source)
    known = prior['source_relation']['known_starts']
    require(order == prior['source_relation']['source_order'] and len(order) == 64 and len(known) == 60,
            'original complete declaration/anchor set differs')
    require(set(order) - set(known) == set(NEW_STARTS), 'previous unresolved set differs')
    header = struct.unpack_from('<16sHHIQQQIHHHHHH', obj)
    require(header[1:3] == (1, 62) and header[11] == 64 and header[12] == 7, 'ELF object layout differs')
    sections = [struct.unpack_from('<IIQQQQIIQQ', obj, header[6] + 64*i) for i in range(7)]
    require(sections[1][4:6] == (64, 263382) and sections[6][5] == 0, 'text/relocation section differs')
    text = obj[64:64+263382]
    linked_at = image.find(text)
    require(linked_at == 460192 and image.rfind(text) == linked_at, 'whole linked helper is not unique/equal')

    calls = read_json(root / 'CALLS.json')
    framing = read_json(root / 'FULL_INSTRUCTION_FRAMING.json')
    starts = dict(known)
    all_calls, instruction_count, caller_bytes = [], 0, 0
    require([row['caller'] for row in framing] == ['f27', 'f30', 'f111'], 'caller set differs')
    for body, caller in zip(framing, binding['callers'], strict=True):
        name = body['caller']
        begin, end = known[name], known[order[order.index(name)+1]]
        require(caller['function'] == name and (caller['start'], caller['end']) == (begin, end), 'caller bounds differ')
        require(caller['source_body'].encode() == source[name], 'complete caller HIA differs')
        matching(pin(source[name]), caller['source_pin'])
        matching(pin(text[begin:end]), caller['machine_pin'])
        instructions = body['instructions']
        require(bytes.fromhex(''.join(row['hex'] for row in instructions)) == text[begin:end], 'full framing bytes differ')
        at = begin
        boundaries = {row['offset'] for row in instructions}
        machine_calls = []
        for row in instructions:
            raw = bytes.fromhex(row['hex'])
            require(row['offset'] == at and row['width'] == len(raw) and 0 < len(raw) <= 15,
                    'instruction framing gap/overlap')
            at += len(raw)
            if row['kind'] in ('direct-call', 'branch', 'conditional-branch'):
                size = 4 if raw[0] in (0xe8, 0xe9, 0x0f) else 1
                displacement = int.from_bytes(raw[-size:], 'little', signed=True)
                require(row['displacement'] == displacement and row['target'] == at+displacement,
                        'actual branch displacement differs')
                if row['kind'] == 'direct-call':
                    require(len(raw) == 5 and raw[0] == 232, 'internal call is not E8 rel32')
                    machine_calls.append(row)
                else:
                    require(row['target'] in boundaries, 'local branch leaves framed instruction boundaries')
        require(at == end and len(instructions) == caller['instructions'], 'full instruction range differs')
        source_calls, block = [], None
        for line in source[name].decode().splitlines():
            if line.startswith('block '):
                block = line.split('(', 1)[0].split()[1]
            match = re.fullmatch(r'  (\w+:\w+ = call\([^()]*\) \{"function":"(f\d+)"\})', line)
            if match:
                source_calls.append({'block': block, 'source': match[1], 'callee': match[2]})
        associated = []
        for ordinal, (instruction, call) in enumerate(zip(machine_calls, source_calls, strict=True)):
            callee, target = call['callee'], instruction['target']
            require(callee in source and 0 <= target < len(text), 'source callee/target differs')
            require(callee not in starts or starts[callee] == target, 'existing target anchor conflicts')
            starts[callee] = target
            associated.append({'caller': name, 'call_ordinal': ordinal,
                'callee_definition_ordinal': order.index(callee), **call, **instruction})
        require(associated == caller['source_and_machine_calls'] and len(associated) == caller['calls'],
                'all actual source/call associations differ')
        all_calls.extend(associated)
        instruction_count += len(instructions)
        caller_bytes += end-begin
    require(all_calls == calls and len(calls) == 32 and instruction_count == 3855 and caller_bytes == 25162,
            'complete caller totals differ')
    require({name: starts[name] for name in NEW_STARTS} == NEW_STARTS and len(starts) == 64,
            'four additional conditional starts differ')
    require([row['name'] for row in binding['ranges']] == order, 'complete range order differs')
    for i, row in enumerate(binding['ranges']):
        begin = starts[row['name']]
        end = starts[order[i+1]] if i+1 < len(order) else len(text)
        require((row['start'], row['end'], row['bytes'], row['definition_ordinal']) ==
                (begin, end, end-begin, i) and end > begin, 'conditional range differs')
        matching(pin(source[row['name']]), row['source_pin'])
        matching(pin(text[begin:end]), row['machine_pin'])
        span = row['linked_span']
        require(span['whole_helper_text_equal'] and span['helper_text_file_offset'] == linked_at and
                (span['target_file_offset'], span['target_file_end']) == (linked_at+begin, linked_at+end),
                'actual linked range differs')
        matching(pin(image[linked_at+begin:linked_at+end]), span['target_bytes'])
    rule = read_json(root / 'EMITTER_RULE.json')
    producer = take(base / 'recovered/inputs/source/examples/hia_bootstrap/current_budgeted_core_object.hepta')[0]
    matching(pin(producer), rule['producer_hia_pin'])
    producer_functions = functions(producer)
    require(set(rule['actual_emitter_functions']) == {'f12','f14','f15','f65','f68','f69','f71','f72'},
            'complete emitter helper set differs')
    for name, row in rule['actual_emitter_functions'].items():
        require(row['source'].encode() == producer_functions[name], 'actual emitter function differs')
        matching(pin(row['source'].encode()), row['pin'])
    require(rule['text_offset'] == 64 and rule['call_opcode'] == 232 and rule['field_bytes'] == 4 and
            rule['relocation_kind'] == 1 and rule['unconditional_compiler_refinement'] is False,
            'conditional producer rule differs')

    source_modules = {}
    for module in MODULES:
        raw, record = take(root / 'source/formal' / (module + '.lean'))
        code = raw.decode()
        require(not re.search(r'\b(sorry|admit|axiom|native_decide|unsafe)\b', code), 'excluded proof construct')
        source_modules[module] = {'pin': pin(raw), 'imports': re.findall(r'^import ([\w.]+)\s*$', code, re.M),
                                  'theorems': re.findall(r'^theorem (\w+)\b', code, re.M)}
    original_data = take(original_data_path)[0]
    matching(pin(original_data), binding['generated_lean_data'])
    data_source = take(root / 'source/formal/HiaPrivateCallData.lean')[0]
    instance = b'instance (call : ObservedCall) (field : Nat) : Decidable (ObservationValid call field) := by\n  unfold ObservationValid\n  infer_instance\n\n'
    require(data_source.count(instance) == 1 and data_source.replace(instance, b'') == original_data,
            'generated data amendment changed more than decidability')
    observation_source = data_source.decode().split('def observations : List ObservedCall := [\n', 1)[1].split('\n]',1)[0]
    parsed = re.findall(r'  \{ caller := "(f\d+)", callee := "(f\d+)", pc := (\d+), bytes := \[([\d, ]+)\], target := (\d+) \}', observation_source)
    require(len(parsed) == 32, 'Lean observation list differs')
    for parsed_row, call in zip(parsed, calls, strict=True):
        require(parsed_row[0:2] == (call['caller'], call['callee']) and int(parsed_row[2]) == call['offset'] and
                bytes(int(x) for x in parsed_row[3].split(', ')).hex() == call['hex'] and
                int(parsed_row[4]) == call['target'], 'Lean observation differs from actual call')

    attempts, dependencies, final_modules = [], [], {}
    checker_base, checker_links = None, None
    working_files = 0
    for name in ATTEMPTS:
        folder = root / 'attempts' / name
        result = read_json(folder / 'RESULT.json')
        require(result['attempt'] == name and result['module'] in MODULES and
                (result['budget_seconds'], result['cleanup_seconds']) == (60, 3), 'math identity/bounds differ')
        require(result['hia_or_native_target_executed'] is False, 'unexpected product execution')
        for field in ('actual_working_inputs_observed_before', 'checker_before_after_equal',
                      'working_inputs_before_after_equal', 'source_unchanged', 'checked_imports_unchanged',
                      'owner_source_unchanged', 'runner_unchanged', 'tool_symlinks_unchanged'):
            require(result[field] is True, 'missing original observation: ' + field)
        for first, last in (('source_before','source_after'), ('checked_imports_before','checked_imports_after'),
                            ('owner_source_before','owner_source_after'), ('runner_before','runner_after'),
                            ('tool_symlinks_before','tool_symlinks_after')):
            require(result[first] == result[last], 'original before/after maps differ')
        checker = read_json(folder / 'CHECKER_BEFORE.json')
        require(checker == read_json(folder / 'CHECKER_AFTER.json') and len(checker) == 809 and
                sum(row['bytes'] for row in checker.values()) == 1112172193, 'whole checker differs')
        if checker_base is None:
            checker_base, checker_links = checker, result['tool_symlinks_before']
        require(checker_base == checker and checker_links == result['tool_symlinks_before'], 'checker changed between attempts')
        copied = read_json(folder / 'WORK_INPUTS_BEFORE.json')
        require(copied == read_json(folder / 'WORK_INPUTS_AFTER.json'), 'actual work inputs changed')
        inputs = {**result['source_before'], **result['checked_imports_before']}
        require(set(copied) == set(inputs), 'actual work input inventory differs')
        work = Path(result['work_directory'])
        require(work == WORK / name, 'original math work path differs')
        for filename, expected in copied.items():
            matching(take(work / filename)[1], expected, physical=True)
            matching(expected, inputs[filename])
            if filename.endswith('.olean'):
                matching(take(Path(inputs[filename]['path']))[1], inputs[filename], physical=True)
        working_files += len(copied)
        matching(take(root / 'check_math_module.py')[1], result['runner_before'], physical=True)
        owner_source = root.parent / 'platform-f127-formal-001/pinned-source/tools/hia_selfhost_process_owner.py'
        matching(take(owner_source)[1], result['owner_source_before'], physical=True)
        require(result['owner_source_before']['git_blob'] == '6f600ab75894859b9840c0311cc8891a67b6c53a', 'owner source differs')
        owner_raw, owner_pin = take(folder / 'OWNER.json')
        owner, returned = json.loads(owner_raw), result['owner']
        require(all(returned[key] == value for key,value in owner.items()) and
                set(returned)-set(owner) == {'receipt_sha256','supervisor_returncode'} and
                returned['receipt_sha256'] == owner_pin['sha256'], 'owner receipt/result differs')
        request_raw, request_pin = take(folder / 'OWNER.json.request.json')
        request = json.loads(request_raw)
        require(owner['request_sha256'] == request_pin['sha256'], 'request hash differs')
        require(request['command'] == result['command'] == [str(TOOL/'bin/lean'), '-o',
                str(work/(result['module']+'.olean')), str(work/(result['module']+'.lean'))], 'math command differs')
        require((request['qualification_seconds'],request['cleanup_seconds']) == (60,3) and
                request['env'] == {'PATH':'/usr/bin:/bin','LANG':'C','LC_ALL':'C','LEAN_PATH':str(work)},
                'original math process inputs differ')
        take(folder / 'OWNER.json.stdout.log')
        take(folder / 'OWNER.json.stderr.log')
        stdout, stdout_pin = take(folder / 'stdout.txt')
        stderr, stderr_pin = take(folder / 'stderr.txt')
        require(owner['cleanup']['complete'] and owner['cleanup']['leader_reaped'] and
                owner['cleanup']['observed_echild'] and not owner['cleanup']['remaining_direct_children'],
                'mathematical cleanup incomplete')
        require(owner['historical_descendant_inventory_complete'] is False and not owner['timed_out'] and
                owner['exit_observed_before_deadline'], 'do not broaden historical process observations')
        accepted = name in ACCEPTED.values()
        require(result['passed'] == accepted and owner['returncode'] == (0 if accepted else 1), 'success/failure differs')
        module = result['module']
        if accepted:
            require(owner['status'] == 'OWNED_PROCESS_COMPLETED' and not result['excluded_axioms_present'] and stderr == b'',
                    'accepted proof has missing result')
            matching(copied[module+'.lean'], source_modules[module]['pin'])
            matching(take(work/(module+'.olean'))[1], result['output_module'], physical=True)
            final_modules[module] = {k:result['output_module'][k] for k in ('bytes','sha256','git_blob')}
            code = take(work/(module+'.lean'))[0].decode()
            names = source_modules[module]['theorems']
            require(re.findall(r'^#print axioms (\w+)\s*$',code,re.M) == names, 'incomplete axiom commands')
            found = []
            for line in stdout.decode().splitlines():
                match = re.fullmatch(r"'HiaPrivateCalls\.(\w+)' (?:depends on axioms: \[(.*)\]|does not depend on any axioms)",line)
                if match:
                    axioms = [] if not match[2] else match[2].split(', ')
                    require(set(axioms) <= ALLOWED_AXIOMS, 'unapproved theorem dependency')
                    found.append(match[1])
                    dependencies.append({'theorem':'HiaPrivateCalls.'+match[1], 'module':module,'attempt':name,'axioms':axioms})
            require(found == names, 'complete theorem printout differs')
        else:
            require(owner['status'] == 'QUALIFICATION_FAILED' and result['excluded_axioms_present'] == ['sorryAx'] and
                    b'error:' in stdout and 'output_module' not in result, 'failed proof not retained exactly')
            for filename in result['source_before']:
                require(take(folder/'checked-source'/filename)[0] == take(work/filename)[0], 'failed source snapshot differs')
        attempts.append({'attempt':name,'module':module,'passed':accepted,'result_pin':pin(take(folder/'RESULT.json')[0]),
            'owner_pin':pin(owner_raw),'request_pin':pin(request_raw),'stdout_pin':pin(stdout),'stderr_pin':pin(stderr),
            'source_pin':{k:copied[module+'.lean'][k] for k in ('bytes','sha256','git_blob')},
            'returncode':owner['returncode'],'bounds':{'work_seconds':60,'cleanup_seconds':3},
            'cleanup_complete':True,'cleanup_observed_echild':True,'historical_descendant_inventory_complete':False,
            'working_input_files':len(copied),'excluded_axioms_present':result['excluded_axioms_present']})
    require(len(dependencies) == 12 and len({row['theorem'] for row in dependencies}) == 12 and
            set(final_modules) == set(MODULES), 'complete successful proof set differs')
    for attempt,module,filename in (('data001','HiaPrivateCallData','DATA_V2.diff'),
                                    ('locations001','HiaPrivateCallLocations','LOCATIONS_V2.diff')):
        old = take(WORK/attempt/(module+'.lean'))[0]
        new = take(root/'source/formal'/(module+'.lean'))[0]
        difference = ''.join(difflib.unified_diff(old.decode().splitlines(True),new.decode().splitlines(True),
                            fromfile=attempt+'/'+module+'.lean',tofile='source/formal/'+module+'.lean')).encode()
        require(take(root/filename)[0] == difference, 'retained correction diff differs')
    for attempt in ('framing001','binding001'):
        take(root/'attempts'/attempt/'FAILURE.json')
        for path in sorted((root/'attempts'/attempt).glob('*.py')):
            take(path)
    require(len(checker_links) == 12, 'checker symlink set differs')
    for relative,expected in checker_links.items():
        path = TOOL/relative
        first = path.lstat()
        resolved = path.resolve(strict=True)
        row = {'target':os.readlink(path),'resolved':resolved.relative_to(TOOL).as_posix(),
               'physical':[getattr(path.lstat(),field) for field in FIELDS]}
        require([getattr(first,field) for field in FIELDS] == row['physical'] and row == expected and
                resolved.is_relative_to(TOOL), 'current tool symlink differs')
        links[str(path)] = row
    for relative,expected in checker_base.items():
        path = TOOL/relative
        matching(take(path.resolve(strict=True) if path.is_symlink() else path)[1],expected,physical=True)
    frozen = dict(before)
    for path in frozen:
        take(Path(path))
    require(before == frozen, 'reader consumed input changed')
    for path,expected in links.items():
        p=Path(path)
        require({'target':os.readlink(p),'resolved':p.resolve(strict=True).relative_to(TOOL).as_posix(),
                 'physical':[getattr(p.lstat(),field) for field in FIELDS]} == expected,'tool link changed after read')
    summary = {'schema':'hepta.private-call-retained-proof-readback.v1','passed':True,
        'packet_source':binding['packet_source'],'producer_source':binding['producer_source'],
        'previous_metadata_starts':60,'additional_conditional_starts':NEW_STARTS,'conditional_known_starts':64,
        'previous_metadata_record_preserved':True,'original_complete_text_bytes':len(text),
        'callers':['f27','f30','f111'],'full_caller_bytes':caller_bytes,'full_caller_instructions':instruction_count,
        'actual_source_calls_matched':len(calls),'proof_modules':source_modules,'output_modules':final_modules,
        'theorems':len(dependencies),'allowed_foundational_axioms':sorted(ALLOWED_AXIOMS),
        'original_math_attempts':attempts,'attempt_count':4,'successful_attempts':2,'failed_attempts':2,
        'data_failures_preserved':['framing001: unsupported AND immediate opcode','binding001: tuple/list JSON comparison'],
        'failed_source_diff_preserved':True,'generated_source_decidability_amendment_disclosed':True,
        'historical_generated_data_relabelled_as_checked':False,'copied_input_observations':working_files,
        'checker_manifest_files':len(checker_base),'checker_manifest_bytes':sum(row['bytes'] for row in checker_base.values()),
        'checker_symlinks':len(checker_links),'checker_current_bodies_read_in_full':True,
        'current_input_files':len(before),'current_input_bytes':sum(row['bytes'] for row in before.values()),
        'current_inputs_unchanged':True,'no_new_math_checks':True,'new_native_calls':0,'project_code_imported':False,
        'source_call_order_and_emitter_are_explicit_premises':True,'full_decoder_formally_proved':False,
        'unconditional_compiler_refinement':False,'whole_vm_semantics_proved':False,
        'normal_or_cold_qualification_granted':False,'elapsed_ns':time.monotonic_ns()-started}
    (output/'SUMMARY.json').write_bytes(encoded(summary))
    (output/'THEOREMS.json').write_bytes(encoded(dependencies))
    (output/'LOCAL_COMPLETE_INPUTS.json').write_bytes(encoded({'before':before,'after':dict(before),'symlinks':links}))
    print(json.dumps({key:summary[key] for key in ('passed','theorems','attempt_count','successful_attempts','failed_attempts',
        'conditional_known_starts','current_input_files','current_input_bytes','elapsed_ns','new_native_calls')},sort_keys=True))


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        if '--output' in sys.argv:
            target = Path(sys.argv[sys.argv.index('--output')+1]).absolute()
            if target.is_dir() and not (target/'FAILURE.json').exists():
                (target/'FAILURE.json').write_bytes(encoded({'schema':'hepta.private-call-data-reader-failure.v1',
                    'passed':False,'error':traceback.format_exc(),'reader_pin':pin(Path(__file__).read_bytes()),
                    'new_math_checks':0,'new_native_calls':0}))
        raise
