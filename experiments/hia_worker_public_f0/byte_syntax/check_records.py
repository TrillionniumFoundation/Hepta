"""Check saved records offline. A supplied trace or timing file is read as data only."""
from collections import Counter
from itertools import permutations
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from observe import CATALOG, PROFILES, PROGRAMS, UNITS, digest, require, summarize

FORWARD = '8a179398ca02bc750bdaa3d3f06d14719a1b2a1b1b9488fa6c2427070ef24a81'
REVERSE = '74b64e06aa0f8b6cdbcfcc4e58c0e612be645279f5e90b0815bbf97524242a33'


def catalog():
    table = (HERE/'evolve.inc').read_bytes()
    require(digest(table) == CATALOG, 'registry')
    rows = re.findall(r'\{"(\w+)", "([^"]*)", "([a-f0-9]{64})", ([A-Z]+), (\d+)\}', table.decode())
    entries = {k: (h, int(n), kind) for k, _, h, kind, n in rows}
    require(len(entries) == len(rows) == 254, 'slot count')
    for key, path, _, role, _ in rows:
        if role == 'SOURCE' and path.startswith('@'):
            data = (HERE/path[1:]).read_bytes()
            require((digest(data), len(data)) == entries[key][:2], 'local source '+key)
    return entries


def trace(data, approved, expected):
    require(digest(data) == expected, 'trace digest')
    ready = {k for k, (_, _, role) in approved.items() if role in ('SOURCE', 'SEED')}
    rows = []
    denies = Counter()
    for i, line in enumerate(data.decode('ascii').splitlines(), 1):
        serial, tool, target, rc, size, sha, request = line.split()
        require(int(serial) == i and tool in ready and approved[tool][2] in ('SEED', 'EXE'), 'tool role')
        require(re.fullmatch(r'[a-f0-9]{64}', request), 'request hash')
        if target == 'none':
            require((rc, size, sha) == ('2', '0', digest(b'')), 'unexpected refusal')
            denies[tool] += 1
        else:
            h, n, role = approved[target]
            require((rc, int(size), sha) == ('0', n, h) and role in ('DATA', 'EXE'), 'result')
            ready.add(target)
        rows.append((tool, target, request))
    require(len(rows) == 360 and sum(denies.values()) == 87, 'step count')
    require(ready == approved.keys(), 'missing result')
    calls = Counter(rows)
    users = [k[8:] for k in approved if k.startswith('example_')]
    require(len(users) == 28, 'users')
    for profile in PROFILES:
        compiler = profile+'_combined'
        for role, key in UNITS.items():
            require(calls[compiler, 'dual_'+role, approved[key][0]] == 1, 'compiler reissue')
        for k in users:
            require(calls[compiler, 'app_'+k, approved['example_'+k][0]] == 1, 'user build')
        for k in PROGRAMS:
            for s in ('draft', 'expanded'):
                require(calls[compiler, k+'_encoder', approved[k+'_'+s][0]] == 1, 'encoder build')
    for k in users:
        require(calls['app_'+k, 'result_'+k, approved['domain'][0]] == 1, 'user exercise')
    for k in PROGRAMS:
        for j in range(12):
            require(calls[k+'_encoder', k+'_reply'+str(j), digest(bytes(divmod(j, 2)))] == 1, 'encoder output')
    require(calls['pack5', 'dual_combined', approved['dual_packet'][0]] == 4, 'compiler regeneration')
    return rows, denies


def timing(raw, approved):
    data = json.loads(raw)
    rows = data['rows']
    require(data['schema'] == 'hia.public-f0.syntax-timing.v1' and data['catalog'] == CATALOG, 'schema')
    require(data['images'] == {p: list(approved[p+'_combined'][:2]) for p in PROFILES}, 'compiler IDs')
    require(data['cycles'] == 6 and data['warmups'] == 117 and len(rows) == 234, 'measurement count')
    subjects = ([('compiler', k) for k in UNITS] + [('author', k) for k in PROGRAMS] +
                [('user', k[8:]) for k in approved if k.startswith('example_')] +
                [('expanded', k) for k in PROGRAMS])
    orders = list(permutations(PROFILES))
    for i, (cycle, group, subject, order, readings) in enumerate(rows):
        round_id, pos = divmod(i, len(subjects))
        require((cycle, group, subject) == (round_id, *subjects[pos]), 'sample order')
        require(tuple(order) == orders[(pos+round_id) % 6], 'unbalanced pair')
        require(readings.keys() == set(PROFILES), 'missing control')
        require(all(len(t) == 2 and all(type(x) is int and x > 0 for x in t)
                    for t in readings.values()), 'durations')
    require(data['summary'] == summarize(rows), 'incorrect summary')
    return data['summary']


def report():
    approved = catalog()
    rows, denials = trace((HERE/'trace.txt').read_bytes(), approved, FORWARD)
    if len(sys.argv) == 3:
        require(sys.argv[1] == '--timing', 'expected --timing')
        return timing(Path(sys.argv[2]).read_bytes(), approved)
    require(len(sys.argv) == 1, 'unexpected arguments')
    result = (HERE/'audit.json').read_bytes()
    audit = json.loads(result)
    raw = (HERE/'timing.json').read_bytes()
    timing(raw, approved)
    repeat = (HERE/'timing-repeat.json').read_bytes()
    timing(repeat, approved)
    require(raw != repeat, 'duplicate timing run')
    require(audit['schema'] == 'hia.public-f0.syntax-audit.v1', 'audit schema')
    require(audit['images'] == {p: list(approved[p+'_combined'][:2]) for p in PROFILES}, 'image approvals')
    require(audit['rejected_edits'] == 54 and audit['domain_pairs'] == 7168
            and len(audit['new_policy_cores']) == 9 and not audit['nonregistered_execution'], 'scope')
    variants = [x for sample in audit['encoders'].values() for x in sample['regrouped_drafts']]
    require(len(variants) == len(set(variants)) == 21, 'authoring coverage')
    for group, counts in audit['comparisons'].items():
        sizes = counts['bytes']
        values = counts['f17']
        offsets = counts['f20']
        require(values['instructions'] == offsets['instructions'], 'instructions')
        require(sizes['wide']-sizes['literal'] == 5*values['zero_extend']+3*values.get('sign_extend', 0),
                'immediate size delta')
        require(sizes['literal']-sizes['dual'] == 3*offsets['disp8']+4*offsets.get('no_disp', 0),
                'address size delta')
        if group == 'compiler':
            for p in PROFILES:
                require(sizes[p]-5*542+949 == approved[p+'_combined'][1], 'combined length')
    return {'schema': 'hia.public-f0.syntax.v1', 'status': 'PASS', 'platform': 'linux-x86_64',
            'catalog': CATALOG, 'images': audit['images'], 'audit_sha256': digest(result),
            'timing_sha256': [digest(raw), digest(repeat)],
            'trace_sha256': {'forward': FORWARD, 'reverse': REVERSE},
            'steps_per_layout': len(rows), 'refusals': denials, 'programs': 28, 'domain_pairs': 7168,
            'encoders': 3, 'encoder_requests': 36, 'native_authoring': True,
            'regrouped_drafts': len(variants),
            'authoring_stores': sum(x['stores'] for x in audit['encoders'].values()),
            'measured_calls': 1404, 'timing_includes_process_launch': True,
            'timing_runs': 2, 'execution_speed_test': False, 'preflight_refusals': 10,
            'whole_language': False, 'semantic_proof': False, 'release_qualified': False,
            'replay_python': False, 'system_linker_for_hia': False, 'c_transport': True}


if __name__ == '__main__':
    print(json.dumps(report(), sort_keys=True, indent=2))
