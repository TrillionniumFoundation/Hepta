"""Read every byte of both original Android build records; execute no target."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile

ARCHIVE = (520826, 'a7265a2f7e8c3fafb5f0ab3213f9bab71974d9696aa5d79d75e7ae4450a7c935')
APK = (53801, '1c3e37703218befda404e39b213a040114bc3808ca4ca39b590c66f778ad8fa0')
ELF = (67992, '275155d92514bdae86ed41ece696eeb713929b246d224e1517db403c4bf0c6a0')


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def inspect(raw):
    need((len(raw), hashlib.sha256(raw).hexdigest()) == ARCHIVE, 'original complete ZIP')
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        names = archive.namelist()
        need(len(names) == len(set(names)) == 125, 'whole ZIP inventory')
        contents = {n: archive.read(n) for n in names}  # CRC checked for every member.
    manifest_raw = contents.pop('COLLECTION-MANIFEST.json')
    manifest = json.loads(manifest_raw)
    need(set(contents) == set(manifest['files']), 'complete member names')
    for name, data in contents.items():
        need(pin(data) == {k: manifest['files'][name][k] for k in ('bytes', 'sha256')}, name)
        need('keystore' not in name, 'private debug identity must not be present')
    need(sum(map(len, contents.values())) == 1964667, 'complete original bytes')
    rows = []
    for folder, count, expected_status in [('build-ab538-v1', 7, 'FAIL'), ('build-a0fc-v2', 13, 'PASS_BUILD')]:
        report = json.loads(contents[folder + '/REPORT.json'])
        need(report['status'] == expected_status and len(report['commands']) == count, 'original build scope')
        command_names = sorted(n[:-len('/RESULT.json')] for n in contents
                               if n.startswith(folder + '/commands/') and n.endswith('/RESULT.json'))
        need(len(command_names) == count, 'all command directories')
        for index, prefix in enumerate(command_names):
            intent = json.loads(contents[prefix + '/INTENT.json'])
            result = json.loads(contents[prefix + '/RESULT.json'])
            need(result == report['commands'][index], 'whole report/command equality')
            need(all(result[k] == value for k, value in intent.items()), 'original command intent')
            need(result['seconds'] == 120 and result['cleanup_seconds'] == 3
                 and result['terminal_echild'] is True and result['timed_out'] is False
                 and result['cleanup_error'] is None, 'original command budgets and terminal')
            for stream in ('stdout', 'stderr'):
                need(pin(contents[prefix + '/' + stream]) == result[stream], 'whole raw ' + stream)
            code = 3 if folder == 'build-ab538-v1' and index == 6 else 0
            need(type(result['returncode']) is int and result['returncode'] == code, 'original return code')
            rows.append({'path': prefix, 'result': pin(contents[prefix + '/RESULT.json']),
                         'returncode': code, 'terminal_echild': True,
                         'elapsed_ns': result['elapsed_ns'], 'stdout': result['stdout'], 'stderr': result['stderr']})
    apk = contents['build-a0fc-v2/hia-android-v9.apk']
    elf = contents['build-a0fc-v2/libhia_sha_v9.so']
    need((len(apk), hashlib.sha256(apk).hexdigest()) == APK, 'original APK')
    need((len(elf), hashlib.sha256(elf).hexdigest()) == ELF, 'original ELF')
    need(elf == contents['build-ab538-v1/libhia_sha_v9.so'], 'Java repair leaves ELF bytes equal')
    with zipfile.ZipFile(io.BytesIO(apk)) as package:
        infos = package.infolist()
        need(len(infos) == len({i.filename for i in infos}) == 8, 'whole APK inventory')
        members = {i.filename: package.read(i) for i in infos}
    need(members['lib/arm64-v8a/libhia_sha_v9.so'] == elf
         and members['assets/android-manifest.json'] == contents['build-a0fc-v2/assets/android-manifest.json'],
         'same installed native member and manifest')
    final = json.loads(contents['build-a0fc-v2/REPORT.json'])
    need(final['apk_members'] == {n: pin(b) for n, b in members.items()}, 'complete APK report binding')
    need(final['sources_unchanged'] is True and final['tools_unchanged'] is True
         and final['built'] is True and final['debug_signed'] is True and final['passed'] is True,
         'original build result')
    return {'schema': 'hepta.hia.android-build-original-archive-readback.v1',
            'status': 'PASS_BUILD_ARCHIVE_BYTES_ONLY', 'archive': pin(raw), 'collection_manifest': pin(manifest_raw),
            'original_members': len(contents), 'original_bytes': sum(map(len, contents.values())),
            'all_member_crc_and_hashes_read': True, 'all_original_commands': rows,
            'first_javac_failure_preserved': True, 'apk': pin(apk), 'elf': pin(elf),
            'apk_members': {n: pin(b) for n, b in members.items()}, 'target_executions': 0,
            'device_install_or_lan_qualified': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    result = inspect(args.archive.read_bytes())
    with args.output.open('x') as stream:
        json.dump(result, stream, sort_keys=True, indent=2); stream.write('\n')
    print(json.dumps({'status': result['status'], 'original_members': result['original_members'],
                      'original_commands': len(result['all_original_commands']), 'target_executions': 0}))
