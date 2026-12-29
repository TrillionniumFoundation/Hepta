"""Recheck the retained private readback offline without writing to either endpoint."""
from hashlib import sha256
import argparse
import base64
import json
from pathlib import Path
import runpy


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def read(f):
    return json.loads(f.read_bytes())


def sha(b):
    return sha256(b).hexdigest()


def wire(o):
    return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()


def controller(d):
    script = d/'reader.py'
    require(sha(script.read_bytes())=='1fdf7d9a040cde2353b59a1776e1ad5ff30a586c0d638bc4390f13d7889b3064',
            'controller driver')
    driver = runpy.run_path(str(script))
    p = read(d/'read-plan.json')
    q = read(d/'reader-controller.json')
    require(sha((d/'read-plan.json').read_bytes())==q['plan_sha256']
            and sha((d/'cross/runtime-config.json').read_bytes())==q['config_sha256']==p['config_sha256'],
            'private plan and configuration')
    before = read(d/'cross/controller-summary.json')
    original = {sha(f.read_bytes()):read(f)['response']['result'] for f in (d/'cross/retained').glob('*.json')}
    retained = {i+1:original[row['report_sha256']] for i,row in enumerate(before['sequence'])}
    require(sorted(original)==q['original_reports'],'prior controller inventory')
    folder = d/'observed'
    journal = folder/'journal.jsonl'
    require(sha(journal.read_bytes())==q['journal_sha256'],'controller journal')
    log = [json.loads(line) for line in journal.read_bytes().splitlines()]
    issued = {sha(read(x)['id'].encode()) for x in (d/'cross/controller/jobs').glob('*.json')}
    require(len(log)==120 and len(issued)==68 and len(q['records'])==40,'all dispatch records')
    data = {label:bytearray() for label in driver['NAMES']}
    cursors = {name:None for name in data}
    events = []
    for i,key in enumerate(q['replay_order']):
        intent,reply,restart = log[2*i],log[2*i+1],log[80+i]
        label = q['labels'][i]
        original = intent['request']
        args = original['arguments']
        response = reply['response']
        raw = (folder/(key+'.json')).read_bytes()
        receipt = json.loads(raw)
        row = q['records'][key]
        require(intent['phase']=='intent' and reply['phase']=='response'
                and intent['label']==label==reply['label'] and original['profile_sha256']==p['profile_sha256']
                and sha(wire(original))==key==reply['request_sha256']==receipt['request_sha256']
                and receipt['tool']==original['tool']==row['tool'] and row['status']==response['status']
                and raw and sha(raw)==row['report_sha256'] and receipt['response']==response
                and receipt['profile_sha256']==p['profile_sha256'] and receipt['complete'] is True
                and all(receipt[k]==v for k,v in p['installation'].items())
                and row['job_sha256'] in issued and sha(wire(args))==row['arguments_sha256']
                and sha(wire(response))==row['response_sha256']
                and restart==dict(phase='restart',request_sha256=key,response_sha256=row['response_sha256']),
                'three-way readback journal')
        if label=='different-buffer-cursor':
            require(args['cursor']==cursors['compiler'] and args['artifact']==p['refs']['output']
                    and response['error']['code']=='E_HIA_CURSOR','cross-artifact refusal')
        elif label=='different-buffer-digest':
            require(args['artifact']==dict(p['refs']['output'],sha256=p['refs']['input']['sha256'])
                    and response['error']['code']=='E_HIA_ARTIFACT_IDENTITY','identity refusal')
        elif label in ('before','after'):
            s = response['result']
            require(s['target_slot']==p['slot'] and s['in_flight_leases']==0
                    and s['current']==retained[29]['current'] and s['active_artifact']==retained[29]['active_artifact']
                    and s['snapshot_is_adoption_authority'] is False,'closed state')
        else:
            value = response['result']
            require(args['artifact']==p['refs'][label]==value['artifact'] and args['max_bytes']==65536
                    and args.get('cursor')==cursors[label],'bound page')
            cursors[label] = value['next_cursor']
            data[label].extend(value['content'].encode() if value['encoding']=='utf8'
                               else base64.b64decode(value['content'],validate=True))
        events.append(key)
    require(len(set(events))==40 and not any(cursors.values())
            and all(sha(v)==q['retained_sha256'][k]==p['refs'][k]['sha256']
                    and len(v)==p['sizes'][k] for k,v in data.items()),'all page bytes and final cursors')
    driver['chain'](p,retained,{k:bytes(v) for k,v in data.items()})
    return sha((d/'reader-controller.json').read_bytes())


def worker(d):
    script = d/'owner.py'
    require(sha(script.read_bytes())=='97b5740e589e228ef761e7c5f2a7d6677f54df73712384dc5a3bd7dfc02d2f77',
            'Linux driver')
    driver = runpy.run_path(str(script))
    p,db = driver['snapshot'](d)
    q = read(d/'reader-worker.json')
    require(read(d/'read-plan.json')==p and sha((d/'read-plan.json').read_bytes())==q['plan_sha256']
            and db==q['database_after'] and p['transaction_sha256']==q['transaction_sha256'],
            'same authority tables and managed result')
    before = read(d/'initial.json')
    now = driver['jobs'](d)
    extra = {k:v for k,v in now.items() if k not in before}
    require(len(now)==68 and len(before)==28 and len(extra)==40
            and all(now[k]==v for k,v in before.items()) and sha(wire(extra))==q['raw_terminal_set_sha256'],
            'all original jobs unchanged')
    for key,value in extra.items():
        entry = q['records'][key]
        folder = d/'cross/owner/jobs'/value['job_id']
        require(entry['report_sha256']==value['raw'][2] and entry['job_sha256']==sha(value['job_id'].encode())
                and entry['arguments_sha256']==sha(wire(read(folder/'stdin.bin')['arguments']))
                and entry['response_sha256']==sha(wire(read(folder/'stdout.log')['response'])),
                'worker readback binding')
    return sha((d/'reader-worker.json').read_bytes())


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('endpoint',choices=('controller','worker'))
    parser.add_argument('root',type=Path)
    args = parser.parse_args()
    print((controller if args.endpoint=='controller' else worker)(args.root.resolve()))
