#!/usr/bin/python3
"""Read only the retained original formal artifact; never rerun the product."""
import collections
import hashlib
import json
from pathlib import Path
import re
import struct
import zipfile

ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT / 'original-artifact-15754541966.zip'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def inspect_archive(raw):
    if len(raw) < 64 or raw[:8] != b'HIAQAR01':
        raise ValueError('archive header is absent')
    magic, members, nodes, plan_bytes = struct.unpack_from('<4Q', raw)
    if not 1 <= members <= 4096 or not 1 <= nodes <= 65536:
        raise ValueError('archive count is outside the original bounds')
    at, names, rows = 64, set(), []
    for index in range(members):
        if len(raw) - at < 176:
            raise ValueError('truncated member header')
        name_size, size = struct.unpack_from('<2Q', raw, at)
        expected = raw[at + 16:at + 48].hex()
        if not 1 <= name_size <= 127:
            raise ValueError('invalid member name length')
        name = raw[at + 48:at + 48 + name_size].decode('ascii')
        if re.fullmatch(r'[A-Za-z0-9_-][A-Za-z0-9_.-]*', name) is None:
            raise ValueError('invalid member name')
        if raw[at + 48 + name_size:at + 176] != bytes(128 - name_size):
            raise ValueError('noncanonical name padding')
        if name in names or (rows and name <= rows[-1]['name']):
            raise ValueError('duplicate or unsorted archive member')
        names.add(name)
        at += 176
        if size > len(raw) - at:
            raise ValueError('truncated member payload')
        observed = digest(memoryview(raw)[at:at + size])
        if observed != expected:
            raise ValueError('archive member hash differs: ' + name)
        rows.append({'name': name, 'bytes': size, 'sha256': observed})
        at += size
    if at != len(raw):
        raise ValueError('archive has trailing bytes')
    return {'members': members, 'nodes': nodes, 'plan_bytes': plan_bytes,
            'plan_sha256': raw[32:64].hex(), 'member_records': rows,
            'structure_and_member_hashes_pass': True}


def main():
    report = {'scope': 'readback of the original failed D4 PR formal job only',
              'run_id': 47162233809, 'job_id': 144452595317,
              'artifact_id': 15754541966,
              'source': '445aca8deff3a7e753beca8370e811e57951da09',
              'phase_completion_or_sealing_claim': False, 'archives': []}
    with zipfile.ZipFile(ARCHIVE) as z:
        for item in z.infolist():
            if not item.filename.endswith('.hiaqar'):
                continue
            raw = z.read(item)
            row = {'path': item.filename, 'bytes': len(raw), 'sha256': digest(raw),
                   'zip_mode': (item.external_attr >> 16) & 0o7777}
            try:
                row.update(inspect_archive(raw))
            except (ValueError, UnicodeError) as error:
                row['error'] = str(error)
            report['archives'].append(row)
    trace = (ROOT / 'original-raw/hia-formal-cold.native-cold.observer/native-owner.exec.trace').read_bytes()
    parents, cpu, executions = {}, {}, {}
    for line in trace.decode().splitlines():
        event = re.match(r'(\d+)\s+.*si_pid=(\d+),.*si_status=([^,}]+), si_utime=(\d+).*si_stime=(\d+)', line)
        if event:
            parent, child = map(int, event.group(1, 2))
            parents.setdefault(child, set()).add(parent)
            observation = {'pid': child, 'parent': parent, 'status': event.group(3),
                           'user_clock_ticks': int(event.group(4)), 'system_clock_ticks': int(event.group(5))}
            previous = cpu.get(child)
            if previous is None or observation['user_clock_ticks'] + observation['system_clock_ticks'] > previous['user_clock_ticks'] + previous['system_clock_ticks']:
                cpu[child] = observation
        execution = re.match(r'(\d+)\s+execve(?:at)?\(.*?\["([^"]+)"', line)
        if execution:
            executions.setdefault(int(execution.group(1)), []).append(execution.group(2))
    def belongs(pid, ancestor, seen=None):
        if pid == ancestor:
            return True
        seen = set() if seen is None else seen
        if pid in seen:
            return False
        seen.add(pid)
        return any(belongs(parent, ancestor, seen) for parent in parents.get(pid, ()))
    groups = {}
    for label, leader in [('toolchain', 2724), ('cold', 3626)]:
        records = [dict(row, exec_argv0=executions.get(pid, [])) for pid, row in cpu.items() if belongs(pid, leader)]
        groups[label] = {'leader': leader, 'observed_reaped_processes': len(records),
                         'user_clock_ticks_sum': sum(row['user_clock_ticks'] for row in records),
                         'system_clock_ticks_sum': sum(row['system_clock_ticks'] for row in records),
                         'top_observed_process_cpu': sorted(records, key=lambda row: row['user_clock_ticks'] + row['system_clock_ticks'], reverse=True)[:16]}
    report['trace'] = {'bytes': len(trace), 'sha256': digest(trace),
                       'note': 'SIGCHLD CPU observations are quantized and do not provide per-phase wall time. Sums retain all observed descendant records and can include kernel-accounted descendant CPU; they are not independent process CPU totals.',
                       'groups': groups,
                       'exec_argv0_counts': dict(collections.Counter(name for names in executions.values() for name in names))}
    raw = json.dumps(report, sort_keys=True, indent=2).encode() + b'\n'
    path = ROOT / 'original-independent-archive-and-process-readback.json'
    path.write_bytes(raw)
    print(json.dumps({'report': str(path), 'bytes': len(raw), 'sha256': digest(raw),
                      'physical_archives': len(report['archives']),
                      'complete_structure_and_member_hashes': sum(row.get('structure_and_member_hashes_pass', False) for row in report['archives']),
                      'errors': [row for row in report['archives'] if 'error' in row],
                      'observed_groups': {key: {k: v for k, v in value.items() if k != 'top_observed_process_cpu'} for key, value in groups.items()}}))


if __name__ == '__main__':
    main()
