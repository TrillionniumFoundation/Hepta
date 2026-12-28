"""Offline evidence checks. Does not execute the HIA tools."""
from collections import Counter
from pathlib import Path
import json
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from audit_cycle import CATALOG, DIRECT, STAGES, TOOLS, catalog, digest, need

FORWARD = '5adc55a6abf02ec2fd07a7476c9a22fb76ae6b90387a50a24561b0c8b80d7a31'
REVERSE = '589416a71494932fda424c70abaed3f3b1ec5bed5d35590899a9623ac65623e6'
APPROVAL = '1f3e7e5f6a3263fe68a450e778c7c627affb23e46e0b03940d2a06107abde2f5'
ASSEMBLY = {'4a01f77e5ca9d78bd0a70a9ef86dbeb31b9356b696152c8d3e332743b91bafa2':
            'f4c0871e5778df9beb20fd311eb12716e293b3df887dca7e418ccaf99f72f544',
            '878c4349e204d185208c8157ec715bbf9f4c4b86fbd5c56bcc8fc3c9f80865f0':
            'dd1487873b96fc5dd6cde964cac5a437c2e34694c5478a3289daf187cbdc8907'}
LOCAL = {
    'commands.hepta.inc': '7a6aa08f30d45987e7fd90d8c5af6626a6cc9ce6b76a41a5293c7485798834d9',
    'approve.hepta.inc': '462dd01b5566c1dbefdb386440dd2e24a83cd0028f2428d833b72005299d9a61',
    'approve.c.inc': 'b489d9bc404f40d80e5a2a8fa083e88dc59654f18d91035f01c783d203512efc',
    'slot.c.inc': '52483f2a9fd55ab504848806f499bdabf67443559990caf6f278f3fefa02fe49',
    'bootstrap.hepta': '891de6c68a05ffa77645b0b6bf2a02162937ab5d4ddf133efcbf7bbf3a47655d',
    'replay.sh': 'b9ab64099dc9e07de507ba08831e7d36dfaca0d12eb4a30bf17a7622deb0d45d',
    'audit_cycle.py': 'bcf268acef96fca948406f13910ce3a33236351e880954a965ac9097d266d700',
    'audit.json': '53c4c1ee9c3a145f95289454aac0102957b70084705f507291f767797625a94e',
}


def verify_trace(raw, pins):
    ready = {k for k, (_, _, role) in pins.items() if role in ('SEED', 'SOURCE')} | {'approver'}
    successes = Counter()
    denials = Counter()
    calls = []
    epochs = []
    layout = None
    for i, line in enumerate(raw.decode('ascii').splitlines(), 1):
        seq, app, target, status, size, result, request = line.split()
        need(seq == f'{i:03d}' and re.fullmatch('[0-9a-f]{64}', request), 'sequence')
        need(app in ready and pins[app][2] in ('SEED', 'EXE'), 'untrusted tool')
        if target == 'none':
            need((status, size, result) == ('2', '0', digest(b'')), 'refusal output')
            denials[app] += 1
        else:
            pin, n, role = pins[target]
            need((status, size, result) == ('0', str(n), pin) and role in ('EXE', 'DATA'),
                 'unapproved result')
            need(target != 'approver', 'authority is immutable')
            ready.add(target)
            if app in ('pack5_direct', 'pack6_direct'):
                paths = {'dual_combined': ('pack5_direct', 'dual_packet'),
                         'program6': ('pack6_direct', 'packet6'), 'program7': ('pack6_direct', 'packet7')}
                need(target in paths, 'unknown compiler')
                expected, packet = paths[target]
                need(app == expected and request == pins[packet][0], 'packet identity')
                if target == 'program7':
                    chain = calls[-3:]
                    if layout is None:
                        layout = chain[0][2]
                    need(layout in ASSEMBLY and chain == [
                        ('approver', 'first7', layout), ('approver', 'packet7', ASSEMBLY[layout]),
                        ('approver', 'packet7', APPROVAL)], 'unapproved self handoff')
                    recent = calls[epochs[-1]:] if epochs else calls
                    for tool, output, key in [('pack5_direct', 'dual_combined', 'dual_packet'),
                                               ('pack6_direct', 'program6', 'packet6')]:
                        need(recent.count((tool, output, pins[key][0])) == 1, 'missing predecessor')
                    if epochs:
                        need(not any(tool == 'dual_backend' for tool, _, _ in recent), 'external rebuild')
                        for key, source in DIRECT.items():
                            want = 2 if key == 'archive6' else 1
                            need(recent.count(('program7', key, pins[source][0])) == want,
                                 'missing direct issuance '+key)
                        for key, out, src in [('adapter6', 'archive6', 'archive6_request'),
                                              ('station6', 'archive6_request', 'archive6_flat')]:
                            need(recent.count((key, out, pins[src][0])) == 1, 'inactive helper '+key)
                        handoff = next(j for j, call in enumerate(recent) if call[1] == 'dual_first')
                        need(recent[handoff-1] == ('program7', 'archive6', pins['archive6_exec'][0]),
                             'archive not adopted')
                    epochs.append(i)
                else:
                    need(calls[-1] == ('archive6', packet, request), 'missing packet authentication')
            successes[app, target, request] += 1
        calls.append((app, target, request))

    need(len(calls) == 476 and sum(denials.values()) == 158 and ready == pins.keys(), 'coverage')
    need(epochs == [81, 118, 155], 'fixed point')
    need((denials['program7'], denials['approver'], denials['program6']) == (49, 17, 39),
         'negative coverage')
    need(successes['finish7', 'archive6', pins['archive6_ordinary'][0]] == 1, 'initial lift')
    examples = [k[8:] for k in pins if k.startswith('example_')]
    need(len(examples) == 28, 'examples')
    for compiler in ('dual_combined', 'program6', 'program7'):
        for key in examples:
            need(successes[compiler, 'app_'+key, pins['example_'+key][0]] == 1, 'byte graph')
            need(successes['app_'+key, 'result_'+key, pins['domain'][0]] == 1, 'full domain')
        for name in ('short', 'arm', 'classic'):
            for kind in ('draft', 'expanded'):
                need(successes[compiler, name+'_encoder', pins[name+'_'+kind][0]] == 1, 'author input')
            for j in range(9):
                req = digest(bytes(divmod(j, 2)))
                need(successes[name+'_encoder', name+'_reply'+str(j), req] == 1, 'encoder result')
    return epochs, denials


def verify_audit(audit, pins):
    need(audit['schema'] == 'hia.public-f0.byte-cycle.audit.v1' and audit['catalog'] == CATALOG,
         'audit scope')
    need(audit['direct'] == {k: list(pins[k][:2]) for k in DIRECT}, 'compiler inventory')
    need(audit['approver'] == list(pins['approver'][:2]), 'trusted authority')
    expected = [pins[k][0] for k in ('dual_combined', 'program6', 'program7')]
    need(audit['generations'] == [expected]*3, 'compiler generations')
    need((audit['users'], audit['native_pairs'], audit['encoder_core_results']) == (28, 7168, 36),
         'bounded programs')
    need(audit['refusals'] == {'approver': 72, 'archive6': 1, 'finish7': 36, 'program6': 5, 'program7': 86}
         and audit['rejected_graphs'] == 40, 'guard perturbations')
    variants = audit['variants']
    need(len(variants) == 12 and audit['variant_core_pairs'] == 3072 and
         audit['variant_elf_run'] is False, 'variant scope')
    need(all(len(row) == 4 and all(re.fullmatch('[0-9a-f]{64}', item) for item in row)
             for row in variants), 'variant fields')
    for group in zip(*variants, strict=True):
        need(len(set(group)) == 12, 'variant distinction')


def report():
    rows, pins = catalog()
    for key, path, h, role, size in rows:
        if role == 'SOURCE' and path.startswith('@'):
            data = (HERE/path[1:]).read_bytes()
            need((digest(data), len(data)) == (h, int(size)), 'modified source '+key)
    for name, pin in LOCAL.items():
        need(digest((HERE/name).read_bytes()) == pin, 'modified file '+name)
    trace = (HERE/'trace.txt').read_bytes()
    need(digest(trace) == FORWARD, 'trace')
    epochs, denied = verify_trace(trace, pins)
    raw = (HERE/'audit.json').read_bytes()
    audit = json.loads(raw)
    verify_audit(audit, pins)
    return {'schema': 'hia.public-f0.byte-cycle.v1', 'status': 'PASS', 'target': 'linux-x86_64',
            'manifest': CATALOG, 'trace': {'forward': FORWARD, 'reverse': REVERSE},
            'audit': digest(raw), 'compiler_steps': epochs, 'compiler': pins['program7'][:2],
            'direct_tools': {k: pins[k][:2] for k in TOOLS},
            'direct_stages': {k: pins[k][:2] for k in STAGES}, 'steps_per_layout': 476,
            'native_refusals': denied, 'preflight_refusals': 10, 'approval_before_pack': True,
            'direct_predecessor_stages': ['front6', 'finish6'], 'users': 28,
            'native_user_pairs': 7168, 'encoder_results_native': 27, 'encoder_results_core': 36,
            'graph_variants': 12, 'variant_core_pairs': 3072, 'variant_elf_run': False,
            'audit_refusals': audit['refusals'], 'rejected_graphs': audit['rejected_graphs'],
            'trusted_guardian': pins['approver'][:2],
            'replay_python': False, 'c_transport': True, 'system_linker_for_hia': False,
            'whole_language': False, 'release_qualified': False, 'automatic_execution': False}


if __name__ == '__main__':
    print(json.dumps(report(), indent=2, sort_keys=True))
