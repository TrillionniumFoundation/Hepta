"""Preserve every existing original D27 artifact member as data only."""
from pathlib import Path, PurePosixPath
import hashlib
import io
import json
import os
import tarfile
import time
import zipfile
import zstandard

ROOT = Path(__file__).resolve().parent
OUT = Path('/tmp/hia-d27-original-custody-a0c846c577cc-v1')


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def safe(name):
    p = PurePosixPath(name)
    assert not p.is_absolute() and all(s not in ('', '.', '..') for s in p.parts)
    assert '\\' not in name and '\0' not in name


def main():
    start = time.monotonic_ns()
    OUT.mkdir(mode=0o700, exist_ok=False)
    target = OUT / 'complete-original-members-and-readers.tar.zst'
    members = []
    names = set()
    metadata = {}
    with target.open('xb') as destination:
        with zstandard.ZstdCompressor(level=10, threads=0).stream_writer(destination, closefd=False) as compressor:
            with tarfile.open(fileobj=compressor, mode='w|', format=tarfile.PAX_FORMAT) as archive:
                def add(name, raw, **extra):
                    safe(name)
                    assert name not in names
                    names.add(name)
                    info = tarfile.TarInfo(name)
                    info.size = len(raw)
                    info.mode = 0o600
                    info.uid = info.gid = info.mtime = 0
                    archive.addfile(info, io.BytesIO(raw))
                    members.append({'path': name, **pin(raw), **extra})
                for kind in ('delivery', 'evidence'):
                    expected = {row['path']: row for row in json.loads((ROOT / kind / 'all-raw-members.json').read_bytes())}
                    report = json.loads((ROOT / kind / 'full-readback.json').read_bytes())
                    assert report['passed'] and report['all_raw_member_bytes_crc_sha_git_verified']
                    zip_raw = (ROOT / (kind + '.zip')).read_bytes()
                    assert len(zip_raw) == report['original_zip']['bytes']
                    assert hashlib.sha256(zip_raw).hexdigest() == report['original_zip']['sha256']
                    metadata[kind] = report
                    with zipfile.ZipFile(io.BytesIO(zip_raw)) as original:
                        files = [info for info in original.infolist() if not info.is_dir()]
                        assert len(files) == len(expected) and {info.filename for info in files} == set(expected)
                        for info in sorted(files, key=lambda item: item.filename):
                            raw = original.read(info)
                            row = expected[info.filename]
                            assert pin(raw) == {key: row[key] for key in ('bytes', 'sha256', 'git_blob')}
                            assert info.CRC == row['crc32'] and info.external_attr == row['external_attr']
                            add('original/' + kind + '/' + info.filename, raw,
                                original_zip_crc32=info.CRC, original_zip_external_attr=info.external_attr)
                additional = [
                    'original-job.log', 'original-jobs.json', 'original-artifacts.json',
                    'delivery/all-raw-members.json', 'delivery/full-readback.json',
                    'evidence/all-raw-members.json', 'evidence/full-readback.json',
                    'frozen-source-tree.json', 'frozen-native-authority.json',
                    'generate_hia_cold_replay_owner.py', 'hia_native_cold_construct.py',
                    'decode_cold_receipts.py', 'reference_d26_binding_reader.py',
                    'reference_d26_frontend_reader.py', 'read_binding.py', 'read_frontend_binding.py',
                    'binding-reader.diff', 'binding-reader-inverse.json', 'frontend-reader.diff',
                    'independent-binding-report.json', 'frontend-full-byte-binding-report.json',
                    'derived-freeze.json', 'derived-publish.json', 'prepare_custody.py',
                ]
                additional += [str(path.relative_to(ROOT)) for path in sorted((ROOT / 'original-plan-git').glob('*.json'))]
                assert len(additional) == len(set(additional))
                for name in additional:
                    add('readback/' + name, (ROOT / name).read_bytes())
        destination.flush()
        os.fsync(destination.fileno())
    originals = [row for row in members if row['path'].startswith('original/')]
    assert len(originals) == 1020 and sum(row['bytes'] for row in originals) == 229847245
    packet_raw = target.read_bytes()
    index = {'schema': 'hepta.f27.original-derivation-complete-custody-index.v1',
             'source_head': '1d17ce8134866bf737cbdb595f7779a735153e21',
             'source_tree': '54b331580154dbe37902e4cba9ac246a026d9b46',
             'derived_head': '631af998eeee403f6cb0e26c9677eb6128e68f72',
             'derived_tree': '0e2479bbeaeec211c361165ed27c94724b4d3e71',
             'run_id': 47377162605, 'job_id': 145195213816, 'packet': pin(packet_raw),
             'original_artifacts_full_readback': metadata, 'members': members,
             'member_count': len(members), 'raw_bytes': sum(row['bytes'] for row in members),
             'original_member_count': len(originals), 'original_raw_bytes': 229847245,
             'all_original_raw_members_preserved_exactly': True,
             'original_zip_containers_not_in_packet': True,
             'original_zip_whole_sha_and_per_member_crc_external_attrs_preserved': True,
             'seven_binary_plans_origin': 'Exact original F27 Git blobs in base64; distinct from original Actions members.',
             'native_executed_by_reader': False, 'whole_cold_qualified': False,
             'elapsed_ns': time.monotonic_ns() - start}
    (ROOT / 'INDEX.json').write_text(json.dumps(index, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'packet': pin(packet_raw), 'members': len(members),
                      'raw_bytes': index['raw_bytes'], 'original_members': len(originals),
                      'original_raw_bytes': 229847245, 'elapsed_ns': index['elapsed_ns']}))


if __name__ == '__main__':
    main()
