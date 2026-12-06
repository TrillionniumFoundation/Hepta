"""Recheck the immutable original ARM Actions artifact, without running Core."""
from pathlib import Path
from hashlib import sha256
import json
import re
import struct

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'extracted/hia-direct-aarch64-native'
SOURCE = 'ae414461b40e5b8165e9a81d99dc0f2bfe3a7d02'

def digest(raw):
    return sha256(raw).hexdigest()

def pairs(items):
    value = {}
    for key, item in items:
        assert key not in value, ('duplicate JSON key', key)
        value[key] = item
    return value

def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=pairs,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))

def equal(a, b):
    def canonical(x):
        return json.dumps(x, ensure_ascii=False, sort_keys=True,
                          separators=(',', ':'), allow_nan=False)
    assert canonical(a) == canonical(b)

def pinned(path, size, expected):
    raw = path.read_bytes()
    assert len(raw) == size and digest(raw) == expected, path
    return raw

def main():
    pinned(ROOT / 'artifact.zip', 1242225,
        '05cf98534dee0ab039e58ade3949d030a9ff006c49ec965ae1ad788c6c455f16')
    pinned(ROOT / 'hia-direct-aarch64-native.tar.gz', 1323976,
        'f013140661f64d261bfc608a92e4aed9aa0e0f868ba357789dff9e00a23603c4')
    pinned(ROOT / 'native-job.log', 22720,
        '6fde9f54291caa6e4dea6cf40e9a63f358c1eed2f4ef42e4d685cacfff01a6da')
    pinned(DATA / 'REPORT.json', 522720,
        '60621944fb617e1313d73bf3be5417a7a33b006b781f24f08ce00e7a065133da')
    report = read(DATA / 'REPORT.json')
    assert report['passed'] is True and report['native_linux_execution'] is True
    for field in ('prepare_only', 'physical_device_execution',
                  'installed_release_qualified', 'mcp_qualified',
                  'whole_backend_refinement_proved', 'loaded_machine_code_proved'):
        assert report[field] is False
    assert report['scenario_denominator'] == 34
    assert report['expected_positive_call_denominator'] == 354
    equal(report['host_before'], report['host_after'])
    host = report['host_before']
    assert host['system'] == 'Linux' and host['machine'] == 'aarch64'
    assert host['python_elf_machine'] == 183 and host['pointer_bytes'] == 8
    assert host['runner_environment']['GITHUB_SHA'] == SOURCE
    assert host['runner_environment']['GITHUB_RUN_ID'] == '47626609989'
    assert host['runner_environment']['RUNNER_ARCH'] == 'ARM64'
    assert host['runner_environment']['RUNNER_ENVIRONMENT'] == 'github-hosted'
    before_raw = (DATA / 'source-before.json').read_bytes()
    after_raw = (DATA / 'source-after.json').read_bytes()
    assert before_raw == after_raw and report['source_inventory_equal'] is True
    inventory = read(DATA / 'source-before.json')
    assert len(inventory) == report['source_files'] == 4018
    assert sum(x['bytes'] for x in inventory) == report['source_bytes'] == 54570026
    assert len({x['path'] for x in inventory}) == len(inventory)
    assert all(x['physical']['st_nlink'] == 1 for x in inventory)
    expected_budgets = {'execute': 25, 'link': 45, 'object': 30, 'runtime_compile': 35}
    equal(report['budgets_seconds'], expected_budgets)
    commands = report['commands']
    assert len(commands) == 140
    by_label = {}
    for index, command in enumerate(commands):
        assert command['number'] == index
        label = command['label']
        assert label not in by_label
        directory = DATA / 'commands' / f'{index:04d}-{label}'
        equal(command, read(directory / 'RESULT.json'))
        intent = read(directory / 'INTENT.json')
        equal(intent, {key: command[key] for key in (
            'argv', 'cwd', 'timeout_seconds', 'stdout_limit', 'stderr_limit')})
        assert command['complete'] is True and command['terminal_echild'] is True
        assert command['capture_error'] is None
        for stream in ('stdout', 'stderr'):
            pinned(directory / stream, command[stream + '_bytes'],
                   command[stream + '_sha256'])
        by_label[label] = (command, directory)
    scenarios = read(DATA / 'SCENARIOS.json')
    assert len(scenarios) == len(report['results']) == 34
    positives = traps = negatives = 0
    artifact_pins = []
    for scenario, result in zip(scenarios, report['results'], strict=True):
        name = result['name']
        assert scenario['name'] == name
        directory = DATA / name
        equal(scenario, read(directory / 'SCENARIO.json'))
        equal(result, read(directory / 'RESULT.json'))
        equal(scenario['document'], read(directory / 'core.json'))
        equal(result['object'], read(directory / 'object.json'))
        assert result['native_observed'] is True and result['prepared'] is True
        assert result['returncode'] == result['expected_returncode']
        obj = result['object']
        assert obj['external_object_compiler_or_assembler'] is False
        assert obj['llvm_imported'] is False
        raw = pinned(directory / 'core.o', obj['object_bytes'], obj['object_sha256'])
        assert raw[:7] == b'\x7fELF\x02\x01\x01'
        assert struct.unpack_from('<HH', raw, 16) == (1, 183)
        for key, filename, kind in (('final_elf', 'program.elf', 2),
                                     ('runtime_object', 'runtime.o', 1)):
            pin = result[key]
            assert pin['path'] == report['output_directory'] + '/' + name + '/' + filename
            raw = pinned(directory / filename, pin['bytes'], pin['sha256'])
            assert raw[:7] == b'\x7fELF\x02\x01\x01'
            assert struct.unpack_from('<HH', raw, 16) == (kind, 183)
            artifact_pins.append({'scenario': name, 'file': filename,
                                  'bytes': len(raw), 'sha256': digest(raw)})
        assert digest((directory / 'runtime.c').read_bytes()) == result['runtime_source_sha256']
        for prefix, budget in (('emit', 30), ('compile', 35), ('link', 45), ('execute', 25)):
            command, command_dir = by_label[prefix + '-' + name]
            assert command['timeout_seconds'] == budget
            if prefix != 'execute':
                assert command['returncode'] == 0
        command, command_dir = by_label['execute-' + name]
        equal(command['argv'], [result['final_elf']['path']])
        assert command['returncode'] == result['returncode']
        text = (command_dir / 'stdout').read_text()
        cases = [[int(a), int(b)] for a, b in re.findall(r'^HIA_DIRECT_AARCH64 case (\d+) (\d+)$', text, re.M)]
        counters = [[int(v) for v in line.split()] for line in re.findall(r'^HIA_AARCH64 resources ([\d ]+)$', text, re.M)]
        equal(cases, result['observed_cases'])
        equal(counters, result['observed_counters'])
        rc = result['expected_returncode']
        # The original finite C wire casts returning scalars to uint64_t;
        # trap rows deliberately have no expected return value.
        expected = ([] if rc == 134 else
                    [[i, row['expected'] & ((1 << 64) - 1)]
                     for i, row in enumerate(result['rows'])])
        if rc == 0:
            equal(cases, expected)
            equal(counters, [result['expected_counters']])
            positives += len(cases)
        elif rc == 134:
            assert text == '' and cases == counters == []
            traps += 1
        elif name == 'wrong-sum-rejected':
            assert rc == 11 and cases == [[0, 113]] and expected[0] == [0, 112]
            assert counters == []
            negatives += 1
        elif name == 'unreleased-runtime-rejected':
            assert rc == 38 and result['leak_control'] is True
            equal(cases, expected)
            assert counters == [[4, 0, 4, 1]]
            negatives += 1
        else:
            raise AssertionError(('undeclared scenario terminal', name, rc))
    assert (positives, traps, negatives) == (354, 25, 2)
    output = {'schema': 'hia.a64.original-workflow-independent-readback.v1',
        'passed': True, 'source_commit': SOURCE, 'run_id': 47626609989,
        'native_job_id': 146009398522, 'source_inventory_files': len(inventory),
        'source_inventory_bytes': report['source_bytes'],
        'source_inventory_sha256': digest(before_raw), 'command_count': len(commands),
        'scenario_count': len(scenarios), 'positive_calls': positives,
        'expected_traps': traps, 'negative_controls': negatives,
        'native_elapsed_ns': report['elapsed_ns'], 'host': host,
        'artifact_pins': artifact_pins,
        'scope': 'Original hosted direct emitter, native Linux AArch64 finite workflow only',
        'full_repository_inventory_claim': False, 'physical_board_claim': False,
        'new_native_HIA_compiler_objects_claim': False, 'installed_MCP_claim': False,
        'offline_tool_executable_rehash_claim': False,
        'reader_sha256': digest(Path(__file__).read_bytes())}
    encoded = (json.dumps(output, sort_keys=True, indent=2) + '\n').encode()
    (ROOT / 'INDEPENDENT-READBACK.json').write_bytes(encoded)
    print(json.dumps({'passed': True, 'bytes': len(encoded), 'sha256': digest(encoded),
                      'scenarios': 34, 'positive_calls': positives, 'traps': traps,
                      'negative_controls': negatives, 'commands': len(commands)}))

if __name__ == '__main__':
    main()
