#!/usr/bin/env python3
"""Full bounded stream read of data-only custody. No extraction or execution."""
import hashlib
import json
import re
import sys
import tarfile
import time
import zlib
from pathlib import Path

import zstandard


def file_pin(path):
    size = path.stat().st_size
    sha = hashlib.sha256()
    git = hashlib.sha1(b'blob '+str(size).encode()+b'\0')
    with path.open('rb') as source:
        while block := source.read(1048576):
            sha.update(block)
            git.update(block)
    return {'bytes':size,'sha256':sha.hexdigest(),'git_blob':git.hexdigest()}


def main():
    started = time.monotonic_ns()
    folder = Path(sys.argv[1])
    index = json.loads((folder/'INDEX.json').read_bytes())
    packet = folder/'all-original-members-and-readers.tar.zst'
    assert file_pin(packet) == index['packet']
    seen, content = {}, None
    with packet.open('rb') as source:
        with zstandard.ZstdDecompressor().stream_reader(source, read_across_frames=True) as stream:
            with tarfile.open(fileobj=stream, mode='r|') as archive:
                for member in archive:
                    assert member.isfile() and member.name not in seen
                    assert member.mode == 0o600 and member.uid == member.gid == member.mtime == 0
                    assert re.fullmatch(r'raw-sha256/[0-9a-f]{64}|readback/[a-zA-Z0-9_.-]+|CONTENT-INDEX.json', member.name)
                    sha = hashlib.sha256()
                    git = hashlib.sha1(b'blob '+str(member.size).encode()+b'\0')
                    crc, size, pieces = 0, 0, []
                    with archive.extractfile(member) as opened:
                        while block := opened.read(1048576):
                            sha.update(block)
                            git.update(block)
                            crc = zlib.crc32(block, crc)
                            size += len(block)
                            if member.name == 'CONTENT-INDEX.json':
                                assert size <= 4194304
                                pieces.append(block)
                    assert size == member.size
                    row = {'bytes':size,'sha256':sha.hexdigest(),'git_blob':git.hexdigest()}
                    seen[member.name] = {**row,'crc32':crc}
                    if member.name.startswith('raw-sha256/'):
                        assert member.name.removeprefix('raw-sha256/') == row['sha256']
                    if member.name == 'CONTENT-INDEX.json':
                        assert row == index['content_index']
                        content = json.loads(b''.join(pieces))
            while trailing := stream.read(1048576):
                assert not any(trailing), 'Nonzero bytes after tar end'
    assert len(seen) == index['tar_members']
    assert content['member_count'] == 2115 and content['raw_bytes'] == 1353500038
    assert content['original_zip']['bytes'] == 321079623
    assert content['original_zip']['sha256'] == '4f756a2caef89a88e3f882b932e262493d2a806952a4351165b4b2cd268062f5'
    assert content['original_zip_container_preserved'] is False
    assert content['original_raw_members_preserved'] is True
    assert content['native_executed'] is False and content['prior_original_failure_reclassified'] is False
    assert len(content['members']) == 2115 and len({r['path'] for r in content['members']}) == 2115
    assert len(content['payloads']) == content['unique_payload_count']
    expected_names = set(content['payloads']) | {r['path'] for r in content['readers_and_reports']} | {'CONTENT-INDEX.json'}
    assert set(seen) == expected_names
    for name, expected in content['payloads'].items():
        assert {key:seen[name][key] for key in ('bytes','sha256','git_blob')} == expected
    for row in content['members']:
        actual = seen[row['payload_member']]
        assert all(actual[key] == row[key] for key in ('bytes','sha256','git_blob'))
        assert actual['crc32'] == row['original_zip_crc32']
    for row in content['readers_and_reports']:
        assert all(seen[row['path']][key] == row[key] for key in ('bytes','sha256','git_blob'))
    report = {'schema':'hepta.d27.custody-full-packet-readback.v1','passed':True,
              'packet':index['packet'],'content_index':index['content_index'],
              'tar_members':len(seen),'original_members':2115,'original_raw_bytes':1353500038,
              'all_original_member_full_crc_sha_git_equal':True,
              'complete_compressed_stream_read':True,'original_zip_container_preserved':False,
              'native_executed':False,'prior_original_failure_reclassified':False,
              'elapsed_ns':time.monotonic_ns()-started}
    raw = (json.dumps(report,sort_keys=True,indent=2)+'\n').encode()
    with Path(sys.argv[2]).open('xb') as target:
        target.write(raw)
    print(json.dumps(report,sort_keys=True),flush=True)


if __name__ == '__main__':
    main()
