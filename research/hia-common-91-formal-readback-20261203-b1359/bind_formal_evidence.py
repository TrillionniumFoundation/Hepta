"""Read retained CI bytes and independently solve retained formulas; no native execution."""
from pathlib import Path
import hashlib
import json
import struct
import subprocess
import time
import zipfile
import z3

ROOT = Path(__file__).resolve().parent
REPO = Path('/workspace/scratch/b1359c98bba6/hepta-decoder')
HEAD = '91bb753d88420e29250000c80e75b2e45da6d7c4'
TREE = '8dd1c362f5441905fa19e5b5034ee332c2a982fa'
TEMP = '/home/runner/work/_temp/'

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def pin(raw):
    return {'bytes': len(raw), 'sha256': sha(raw)}

def elf(raw):
    header = struct.unpack_from('<16sHHIQQQIHHHHHH', raw)
    assert header[0][:7] == b'\x7fELF\x02\x01\x01' and header[2] == 62
    assert header[8] == 64 and header[11] == 64
    sections = [struct.unpack_from('<IIQQQQIIQQ', raw, header[6] + index * 64)
                for index in range(header[12])]
    strings = sections[header[13]]
    names = raw[strings[4]:strings[4] + strings[5]]
    named = {names[row[0]:].split(b'\0', 1)[0].decode(): row for row in sections}
    programs = [struct.unpack_from('<IIQQQQQQ', raw, header[5] + index * header[9])
                for index in range(header[10])]
    return named, sections, programs

def exported_offset(raw, symbol):
    named, sections, programs = elf(raw)
    table = named['.dynsym']
    strings = sections[table[6]]
    names = raw[strings[4]:strings[4] + strings[5]]
    found = []
    assert table[9] == 24
    for at in range(table[4], table[4] + table[5], 24):
        offset, info, other, section, address, size = struct.unpack_from('<IBBHQQ', raw, at)
        name = names[offset:].split(b'\0', 1)[0].decode()
        if name == symbol:
            assert section != 0 and info & 15 == 2
            segments = [row for row in programs if row[0] == 1 and row[1] & 1
                        and row[3] <= address < row[3] + row[5]]
            assert len(segments) == 1
            row = segments[0]
            found.append(row[2] + address - row[3])
    assert len(found) == 1
    return found[0]

git = subprocess.Popen(['git', '--no-replace-objects', '-C', str(REPO), 'cat-file', '--batch'],
                       stdin=subprocess.PIPE, stdout=subprocess.PIPE)
source_pins = {}

def source(name):
    assert name and '\n' not in name and not name.startswith('/') and '..' not in name.split('/')
    git.stdin.write((HEAD + ':' + name + '\n').encode())
    git.stdin.flush()
    fields = git.stdout.readline().split()
    assert len(fields) == 3 and fields[1] == b'blob', (name, fields)
    data = git.stdout.read(int(fields[2]))
    assert git.stdout.read(1) == b'\n'
    assert hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == fields[0].decode()
    source_pins[name] = pin(data)
    return data

started = time.monotonic_ns()
result = {'schema': 'hepta.hia.same-source-formal-physical-readback.v1', 'source_commit': HEAD,
          'source_tree': TREE, 'new_native_programs_executed': 0, 'cases': [], 'helpers': {},
          'scope': 'retained_same_head_source_examples_and_actual_native_checker_helpers',
          'installed_worker_or_real_agent_qualified': False, 'whole_language_refinement_proved': False}
inventory = json.loads((ROOT / 'INVENTORY.json').read_bytes())
indexed = {row['path']: row for row in inventory}
assert len(indexed) == 2288
assert subprocess.check_output(['git', '--no-replace-objects', '-C', str(REPO), 'rev-parse', HEAD + '^{tree}'], text=True).strip() == TREE
try:
    with zipfile.ZipFile(ROOT / 'artifact.zip') as archive:
        def read(name):
            data = archive.read(name)
            assert pin(data) == {key: indexed[name][key] for key in ('bytes', 'sha256')}
            return data
        cold_raw = read('hia-formal-cold.native-cold/cold/final-cold.json')
        cold = json.loads(cold_raw)
        assert cold['status'] == 'NATIVE_COLD_SELFHOST_REPLAY_PASS' and cold['returncode'] == 0
        assert cold['qualification_wall_limit_seconds'] == 180 and cold['cleanup_wall_limit_seconds'] == 3
        assert cold['nested_wall_elapsed_ns'] <= 180_000_000_000 and cold['cleanup_wall_elapsed_ns'] <= 3_000_000_000
        assert all(value is True for value in cold['checks'].values())
        assert len(cold['phases']) == 60 and all(row['sealed'] is True and row['cleanup_complete'] is True
            and row['returncode'] == 0 and row['node_count'] == row['nodes_retained'] for row in cold['phases'])
        for name, digest in cold['source_manifest'].items():
            assert sha(source(name)) == digest, name
        assert len(cold['source_manifest']) == 1898
        result['cold'] = {'report': pin(cold_raw), 'phases': 60, 'source_files': 1898,
            'nested_wall_elapsed_ns': cold['nested_wall_elapsed_ns'],
            'cleanup_wall_elapsed_ns': cold['cleanup_wall_elapsed_ns'], 'checks': cold['checks']}
        compiler_sha = cold['generation_sha256'][0]
        assert cold['generation_sha256'] == [compiler_sha] * 3
        compiler_images = [row for row in inventory if row['sha256'] == compiler_sha]
        assert len(compiler_images) >= 3 and all(row['bytes'] == 641344 for row in compiler_images)
        result['cold']['compiler_images'] = compiler_images
        for label, prefix, stem, source_name in (
            ('decoder', 'formal-native-decoder', 'safe-core-x64-decode', 'safe_core_x64_decode.hepta'),
            ('cnf', 'formal-native-cnf', 'cnf', 'cnf.hepta')):
            build_raw = read(prefix + '/build.json')
            build = json.loads(build_raw)
            manifest = json.loads(read(prefix + '/manifest.json'))
            assert build['status'] == 'NATIVE_CANDIDATE_BUILT'
            assert build['cold_report_sha256'] == sha(cold_raw) and build['source_manifest'] == cold['source_manifest']
            assert build['manifest'] == manifest and manifest['compiler_sha256'] == compiler_sha
            image = read(prefix + '/' + stem + '.image.bin')
            original_source = source('examples/hia_bootstrap/' + source_name)
            assert read(prefix + '/' + stem + '.input.bin') == original_source
            assert manifest['source_sha256'] == sha(original_source) and manifest['image_sha256'] == sha(image)
            receipt = json.loads(read(prefix + '/' + stem + '.receipt.json'))
            assert receipt == build['native_compile_receipt']
            assert receipt['status'] == 'returned' and receipt['abi_status'] == 0
            assert receipt['fresh_native_exec'] is True and receipt['forbidden_compiler_modules_loaded'] == []
            assert receipt['source_unchanged'] is True and receipt['artifact_sha256'] == compiler_sha
            assert receipt['produced_bytes'] == len(image) and receipt['produced_sha256'] == sha(image)
            assert receipt['source_sha256'] == sha(original_source)
            result['helpers'][label] = {'build': pin(build_raw), 'image': pin(image),
                'source': pin(original_source), 'compiler_sha256': compiler_sha, 'limits': receipt['limits']}
        loaded_raw = read('hia-safe-core-loaded/report.json')
        loaded = json.loads(loaded_raw)
        assert loaded['ok'] is True and loaded['status'] == 'passed' and loaded['expected_head'] == HEAD
        assert loaded['source_before'] == loaded['source_after']
        assert loaded['source_before']['head'] == HEAD and loaded['source_before']['tree'] == TREE
        assert {row['case'] for row in loaded['cases']} == {'scalar_add', 'guarded_update', 'read_byte'}
        for row in loaded['cases']:
            name = row['case']
            prefix = 'hia-safe-core-loaded/' + name
            assert json.loads(read(prefix + '/result.json')) == row and row['resources_closed'] is True
            original_source = source('examples/hia_safe_core/' + name + '.core.hepta')
            assert read(prefix + '/source.core.hepta') == original_source and sha(original_source) == row['source_sha256']
            object_bytes, final_bytes = read(prefix + '/candidate.o'), read(prefix + '/candidate.so')
            validation = row['validation']
            assert validation['ok'] is True and validation['complete'] is True
            assert validation['validation_mode'] == 'independent_supplied_bytes'
            assert validation['checker']['producer_reemission_used'] is False
            assert row['loaded_before'] == row['loaded_after']
            binding = row['loaded_before']
            assert binding['exact_live_executable_bytes_observed'] is True
            assert binding['exact_sealed_file_bytes_observed'] is True
            assert binding['image_binding'] == validation['image_binding']
            image_binding = binding['image_binding']
            assert image_binding['object_sha256'] == sha(object_bytes) and image_binding['final_image_sha256'] == sha(final_bytes)
            assert binding['loaded_mapping']['file_bytes'] == len(final_bytes) and binding['loaded_mapping']['seals'] == 15
            named, sections, programs = elf(final_bytes)
            text_section = named['.text']
            assert text_section[4] == image_binding['linked_text_file_offset']
            assert text_section[3] == image_binding['linked_text_vaddr']
            assert sha(final_bytes[text_section[4]:text_section[4] + text_section[5]]) == image_binding['linked_text_sha256']
            executable = [program for program in programs if program[0] == 1 and program[1] & 1]
            assert len(executable) == len(binding['executable_ranges'])
            observed = b''
            for segment, actual in zip(executable, binding['executable_ranges']):
                assert not segment[1] & 2 and segment[2] == actual['file_offset'] and segment[5] == actual['bytes']
                assert actual['permissions'] == 'r-xp'
                observed += final_bytes[segment[2]:segment[2] + segment[5]]
            assert len(observed) == binding['loaded_executable_bytes'] and sha(observed) == binding['loaded_executable_sha256']
            assert exported_offset(final_bytes, image_binding['entry_symbol']) == binding['entry_file_offset']
            for key, digest in validation['source_identity'].items():
                if key.endswith('.py'):
                    assert sha(source('hepta/' + key)) == digest, key
            helpers = validation['checker']['input_execution']['native_helpers']
            assert len(helpers) == 2
            by_schema = {value['schema']: value for value in helpers}
            for label, schema in (('decoder', 'hepta.hia.safe-core-x64-decode-native.v1'), ('cnf', 'hepta.hia.cnf-native.v1')):
                helper = by_schema[schema]
                assert helper['mapped_image_sha256'] == result['helpers'][label]['image']['sha256']
                assert helper['image_bytes'] == result['helpers'][label]['image']['bytes']
                assert helper['mapping']['permissions'] == 'r-xs' and helper['source_sha256'] == result['helpers'][label]['source']['sha256']
            formulas = []
            assert len(validation['obligations']) == 5
            for obligation in validation['obligations']:
                query = read(prefix + '/queries/' + obligation['query_file'])
                assert sha(query) == obligation['query_sha256'] and obligation['result'] == obligation['expected']
                assert obligation['native_cnf']['image_sha256'] == result['helpers']['cnf']['image']['sha256']
                solver = z3.Solver()
                solver.set(timeout=15000)
                solver.from_string(query.decode())
                start = time.monotonic_ns()
                answer = str(solver.check())
                elapsed = time.monotonic_ns() - start
                assert answer == obligation['expected'], (name, obligation['name'], answer)
                formulas.append({'name': obligation['name'], 'query': pin(query), 'actual_z3_result': answer,
                                 'native_hia_result': obligation['result'], 'elapsed_ns': elapsed})
            observation = row['finite_observation']
            assert observation['status'] == 'passed' and observation['native_calls'] == {'scalar_add':64, 'guarded_update':262, 'read_byte':65}[name]
            result['cases'].append({'case': name, 'source': pin(original_source), 'object': pin(object_bytes),
                'final_elf': pin(final_bytes), 'observed_executable_ranges': binding['executable_ranges'],
                'observed_executable_bytes': pin(observed), 'entry_file_offset': binding['entry_file_offset'],
                'original_native_calls': observation['native_calls'], 'formulas': formulas,
                'resources_closed': True, 'before_after_loaded_bytes_equal': True})
        result['loaded_report'] = pin(loaded_raw)
        result['source_inventory'] = loaded['source_before']
        result['source_files_independently_read'] = len(source_pins)
        result['complete_source_pins'] = source_pins
        result['independent_solver_version'] = z3.get_full_version()
        result['independent_formulas'] = sum(len(row['formulas']) for row in result['cases'])
        result['original_finite_calls'] = sum(row['original_native_calls'] for row in result['cases'])
        result['passed'] = True
finally:
    git.stdin.close()
    git.stdout.close()
    git.wait(timeout=10)
    result['elapsed_ns'] = time.monotonic_ns() - started
    (ROOT / 'PHYSICAL-BINDING.json').write_text(json.dumps(result, sort_keys=True, indent=2) + '\n')
print(json.dumps({key: result[key] for key in ('passed', 'source_files_independently_read',
    'independent_formulas', 'original_finite_calls', 'elapsed_ns', 'installed_worker_or_real_agent_qualified')}, sort_keys=True))
