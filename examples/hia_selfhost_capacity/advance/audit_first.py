"""Replay through first-pass completion using fresh native leases and the original verifier."""
from contextlib import ExitStack
import ctypes as ct
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path[:0] = [str(HERE),str(BASE)]
from whole import full,asm,verify_program,digest,need,refusal,IMAGE
from calls import audit_calls as links
from functions import audit_packets as packets
from composite.audit import _INPUT_IMAGE_OBSERVERS,selectors,ROOT,HEAD,call,composite

HASHES = {'input':'ecb5edd9da16223a58664361722100103117ff4e7370889038626d5991843cd5',
          'output':'c4a8d339056569235a6a91d7590d929e204e23659b134143aefe6a8b787c63c4'}


def inputs(args,build):
    pins = {
        HERE/'whole.py':'d8772a014f29be91b9da6a4dac1ab27f78d87954de7ae3b5139126b1569f85b4',
        HERE/'rebuild.sh':'b4ea6ac3a1e0df3f1711da8ca659862e2ac53f40877063013ebb023b4f31e77b',
        BASE/'calls/audit_calls.py':'8054769594e7000fa5d37ec8dbdc6122a11c65d01e5c30fe51fc4a62058e6014',
        BASE/'calls/evidence.json':'3aeeccf0813f980200b00cb916a3c002b68e341b3402411a852844e2fe45b7ee',
        build/'flow':IMAGE,
    }
    for key,sha in HASHES.items():
        path = HERE/(key+'.sha256')
        need(digest(path.read_bytes())==sha,'pins')
        for line in path.read_text().splitlines():
            value,name = line.split()
            if key=='input':
                pins[build/name] = value
                if (HERE/name).exists():
                    pins[HERE/name] = value
            else:
                for cc in ('tuples.out','borrowed.out'):
                    pins[build/cc/name] = value
    for path,sha in pins.items():
        need(digest(path.read_bytes())==sha,'changed '+path.name)
    return links.inputs(*args)


def splice(build):
    out = build/'borrowed.out'
    for key,source in [('table','link'),('constructor','envelope'),('registry','admission')]:
        data = (build/('borrowed.'+source+'.hepta')).read_bytes()
        chunk = (HERE/(key+'.hia.inc')).read_bytes()
        sizes = (HERE/(key+'.len')).read_bytes()
        need(sizes==f'{len(data)+len(chunk)}{len(data)}\n'.encode(),'author extents')
        previous,parts = 0,[]
        while chunk:
            header,chunk = chunk.split(b'\n',1)
            left,right,n = map(int,header.split())
            need(previous<=left<=right<=len(data) and 0<=n<=len(chunk),'splice bounds')
            parts.extend([data[previous:left],chunk[:n]])
            previous,chunk = right,chunk[n:]
        need((out/key).read_bytes()==b''.join(parts)+data[previous:],'splice')
    parts = [(out/key).read_bytes() for key in ['constructor','registry']]
    parts += [(HERE/(key+'.hia.inc')).read_bytes() for key in ['forward','messages','dispatch','loop','imports']]
    need((out/'main').read_bytes()==b''.join(parts),'assembled source')
    before = asm.assemble_program((build/'borrowed.link.hepta').read_bytes())
    after = asm.assemble_program((out/'table').read_bytes())
    delta = [f['name'] for f,g in zip(before.as_dict()['functions'],after.as_dict()['functions'],strict=True)
             if f!=g]
    need(delta==['dispatch','member'],'unexpected linker edit')
    return after.sha256


def capture(owners,roles,raw,checked):
    wrapped,leases,events = set(),{},[]
    done = False
    with ExitStack() as stack:
        def observe(path,src,schema,factory,image):
            role = roles[image.image_sha256]
            need(Path(path).resolve()==owners/role/'manifest.json','manifest')
            if image in wrapped:
                return
            wrapped.add(image)
            entry = image._entry
            def traced(a,n,b,m,c,k):
                nonlocal done
                if done:
                    return entry(a,n,b,m,c,k)
                def address(ptr):
                    return ct.cast(ptr,ct.c_void_p).value
                if role=='composite-types':
                    need(k==134217728 and leases.setdefault('types',address(c))==address(c),'type lease')
                if not events and role!='functions/admit':
                    return entry(a,n,b,m,c,k)
                if role!='composite-types':
                    group = role.split('/')[0]
                    need(group in ('outer','functions') and m==65536,'dispatch')
                    need(k==(83886080 if group=='outer' else 201326592) and
                         leases.setdefault(group,address(c))==address(c),'work lease')
                if n==134217728:
                    need(address(a)==leases['types'],'type dependency')
                    wire = b''
                else:
                    need(0<=n<=131072,'wire capacity')
                    wire = ct.string_at(a,n)
                size = entry(a,n,b,m,c,k)
                need(64<=size<=min(m,131072) and (not wire or wire==ct.string_at(a,n)),'native exchange')
                reply = ct.string_at(b,size)
                events.append((role,wire,reply))
                if role=='functions/admit' and struct.unpack_from('<Q',reply,8)[0]==10:
                    need(n==134217728 and struct.unpack_from('<8Q',reply)[1:4]==(10,0,100),'handoff')
                    done = True
                return size
            stack.enter_context(patch.object(image,'_entry',traced))
        stack.enter_context(patch.dict(os.environ,selectors(owners),clear=True))
        token = _INPUT_IMAGE_OBSERVERS.set((observe,))
        stack.callback(_INPUT_IMAGE_OBSERVERS.reset,token)
        core = verify_program(composite.elaborate_program(json.loads(raw)))
        need(checked.canonical_bytes==core.canonical_bytes and done,'original schema')
    sequence = [role for role,wire,reply in events]
    header = ['functions/admit','outer/owner','outer/owner','outer/render','functions/admit']
    cycle = ['functions/admit','functions/render','composite-types','functions/admit']
    rounds = struct.unpack_from('<8Q',events[-1][2])[6]
    need(sequence==header+cycle*rounds+['functions/admit'] and 1<=rounds<=256,'stage inventory')
    need(events[4][1].startswith(b'HIAFNX01') and len(set(leases.values()))==3,'leases')
    payload = [data for role,wire,reply in events for data in (wire,reply) if data]
    need(len(payload)==9+6*rounds,'payload count')
    return b'HIAPAS01'+b''.join(struct.pack('<Q',len(x))+x for x in payload),rounds,len(events),len(payload)


def controls(previous,build,cwd):
    out = build/'borrowed.out'
    program = (out/'main').read_bytes()
    decl = (HERE/'imports.hia.inc').read_bytes()
    first,second,rest = decl.split(b'\n',2)
    original = program[:-len(decl)]
    bad = dict(order=original+second+b'\n'+first+b'\n'+rest,
               incomplete=program.rsplit(b'\n',2)[0]+b'\n',
               missing=original,extent=program.replace(b') 194710\n',b') 194711\n'),
               signature=original+decl.replace(b'v2:mutbuf',b'v2:readbuf',1),
               alias=original+decl.replace(b'fn x0(',b'fn q0('))
    for key,value in bad.items():
        need(value!=program,key)
        call(out/'link',value,cwd,2)
    call(previous/'borrowed.link',program,cwd,2)
    call(previous/'borrowed',program,cwd,2)
    raw = (ROOT/'examples/hia_program/generic_owned_enum.hepta').read_bytes()
    failures = {}
    for name in ('block_type','duplicate','label','result_type','result_name'):
        doc = json.loads(raw)
        blocks = doc['functions'][0]['blocks']
        first_block = blocks[0]
        params = first_block['params']
        result = first_block['ops'][0]['out'][0]
        if name=='block_type':
            params[0]['type'] = 'Gone'
        elif name=='duplicate':
            params[1]['name'] = params[0]['name']
        elif name=='label':
            blocks[1]['id'] = first_block['id']
        elif name=='result_type':
            result['type'] = 'Gone'
        else:
            result['name'] = params[0]['name']
        data = json.dumps(doc).encode()
        call(previous/'pipeline',data,cwd)
        call(build/'flow',data,cwd,2)
        failures[name] = dict(input_sha256=digest(data),schema_refusal=refusal(verify_program,data))
    prior = {}
    for name in ('generic_owned_enum','cooperative_task'):
        for key,data in packets.audit_session.invalid_cases((ROOT/f'examples/hia_program/{name}.hepta').read_bytes()):
            call(build/'flow',data,cwd,2)
            prior[name+'.'+key] = digest(data)
    need(prior==json.loads((BASE/'calls/evidence.json').read_bytes())['controls']['inputs'],'old controls')
    late = raw.replace(b'"variant": "ok"',b'"variant": "xx"')
    need(refusal(verify_program,late)=='E_HIA_TYPE','late type')
    call(build/'flow',late,cwd)
    return dict(declarations={k:digest(v) for k,v in bad.items()},prior=prior,first_pass=failures,
                late_error_sha256=digest(late))


def run(cold,pin,owners,direct,first,session,registration,previous,build):
    args = cold,pin,owners,direct,first,session,registration,previous
    roles,custody = inputs(args,build)
    linked = splice(build)
    checked,model = full(direct,build)
    rows = []
    with tempfile.TemporaryDirectory() as cwd:
        checks = controls(previous,build,cwd)
        for row in json.loads((BASE/'calls/evidence.json').read_bytes())['rows']:
            data = (ROOT/row['name']).read_bytes()
            if row['variant']=='sorted':
                data = json.dumps(json.loads(data),sort_keys=True).encode()
            need(digest(data)==row['input_sha256'],'input')
            program = verify_program(data)
            expected,rounds,calls,frames = capture(owners,roles,data,program)
            product = call(build/'flow',data,cwd)
            need(product==expected,'native first pass')
            rows.append(dict(name=row['name'],variant=row['variant'],input_sha256=digest(data),
                             transcript_sha256=digest(product),transcript_bytes=len(product),
                             rounds=rounds,calls=calls,payloads=frames,program_core_sha256=program.sha256))
    need(len(rows)==10 and inputs(args,build)==(roles,custody),'coverage')
    return dict(schema='hepta.hia.selfhost-capacity.first-pass.v1',head=HEAD,cold_sha256=pin,
                driver_sha256=digest(Path(__file__).read_bytes()),controller=model,link_core_sha256=linked,
                rows=rows,controls=checks,first_function_only=True,lowering_complete=False,default_changed=False)


if __name__=='__main__':
    cold,pin,*paths = sys.argv[1:]
    with patch.dict(os.environ,{'PATH':'/usr/bin:/bin'},clear=True):
        report = run(Path(cold).resolve(strict=True),pin,*(Path(p).resolve(strict=True) for p in paths))
    print(json.dumps(report,sort_keys=True,indent=2))
