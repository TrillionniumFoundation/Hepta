"""Local real-filesystem controls for the unchanged 7479 contract-reader chain."""
from hashlib import sha256
import json
import os
from pathlib import Path
import selectors
import signal
import stat
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

ROOT = Path('<audit-worktree>')
BASE = '7479a34c3d33eb8dca133400d8fe962d68ebf4d5'
EVIDENCE = Path('<audit-workspace>/audit-evidence/verifier/source-contract-capture')
sys.path.insert(0, str(ROOT))
from tools import hia_release_contract as release
from tools import hia_native_worker_source_authority as authority
from tools import generate_hia_source_release_cold_admit as admit


def source_pins():
    result = {}
    for name in ('tools/hia_release_contract.py', 'tools/hia_native_worker_source_authority.py',
                 'tools/generate_hia_source_release_cold_admit.py'):
        raw = (ROOT / name).read_bytes()
        expected = subprocess.check_output(['git', '-C', str(ROOT), 'show', BASE + ':' + name])
        assert raw == expected, name
        result[name] = dict(bytes=len(raw), sha256=sha256(raw).hexdigest())
    return result


def fixture(root):
    names = sorted([release.CONTRACT_PATH, admit.NATIVE_METADATA, 'samples/probe.hepta'])
    values = {release.CONTRACT_PATH: b'{"fixture_only":true}\n',
              admit.NATIVE_METADATA: b'{"profile":"fixture-only","source_identity":{"files":{}}}\n',
              'samples/probe.hepta': b'fixture source; never compiled\n'}
    for name, raw in values.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    catalog = root / 'catalog.json'
    catalog.write_text(json.dumps(dict(schema=authority.SCHEMA, paths=names)))
    return catalog, values


def ready(**record):
    print(json.dumps(dict(event='actual_reader_cut_ready', **record)), flush=True)


def child(case, root):
    catalog, values = fixture(root)
    if case == 'contract_fifo':
        target = root / release.CONTRACT_PATH
        target.unlink()
        os.mkfifo(target)
        ready(case=case, target=str(target), kind='fifo', entry='validate_release_contract -> read_contract')
        release.validate_release_contract(root)
    elif case == 'authority_fifo':
        catalog.unlink()
        os.mkfifo(catalog)
        ready(case=case, target=str(catalog), kind='fifo', entry='load_native_source_authority')
        authority.load_native_source_authority(catalog)
    elif case == 'native_member_fifo_after_stat':
        target = root / 'samples/probe.hepta'
        real_stat = Path.stat
        replaced = False

        def stat_then_replace(path, *args, **kwargs):
            nonlocal replaced
            result = real_stat(path, *args, **kwargs)
            if path == target and not replaced and sys._getframe(1).f_code is admit.native_authority_contract.__code__:
                assert stat.S_ISREG(result.st_mode)
                target.rename(root / 'retained-probe')
                os.mkfifo(target)
                replaced = True
                ready(case=case, target=str(target), actual_regular_stat_returned=True,
                      actual_fifo_replacement=True, entry='native_authority_contract')
            return result

        with patch.object(Path, 'stat', stat_then_replace):
            admit.native_authority_contract(root, catalog)
        assert replaced
    else:
        raise AssertionError(case)
    print(json.dumps(dict(event='reader_returned_without_refusal', case=case)), flush=True)


def bounded_child(case):
    with tempfile.TemporaryDirectory(prefix='hia-contract-reader-control-') as directory:
        command = [sys.executable, '-I', '-B', __file__, '--child', case, directory]
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   text=True, start_new_session=True)
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            assert selector.select(timeout=5), (case, 'no actual cut reached')
            line = process.stdout.readline()
        record = json.loads(line)
        assert record['event'] == 'actual_reader_cut_ready'
        start = time.monotonic_ns()
        blocked = False
        try:
            stdout, stderr = process.communicate(timeout=0.5)
        except subprocess.TimeoutExpired:
            blocked = True
            os.killpg(process.pid, signal.SIGTERM)
            stdout, stderr = process.communicate(timeout=3)
        elapsed = (time.monotonic_ns() - start) / 1e9
        assert blocked and process.returncode == -signal.SIGTERM, (case, stdout, stderr)
        try:
            os.killpg(process.pid, 0)
        except ProcessLookupError:
            absent = True
        else:
            absent = False
        assert absent and not stderr
        return dict(case=case, actual_cut=record, blocked_at_half_second=True,
                    controlled_external_termination_not_reader_refusal=True,
                    child_returncode=process.returncode, leader_reaped=True,
                    process_group_absent=True, observed_seconds=elapsed,
                    stdout_after_cut=stdout, stderr=stderr)


class ObservedStream:
    def __init__(self, stream, records, first=None):
        self.stream, self.records, self.first = stream, records, first

    def __getattr__(self, name):
        return getattr(self.stream, name)

    def __enter__(self):
        self.stream.__enter__()
        return self

    def __exit__(self, *args):
        return self.stream.__exit__(*args)

    def read(self, size=-1):
        if self.first is not None:
            action, self.first = self.first, None
            action()
        raw = self.stream.read(size)
        self.records.append(dict(requested=size, returned=len(raw)))
        return raw


def policies_and_extents():
    with tempfile.TemporaryDirectory(prefix='hia-contract-reader-policy-') as directory:
        root = Path(directory)
        catalog, values = fixture(root)
        assert release.read_contract(root) == {'fixture_only': True}
        assert authority.load_native_source_authority(catalog) == tuple(sorted(values))
        contract = admit.native_authority_contract(root, catalog)
        assert contract['source_identity']['files'] == {
            name: sha256(raw).hexdigest() for name, raw in values.items() if name != release.CONTRACT_PATH}
        target = root / release.CONTRACT_PATH
        retained = root / 'retained-contract'
        target.rename(retained)
        target.symlink_to(retained)
        assert release.read_contract(root) == {'fixture_only': True}
        target.unlink()
        os.link(retained, target)
        assert target.stat().st_nlink == 2 and release.read_contract(root) == {'fixture_only': True}
        alias = root / 'authority-alias.json'
        alias.symlink_to(catalog)
        assert authority.load_native_source_authority(alias) == tuple(sorted(values))
        os.link(catalog, root / 'authority-hardlink.json')
        assert catalog.stat().st_nlink == 2 and authority.load_native_source_authority(catalog) == tuple(sorted(values))
        probe = root / 'samples/probe.hepta'
        os.link(probe, root / 'probe-hardlink')
        assert admit.native_authority_contract(root, catalog) == contract
        probe.rename(root / 'retained-probe')
        probe.symlink_to(root / 'retained-probe')
        try:
            admit.native_authority_contract(root, catalog)
        except ValueError as error:
            assert 'symlink' in str(error)
        else:
            raise AssertionError('native member alias accepted')
        probe.unlink()
        (root / 'retained-probe').rename(probe)

        real_open = Path.open
        target_read, records = catalog, []

        def observed_open(path, *args, **kwargs):
            stream = real_open(path, *args, **kwargs)
            mode = kwargs.get('mode', args[0] if args else 'r')
            return ObservedStream(stream, records) if path == target_read and 'b' in str(mode) else stream

        oversized = b' ' * (1048576 + 17)
        catalog.write_bytes(oversized)
        with patch.object(Path, 'open', observed_open):
            try:
                authority.load_native_source_authority(catalog)
            except ValueError as error:
                assert 'exceeds 1 MiB' in str(error)
            else:
                raise AssertionError('oversized authority accepted')
        assert records == [dict(requested=-1, returned=len(oversized))]
        oversized_read = list(records)
        target_read, records = target, []
        target.write_bytes(b'{}' + b' ' * 2097152)
        with patch.object(Path, 'open', observed_open):
            assert release.read_contract(root) == {}
        assert records == [dict(requested=-1, returned=2097154)]
        return dict(stable_release_symlink_and_hardlink_accepted=True,
                    stable_authority_symlink_and_hardlink_accepted=True,
                    native_member_stable_hardlink_accepted_and_symlink_rejected=True,
                    authority_one_mib_limit_is_applied_only_after_complete_read=oversized_read,
                    release_contract_read_has_no_declared_global_byte_cap=list(records),
                    fixture_only=True, native_qualification_claimed=False)


def main():
    before = source_pins()
    policies = policies_and_extents()
    cases = [bounded_child(case) for case in ('contract_fifo', 'authority_fifo', 'native_member_fifo_after_stat')]
    after = source_pins()
    assert before == after
    report = dict(schema='hia.audit.contract-reader-physical-boundaries.v1', source_base=BASE,
                  source_before=before, source_after=after, policies=policies, cases=cases,
                  all_three_actual_fifo_blocks_reproduced=True, native_qualification_claimed=False)
    with (EVIDENCE / 'baseline-boundaries.json').open('x') as stream:
        json.dump(report, stream, sort_keys=True, indent=2)
        stream.write('\n')
    print(json.dumps(report, sort_keys=True))


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--child':
        child(sys.argv[2], Path(sys.argv[3]))
    else:
        main()
