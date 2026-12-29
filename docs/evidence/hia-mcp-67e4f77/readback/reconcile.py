"""Independently rebuild every typed page and native observation from the original Linux jobs."""
from hashlib import sha256
import base64
import json
import os
from pathlib import Path
import runpy
import sqlite3
import sys


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def load(path):
    return json.loads(path.read_bytes())


def wire(o):
    return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()


def sha(b):
    return sha256(b).hexdigest()


def reconcile(d,runtime):
    origin = runtime/'tests/hia_native_helper_mcp_integration.py'
    require(sha(origin.read_bytes())=='b147a9876430608bd6e847c9b456396819dbb2dbf2f844c13468b90432e15216',
            'Runtime checker')
    validate = runpy.run_path(str(origin))['validate_native_slot_status_observation']
    selection = load(d.parent/'helpers/selection.json')
    identities = {}
    for key,name in [('journal','agent_journal'),('slot_ledger','slot_ledger')]:
        manifest = d.parent/'helpers'/name/'manifest.json'
        role = selection['members'][name]
        require(sha(manifest.read_bytes())==role['manifest_sha256'],'role manifest')
        identities[key] = dict(role,schema=load(manifest)['schema'])
    private = load(d/'read-plan.json')
    summary = load(d/'reader-worker.json')
    require(summary['plan_sha256']==sha((d/'read-plan.json').read_bytes()) and
            selection['installation']==private['installation'],'operator input')
    stage = d/'cross'
    q = load(stage/'trial/qualification.json')
    state = stage/'state'
    db = state/'state.sqlite3'
    require(list(state.glob('state.sqlite3*'))==[db]
            and sha(db.read_bytes())==summary['database_after'],'quiescent state')
    cx = sqlite3.connect(db.as_uri()+'?mode=ro&immutable=1',uri=True)
    try:
        cursors = {k:(ref,pin,offset) for k,ref,pin,offset in cx.execute('SELECT * FROM cursors')}
    finally:
        cx.close()
    rows = {}
    for p in (stage/'owner/jobs').iterdir():
        request = load(p/'stdin.bin')
        key = request['request_sha256']
        if key in summary['records']:
            row = summary['records'][key]
            require(key not in rows and row['report_sha256']==sha((p/'stdout.log').read_bytes()) and
                    row['job_sha256']==sha(p.name.encode()),'distinct receipt')
            rows[key] = (request,load(p/'stdout.log')['response'])
    require(rows.keys()==summary['records'].keys(),'complete terminal set')
    catalog = selection['installation']['catalog_sha256']
    sequence = []
    def take(name,args):
        key = sha(wire(dict(schema='hia-agent-worker-request-v1',tool=name,arguments=args,
                       profile_sha256=private['profile_sha256'],catalog_sha256=catalog)))
        request,reply = rows.pop(key)
        require(request['tool']==name and request['arguments']==args and 'operation' not in reply,'direct result')
        sequence.append(key)
        return reply
    def observe(moment):
        expected = q['snapshots']['released']
        args = dict(catalog_sha256=catalog,target_slot=private['slot'],request_key='managed/post-release/'+moment)
        result = validate(take('hia_slot_status',args),arguments=args,identities=identities,
                          expected_snapshot=expected)
        native = result['native_observation']
        return dict(journal_state_sha256=native['journal']['state_sha256'],
                    ledger_receipt_sha256=native['slot_ledger']['receipt_sha256'],
                    request_sha256=native['journal']['request_digest'],current=result['current'],
                    leases=result['in_flight_leases'],authority=result['snapshot_is_adoption_authority'])
    fresh = [observe('before')]
    refusals = {}
    def deny(args,reason):
        reply = take('hia_read',args)
        require(reply['status']=='rejected' and 'result' not in reply and reply['error']['code']==reason,
                'typed refusal '+reason)
        refusals[reason] = sequence[-1]
    refs = private['refs']
    consumed = set()
    pages = {}
    for label in ('core','encoding','lowering','build','evaluation','adoption','rollback',
                  'input','output','compiler','scratch'):
        ref = refs[label]
        args = dict(artifact=ref,catalog_sha256=catalog,max_bytes=65536)
        data = (state/'artifacts'/ref['sha256']).read_bytes()
        require(len(data)==private['sizes'][label] and sha(data)==ref['sha256'],'exact original artifact')
        pieces = []
        for offset in range(0,len(data),65536):
            response = take('hia_read',args)
            result = response['result']
            require(response['status']=='completed' and result['artifact']==ref,'bound response')
            content = result['content']
            if result['encoding']=='base64':
                chunk = base64.b64decode(content,validate=True)
            else:
                require(result['encoding']=='utf8','page encoding')
                chunk = content.encode()
            require(chunk==data[offset:offset+65536],'exact slice '+label)
            pieces.append(dict(bytes=len(chunk),sha256=sha(chunk),request_sha256=sequence[-1]))
            cursor = result['next_cursor']
            if offset+len(chunk)==len(data):
                require(cursor is None,'complete tail')
            else:
                require(cursor not in consumed and cursors[cursor]==(ref['id'],ref['sha256'],offset+len(chunk)),
                        'durable cursor')
                consumed.add(cursor)
                args = dict(args,cursor=cursor)
                if label=='compiler' and offset==0:
                    deny(dict(args,artifact=refs['output']),'E_HIA_CURSOR')
        pages[label] = pieces
    deny(dict(catalog_sha256=catalog,max_bytes=65536,artifact=dict(refs['output'],sha256=refs['input']['sha256'])),
         'E_HIA_ARTIFACT_IDENTITY')
    fresh.append(observe('after'))
    require(not rows and consumed==set(cursors) and sha(db.read_bytes())==summary['database_after'],
            'coverage and read-only audit')
    public = dict(schema='hepta.audit.managed-readback.v1',cursors=len(consumed),pages=pages,
                  request_order=sequence,refusals=refusals,snapshots=fresh,production=False,
                  worker_summary_sha256=sha((d/'reader-worker.json').read_bytes()))
    with (d/'readback.json').open('xb') as f:
        f.write(wire(public)+b'\n')
    print(len(sequence),len(consumed),sorted(refusals))


if __name__=='__main__':
    os.umask(0o077)
    reconcile(*(Path(x).resolve() for x in sys.argv[1:]))
