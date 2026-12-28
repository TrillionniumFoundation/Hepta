"""Reconcile client transcripts and the private Worker ledger without dispatch."""
from copy import deepcopy
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from client import (INSTALLATION, PIN, Hold, check_owner, digest, matches,
                    replay, require, save, wire)


def expected_ledger(rows):
    charges = []
    mutations = {}
    for row in rows[1:]:
        req = json.loads(row['stdin'])
        out = json.loads(row['stdout'])['response']
        tool, args = req['tool'], req['arguments']
        owner = digest(wire({'tool': tool, 'arguments': args,
                             'current_v9_module_backend': INSTALLATION['backend_sha256']}))
        require(out['request_id'] == 'r-' + owner, 'request owner')
        if 'request_key' in args:
            key = digest(wire({'tool': tool, 'key': args['request_key']}))
            durable = [key, owner, tool, digest(wire(out))]
            if key in mutations:
                require(durable == mutations[key] and tool == 'hia_emit', 'unplanned replay')
                continue
            mutations[key] = durable
        charges.append([tool, out['request_id']])
    return {'requests': len(mutations), 'requests_sha256': digest(wire(sorted(mutations.values()))),
            'costs': len(charges), 'costs_sha256': digest(wire(charges))}


def modified(row, raw):
    row['stdout'] = wire(raw).decode() + '\n'
    n = len(row['stdout'].encode())
    row['terminal']['log_bytes']['stdout'] = {'stored': n, 'seen': n}


def mutations(rows, inputs):
    # Use the actual retained envelopes and exercise replay only.
    outcomes = []

    def reject(label, perturb):
        altered = deepcopy(rows)
        changed = deepcopy(inputs)
        perturb(altered, changed)
        try:
            replay(altered, changed)
        except Hold:
            outcomes.append(label)
        else:
            raise AssertionError('accepted change: ' + label)

    def packet(label, i, perturb):
        def alter(q, _):
            item = json.loads(q[i]['stdout'])
            perturb(item)
            modified(q[i], item)
        reject(label, alter)

    reject('duplicate_job', lambda q, _: q[2].update(
        owner=q[1]['owner'], terminal=dict(q[2]['terminal'], job_id=q[1]['owner']['id'])))
    reject('unbound_job', lambda q, _: q[1]['terminal'].update(job_id='wrong'))
    reject('request_owner', lambda q, _: q[1]['owner'].update(request_digest='unknown'))
    for field in ('output_durable', 'output_complete', 'terminal_publication_confirmed'):
        reject(field, lambda q, _: q[1]['terminal'].update({field: False}))
    reject('cancelled', lambda q, _: q[1]['terminal'].update(cancelled=True))
    reject('truncation', lambda q, _: q[1]['terminal']['log_truncated'].update(stdout=True))
    reject('bytes', lambda q, _: q[1]['terminal']['log_bytes']['stdout'].update(stored=0))
    reject('stderr', lambda q, _: q[1]['terminal']['log_bytes']['stderr'].update(seen=1))
    reject('input_bytes', lambda q, _: q[1].update(stdin=q[1]['stdin'] + ' '))
    reject('profile_root', lambda _, x: x.update(state_root=x['state_root'] + '-other'))
    reject('workload', lambda _, x: x.update(workload='e30='))
    reject('word_program', lambda _, x: x.update(word='e30='))
    for field in ('request_sha256', 'profile_sha256', *INSTALLATION):
        packet(field, 1, lambda p: p.update({field: '0'*64}))
    packet('incomplete', 1, lambda p: p.update(complete=False))
    packet('rejected', 1, lambda p: p['response'].update(status='rejected'))
    packet('page_content', 2, lambda p: p['response']['result'].update(content='{}'))
    packet('page_reference', 2, lambda p: p['response']['result']['artifact'].update(sha256='0'*64))
    last_emit = max(i for i, q in enumerate(rows[1:], 1) if json.loads(q['stdin'])['tool'] == 'hia_emit')
    packet('keyed_response', last_emit, lambda p: p['response'].update(request_id='other'))
    first_verify = next(i for i, q in enumerate(rows[1:], 1) if json.loads(q['stdin'])['tool'] == 'hia_verify')
    packet('proof', first_verify, lambda p: p['response']['result']['checks'][0].update(status='unknown'))
    reject('trailing_job', lambda q, _: q.append(q[1]))
    return outcomes


def verify(root, evidence):
    require(matches(json.loads((root/'selected.json').read_bytes()), PIN), 'selected source')
    inputs = json.loads((root/'inputs.json').read_bytes())
    names = sorted(root.glob('row-*.json'))
    require(1 < len(names) <= 65 and len(names) == len(evidence['controller']), 'record count')
    rows = [json.loads((root / ('row-%02d.json' % n)).read_bytes()) for n in range(len(names))]
    runs = evidence['controller']
    require(len(evidence['producer']) == len(rows), 'producer metadata')
    jobs = set()
    terminals = []
    for n, (production, client, row) in enumerate(zip(evidence['producer'], runs, rows)):
        result = (root / ('next-%02d.raw' % n)).read_bytes()
        require(replay(rows[:n+1], inputs) == result, 'prefix')
        check_owner(row, jobs)
        require(matches({key: production[key] for key in ('owner', 'terminal')},
                        {key: row[key] for key in ('owner', 'terminal')}), 'producer terminal')
        check_owner(dict(client, stdout=result.decode()), jobs)
        for job in (production, client):
            require(type(job['created_unix_ms']) is int and
                    job['terminal']['at_unix_ms'] >= job['created_unix_ms'], 'job time')
            terminals.append(job['terminal']['at_unix_ms'] - job['created_unix_ms'])
    summary = json.loads(replay(rows, inputs))
    require(summary['schema'] == 'hepta.audit.hia-managed-word-replay.v1', 'unfinished')
    first_emit = summary['tools'].index('hia_emit') + 1
    observed = evidence['reobserved']
    require(matches(observed, rows[first_emit]), 'original emit changed')
    require(len(jobs) == len(rows) * 2, 'unique jobs')
    expected = expected_ledger(rows)
    ledger = evidence['ledger']
    for key, val in expected.items():
        require(matches(ledger[key], val), 'ledger ' + key)
    source = Path(__file__).with_name('client.py').read_bytes()
    require(digest(source) == evidence['source_sha256'], 'observer source')
    return dict(summary,
                controller_jobs=len(runs), unique_jobs=len(jobs),
                producer_stdin_bytes=sum(len(q['stdin'].encode()) for q in rows),
                producer_stdout_bytes=sum(len(q['stdout'].encode()) for q in rows),
                controller=evidence['controller_platform'], ledger=ledger,
                original_job_reread=True, metadata_sha256=digest(wire(evidence)),
                max_job_elapsed_ms=max(terminals), observer_sha256=digest(source),
                controls=mutations(rows, inputs))


if __name__ == '__main__':
    root = Path.cwd()
    if sys.argv[1:] == ['--seal']:
        os.umask(0o077)
        require((root.stat().st_mode & 0o777) == 0o700 and root.stat().st_uid == os.getuid(),
                'private workspace')
        evidence = json.load(sys.stdin)
        checked = verify(root, evidence)
        save(root/'evidence.json', wire(evidence))
        save(root/'checked.json', wire(checked) + b'\n')
    elif sys.argv[1:] == ['--check']:
        checked = verify(root, json.loads((root/'evidence.json').read_bytes()))
        require(wire(checked) + b'\n' == (root/'checked.json').read_bytes(), 'aggregate')
    else:
        raise SystemExit('select --seal or --check')
    sys.stdout.buffer.write(wire(checked) + b'\n')
