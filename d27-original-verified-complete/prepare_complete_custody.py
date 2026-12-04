#!/usr/bin/env python3
"""Preserve complete original bytes only; never execute artifact contents."""
import hashlib
import io
import json
import tarfile
import time
import traceback
import zipfile
import zlib
from pathlib import Path

import zstandard

SOURCE = Path('/tmp/hia-d27-verified-original-a0c846c577cc-v1/original.zip')
LOCAL = Path('/workspace/scratch/a0c846c577cc/d27-verified-original-v1')
OUT = Path('/tmp/hia-d27-verified-complete-custody-a0c846c577cc-v1')
ZIP_BYTES = 321079623
ZIP_SHA = '4f756a2caef89a88e3f882b932e262493d2a806952a4351165b4b2cd268062f5'
INVENTORY_SHA = 'c5de01efc8488bea4a0aca304909748d5a3b059c2e2b344df1a134c7beb0e8f1'


def pin(data):
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
            'git_blob': hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()}


def file_pin(path):
    size = path.stat().st_size
    sha = hashlib.sha256()
    git = hashlib.sha1(b'blob '+str(size).encode()+b'\0')
    with path.open('rb') as source:
        while block := source.read(1048576):
            sha.update(block)
            git.update(block)
    return {'bytes': size, 'sha256': sha.hexdigest(), 'git_blob': git.hexdigest()}


def write_json(path, data):
    raw = (json.dumps(data, sort_keys=True, indent=2)+'\n').encode()
    with path.open('xb') as target:
        target.write(raw)
    return pin(raw)


def add_bytes(archive, name, raw):
    member = tarfile.TarInfo(name)
    member.size = len(raw)
    member.mode = 0o600
    member.mtime = 0
    archive.addfile(member, io.BytesIO(raw))


class CheckedReader:
    def __init__(self, stream, expected):
        self.stream, self.expected = stream, expected
        self.sha = hashlib.sha256()
        self.git = hashlib.sha1(b'blob '+str(expected['bytes']).encode()+b'\0')
        self.crc, self.count = 0, 0

    def read(self, size=-1):
        raw = self.stream.read(size)
        self.sha.update(raw)
        self.git.update(raw)
        self.crc = zlib.crc32(raw, self.crc)
        self.count += len(raw)
        return raw

    def finish(self):
        assert self.read(1) == b''
        assert self.count == self.expected['bytes']
        assert self.sha.hexdigest() == self.expected['sha256']
        assert self.git.hexdigest() == self.expected['git_blob']
        assert self.crc == self.expected['original_zip_crc32']


def main():
    started = time.monotonic_ns()
    OUT.mkdir(mode=0o700)
    original_zip = file_pin(SOURCE)
    assert original_zip['bytes'] == ZIP_BYTES and original_zip['sha256'] == ZIP_SHA
    inventory_raw = (LOCAL/'full-readback.json').read_bytes()
    assert hashlib.sha256(inventory_raw).hexdigest() == INVENTORY_SHA
    inventory = json.loads(inventory_raw)
    assert inventory['all_members_full_crc_sha_git'] and inventory['member_count'] == 2115
    expected = {row['path']: row for row in inventory['members']}
    assert len(expected) == 2115
    payloads, rows, extras = {}, [], []
    packet_path = OUT/'all-original-members-and-readers.tar.zst'
    with packet_path.open('xb') as output:
        with zstandard.ZstdCompressor(level=9, threads=0, write_checksum=True).stream_writer(output, closefd=False) as compressed:
            with tarfile.open(fileobj=compressed, mode='w|', format=tarfile.PAX_FORMAT) as archive:
                with zipfile.ZipFile(SOURCE) as source:
                    infos = source.infolist()
                    assert len(infos) == 2115 and len({x.filename for x in infos}) == 2115
                    assert {x.filename for x in infos} == set(expected)
                    for info in infos:
                        row = expected[info.filename]
                        assert not info.is_dir() and not info.flag_bits & 1
                        assert info.file_size == row['bytes'] and info.CRC == row['original_zip_crc32']
                        assert info.external_attr == row['original_zip_external_attr']
                        payload = 'raw-sha256/'+row['sha256']
                        with source.open(info) as opened:
                            checked = CheckedReader(opened, row)
                            if payload not in payloads:
                                member = tarfile.TarInfo(payload)
                                member.size, member.mode, member.mtime = info.file_size, 0o600, 0
                                archive.addfile(member, checked)
                                payloads[payload] = {key:row[key] for key in ('bytes','sha256','git_blob')}
                            else:
                                assert payloads[payload] == {key:row[key] for key in ('bytes','sha256','git_blob')}
                                while checked.read(1048576):
                                    pass
                            checked.finish()
                        rows.append({**row, 'payload_member':payload,
                                     'original_zip_compress_type':info.compress_type,
                                     'original_zip_compress_size':info.compress_size,
                                     'original_zip_date_time':list(info.date_time),
                                     'original_zip_create_system':info.create_system,
                                     'original_zip_flag_bits':info.flag_bits,
                                     'original_zip_extra_hex':info.extra.hex(),
                                     'original_zip_comment_hex':info.comment.hex()})
                for name in ('full-readback.json','owner-readback.json','original-job.log',
                             'read_original_artifact.py','prepare_complete_custody.py'):
                    raw = (LOCAL/name).read_bytes()
                    member = 'readback/'+name
                    add_bytes(archive, member, raw)
                    extras.append({'path':member, **pin(raw)})
                content_index = {
                    'schema':'hepta.d27.original-verified-complete-raw-custody.v1',
                    'source_head':'631af998eeee403f6cb0e26c9677eb6128e68f72',
                    'source_tree':'0e2479bbeaeec211c361165ed27c94724b4d3e71',
                    'run_id':47380765488, 'job_id':145207934347, 'artifact_id':15864686014,
                    'original_zip':original_zip, 'original_zip_container_preserved':False,
                    'original_raw_members_preserved':True, 'member_count':len(rows),
                    'raw_bytes':sum(row['bytes'] for row in rows),
                    'unique_payload_count':len(payloads),
                    'unique_payload_bytes':sum(row['bytes'] for row in payloads.values()),
                    'members':rows, 'payloads':payloads, 'readers_and_reports':extras,
                    'native_executed':False, 'prior_original_failure_reclassified':False,
                }
                index_raw = (json.dumps(content_index, sort_keys=True, indent=2)+'\n').encode()
                add_bytes(archive, 'CONTENT-INDEX.json', index_raw)
    packet = file_pin(packet_path)
    index = {'schema':'hepta.d27.original-verified-custody-packet.v1',
             'packet':packet, 'content_index':pin(index_raw),
             'tar_members':len(payloads)+len(extras)+1,
             'raw_original_members':2115, 'raw_original_bytes':1353500038,
             'all_original_members_full_crc_sha_git':True,
             'elapsed_ns':time.monotonic_ns()-started, 'native_executed':False,
             'original_zip_container_preserved':False,
             'all_raw_original_members_preserved':True}
    write_json(OUT/'INDEX.json', index)
    with (OUT/'CONTENT-INDEX.json').open('xb') as target:
        target.write(index_raw)
    print(json.dumps(index, sort_keys=True), flush=True)


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        if OUT.is_dir():
            with (OUT/'failure.traceback').open('x') as target:
                traceback.print_exc(file=target)
        raise
