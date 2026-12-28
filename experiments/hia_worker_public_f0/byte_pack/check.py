"""Offline verification of identity, handoff, coverage, and guard ordering."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from audit_pack import CATALOG, STAGES, TOOLS, catalog, digest, need

FORWARD = 'd6c44ecea1e1481e467a839946b7e561c532752ad9c90d5fb7159de769ab9566'
REVERSE = '289aaa8735c6de3fcdb8893b17fd47446959351f0d45d99eefd062bdfa65324d'


def verify_trace(raw, pins):
    ready = {key for key, (_, _, role) in pins.items() if role in ('SOURCE', 'SEED')}
    refusals = Counter()
    success = Counter()
    calls = []
    epochs = []
    for idx, line in enumerate(raw.decode('ascii').splitlines(), 1):
        seq, tool, result, rc, length, produced, incoming = line.split()
        need(seq == f'{idx:03d}' and re.fullmatch('[0-9a-f]{64}', incoming), 'record order or hash')
        need(tool in ready and pins[tool][2] in ('SEED', 'EXE'), 'unapproved executable')
        if result == 'none':
            need((rc, length, produced) == ('2', '0', digest(b'')), 'refusal leaked data')
            refusals[tool] += 1
        else:
            pin, size, role = pins[result]
            need((rc, length, produced) == ('0', str(size), pin) and role in ('DATA', 'EXE'),
                 'unexpected result')
            ready.add(result)
            if tool in ('pack5_direct', 'pack6_direct'):
                key, output = (('dual_packet', 'dual_combined') if tool == 'pack5_direct'
                               else ('packet6', 'program6'))
                need(result == output and incoming == pins[key][0], 'unexpected frame')
                need(calls[-1] == ('archive6', key, incoming), 'missing full frame identity check')
                if tool == 'pack6_direct':
                    recent = Counter(calls[epochs[-1]:]) if epochs else Counter(calls)
                    if epochs:
                        for name, source in STAGES.items():
                            need(recent['program6', name, pins[source][0]] == 1, 'stale '+name)
                        for name in TOOLS:
                            need(recent['program6', name+'_direct', pins[name+'_exec'][0]] == 1,
                                 'stale helper '+name)
                    need(recent['dual_backend', 'archive6_flat', pins['archive6_src'][0]] == 1,
                         'stale archive body')
                    need(recent['adapter6', 'archive6', pins['archive6_request'][0]] == 1,
                         'stale archive')
                    need(recent['pack5_direct', 'dual_combined', pins['dual_packet'][0]] == 1,
                         'legacy reconstruction missing')
                    epochs.append(idx)
            success[tool, result, incoming] += 1
        calls.append((tool, result, incoming))
    need(len(calls) == 347 and sum(refusals.values()) == 82 and ready == pins.keys(), 'coverage')
    need(len(epochs) == 3, 'missing successor')
    for key in TOOLS:
        need(success['finish6', key+'_direct', pins[key+'_ordinary'][0]] == 1, 'initial tool')
        need(('finish6', 'none', pins[key+'_changed'][0]) in calls, 'unverified damaged body')
    for key in ('pack5_direct', 'pack6_direct'):
        need(refusals[key] == 2, 'shape test')
    examples = [key[8:] for key in pins if key.startswith('example_')]
    need(len(examples) == 28, 'program list')
    for k in examples:
        for compiler in ('dual_combined', 'program6'):
            need(success[compiler, 'app_'+k, pins['example_'+k][0]] == 1, 'missing user program')
        need(success['app_'+k, 'result_'+k, pins['domain'][0]] == 1, 'program domain')
    for name in ('short', 'arm', 'classic'):
        for compiler in ('dual_combined', 'program6'):
            for kind in ('draft', 'expanded'):
                source = pins[name+'_'+kind][0]
                need(success[compiler, name+'_encoder', source] == 1, 'missing syntax coverage')
        for i in range(12):
            request = digest(bytes(divmod(i, 2)))
            need(success[name+'_encoder', name+'_reply'+str(i), request] == 1, 'encoder exercise')
    return epochs, refusals


def report():
    rows, pins = catalog()
    for key, path, h, role, n in rows:
        if role == 'SOURCE' and path.startswith('@'):
            data = (HERE/path[1:]).read_bytes()
            need((digest(data), len(data)) == (h, int(n)), 'local source '+key)
    raw = (HERE/'trace.txt').read_bytes()
    need(digest(raw) == FORWARD, 'trace identity')
    epochs, refused = verify_trace(raw, pins)
    result = (HERE/'audit.json').read_bytes()
    audit = json.loads(result)
    need(audit['catalog'] == CATALOG and not audit['direct_archive6'], 'audit scope')
    five, six = pins['dual_combined'][:2], pins['program6'][:2]
    need(audit['generations'] == [[five[0], six[0]]]*3, 'independent replay')
    for key in STAGES:
        need(audit['components'][key] == list(pins[key][:2]), 'stage identity')
    for key in TOOLS:
        need(audit['tools'][key]['large'] == list(pins[key+'_direct'][:2]), 'packer identity')
        need(audit['tools'][key]['standard'] == list(pins[key+'_ordinary'][:2]), 'preimage')
    need(audit['standalone_archive6'] == list(pins['archive6'][:2]), 'archive identity')
    need(audit['refusals']['archive6'] == 12, 'whole frame rejections')
    return {'schema': 'hia.public-f0.byte-pack.v1', 'status': 'PASS', 'target': 'linux-x86_64',
            'catalog_sha256': CATALOG, 'trace_sha256': {'forward': FORWARD, 'reverse': REVERSE},
            'audit_sha256': digest(result), 'compiler': six, 'previous_compiler': five,
            'compiler_steps': epochs, 'direct_tools': {k: pins[k+'_direct'][:2] for k in TOOLS},
            'standalone_helpers': ['archive6', 'adapter6', 'station6'],
            'steps_per_layout': 347, 'native_refusals': refused, 'preflight_refusals': 12,
            'approval_before_pack': True, 'standalone_packer_authenticates_payload': False,
            'users': 28, 'input_output_pairs': 7168, 'encoders': 3, 'encoder_results': 36,
            'replay_python': False, 'system_linker_for_hia': False, 'c_transport': True,
            'whole_language': False, 'release_qualified': False, 'automatic_execution': False}


if __name__ == '__main__':
    print(json.dumps(report(), indent=2, sort_keys=True))
