"""Bounded, explicit entry plans for the non-wide subset. Private compilation only."""
from pathlib import Path
from hashlib import sha256
import json
import struct
import subprocess
import sys
import tempfile

here=Path(__file__).resolve().parent
audit=here.parents[1]/'experiments/hia_agent_audit'
root,rebuild,fixtures=[Path(v).resolve(strict=True) for v in sys.argv[1:]]
sys.path[:0]=[str(here),str(root)]
from plan import proposal,need
from check import check
from hepta.hia_agent_assembly import render_assembly,assemble_program
from hepta.hia_program import verify_program
from hepta.hia_program_native import inspect_object_symbols,IMPORTS
from workloads import controls


def digest(raw):
    return sha256(raw).hexdigest()


def git(*args):
    return subprocess.check_output(['git','-C',root,*args]).decode().strip()


def command(tool,data):
    r=subprocess.run([tool],cwd=rebuild,input=data,capture_output=True,timeout=30,env={'PATH':''})
    need(not r.stderr and r.returncode==0 and r.stdout,'native tool '+tool.name)
    return r.stdout


def prepare(folder):
    base=rebuild/'replay'
    expected=json.loads((here.parent/'hia_native_rebuild/evidence.json').read_bytes())
    for name in ['core_json_frontend.flat','selfhost.flat','core_json_cli_packer.exec','selfhost.exec']:
        need(digest((base/name).read_bytes())==expected['direct_reference'][name]['sha256'],name)
    front,compiler=[(base/n).read_bytes() for n in ('core_json_frontend.flat','selfhost.flat')]
    frame=struct.pack('<8s3Q',b'HIAJCLI1',len(front),len(compiler),1)+front+compiler
    elf=command(base/'core_json_cli_packer.exec',frame)
    p=folder/'elf'
    p.write_bytes(elf)
    p.chmod(0o500)
    paths={'elf':p,'direct':base/'selfhost.exec','parse':base/'filters/parse','flat':base/'filters/flat'}
    pins=json.loads((audit/'nonflat-1d4bfca.json').read_bytes())['producers']
    pins['flat']=expected['native_filters']['flat']['sha256']
    need(all(digest(path.read_bytes())==pins[k] for k,path in paths.items()),'compiler pins')
    return paths


def variant(checked,entry):
    # Only internal trusted, disjoint buffer triples. The third buffer carries
    # the task seed as a little-endian u64, low 32 bits used. No pointer ABI.
    d=checked.as_dict()
    fn,=[f for f in d['functions'] if f['name']==entry]
    types=[p['type'] for p in fn['params']]
    need(types in (['readbuf'],['readbuf','mutbuf'],['readbuf','mutbuf','u32'])
         and fn['returns']==['u32'] and 'exports' not in d,'entry shape')
    head,body=render_assembly(checked).split('\n',1)
    signature='(a:readbuf,b:mutbuf,c:mutbuf)'
    head=head.rsplit(' ',1)[0]+' selfhost_elf'
    wrap='fn through'+signature+' -> (u32) effects('+','.join(fn['effects'])+') entry(start)\nblock start'+signature+'\n'
    if len(types)==3:
        need(d['schema']=='hepta.hia.program.v9','word version')
        wrap+='  idx:usize = const() {"value":0}\n  w:u64 = buffer.load.u64.le(c,idx)\n  z:u32 = int.cast(w) {"mode":"wrap"}\n'
    args=','.join(['a','b','z'][:len(types)])
    wrap+='  code:u32 = call('+args+') {"function":"'+entry+'"}\n  ret(code)\nend\n'
    text=(head+'\n'+wrap+body).encode()
    adapted=assemble_program(text).as_dict()
    adapted['functions'].pop(0)
    adapted['module']=d['module']
    need(adapted==d,'changed body')
    return text


def width(c):
    return max(len(b['params']) for f in c.as_dict()['functions'] for b in f['blocks'])


def block_plan(checked,plan):
    c,src,proof,counts=proposal(checked.as_dict(),plan)
    lemmas=check(checked.as_dict(),c.as_dict(),plan)
    rejected=[]
    for kind in ['offset','body','scope','incoming']:
        d=c.as_dict()
        f,=[f for f in d['functions'] if f['name']==plan['function']]
        b=next(b for b in f['blocks'] if b['id']==plan['blocks'][0])
        if kind=='offset':
            b['ops'][0]['attrs']['value']+=1
        if kind=='body':
            b['ops'][1]['op']='int.sub.wrap'
        if kind=='scope':
            d['module']+='X'
        if kind=='incoming':
            from plan import edges
            e=next(e for s in f['blocks'] for e in edges(s['term']) if e['target']==b['id'])
            e['args'][plan['base']]=e['args'][plan['base']+1]
        verify_program(d)
        try:
            check(checked.as_dict(),d,plan)
        except ValueError:
            rejected.append(kind)
    need(len(rejected)==4,'changed Core was accepted')
    return src,dict(before=width(checked),after=width(c),proof=proof,counts=counts,
                    unsat=lemmas,rejected=rejected,candidate=c.sha256)


def main(folder):
    head=git('rev-parse','HEAD')
    source=json.loads((audit/'alternate-1d4bfca.json').read_bytes())
    need(head==source['head'] and not git('status','--porcelain'),'source')
    tools=prepare(folder)
    plans={p['path']:p for p in json.loads((here/'plans.json').read_bytes())}
    buffers={p['path']:[x[0] for x in p['foreign_buffer_exports']] for p in
             json.loads((audit/'buffer-1d4bfca.json').read_bytes())['rows']}
    buffers['examples/hia_maxmargin_q53/maxmargin_q53.hepta']=['program_maxmargin']
    rows=[]
    for item in source['rows']:
        if item['development']['exit']==0:
            continue
        name=item['path']
        raw=(root/name).read_bytes()
        c=assemble_program(raw)
        need(digest(raw)==item['sha256'] and c.sha256==item['core_sha256'],name)
        row=dict(path=name,original=c.sha256,outputs=[])
        variants=[]
        if name in plans:
            src,row['block_plan']=block_plan(c,plans[name])
            variants.append(('block plan','f0',src))
        elif name in buffers:
            for key in buffers[name]:
                variants.append(('borrowed entry',key,variant(c,key)))
        else:
            d=c.as_dict()
            if d['schema']=='hepta.hia.program.v6':
                need(d['exports']==['target'] and len(d['functions'])==1,'schema')
                d['schema']='hepta.hia.program.v8'
                label='explicit v6 to v8'
            else:
                need('exports' not in d and c.scalar_entrypoints,'scalar entry')
                d['exports']=sorted(c.scalar_entrypoints)
                label='explicit scalar exports'
            text=render_assembly(verify_program(d)).encode()
            need(assemble_program(text).as_dict()==d,'scalar change')
            variants.append((label,'scalar',text))
        for kind,key,src in variants:
            prepared=assemble_program(src)
            wire=command(tools['parse'],src)
            need(json.loads(wire)==prepared.as_dict(),'parser difference')
            emit=command(tools['direct'],src)
            if kind=='block plan':
                need(emit==command(tools['flat'],wire),'flat')
                objtext=src.split(b'\n',1)
                src=objtext[0].rsplit(b' ',1)[0]+b' selfhost_elf\n'+objtext[1]
                row['flat']=dict(bytes=len(emit),sha256=digest(emit))
                wire=command(tools['parse'],src)
                emit=command(tools['direct'],src)
            need(emit==command(tools['elf'],wire),'object mismatch')
            symbols=inspect_object_symbols(emit,'ELF64',62)
            exports=set(prepared.as_dict()['exports']) if key=='scalar' else {'f0'}
            need(symbols['defined']==exports and symbols['undefined']<=IMPORTS,'symbols')
            folder_key=folder/str(len(rows))/str(len(row['outputs']))
            folder_key.mkdir(parents=True)
            obj=folder_key/'module.o'
            so=folder_key/'module.so'
            obj.write_bytes(emit)
            subprocess.run(['ld','-shared','-z','noexecstack','-z','now','-o',so,obj],
                           check=True,timeout=15)
            cases=controls(root,name,key,so,fixtures)
            row['outputs'].append(dict(profile=kind,key=key,source=digest(src),wire=digest(wire),
                object_sha256=digest(emit),object_bytes=len(emit),symbols=sorted(exports),
                cases=cases))
        rows.append(row)
        print(len(rows),name,[r['cases'] for r in row['outputs']],file=sys.stderr,flush=True)
    need(len(rows)==19 and head==git('rev-parse','HEAD') and not git('status','--porcelain'),'scope')
    return dict(head=head,rows=rows,tools={k:digest(v.read_bytes()) for k,v in tools.items()},
        drivers={p.name:digest(p.read_bytes()) for p in here.glob('*.py')},
        plan_sha256=digest((here/'plans.json').read_bytes()))


with tempfile.TemporaryDirectory() as output:
    print(json.dumps(main(Path(output)),sort_keys=True,indent=2))
