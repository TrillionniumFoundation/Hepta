"""Offline validation of the HIA job queue, trusted roles and measured handoffs."""
from collections import Counter
import json
from pathlib import Path
import re
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from audit_arm import ARM, CATALOG, DIRECT, FRONT, STAGES, catalog, digest, guardian, need

FORWARD = '52113c788aefc7bd5db9e4f8742e4640e5947eea575c0a78b4e34369746359ff'
REVERSE = '49b0b50f9dfdf9edd1eaaaf302a33cf8986dc3d89fd3690749bf5c5528e55763'
LOCAL = {
    'approve.hepta.inc': '0cfa8c27bb00dfd25ed3248d068acef92f8e4852d48ed040b32b4c1d5e93f503',
    'bootstrap.hepta': '1b44d1b31073860823a5c1f31db7c133e349fdc75e8d6919cb829fb2daa03fa8',
    'replay.sh': '633fce702cc568fd1ee0b873ffe17e96db92394a632cdb8310ca5fc61f47d940',
    'audit_arm.py': '80838883a0d7997eeaf10a80952746bccafc35d93c0a627b95152c9abb1c9ff1',
    'audit.json': '807abe174e4f2d728e1e72f05c0e0aa09754f831af8586df75588ed3b0b6eb56',
    'reverse.json': '193d520333e33b3f652bcbfd9cfe47b7f4dda691cceb37b6bc79ad18e54dfbe6',
}
UPSTREAM = {
    'byte_guardian/guardian.hepta': '3185a5e8a8e93295a4a0561635ef4ed9628300ae075c420982fa547079859883',
    'byte_guardian/transport.c': '36e955265a97b5edeaf7d2682535c4acaacd22b51b573053e6cd2d9f4cfd330a',
    'byte_cycle/commands.hepta.inc': '7a6aa08f30d45987e7fd90d8c5af6626a6cc9ce6b76a41a5293c7485798834d9',
    'byte_cycle/approve.c.inc': 'b489d9bc404f40d80e5a2a8fa083e88dc59654f18d91035f01c783d203512efc',
    'byte_cycle/slot.c.inc': '52483f2a9fd55ab504848806f499bdabf67443559990caf6f278f3fefa02fe49',
    'byte_arm64/direct/front.json': '5c8b9392c16395f778cfd490bcc9bd7870d96bf34f5f4ee49c4a5019582e7ec0',
}
APPROVAL = {'packet7': '1f3e7e5f6a3263fe68a450e778c7c627affb23e46e0b03940d2a06107abde2f5',
            'packet8': '75fa9d230d04734e6bdafa401eb90481fa802328338f2020dacbcbaa3de51d89'}
FRAMES = {'dual_combined': ('pack5_direct', 'dual_packet', 'archive6'),
          'program6': ('pack6_direct', 'packet6', 'archive6'),
          'program7': ('pack6_direct', 'packet7', 'approver'),
          'program8': ('pack6_direct', 'packet8', 'approver')}


def plan(body, pins):
    # Decode the declarative HIA planner independently and compare with native output.
    names = ['none', *pins]
    mode = ['plain', 'flip', 'trim']
    constants = re.findall(r'^  (\w+):u8 = const\(\) \{"value":(\d+)\}$', body, re.M)
    expected = [(name, str(i)) for group in (names, mode) for i, name in enumerate(group)]
    need(constants == expected, 'role indices')
    rows = re.findall(r'^  row(\d+):usize = call\(dst,row(\d+),([\w,]+)\) \{"function":"f1"\}$', body, re.M)
    queue = bytearray()
    calls = [('seed', 'planner', ('jobs_src',), 'plain'), ('planner', 'program', ('jobs_src',), 'plain')]
    for i, (after, before, text) in enumerate(rows, 1):
        need((int(after), int(before)) == (i, i-1), 'planner cursor')
        app, target, a, b, c, d, action = text.split(',')
        fields = [a, b, c, d]
        args = tuple(k for k in fields if k != 'none')
        need(args and list(args) == fields[:len(args)], 'holes in request')
        need(action == 'plain' or target == 'none', 'mutated positive')
        queue.extend(names.index(k) for k in [app, target, *fields])
        queue.append(mode.index(action))
        calls.append((app, target, args, action))
    need((digest(queue), len(queue), 'DATA') == pins['program'] and len(calls) == 635, 'planner bytes')
    return calls


def verify_trace(raw, pins, jobs, layouts):
    ready = {k for k, (_, _, role) in pins.items() if role in ('SEED', 'SOURCE')} | {'approver'}
    accepted = Counter()
    denied = Counter()
    epochs = []
    issued = []
    requests = {}
    direction = None
    lines = raw.decode('ascii').splitlines()
    need(len(lines) == len(jobs) == 635, 'step count')
    for i, (line, row) in enumerate(zip(lines, jobs, strict=True), 1):
        seq, app, out, status, size, result, payload = line.split()
        need(seq == f'{i:03d}' and re.fullmatch('[0-9a-f]{64}', payload), 'sequence')
        need((app, out) == row[:2], 'job mismatch')
        args, action = row[2:]
        need(app in ready and pins[app][2] in ('SEED', 'EXE'), 'untrusted tool')
        need(set(args) <= ready, 'input not yet generated')
        if action == 'plain' and len(args) == 1 and app != 'approver':
            need(payload == pins[args[0]][0], 'input identity')
        key = (app == 'approver', args, action)
        need(requests.setdefault(key, payload) == payload, 'input changed')
        issued.append((app, out, args))
        if out == 'none':
            need((status, size, result) == ('2', '0', digest(b'')), 'refusal output')
            denied[app] += 1
            continue
        h, n, role = pins[out]
        need((status, size, result) == ('0', str(n), h) and role in ('EXE', 'DATA'), 'output identity')
        need(out != 'approver', 'authority is immutable')
        ready.add(out)
        accepted[app, out, args] += 1
        if app == 'arm_pack':
            count = {'wire_map': 3, 'arm_map': 4}[out]
            need(args == tuple(ARM)[:count] and payload in layouts[out], 'arm composition')
            if direction is None:
                direction = layouts[out].index(payload)
            need(payload == layouts[out][direction], 'mixed layouts')
        if app in ('wire_map', 'arm_map'):
            prefix = 'wire_' if app == 'wire_map' else 'a64_'
            need(len(args) == 1 and args[0].startswith('example_') and role == 'DATA' and
                 out == prefix+args[0][8:], 'non-data target')
        if app not in ('pack5_direct', 'pack6_direct'):
            continue
        need(out in FRAMES, 'unknown compiler')
        tool, packet, authority = FRAMES[out]
        need(app == tool and args == (packet,) and issued[-2] == (authority, packet, (packet,)),
             'missing packet authentication')
        if authority == 'approver':
            need(lines[i-2].split()[-1] == APPROVAL[packet], 'wrong packet envelope')
        if out != 'program8':
            continue
        window = issued[epochs[-1]:] if epochs else issued
        need(all(sum(1 for _, key, _ in window if key == name) == 1 for name in FRAMES),
             'missing predecessor')
        if epochs:
            need(not any(tool == 'dual_backend' for tool, _, _ in window), 'external rebuild')
            wanted = Counter({(name, (source,)): 1 for name, source in DIRECT.items()})
            wanted['archive6', ('archive6_exec',)] += 1
            actual = Counter((name, source) for tool, name, source in window if tool == 'program8')
            need(actual == wanted, 'direct issuance set')
            for mark in [('adapter6', 'archive6', ('archive6_request',)),
                         ('station6', 'archive6_request', ('archive6_flat',)),
                         ('approver', 'arm_graph_exec', ('graph_src',)),
                         ('approver', 'arm_lower_exec', ('arm_lower_src',))]:
                need(window.count(mark) == 1, 'inactive helper')
            names = [out for _, out, _ in window]
            start = names.index('dual_first')
            need(window[start-1] == ('program8', 'archive6', ('archive6_exec',)), 'archive not adopted')
            need(names[names.index('arm_pack')+1:names.index('arm_pack')+3] == ['wire_map', 'arm_map'],
                 'packer not adopted')
            need(all(names.index(part) < names.index('arm_pack') for part in ARM), 'stale arm component')
            for sample in ('identity', 'classify'):
                for kind in ('wire_', 'a64_'):
                    need(names.index(kind+sample) > names.index('arm_map'), 'inactive target compiler')
        epochs.append(i)
    need(ready == pins.keys() and epochs == [92, 148, 204, 312], 'fixed point')
    need(sum(denied.values()) == 288 and [denied[k] for k in ('program8', 'approver', 'arm_pack',
         'wire_map', 'arm_map')] == [67, 34, 9, 14, 14], 'negative coverage')
    need(accepted['finish8', 'arm_pack', ('arm_pack_raw',)] == 1, 'initial packer lift')
    examples = [k for k in pins if k.startswith('example_')]
    need(len(examples) == 29, 'graph programs')
    for source in examples:
        for tool, prefix in [('wire_map', 'wire_'), ('arm_map', 'a64_')]:
            count = 3 if source in ('example_identity', 'example_classify') else 1
            need(accepted[tool, prefix+source[8:], (source,)] == count, 'native target count')
    return epochs, denied, direction


def verify_audit(audit, pins, pack):
    need(audit['schema'] == 'hia.public-f0.arm-cycle.audit.v1' and audit['catalog'] == CATALOG,
         'audit scope')
    need(audit['direct'] == {k: list(pins[k][:2]) for k in DIRECT}, 'compiler inventory')
    need(audit['approver'] == list(pins['approver'][:2]), 'trusted authority')
    expected = {k: pins[k][0] for k in ('program8', 'wire_map', 'arm_map')}
    need(audit['generations'] == [expected]*3 and audit['seed_image'] == expected['program8'],
         'compiler generations')
    need(audit['permutations'] == {'wire_map': 6, 'arm_map': 24}, 'physical layouts')
    for index, role in enumerate(('wire_map', 'arm_map')):
        words = re.findall(r'^  digest'+str(index)+r'_[0-3]:u64 = const\(\) \{"value":(\d+)\}$', pack, re.M)
        need(struct.pack('<4Q', *map(int, words)).hex() == audit['approvals'][role], 'layout pin')
        need(len(set(audit['layouts'][role])) == 2, 'sorted requests')
    need(audit['refusals'] == {'approver': 72, 'finish8': 16, 'arm_pack': 60, 'program8': 24,
                                'arm_map': 77, 'wire_map': 77}, 'independent refusals')
    need(audit['target_corpus'] == FRONT and audit['pairs'] == 19456 and not audit['hardware']
         and audit['emulated_write_sizes'] == [256, 255], 'bounded execution')
    cases = audit['target_hashes']
    need(len(cases) == 76 and all(len(row) == 3 and all(re.fullmatch('[0-9a-f]{64}', h) for h in row)
                                for row in cases.values()), 'target hashes')
    for name in pins:
        if name.startswith('example_'):
            key = name[8:]
            need(cases[key][:2] == [pins['wire_'+key][0], pins['a64_'+key][0]], 'target bytes')
    for slot in ('arm_graph', 'arm_lower', 'arm_emit', 'arm_pack_raw'):
        need(pins[slot][2] == 'DATA', 'component activation')


def reverse_trace(forward, delta, jobs):
    # Only requests with multiple distinct inputs can differ. Rebuild the complete
    # second transcript, then compare it with the independently captured commitment.
    expected = {f'{i:03d}' for i, row in enumerate(jobs, 1) if len(row[2]) > 1}
    need(len(expected) == 106 and delta.keys() == expected, 'layout coverage')
    lines = []
    for line in forward.decode('ascii').splitlines():
        head, old = line.rsplit(' ', 1)
        seq = head[:3]
        if seq in delta:
            need(old != delta[seq] and re.fullmatch('[0-9a-f]{64}', delta[seq]), 'layout unchanged')
            line = head+' '+delta[seq]
        lines.append(line)
    raw = ('\n'.join(lines)+'\n').encode('ascii')
    need(digest(raw) == REVERSE, 'reverse trace')
    return raw


def verify_sources(root, rows):
    base = root/'experiments/hia_worker_public_f0'
    for name, h in UPSTREAM.items():
        need(digest((base/name).read_bytes()) == h, 'upstream '+name)
    guardian(base/'byte_guardian/guardian.hepta')
    count = 0
    for key, path, h, role, size in rows:
        if role == 'SOURCE' and not path.startswith('@'):
            data = (root/path).read_bytes()
            need((digest(data), len(data)) == (h, int(size)), 'stale upstream source '+key)
            count += 1
    need(count == 78, 'upstream source coverage')


def report(root=None):
    rows, pins = catalog()
    if root is not None:
        verify_sources(root, rows)
    for key, path, h, role, size in rows:
        if role == 'SOURCE' and path.startswith('@'):
            data = (HERE/path[1:]).read_bytes()
            need((digest(data), len(data)) == (h, int(size)), 'modified source '+key)
    for name, pin in LOCAL.items():
        need(digest((HERE/name).read_bytes()) == pin, 'modified file '+name)
    jobs = plan((HERE/'jobs.hepta').read_text(), pins)
    trace = (HERE/'trace.txt').read_bytes()
    need(digest(trace) == FORWARD, 'trace')
    raw = (HERE/'audit.json').read_bytes()
    audit = json.loads(raw)
    verify_audit(audit, pins, (HERE/'pack.hepta').read_text())
    epochs, denied, direction = verify_trace(trace, pins, jobs, audit['layouts'])
    need(direction == 0, 'trace direction')
    delta = json.loads((HERE/'reverse.json').read_bytes())
    reverse = reverse_trace(trace, delta, jobs)
    need(verify_trace(reverse, pins, jobs, audit['layouts']) == (epochs, denied, 1), 'reverse results')
    return {'schema': 'hia.public-f0.arm-cycle.v1', 'status': 'PASS', 'host': 'linux-x86_64',
            'target': 'linux-aarch64', 'manifest': CATALOG, 'trace': {'forward': FORWARD, 'reverse': REVERSE},
            'audit': digest(raw), 'compiler_steps': epochs, 'compiler': pins['program8'][:2],
            'reissued': {k: pins[k][:2] for k in DIRECT}, 'stage_order': list(STAGES),
            'arm_stage_order': list(ARM), 'steps_per_layout': len(jobs), 'native_refusals': denied,
            'changed_requests': len(delta), 'preflight_refusals': 12, 'successor_generations': 3, 'approval_before_pack': True,
            'wire_map': pins['wire_map'][:2], 'arm_map': pins['arm_map'][:2],
            'packer_approvals': audit['approvals'], 'all_layouts': audit['permutations'],
            'inside_replay_sources': 29, 'audit_sources': 76, 'emulated_input_pairs': audit['pairs'],
            'audit_refusals': audit['refusals'], 'trusted_guardian': pins['approver'][:2],
            'replay_python': False, 'c_transport': True, 'system_linker_for_hia': False,
            'target_hardware': False, 'whole_language': False, 'release_qualified': False,
            'automatic_execution': False}


if __name__ == '__main__':
    if len(sys.argv) > 2:
        raise SystemExit(2)
    print(json.dumps(report(Path(sys.argv[1]) if len(sys.argv) == 2 else None), indent=2, sort_keys=True))
