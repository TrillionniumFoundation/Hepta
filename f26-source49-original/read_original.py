"""Read fixed official Source49 bytes; no archive member is executed.

This data-only recovery reader replaces the local script lost with /tmp. The
original artifact identity is unchanged. Private URL data is never reported.
"""
from pathlib import Path, PurePosixPath
import hashlib
import json
import os
import time
import urllib.error
import urllib.request
import zipfile
import zlib

ROOT = Path(__file__).parent
EXPECTED = {'id': 15857211087, 'bytes': 8557741,
            'sha256': '32de42374d9f610d5036eb555e7a07889ba8a7d397d2900194ddb62bd4a259f7'}


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def save(path, value):
    raw = (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()
    with path.open('xb') as out:
        out.write(raw)
        out.flush()
        os.fsync(out.fileno())
    assert path.read_bytes() == raw
    return pin(raw)


def main():
    started = time.monotonic_ns()
    original = json.loads((ROOT / 'download-private.json').read_bytes())
    assert original['artifact_id'] == EXPECTED['id']
    report = {'schema': 'hepta.f26.source49.original-complete-data-read.v2',
              'run': 47348539922, 'job': 145094544439,
              'head': '3e09c2e943706e049a8bfdc65a85aaa705ce9e6b',
              'artifact': EXPECTED, 'passed': False,
              'archive_members_executed': False, 'original_gate_result_changed': False,
              'first_local_copy_lost_before_durable_git_root': True}
    target = ROOT / 'original.zip'
    selected = ROOT / 'selected'
    selected.mkdir(mode=0o700)
    try:
        digest = hashlib.sha256()
        gh = hashlib.sha1(b'blob ' + str(EXPECTED['bytes']).encode() + b'\0')
        size = 0
        request = urllib.request.Request(original['url'], headers={'Accept-Encoding': 'identity'})
        with urllib.request.urlopen(request, timeout=40) as response, target.open('xb') as out:
            assert response.status == 200
            if response.headers.get('Content-Length'):
                assert int(response.headers['Content-Length']) == EXPECTED['bytes']
            while True:
                block = response.read(1048576)
                if not block:
                    break
                size += len(block)
                assert size <= EXPECTED['bytes']
                digest.update(block)
                gh.update(block)
                out.write(block)
            out.flush()
            os.fsync(out.fileno())
        assert size == EXPECTED['bytes'] and digest.hexdigest() == EXPECTED['sha256']
        report['archive'] = {'bytes': size, 'sha256': digest.hexdigest(), 'git_blob': gh.hexdigest()}
        rows, retained, seen = [], [], set()
        with zipfile.ZipFile(target) as archive:
            entries = archive.infolist()
            assert 0 < len(entries) <= 1000000
            assert sum(x.file_size for x in entries) <= 16 << 30
            for info in entries:
                p = PurePosixPath(info.filename)
                assert not p.is_absolute() and all(x not in ('', '.', '..') for x in p.parts)
                assert '\\' not in info.filename and '\0' not in info.filename
                assert info.filename not in seen and not info.flag_bits & 1 and not info.is_dir()
                seen.add(info.filename)
                digest = hashlib.sha256()
                gh = hashlib.sha1(b'blob ' + str(info.file_size).encode() + b'\0')
                crc, count = 0, 0
                keep = info.file_size <= 2 << 20 and p.suffix in ('.json', '.stderr', '.stdout', '.log', '.receipt')
                blocks = []
                with archive.open(info) as stream:
                    while True:
                        block = stream.read(1048576)
                        if not block:
                            break
                        count += len(block)
                        digest.update(block)
                        gh.update(block)
                        crc = zlib.crc32(block, crc)
                        if keep:
                            blocks.append(block)
                assert count == info.file_size and crc == info.CRC
                row = {'path': info.filename, 'bytes': count, 'sha256': digest.hexdigest(),
                       'git_blob': gh.hexdigest(), 'original_zip_crc32': '%08x' % crc,
                       'compressed_bytes': info.compress_size, 'compression': info.compress_type,
                       'header_offset': info.header_offset, 'date_time': list(info.date_time),
                       'flag_bits': info.flag_bits, 'external_attributes': info.external_attr,
                       'internal_attributes': info.internal_attr}
                rows.append(row)
                if keep:
                    raw = b''.join(blocks)
                    dest = selected / ('%05d.bin' % len(retained))
                    with dest.open('xb') as out:
                        out.write(raw)
                        out.flush()
                        os.fsync(out.fileno())
                    assert dest.read_bytes() == raw and pin(raw) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob')}
                    retained.append({'original_path': row['path'], 'local_path': str(dest.relative_to(ROOT)),
                                     **pin(raw)})
        assert pin(target.read_bytes()) == report['archive']
        report.update(passed=True, member_count=len(rows), raw_bytes=sum(r['bytes'] for r in rows),
                      all_member_bytes_crc_sha_git_verified=True,
                      complete_container_full_reread_equal=True,
                      inventory=save(ROOT / 'all-raw-members.json', rows),
                      selected=save(ROOT / 'selected-index.json', retained))
    except BaseException as error:
        report['error_type'] = type(error).__name__
        if isinstance(error, urllib.error.HTTPError):
            report['http_status'] = error.code
        raise RuntimeError('fixed Source49 original data read failed') from None
    finally:
        report['elapsed_ns'] = time.monotonic_ns() - started
        saved = save(ROOT / 'full-readback.json', report)
    print(json.dumps({'passed': report['passed'], 'members': report['member_count'],
                      'raw_bytes': report['raw_bytes'], 'report': saved,
                      'elapsed_ns': report['elapsed_ns']}), flush=True)


if __name__ == '__main__':
    main()
