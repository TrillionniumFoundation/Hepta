"""Prepare fresh fixed local observations; execute no product or project code."""
from pathlib import Path
import hashlib
import json
import os
import stat
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from observation_io import capture, json_bytes, pin, require_pin, save_raw, save_json, stamp, parent_identity

DECLARED_PIN = {"bytes":95243,"sha256":"8a057cb1ffdfe3d3cef0f7281f1dfb34ef9924ef306c836a0140c905ad5490a1","git_blob":"836f991b5663fbb06399f00fa8ca69e875bbe76c"}
SOURCE = Path('/workspace/scratch/38b49c2e4241/platform-38b4/current-budgeted-core-compiler-001/source')
BUILD = Path('/workspace/scratch/38b49c2e4241/platform-38b4/current-budgeted-core-build-001/attempt001')
REFERENCE = Path('/workspace/scratch/38b49c2e4241/native-continuation-001/fullcold-original-001/archive-inputs/qualification/base/B3.flat')
REFERENCE_REVIEW = Path('/workspace/scratch/38b49c2e4241/platform-38b4/current-budgeted-core-semantics-entry-001/reference-base-prefix-001/RESULT.json')
BUILD_REVIEW = Path('/workspace/scratch/38b49c2e4241/platform-38b4/current-budgeted-core-custody-001/READBACK.json')


def main():
    raw, declaration_before = capture(HERE / 'DECLARED_INPUTS.json')
    require_pin(raw, DECLARED_PIN)
    config = json.loads(raw)
    observed = {'declaration': declaration_before}
    for relative, expected in config['source_files'].items():
        value, row = capture(SOURCE / relative)
        require_pin(value, expected)
        if row['mode'] != expected['mode']:
            raise ValueError('source mode differs: ' + relative)
        observed['source/' + relative] = row
    paths = {str(p.relative_to(SOURCE)) for p in SOURCE.rglob('*') if p.is_file()}
    if paths != set(config['source_files']):
        raise ValueError('local source closure differs')
    for relative, expected in config['build']['selected_files'].items():
        value, row = capture(BUILD / relative)
        require_pin(value, expected)
        if row['mode'] != expected['mode']:
            raise ValueError('actual build file mode differs: ' + relative)
        observed['build/' + relative] = row
    for name, path, expected in (
        ('reference-B3.flat', REFERENCE, config['reference']['expected']),
        ('reference-readback.json', REFERENCE_REVIEW, config['reference']['prior_data_readback']['pin']),
        ('build-readback.json', BUILD_REVIEW, config['build']['independent_readback']['pin'])):
        value, before = capture(path)
        require_pin(value, expected)
        saved = save_raw(HERE / 'frozen' / name, value)
        _, after = capture(path)
        if before != after:
            raise ValueError('retained input changed during the complete data copy')
        observed['copy/' + name] = {'origin': str(path), 'origin_before': before,
                                   'origin_after': after, 'new_copy': saved}
    interpreter = Path(sys.executable).resolve(strict=True)
    a = interpreter.lstat()
    if (not stat.S_ISREG(a.st_mode) or a.st_nlink != 1 or a.st_mode & 0o022
            or not 0 < a.st_size <= 64 << 20):
        raise ValueError('configured interpreter is not a bounded regular file')
    parents = parent_identity(interpreter)
    fd = os.open(interpreter, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    try:
        if stamp(os.fstat(fd)) != stamp(a):
            raise ValueError('configured interpreter changed before open')
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            image = stream.read(a.st_size + 1)
        b = os.fstat(fd)
    finally:
        os.close(fd)
    if (len(image) != a.st_size or stamp(a) != stamp(b) or stamp(b) != stamp(interpreter.lstat())
            or parents != parent_identity(interpreter)):
        raise ValueError('configured interpreter changed while being read')
    host = {'path': str(interpreter), 'expected_uid': a.st_uid, 'expected_gid': a.st_gid,
            'expected_nlink': a.st_nlink, 'expected_mode': stat.S_IMODE(a.st_mode),
            'pin': pin(image), 'physical': stamp(a), 'parents': parents,
            'executed_python_code_attested': False,
            'observation_kind': 'fresh unique sys.executable realpath; no ordinary-input exception'}
    host_raw = json_bytes(host)
    save_raw(HERE / 'HOST_INTERPRETER.json', host_raw)
    config['source_root'] = str(SOURCE)
    config['build_root'] = str(BUILD)
    config['reference_path'] = str(HERE / 'frozen/reference-B3.flat')
    config['reference_readback_path'] = str(HERE / 'frozen/reference-readback.json')
    config['build_readback_path'] = str(HERE / 'frozen/build-readback.json')
    config['host_interpreter_path'] = str(interpreter)
    config['host_declaration_pin'] = pin(host_raw)
    config['recovery'] = {'fresh_complete_input_observation': True,
                          'original_producer_physical_stamps_remain_historical': True,
                          'existing_eight_controls_are_not_rerun': True}
    config['reference']['public_copy'] = {
        'commit': 'b0797994df1ba81693b3cba2ea34297610ad61cc',
        'path': 'docs/audit/evidence/selected-core-named-ssa-38b4/current-package-source-v1/current-budgeted-core-compiler-data-001/reference/B3.flat'}
    config['limits']['phase_seconds'].pop('controls')
    final = json_bytes(config)
    save_raw(HERE / 'INPUTS.json', final)
    save_json(HERE / 'PREPARED_INPUTS_OBSERVATION.json', observed)
    print(json.dumps({'inputs_pin': pin(final), 'host_declaration_pin': pin(host_raw),
                      'host_path': str(interpreter), 'source_files': len(config['source_files']),
                      'original_build_files': len(config['build']['selected_files']),
                      'target_calls': 0, 'project_imported': False}, sort_keys=True))


if __name__ == '__main__':
    main()
