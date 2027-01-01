#!/usr/bin/env python3
"""Create one fully pinned file in the already admitted V4 inbox; no execution."""
import hashlib, json, os, re, select, stat, sys, time, traceback
from pathlib import Path


EXPECTED = {'Carrier.commit.raw': {'bytes': 784, 'sha256': '71bfcdb16c86a5df284911f8c092bc82357a0b157449f6b5e80c389a72595d54'}, 'Carrier.objects.txt': {'bytes': 403730, 'sha256': 'f927196b8e04d726cc0e687d1cde1ab2157ad29b3bfa509510bfd437311c40ed'}, 'Carrier.pack': {'bytes': 75149363, 'sha256': 'c67f298afe0744f9d23c6f8c1bf7197dc915852e399b3ef2bf0e457ed7473550'}, 'Carrier.rows.json': {'bytes': 1880819, 'sha256': '05c5841eb53020cad6acbda41603119f665a71e9915bcdaef442f89113d4c119'}, 'Carrier.shallow': {'bytes': 82, 'sha256': '9991cfa46ff46c65bb2204153ba67db9517f9c52b8d9107f6eb12c151c8f62b8'}, 'Core.commit.raw': {'bytes': 958, 'sha256': '2d29e83cadb490c02e121e7a4c74a1211ab48425b913147e92b33c77d67fafc3'}, 'Core.objects.txt': {'bytes': 390467, 'sha256': '498ec02d67ad1b2780f5b3a4fdd6b2e86a3a484b996563c6239eeacbfdaecdbd'}, 'Core.pack': {'bytes': 74766965, 'sha256': '032fb1805b6e0a53ac2d5467c83781bc028a3ff48b2e90c07242f750a94f25a5'}, 'Core.rows.json': {'bytes': 1631502, 'sha256': 'b8d509797c0e695f31b22f3625ca3c95130ea094e1b23bcb247b21c456992830'}, 'Core.shallow': {'bytes': 41, 'sha256': 'dc5bd1f0a94d0a1c9e494fcdb14a7bf3a4dffc8a0bf8cd486fda1ebe6c65a961'}, 'Runtime.commit.raw': {'bytes': 766, 'sha256': '4b681bb5d2445b8a0f802bde95c2d7c8fd2c7912b630ac58ef4b3bffdcd5caf2'}, 'Runtime.objects.txt': {'bytes': 2158533, 'sha256': 'b052db227a5b5b3f38b6ea27c49a6143155af36b9467fef29514a1a186361337'}, 'Runtime.pack': {'bytes': 1242193091, 'sha256': 'b0bfeaf62d84370bcc0e0b27cc445e73d2a5aa40e22231c4cd9a5598b0b9a5be'}, 'Runtime.rows.json': {'bytes': 3458431, 'sha256': '9aabf815b51a1eaf006810425794835e70ff572375603be0ac17ae77799d2dc8'}, 'Runtime.shallow': {'bytes': 0, 'sha256': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'}, 'EXPORT.json': {'bytes': 6713, 'sha256': '294a19b8e465a67df9538a0a00ae83daeec4d8d18296b47e4b9a782157ddc576'}, 'REPORT.json': {'bytes': 166873, 'sha256': 'e584fdcecc7972345dfe5496837703fec045a4ec27eb2814e7e0b007836bc7c7'}, 'FINAL.json': {'bytes': 445, 'sha256': '00a276c9673b2de67e9584d04e059a2a18b277aba21010df294ff642822194c8'}}
ALLOWED_NAMES = frozenset(EXPECTED)
PYTHON_PREFIX = Path('/home/alex/HeptaRuntimeTasks/hia-python31410-official-private-transport-a79e-r1/python')
INBOX = Path('/home/alex/HeptaRuntimeTasks/hia-final-c7-r4-v4-incoming-a79e-r1/incoming')
INBOX_REPORT = INBOX.parent/'metadata/REPORT.json'
INBOX_REPORT_PIN = {'bytes':29898,'sha256':'e5c5a02780114b92716fae54cd811cc4bca8c22f03c3402e367aebd85779b67a'}

FIELDS = ('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
STABLE_DIRECTORY = ('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink')
MAX_FILE = 2 << 30

def need(value, message):
    if not value:
        raise ValueError(message)

def native(info):
    return {key: getattr(info, key) for key in FIELDS}

def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()

def check_time(deadline, now=time.monotonic_ns):
    need(now() < deadline, 'complete stream deadline expired')

def digest_file(path, deadline, *, expected=None):
    check_time(deadline)
    before = path.lstat()
    need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
         and before.st_uid == os.geteuid() and stat.S_IMODE(before.st_mode) == 0o600
         and 0 <= before.st_size <= MAX_FILE, 'private single-link complete file required')
    fd = os.open(path, os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
    sha = hashlib.sha256(); count = 0
    try:
        need(native(os.fstat(fd)) == native(before), 'opened file identity differs')
        while count < before.st_size:
            check_time(deadline)
            data = os.read(fd, min(1 << 20, before.st_size-count))
            need(data, 'file truncated during verification')
            count += len(data); sha.update(data)
        need(not os.read(fd, 1), 'file grew during verification')
        need(native(os.fstat(fd)) == native(path.lstat()) == native(before), 'file changed during verification')
    finally:
        os.close(fd)
    result = {'path': str(path), 'bytes': count, 'sha256': sha.hexdigest(), 'native9': native(before)}
    if expected is not None:
        need({key: result[key] for key in ('bytes','sha256')} == expected, 'whole file pin differs')
    check_time(deadline)
    return result

def directory(path):
    need(path.is_absolute() and path.resolve(strict=True) == path, 'ordinary absolute inbox required')
    before = path.lstat()
    need(stat.S_ISDIR(before.st_mode) and before.st_uid == os.geteuid()
         and stat.S_IMODE(before.st_mode) == 0o700, 'existing private inbox required')
    fd = os.open(path, os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    need(native(os.fstat(fd)) == native(before), 'opened inbox changed')
    return fd, native(before)

def receive(input_fd, target, name, expected, deadline, *, now=time.monotonic_ns):
    """Stream bounded bytes, require EOF, hash readback, then publish without overwrite."""
    need(name in ALLOWED_NAMES and '/' not in name and '\\' not in name, 'closed original export basename required')
    need(set(expected) == {'bytes','sha256'} and type(expected['bytes']) is int
         and 0 <= expected['bytes'] <= MAX_FILE and re.fullmatch('[0-9a-f]{64}', expected['sha256']), 'complete expected length and hash required')
    check_time(deadline, now)
    dfd, before = directory(target)
    temp = '.'+name+'.transfer.'+os.urandom(12).hex()
    output_fd = None; owned = None; published = False; result = {'published': False, 'cleanup': []}
    try:
        try:
            os.stat(name, dir_fd=dfd, follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            raise ValueError('create-only target already exists')
        output_fd = os.open(temp, os.O_RDWR|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC, 0o600, dir_fd=dfd)
        owned = native(os.fstat(output_fd)); count = 0; sha = hashlib.sha256()
        while True:
            check_time(deadline, now)
            left = (deadline-now())/1e9
            need(left > 0 and select.select([input_fd], [], [], left)[0], 'stream read deadline expired')
            block = os.read(input_fd, min(1 << 20, expected['bytes']-count+1))
            if not block:
                break
            need(count+len(block) <= expected['bytes'], 'extra bytes beyond complete file length')
            view = memoryview(block)
            while view:
                check_time(deadline, now)
                written = os.write(output_fd, view)
                need(written > 0, 'incomplete stream file write'); view = view[written:]
            count += len(block); sha.update(block)
        need(count == expected['bytes'], 'truncated stream')
        need(sha.hexdigest() == expected['sha256'], 'stream hash differs')
        os.fsync(output_fd)
        output_info = os.fstat(output_fd)
        need(output_info.st_size == count and output_info.st_nlink == 1
             and stat.S_IMODE(output_info.st_mode) == 0o600
             and output_info.st_dev == owned['st_dev'] and output_info.st_ino == owned['st_ino'], 'staged file identity differs')
        stage_before = native(output_info)
        need(native(os.stat(temp, dir_fd=dfd, follow_symlinks=False)) == stage_before, 'staged name differs from held descriptor')
        os.lseek(output_fd, 0, os.SEEK_SET); read_count = 0; read_sha = hashlib.sha256()
        while read_count < expected['bytes']:
            check_time(deadline, now)
            block = os.read(output_fd, min(1 << 20, expected['bytes']-read_count))
            need(block, 'staged readback truncated');read_count += len(block);read_sha.update(block)
        need(not os.read(output_fd, 1) and read_count == expected['bytes']
             and read_sha.hexdigest() == expected['sha256'], 'staged complete readback hash differs')
        need(native(os.fstat(output_fd)) == native(os.stat(temp, dir_fd=dfd, follow_symlinks=False)) == stage_before,
             'staged readback physical identity changed')
        result['stage_readback'] = {'bytes': read_count, 'sha256': read_sha.hexdigest(), 'native9': stage_before}
        check_time(deadline, now)
        # link() is create-only. No rename/replace can overwrite a prior result.
        os.link(temp, name, src_dir_fd=dfd, dst_dir_fd=dfd, follow_symlinks=False)
        published = True
        os.unlink(temp, dir_fd=dfd); temp = None
        os.fsync(dfd)
        result.update(published=True, eof=True, received_bytes=count)
        record = digest_file(target/name, deadline, expected=expected)
        need(record['native9']['st_dev'] == owned['st_dev'] and record['native9']['st_ino'] == owned['st_ino'], 'published inode differs')
        result['file'] = record
        after = native(os.fstat(dfd)); path_after = native(target.lstat())
        need(after == path_after and all(after[key] == before[key] for key in STABLE_DIRECTORY), 'inbox physical identity changed')
        result.update(directory_before=before, directory_after=after)
        check_time(deadline, now)
        return result
    finally:
        if output_fd is not None:
            os.close(output_fd)
        if temp is not None and owned is not None:
            try:
                current = os.stat(temp, dir_fd=dfd, follow_symlinks=False)
                need(current.st_dev == owned['st_dev'] and current.st_ino == owned['st_ino'], 'owned temporary identity changed')
                os.unlink(temp, dir_fd=dfd); os.fsync(dfd)
            except FileNotFoundError:
                pass
        os.close(dfd)

def main():
    started = time.monotonic_ns(); result = {'schema': 'hepta.audit.v4-pinned-ssh-file-receiver.v1', 'status': 'FAIL', 'product_executions': 0, 'cleanup': []}
    deadline = started
    self_before = report_before = None
    try:
        need(len(sys.argv) == 3, 'one original filename and bounded remaining interval required')
        name = sys.argv[1]; interval = int(sys.argv[2])
        need(0 < interval <= 180_000_000_000 and name in EXPECTED, 'closed original stream request')
        deadline = started+interval; result.update(name=name, started_ns=started, deadline_ns=deadline)
        need(sys.flags.isolated and sys.dont_write_bytecode and sys.version_info[:3] == (3,14,10)
             and sys.prefix == sys.base_prefix == str(PYTHON_PREFIX), 'actual strict private Python required')
        self_before = digest_file(Path(__file__), deadline)
        report_before = digest_file(INBOX_REPORT, deadline, expected=INBOX_REPORT_PIN)
        value = json.loads(INBOX_REPORT.read_bytes())
        need(value['status'] == 'PASS_METADATA_ONLY' and value['phase'] == 'inbox'
             and value['closure'] == [] and value['create_only_inbox'] == str(INBOX)
             and value['finished_ns'] < value['deadline_ns'] and value['product_executions'] == 0, 'actual original inbox admission required')
        result['transfer'] = receive(0, INBOX, name, EXPECTED[name], deadline)
        result['status'] = 'PASS_METADATA_ONLY'
    except BaseException as error:
        result['error'] = {'type': type(error).__name__, 'message': str(error), 'traceback': traceback.format_exc()}
    finally:
        for label, path, before in [('implementation', Path(__file__), self_before), ('inbox_report', INBOX_REPORT, report_before)]:
            if before is not None:
                try:
                    after = digest_file(path, deadline); result[label] = {'before': before, 'after': after}
                    need(after == before, 'complete '+label+' tail changed')
                except BaseException as error:
                    result['cleanup'].append({'domain': label, 'error': repr(error)})
        result['finished_ns'] = time.monotonic_ns()
        if result.get('error') or result['cleanup'] or result['finished_ns'] >= deadline:
            result['status'] = 'FAIL'
    print(wire(result).decode(), end='', flush=True)
    return 0 if result['status'] == 'PASS_METADATA_ONLY' and time.monotonic_ns() < deadline else 1

if __name__ == '__main__':
    raise SystemExit(main())
