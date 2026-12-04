"""Read one fixed official failure artifact; never execute or extract members."""
from pathlib import Path, PurePosixPath
import hashlib
import json
import os
import re
import signal
import stat
import sys
import time
import traceback
import urllib.request
import zipfile
import zlib

ROOT = Path(__file__).resolve().parent
SIZE = 230816406
SHA256 = 'eadc6b14ec0dee7a7d6b365a56cc72f50e5d488c782a8ebea56ad47b52ac1857'
HEAD = 'f407afdc6c19bc08ad8d87441ebac761e1fffa55'
RUN = 47227855855
JOB = 144686815173
ARTIFACT = 15784632399
START = time.monotonic()
DEADLINE = START + 300
REPORT = {'schema': 'hepta.fu16.formal.original-artifact-full-readback.v1',
          'status': 'HOLD', 'run': RUN, 'job': JOB, 'artifact': ARTIFACT,
          'head': HEAD, 'observer_seconds': 300,
          'original_failure_reclassified': False, 'native_or_artifact_executed': False,
          'archive_members_extracted': False}


def remaining():
    left = DEADLINE - time.monotonic()
    if left <= 0:
        raise TimeoutError('fixed read-only 300-second deadline exhausted')
    return left


def expired(_signal, _frame):
    raise TimeoutError('fixed read-only 300-second alarm exhausted')


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def stamp(info):
    return [info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns]


def save(name, obj):
    raw = (json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=True, allow_nan=False) + '\n').encode()
    path = ROOT / name
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return pin(raw)


def capability(value):
    if isinstance(value, dict):
        if isinstance(value.get('download_url'), str):
            return value['download_url']
        for item in value.values():
            result = capability(item)
            if result:
                return result
    if isinstance(value, list):
        for item in value:
            result = capability(item)
            if result:
                return result
    return None


def main():
    old_handler = signal.signal(signal.SIGALRM, expired)
    signal.setitimer(signal.ITIMER_REAL, remaining())
    try:
        meta = json.loads((ROOT / 'original-artifact-meta.json').read_bytes())
        assert meta['id'] == ARTIFACT and meta['size_in_bytes'] == SIZE
        assert meta['digest'] == 'sha256:' + SHA256
        assert meta['workflow_run']['id'] == RUN and meta['workflow_run']['head_sha'] == HEAD
        jobs = json.loads((ROOT / 'original-jobs.json').read_bytes())
        job = next(row for row in jobs['jobs'] if row['id'] == JOB)
        assert job['conclusion'] == 'failure'
        REPORT['original_job'] = job
        url = capability(json.loads((ROOT / 'download-private.json').read_bytes()))
        assert url and url.startswith('https://')
        archive = ROOT / 'original.zip'
        partial = ROOT / 'original.zip.part'
        assert not archive.exists() and not partial.exists()
        count, digest = 0, hashlib.sha256()
        before_download = time.monotonic()
        with urllib.request.urlopen(url, timeout=min(60, remaining())) as response, partial.open('xb') as output:
            while True:
                remaining()
                chunk = response.read(min(1 << 20, SIZE + 1 - count))
                if not chunk:
                    break
                count += len(chunk)
                assert count <= SIZE
                digest.update(chunk)
                output.write(chunk)
            output.flush()
            os.fsync(output.fileno())
        assert count == SIZE and digest.hexdigest() == SHA256
        partial.chmod(0o400)
        partial.rename(archive)
        REPORT['download'] = {'bytes': count, 'sha256': digest.hexdigest(),
                              'seconds': time.monotonic() - before_download, 'complete': True}
        inventory, selected, hints = {}, {}, {}
        logical, retained = 0, 0
        fd = os.open(archive, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        with os.fdopen(fd, 'rb') as stream:
            before = os.fstat(stream.fileno())
            assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_size == SIZE
            digest = hashlib.sha256()
            while True:
                remaining()
                chunk = stream.read(1 << 20)
                if not chunk:
                    break
                digest.update(chunk)
            assert digest.hexdigest() == SHA256
            stream.seek(0)
            with zipfile.ZipFile(stream) as bundle:
                for info in bundle.infolist():
                    remaining()
                    name = info.filename
                    path = PurePosixPath(name)
                    assert name not in inventory and not path.is_absolute() and '..' not in path.parts
                    assert '\\' not in name and not info.is_dir()
                    assert 0 <= info.file_size <= 4 << 30
                    logical += info.file_size
                    assert logical <= 16 << 30
                    mode = info.external_attr >> 16
                    digest, crc, observed = hashlib.sha256(), 0, 0
                    textual = name.endswith(('.json', '.jsonl', '.stdout', '.stderr', '.log', '.txt'))
                    owner_record = bool(re.search(r'(^|/)(?:process-owner|native-owner|owner|process|cold-report|status|terminal)[^/]*$', name))
                    retain = (textual or owner_record) and info.file_size <= 4 << 20 and retained + info.file_size <= 64 << 20
                    chunks, prefix, tail = [], b'', b''
                    with bundle.open(info) as member:
                        while True:
                            remaining()
                            raw = member.read(1 << 20)
                            if not raw:
                                break
                            digest.update(raw)
                            crc = zlib.crc32(raw, crc)
                            observed += len(raw)
                            assert observed <= info.file_size
                            if retain:
                                chunks.append(raw)
                            if len(prefix) < 4096:
                                prefix += raw[:4096 - len(prefix)]
                            tail = (tail + raw)[-4096:]
                    assert observed == info.file_size and crc & 0xffffffff == info.CRC
                    inventory[name] = {'bytes': observed, 'sha256': digest.hexdigest(),
                                       'crc32': info.CRC, 'zip_mode': mode,
                                       'compressed_bytes': info.compress_size,
                                       'header_offset': info.header_offset,
                                       'type': 'regular' if stat.S_ISREG(mode) or not stat.S_IFMT(mode) else 'other'}
                    if retain:
                        raw = b''.join(chunks)
                        retained += len(raw)
                        try:
                            text = raw.decode('utf-8', 'strict')
                        except UnicodeDecodeError:
                            text = None
                        selected[name] = {'pin': pin(raw), 'text': text,
                                          'base64': None if text is not None else __import__('base64').b64encode(raw).decode()}
                    elif any(word in name.lower() for word in ('owner', 'journal', 'phase', 'trace', 'cold')):
                        hints[name] = {'pin': inventory[name], 'prefix_hex': prefix.hex(), 'tail_hex': tail.hex(),
                                       'partial_preview_only': True}
            assert stamp(os.fstat(stream.fileno())) == stamp(before)
            assert stamp(archive.stat(follow_symlinks=False)) == stamp(before)
        REPORT['zip_members'] = len(inventory)
        REPORT['logical_bytes'] = logical
        REPORT['all_member_crc_sha256_verified'] = True
        REPORT['original_upload_2114_file_count_equal'] = len(inventory) == 2114
        REPORT['selected_files'] = len(selected)
        REPORT['selected_bytes'] = retained
        REPORT['inventory'] = save('inventory.json', inventory)
        REPORT['selected'] = save('selected.json', selected)
        REPORT['partial_hints'] = save('partial-hints.json', hints)
        REPORT['same_held_zip_fd_and_terminal_name_identity_equal'] = True
        REPORT['seconds'] = time.monotonic() - START
        remaining()
        REPORT['status'] = 'PASS_READBACK_ONLY'
        report_pin = save('report.json', REPORT)
        remaining()
        print(json.dumps({'status': REPORT['status'], 'seconds': REPORT['seconds'],
                          'files': len(inventory), 'logical_bytes': logical,
                          'selected_files': len(selected), 'selected_bytes': retained,
                          'report': report_pin}), flush=True)
        remaining()
        return 0
    except BaseException as error:
        REPORT['status'] = 'HOLD_READBACK_ONLY'
        REPORT['error'] = {'type': type(error).__name__, 'message': str(error),
                           'traceback': traceback.format_exc()}
        REPORT['seconds'] = time.monotonic() - START
        name = 'late-or-error-hold.json' if (ROOT / 'report.json').exists() else 'report.json'
        save(name, REPORT)
        print(json.dumps({'status': REPORT['status'], 'seconds': REPORT['seconds'],
                          'error': type(error).__name__}), flush=True)
        return 1
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old_handler)


if __name__ == '__main__':
    raise SystemExit(main())
