"""Check retained summaries against controller receipts. This does not replay private traces."""
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
CONTROL = HERE.parent / 'hia_direct_controller'
HEADS = {'first': '5f54fe973bca0b930ede38935097729a08a4f26d',
         'second': '780d89b6dd175fb9fbec183119b9fe23742c4c0b',
         'third': 'ed420bcb02e64655a74f8b9b7da2a14124d73dc7',
         'fourth': 'b02a624f1e3d387968b826433644f0ba6c47061b'}
IMAGE = 'b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
CHANGED = '3a4d38c179862df59622fe05f3a0ace6ed10be037e8a61798ea67b835d11fb83'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_bytes())


def audit():
    reference = load(CONTROL / 'install-40f.json')
    trace = load(CONTROL / 'trace-40f.json')
    evidence = []
    for label, head in HEADS.items():
        row = load(HERE / (label + '.json'))
        need(row['head'] == head, label)
        cold, receipt, census = (row[k] for k in ('cold', 'receipt', 'trace'))
        need(cold['status'] == 'COLD_SELFHOST_REPLAY_PASS' and len(cold['checks']) == 11
             and all(v is True for v in cold['checks'].values()), 'cold checks')
        need(cold['qualification_wall_limit_seconds'] == 180
             and 0 < cold['wall_elapsed_ns'] <= 180_000_000_000, 'time')
        need(cold['generation_sha256'] == [IMAGE] * 3 and
             cold['modified_generation_sha256'][0] not in (IMAGE, CHANGED) and
             cold['modified_generation_sha256'][1:] == [CHANGED] * 2, 'fixed points')
        need(set(trace) == set(census) and all(trace[k] == census[k] for k in trace if k != 'private_trace'),
             'traced execution and artifact pins')
        need(set(reference) == set(receipt) and all(reference[k] == receipt[k] for k in reference
             if k not in ('seconds', 'sha256')), 'package, installer, tools and negative controls')
        for name in ('install_driver', 'install_refusals_driver', 'inventory', 'original',
                     'service', 'stateful_driver', 'stdio_driver'):
            need(receipt['sha256'][name] == reference['sha256'][name], name)
        for pin in [*receipt['sha256'].values(), census['private_trace'], cold['nested_report_sha256']]:
            need(re.fullmatch('[0-9a-f]{64}', pin), 'digest form')
        for name, path in [('service', 'service.json'), ('suite', 'stdio.json'),
                           ('schema', 'schema-40f.json'), ('log', 'combined.log')]:
            need(sha256((CONTROL / path).read_bytes()).hexdigest() == census[name], name)
        need(len(receipt['refused']) == 36 and len(receipt['roles']) == 19 and
             receipt['package'] == census['package'], 'installed release')
        evidence.append((cold, receipt, census))
    a, _, c = evidence[0]
    for d, _, _ in evidence[1:]:
        need(a['checks'] == d['checks'] and a['modified_generation_sha256'] == d['modified_generation_sha256']
             and a['seed_sha256'] == d['seed_sha256'] and a['profile'] == d['profile'], 'cold identities')
    need(len({row[0]['nested_report_sha256'] for row in evidence}) == len(HEADS)
         and len({row[1]['sha256']['installation'] for row in evidence}) == len(HEADS)
         and len({row[2]['private_trace'] for row in evidence}) == len(HEADS), 'distinct observations')
    return {'summaries': len(HEADS), 'package': c['package'], 'cold_checks_each': 11,
            'attempts_each': c['total_attempts'], 'raw_trace_replayed': False}


if __name__ == '__main__':
    print(json.dumps(audit(), sort_keys=True))
