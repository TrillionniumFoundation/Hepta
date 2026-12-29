"""Verify original v6/v7 inputs, entry selection, historical oracles and negative cases."""
from collections import Counter
import ctypes as ct
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent)]
from exports.check import (ROOT, HISTORY, asm, authoring, verify_program, scalar, controls,
                   inspect_object_symbols, IMPORTS, digest, need, prefix, invalid)
from tools.hia_selfhost_cases import HEADER
from corpus import NEW, OLD


def samples():
    simple = '''hia-asm.v1 hepta.hia.program.v8 matrix
exports(identity)
fn identity(x:u32) -> (u32) effects() entry(start)
block start(x:u32)
  ret(x)
end
'''
    chain = '''fn consume(c:chain) -> (u32) effects(alloc) entry(start)
block start(c:chain)
  _ = owner.drop(c)
  zero:u32 = const() {"value":0}
  ret(zero)
end
'''
    loan = '''fn forward(v:readbuf) -> (readbuf) effects() entry(start) return_loans(["v"])
block start(v:readbuf)
  ret(v)
end
'''
    words = '''fn read(v:readbuf,p:usize) -> (u64) effects(read,trap) entry(start)
block start(v:readbuf,p:usize)
  x:u64 = buffer.load.u64.le(v,p)
  ret(x)
end
'''
    plain = HEADER + '  v3:u32 = const() {"value":0}\n  ret(v3)\nend\n'
    yield 'scalar', simple, 6
    yield 'keyword', simple.replace('identity','chain'), 6
    yield 'named', simple.replace('identity','return_loans'), 6
    yield 'chain type', simple+chain, 7
    yield 'return loans', simple+loan, 8
    yield 'metadata', simple.replace('entry(start)','entry(start) return_loans([null])'), 8
    yield 'word', simple+words, 9
    yield 'plain', plain, 6
    yield 'tagged', 'HBR1'+plain, 8
    yield 'big endian load', simple+words.replace('.le','.be'), 9
    for order in ('le','be'):
        yield 'store '+order, simple+f'''fn write(v:mutbuf,p:usize,x:u64) -> (u64) effects(write,trap) entry(start)
block start(v:mutbuf,p:usize,x:u64)
  _ = buffer.store.u64.{order}(v,p,x)
  ret(x)
end
''', 9


def gate(call,old,new):
    counts = Counter()
    rows = []
    for name,text,minimum in samples():
        reference = None
        for i in range(6,10):
            data = text.replace('program.v8','program.v'+str(i)).encode()
            try:
                core = asm.assemble_program(data.removeprefix(b'HBR1'))
            except asm.HIAAssemblyRejected as exc:
                need(i<minimum and name!='tagged','unexpected source refusal')
                checked = exc.code
            else:
                need(i>=minimum or name=='tagged','unexpected source acceptance')
                checked = core.sha256
            accepted = i>=minimum
            result = call(new,data,0 if accepted else 2)
            prior = call(old,data,0 if accepted and i>=8 else 2)
            if i>=8:
                need(prior==result,'modern schema bytes')
            if accepted:
                reference = reference or result
                need(result==reference,'schema changed output')
            if name!='tagged':
                # The compact spelling exercises the v2 parser even when Core rejects it.
                short = data.replace(b'hia-asm.v1',b'hia-asm.v2')
                need(call(new,short,0 if accepted else 2)==result,'v2 matrix')
                need(call(old,short,0 if accepted and i>=8 else 2)==prior,'old v2 matrix')
            counts['accepted' if accepted else 'refused'] += 1
            rows.append((name,i,digest(data),checked,digest(result)))
    leaf = (ROOT/'examples/hia_optimized_leaf/original.hepta').read_bytes()
    negatives = invalid(leaf,[f'pick{i}' for i in range(129)])
    previous = json.loads((HERE.parent/'exports/execution.json').read_bytes())
    need({name:digest(data) for name,data in negatives.items()}==previous['refusals'],'control binding')
    for name,data in negatives.items():
        call(old,data,2)
        if name in ('version6','version7'):
            result = call(new,data,0)
            need(result==call(old,prefix(['adjust'])+leaf,0),'now supported version')
            counts['previous_newly_valid'] += 1
        else:
            call(new,data,2)
            counts['previous_refused'] += 1
    original = asm.render_assembly(asm.assemble_program(leaf)).encode()
    for token in (b'v1',b'v2',b'v3',b'v4',b'v5',b'v60',b'v07',b'v7x',b'v10',b'v'):
        for spelling in (leaf,original):
            src = prefix(['adjust'])+spelling.replace(b'program.v8',b'program.'+token)
            for app in (old,new):
                call(app,src,2)
        counts['unsupported_spellings'] += 1
    return dict(counts=counts,rows_sha256=digest(json.dumps(rows,separators=(',',':')).encode()))


def run(build):
    old,new = build/'exports',build/'legacy'
    pins = {
        old:OLD, new:NEW,
        HERE.parent/'exports/check.py':'a31608c0da86092c0f018edf474ee9ac74a29a279416daa4dcaf2638cdccb9fa',
        HERE.parent/'exports/execution.json':'4dfcc66e58f9d7cd921ab0b66dcc4a71baea668477aead1189ea76fd518a6123',
        HISTORY/'audit.json':'de912b7332fc55ccebf8a024ac3b2e1eaf5a90de3f7db8811aa4f479a7490665',
        HISTORY/'execution.json':'5faa0d788d4f0e556b8584a7bc07f254338744b804a061f95dd5928253505706',
        HISTORY/'exercise.py':'4a45ef1bb7414093fdf670afae84d896f3a42cf54c1a4f2bc703d7a6f9dabfd0',
    }
    history = json.loads((HISTORY/'audit.json').read_bytes())
    trials = {r['stem']:r for r in json.loads((HISTORY/'execution.json').read_bytes())['trials']}
    previous = json.loads((HERE.parent/'exports/execution.json').read_bytes())

    def verify():
        def git(*args):
            return subprocess.check_output(['git',*args],env={**os.environ,'GIT_OPTIONAL_LOCKS':'0'}).decode()
        need(git('rev-parse','HEAD').strip()==history['head'] and not git('status','--porcelain'),'clean snapshot')
        for path,pin in pins.items():
            need(digest(path.read_bytes())==pin,'pin '+path.name)

    verify()
    counts,rows = Counter(),[]
    with tempfile.TemporaryDirectory() as temp:
        def call(tool,data,expected):
            p = subprocess.run([tool],cwd=temp,input=data,capture_output=True,timeout=30,env={'PATH':''})
            need(p.returncode==expected and bool(p.stdout)==(expected==0) and not p.stderr,
                 'unexpected result '+str(p.returncode)+' on '+digest(data))
            return p.stdout

        matrix = gate(call,old,new)
        for row in previous['rows']:
            data = (ROOT/row['name']).read_bytes()
            if row['kind']=='json':
                data = asm.render_assembly(verify_program(data)).encode()
            request = prefix(row['names'])+data
            need(digest(request)==row['wire'] and digest(call(new,request,0))==row['sha256'],'exports replay')
            counts['previous_explicit'] += 1

        for row in history['rows']:
            if row['error']!=45:
                continue
            name = row['name']
            plan, = row['products']
            raw = (ROOT/name).read_bytes()
            is_json = row['kind']=='json'
            core = verify_program(raw) if is_json else asm.assemble_program(raw)
            doc = core.as_dict()
            schema = doc['schema']
            need(schema in ('hepta.hia.program.v6','hepta.hia.program.v7') and
                 digest(raw)==row['sha256'] and core.sha256==row['core'],'declared version')
            v1,v2,_ = authoring(core,asm)
            source = v1.encode() if is_json else raw
            names = plan['exports']
            selection = prefix(names) if is_json else b''
            need(doc.get('exports')==(None if is_json else names),'unexpected metadata')
            selected = verify_program({**doc,'exports':names})
            explicit = asm.render_assembly(selected).encode()
            need(selected.as_dict()=={**doc,'exports':names} and
                 asm.assemble_program(explicit).canonical_bytes==selected.canonical_bytes,'changed Core')
            request = selection+source
            obj = call(new,request,0)
            need(digest(obj)==plan['sha256'] and len(obj)==plan['size'],'historical object')
            for data in (source,v1.encode(),v2.encode()):
                call(old,data,2)
                if is_json:
                    call(old,selection+data,2)
                    call(new,data,2)
                need(call(new,selection+data,0)==obj,'canonical spelling')
            need(call(new,explicit,0)==obj,'declaration and request')
            call(old,explicit,2)
            if schema.endswith('v7'):
                call(new,request.replace(b'program.v7',b'program.v6'),2)
                counts['chain_downversion_refusal'] += 1
            table = inspect_object_symbols(obj,'ELF64',62)
            need(table['defined']==set(names) and table['undefined']<=IMPORTS,'symbol mismatch')
            local = Path(temp)/(plan['stem']+'.o')
            image = local.with_suffix('.so')
            local.write_bytes(obj)
            subprocess.run(['/usr/bin/ld','-shared','-z','noexecstack','-z','now','-o',image,local],
                           check=True,cwd=temp,timeout=20,env={'PATH':'/usr/bin:/bin'})
            if row['profile']=='existing':
                result = dict(cases=controls(ROOT,name,'scalar',image,None),traps=0)
            else:
                result = scalar(ct.CDLL(str(image)),core,selected,names)
            trial = dict(name=name,stem=plan['stem'],sha256=digest(obj),**result)
            need(trial==trials[plan['stem']],'execution changed')
            rows.append(dict(**trial,schema=schema,wire=digest(request),core=core.sha256,
                             selected=selected.sha256,explicit_selection=is_json))
            counts['json_selected' if is_json else 'assembly_direct'] += 1
            counts['calls'] += result['cases']
            counts['traps'] += result['traps']
        need(len(rows)==12 and counts['previous_explicit']==10 and counts['traps']==1,'coverage')
    verify()
    return dict(schema='hepta.hia.selfhost-capacity.legacy.v1',head=history['head'],counts=counts,rows=rows,
                previous_sha256=OLD,compiler_sha256=NEW,matrix=matrix,default_changed=False,
                driver_sha256=digest(Path(__file__).read_bytes()))


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve(strict=True)),indent=2,sort_keys=True))
