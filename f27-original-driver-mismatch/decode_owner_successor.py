"""Decode the exact original HIACOR01 records as data, with PID/start-time custody."""
from pathlib import Path
import hashlib
import json
import struct

ROOT = Path(__file__).resolve().parent
OWNER_SOURCE = '37283df71cac4ed842bd8545f56c7ee159452094'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def decode_owner(raw):
    assert raw[:8] == b'HIACOR01' and len(raw) >= 256
    words = struct.unpack_from('<32Q', raw)
    assert len(raw) == 256 + words[18] * 48 + words[16] * 40
    assert words[25:] == (4096, 16384, 65536, 1, 0, 0, 0)
    assert words[6:8] == (180, 3000000000) and words[5]-words[4] == 180000000000
    assert words[20]-words[19] == 3000000000
    assert words[19] <= words[23] <= words[20]
    assert words[14] == words[15] == words[17] == words[21] == words[24] == 0
    assert words[12] == words[13] == words[22] == 1
    children = []
    for index in range(words[18]):
        row = struct.unpack_from('<6Q', raw, 256 + 48*index)
        children.append(dict(zip(('pid', 'start_ticks', 'pgrp', 'sid', 'parent_pid', 'flags'), row)))
    events = []
    offset = 256 + 48*words[18]
    for index in range(words[16]):
        row = struct.unpack_from('<5Q', raw, offset + 40*index)
        events.append(dict(zip(('kind', 'time_ns', 'pid', 'a', 'b'), row)))
    keys = {(row['pid'], row['start_ticks']) for row in children}
    assert len(keys) == len(children)
    for child in children:
        assert child['parent_pid'] == words[2]
        assert child['flags'] & 2 and child['flags'] & ~3 == 0
        terminal = [event for event in events if event['kind'] == 5 and
                    (event['pid'], event['a']) == (child['pid'], child['start_ticks'])]
        assert len(terminal) == 1
        if child['flags'] & 1:
            signal = [event for event in events if event['kind'] == 4 and
                      (event['pid'], event['a'], event['b']) == (child['pid'], child['start_ticks'], 9)]
            assert len(signal) == 1
    leader = [row for row in children if row['pid'] == words[8]]
    assert len(leader) == 1
    terminal = next(e for e in events if e['kind'] == 5 and
                    (e['pid'], e['a']) == (leader[0]['pid'], leader[0]['start_ticks']))
    assert terminal['b'] == words[9]
    status = words[1]
    assert status in (0, 1, 2)
    if status == 0:
        assert words[9] == words[10] == 0 and words[11] == 1
        assert words[19] <= words[5]
    elif status == 1:
        assert words[9] != 0 and words[10] == 0 and words[11] == 1
        assert words[19] < words[5]
    else:
        assert words[10] == 1 and words[19] >= words[5]
    return {'status': status, 'status_meaning': {0: 'completed', 1: 'child-nonzero', 2: 'qualification-timeout'}[status],
            'work_seconds': words[6], 'cleanup_seconds': words[7] / 1000000000,
            'start_ns': words[4], 'deadline_ns': words[5],
            'cleanup_start_ns': words[19], 'cleanup_deadline_ns': words[20], 'report_ns': words[23],
            'nested_elapsed_ns': words[19]-words[4], 'cleanup_elapsed_ns': words[23]-words[19],
            'leader_pid': words[8], 'leader_exit': words[9]-(1 << 64) if words[9] >= (1 << 63) else words[9],
            'timed_out': bool(words[10]), 'leader_exit_observed_before_cleanup': bool(words[11]),
            'final_children_absent': True, 'final_echild_observed': True,
            'leader_reaped_in_cleanup': True, 'every_pid_start_identity_has_terminal_reap': True,
            'child_count': words[18], 'event_count': words[16], 'children': children, 'events': events,
            'all32_original_words': list(words), 'receipt': pin(raw)}


def source_manifest(raw):
    assert raw[:8] == b'HIASXM01'
    count, version, reserved = struct.unpack_from('<3Q', raw, 8)
    assert version == 1 and reserved == 0
    result = {}
    offset = 32
    for unused in range(count):
        name_bytes, size = struct.unpack_from('<2Q', raw, offset)
        digest = raw[offset+16:offset+48].hex()
        name = raw[offset+48:offset+48+name_bytes].decode('ascii')
        assert name and name not in result
        result[name] = {'bytes': size, 'sha256': digest}
        offset += 48 + name_bytes
    assert offset == len(raw) and list(result) == sorted(result)
    return result


def main():
    official = ROOT / 'official-source/generate_hia_cold_replay_owner.py'
    assert pin(official.read_bytes())['git_blob'] == OWNER_SOURCE
    report = {'schema': 'hepta.f26.original-three-domain-owner-comparison.v1',
              'source_head': '3e09c2e943706e049a8bfdc65a85aaa705ce9e6b',
              'owner_original_source': pin(official.read_bytes()),
              'domains': {}, 'no_new_native_execution': True,
              'cross_runner_variation_is_not_optimization_causality': True}
    sources, tools = [], []
    for kind, stem in (('formal','hia-formal-cold'), ('native','hia-cold'), ('verified','verified-native-cold')):
        base = ROOT / kind / 'selected'
        inner = base / (stem + '.native-cold')
        cold = decode_owner((inner / 'cold/process-owner.receipt').read_bytes())
        bootstrap = decode_owner((inner / 'toolchain/process-owner.receipt').read_bytes())
        observer = json.loads((base / (stem + '.native-cold.observer/build.json')).read_bytes())
        assert observer['source_head'] == report['source_head']
        calls = observer['calls']
        assert len(calls) == 1 and calls[0]['label'] == 'native-owner' and calls[0]['terminal']
        call = calls[0]
        assert call['timeout_seconds'] == 756
        assert call['elapsed_ns'] < 756000000000
        stdout = (base / (stem + '.native-cold.observer/native-owner.stdout')).read_bytes()
        stderr = (base / (stem + '.native-cold.observer/native-owner.stderr')).read_bytes()
        assert {k:pin(stdout)[k] for k in ('bytes','sha256')} == call['stdout']
        assert {k:pin(stderr)[k] for k in ('bytes','sha256')} == call['stderr']
        assert not stderr
        source_raw = (inner / 'toolchain/source.manifest.hiasxm').read_bytes()
        tool_raw = (inner / 'toolchain/toolchain.manifest.hiasxm').read_bytes()
        sources.append(source_raw);tools.append(tool_raw)
        source_rows, tool_rows = source_manifest(source_raw), source_manifest(tool_raw)
        assert len(source_rows) == 1897
        build_raw = (inner / 'toolchain/build.receipt').read_bytes()
        assert len(build_raw) == 128 and build_raw[:8] == b'HIATBOK1'
        envelope_raw = (inner / '00-bootstrap.receipt').read_bytes()
        assert len(envelope_raw) == 128 and envelope_raw[:8] == b'HIASBR01'
        assert build_raw == (inner / '00-bootstrap.stdout').read_bytes()
        assert not (inner / '00-bootstrap.stderr').read_bytes()
        header = struct.unpack_from('<7Q', build_raw, 8)
        assert header[:4] == (1,7,1897,len(tool_rows)) and header[-1] == 0
        assert header[4:6] == (len(source_raw),len(tool_raw))
        assert build_raw[64:96] == hashlib.sha256(source_raw).digest()
        assert build_raw[96:128] == hashlib.sha256(tool_raw).digest()
        domain = {'cold': cold, 'bootstrap': bootstrap,
                  'outer_observer': {'returncode':call['returncode'], 'elapsed_ns':call['elapsed_ns'],
                                     'budget_seconds':756, 'terminal':True, 'stderr_empty':True},
                  'source_manifest':pin(source_raw), 'source_count':len(source_rows),
                  'source_bytes':sum(r['bytes'] for r in source_rows.values()),
                  'toolchain_manifest':pin(tool_raw), 'tool_count':len(tool_rows),
                  'actual_bootstrap_receipt':pin(build_raw),
                  'actual_bootstrap_envelope':{'raw':pin(envelope_raw), 'words':list(struct.unpack('<16Q',envelope_raw))}}
        if kind == 'formal':
            raw=(base/(stem+'.json')).read_bytes()
            assert raw==(inner/'cold/final-cold.json').read_bytes()
            final=json.loads(raw)
            assert final['status']=='NATIVE_COLD_SELFHOST_REPLAY_PASS' and final['returncode']==0
            assert (final['qualification_wall_limit_seconds'],final['cleanup_wall_limit_seconds'])==(180,3)
            assert final['nested_wall_elapsed_ns']==cold['nested_elapsed_ns']
            assert final['cleanup_wall_elapsed_ns']==cold['cleanup_elapsed_ns']
            assert len(final['phases'])==60
            assert final['scheduler']['phase_workers']==2 and final['scheduler']['archive_workers']==1
            assert final['source_manifest']=={name:r['sha256'] for name,r in source_rows.items()}
            assert all(final['checks'].values())
            assert len(final['qualification_families'])==19
            assert all(row['original'] and row['modified'] for row in final['qualification_families'].values())
            assert observer['passed'] and call['returncode']==0
            domain['full_original_cold_report']={'raw':pin(raw), 'phase_count':60,
                'phases':final['phases'], 'checks':final['checks'], 'scheduler':final['scheduler'],
                'wall_elapsed_ns':final['wall_elapsed_ns'], 'generation_sha256':final['generation_sha256']}
        else:
            assert cold['timed_out'] and call['returncode']==74 and not stdout
            assert not observer['passed']
            domain['first_failure']='Original inner full-cold work owner exhausted its unchanged 180-second budget; native coordinator returned 74 before final report publication.'
        report['domains'][kind]=domain
    assert sources[0]==sources[1]==sources[2]
    assert tools[0]==tools[1]==tools[2]
    report['all_three_complete_1897_source_manifests_byte_equal']=True
    report['all_three_complete_toolchain_manifests_byte_equal']=True
    (ROOT/'owner-comparison.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
    for kind,row in report['domains'].items():
        print(json.dumps({'kind':kind, 'cold_status':row['cold']['status_meaning'],
                          'cold_ns':row['cold']['nested_elapsed_ns'], 'cold_cleanup_ns':row['cold']['cleanup_elapsed_ns'],
                          'cold_exit':row['cold']['leader_exit'], 'bootstrap_ns':row['bootstrap']['nested_elapsed_ns'],
                          'outer_observer':row['outer_observer'], 'source_count':row['source_count'],
                          'source_bytes':row['source_bytes'],'tool_count':row['tool_count']},sort_keys=True))


if __name__ == '__main__':
    main()
