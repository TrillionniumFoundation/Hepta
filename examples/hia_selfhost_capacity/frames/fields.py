"""Check nominal field offsets using actual submitted v4 programs."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from hashlib import sha256
import json
import os
import subprocess
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path.cwd()))
from hepta.hia_program import verify_program,HIAProgramRejected

FIRST = b'elaborate\n'
SECOND = b'composite\n'
IMAGE = '1c92bc0efa3059bbecb4a8ccbb64eab6ae655d2ae38bf1aa5b65f453d5a50367'


def encode(x):
    return json.dumps(x,separators=(',',':')).encode()


def digest(x):
    return sha256(x).hexdigest()


def need(ok,message):
    if not ok:
        raise ValueError(message)


def row(name,t):
    return dict(name=name,type=t)


def record(name,children):
    return dict(name=name,kind='record',params=[],fields=children)


def unpack(name,items):
    return dict(op='record.unpack',args=[name],attrs={},out=items)


def source(index,kind='readbuf'):
    # Each Pack contributes 64 scalar slots. The selected borrow is the last
    # field of a final record after the remaining scalar entries.
    packs,width = divmod(index,64)
    types = []
    if packs:
        types.append(record('Pack',[row('p'+str(i),'u8') for i in range(64)]))
    groups = [row('group'+str(i),'Pack') for i in range(packs)]+[row('tail','Tail')]
    tail = [row('item'+str(i),'u8') for i in range(width)]+[row('chosen',kind)]
    types.extend([record('Tail',tail),record('Container',groups)])
    params = [row('value','Container')]
    block = dict(id='entry',params=params,ops=[unpack('value',groups),unpack('tail',tail)],
                 term=dict(op='ret',values=['chosen']))
    view = dict(name='view',params=params,returns=[kind],effects=[],entry='entry',blocks=[block],
                return_loans=[dict(param='value',fields=['tail','chosen'])])
    return dict(schema='hepta.hia.composite.v4',module='projection',types=types,functions=[view])


def invoke(command,raw):
    p = subprocess.run([command],input=raw,capture_output=True,timeout=180,env={'PATH':''})
    need(not p.stderr and p.returncode in (0,2,3) and bool(p.stdout)==(p.returncode==0),
         'native status '+digest(raw))
    return p.returncode,p.stdout


UPDATED = '358139bfd33e803577c05c7913ccf1304984b3a7901862955a35ba9caecc29db'


def run(out):
    current = out/'second/compiler'
    previous = out/'prior-compiler'
    def pinned():
        for path,expected in ((current,UPDATED),(previous,IMAGE)):
            need(digest(path.read_bytes())==expected, 'unreviewed tool')
    pinned()

    def check(item):
        index,kind = item
        raw = encode(source(index,kind))
        key = kind+' '+str(index)
        if index==512:
            try:
                verify_program(raw)
            except HIAProgramRejected as error:
                need(error.code=='E_HIA_LIMIT',key+' policy')
            else:
                raise ValueError('513 slots accepted')
            for tool in (current,previous):
                need(invoke(tool,FIRST+raw)==(2,b''),key+' refusal')
            return [kind,index,digest(raw),2,2,None,0]
        expected = verify_program(raw).as_dict()
        need(not expected['exports'], key+' private module')
        status,wire = invoke(current,FIRST+raw)
        need(status==0 and json.loads(wire)==expected, key+' full Core')
        code,prior = invoke(previous,FIRST+raw)
        need((code==0 and prior==wire) or (code==2 and not prior),key+' previous command')
        if index in (0,63,64,255,256,510,511):
            # The return is a borrowed view. No public scalar entry is present.
            need(invoke(current,SECOND+raw)==(2,b''),key+' no object')
        return [kind,index,digest(raw),code,status,digest(wire),len(wire)]

    kinds = ('readbuf','mutbuf')
    with ThreadPoolExecutor(max_workers=2) as pool:
        rows = list(pool.map(check,((i,k) for k in kinds for i in range(513))))
    pinned()
    by_kind = {}
    for kind in kinds:
        cases = [row for row in rows if row[0]==kind]
        changed = [row[1] for row in cases if row[3]!=row[4]]
        need(len(cases)==513 and {510,511}.issubset(changed),kind+' coverage')
        by_kind[kind] = dict(admitted=512,refused=1,previously_refused=len(changed),
                             first_difference=min(changed),last_difference=max(changed),
                             rows_sha256=digest(encode(cases)),last=cases[-2:])
    return dict(schema='hepta.hia.selfhost.frames.v1',program=UPDATED,prior=IMAGE,
                checked=len(rows),no_export_refusals=14,by_kind=by_kind,
                driver_sha256=digest(Path(__file__).read_bytes()),
                generated_function_executed=False,default_changed=False)


if __name__=='__main__':
    with patch.dict(os.environ,{'PATH':'/usr/bin:/bin'},clear=True):
        report = run(Path(sys.argv[1]).resolve(strict=True))
    print(json.dumps(report,sort_keys=True,indent=2))
