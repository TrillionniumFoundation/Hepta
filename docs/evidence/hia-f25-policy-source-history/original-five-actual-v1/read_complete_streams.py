"""Verify original F25 five-script streams; this reader executes no artifact."""
import base64
from hashlib import sha1, sha256
import json
from pathlib import Path, PurePosixPath

BASE = Path(__file__).resolve().parent


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def main():
    carrier_raw = (BASE / 'complete-stream-readback.json').read_bytes()
    carrier = json.loads(carrier_raw)
    actual = json.loads((BASE / 'result.json').read_bytes())
    assert actual['complete'] is True and actual['all_five_frozen_commands_passed'] is False
    assert actual['source_head'] == carrier['source_commit']
    assert actual['source_tree'] == carrier['source_tree']
    rows = {}
    for row in carrier['files']:
        name = row['path']
        assert name not in rows
        assert not name.startswith('/') and PurePosixPath(name).as_posix() == name
        assert all(part not in ('', '.', '..') for part in name.split('/'))
        info, read = json.loads(row['file_info_raw']), json.loads(row['binary_read_raw'])
        raw = base64.b64decode(read['data_base64'], validate=True)
        identity = pin(raw)
        assert identity == row['pin']
        assert identity['bytes'] == info['size'] == read['size'] == read['next_offset']
        assert read['offset'] == 0 and read['eof'] is True
        assert identity['sha256'] == info['sha256'] == read['chunk_sha256']
        assert info['path'] == read['path'] == row['physical_path']
        assert info['version'] == read['version']
        path = BASE / 'complete-streams' / name
        assert path.read_bytes() == raw
        rows[name] = identity
    for name in ('step-11.stdout', 'step-11.stderr'):
        rows[name] = pin((BASE / name).read_bytes())
    verified_steps = []
    for step in actual['steps']:
        number = step['ci_step']
        assert rows[f'step-{number}.sh']['sha256'] == step['script_sha256']
        for channel in ('stdout', 'stderr'):
            expected = step[channel]
            observed = rows[f'step-{number}.{channel}']
            assert observed['bytes'] == expected['bytes']
            assert observed['sha256'] == expected['sha256']
        verified_steps.append({'step': number, 'status': step['status'],
                               'returncode': step['returncode'], 'elapsed_ns': step['elapsed_ns']})
    assert len(rows) == 16 and [s['returncode'] for s in verified_steps] == [0, 0, 0, 0, 1]
    cold = json.loads((BASE / 'hia-cold.json').read_bytes())
    assert pin((BASE / 'hia-cold.json').read_bytes())['git_blob'] == 'da422b654863e70e4033933b5bc0c00bac972118'
    report = {'schema': 'hepta.f25.original-five.full-script-stream-data-review.v1',
              'carrier': pin(carrier_raw), 'file_count': len(rows), 'files': rows,
              'five_actual_steps': verified_steps,
              'five_scripts_complete': True, 'all_ten_original_stdout_stderr_complete': True,
              'generations_json_complete': True, 'original_failure_preserved': True,
              'artifact_code_executed': False, 'new_remote_job_started': False,
              'whole_cold_artifact_transport_complete': False,
              'whole_original_ci_qualified': False, 'installed_package_qualified': False}
    output = (json.dumps(report, indent=2, sort_keys=True) + '\n').encode()
    (BASE / 'complete-stream-review.json').write_bytes(output)
    print(json.dumps({'status': 'PASS_DATA_READBACK_SCOPE', 'report': pin(output)}, sort_keys=True))


if __name__ == '__main__':
    main()
