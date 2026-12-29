"""Replay through first-function completion and compare the exact machine output."""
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
from modules import model,asm,verify_program,digest,need,refusal,IMAGE,UNPACK
from advance import audit_first as first
from functions import audit_packets as packets
from composite.audit import _INPUT_IMAGE_OBSERVERS,selectors,ROOT,HEAD,call,composite,invalid

HASHES = {'input':'0d8235d78bb91788ba41b4795abe23599488ddd5586a75542a1fada8ab7c6fa8',
          'output':'3d61cf9a97ed8d22db8bb3998ae92070eb8c6c7e335244c476495529bbe4082f'}


def inputs(args,build):
    pins = {
        HERE/'modules.py':'c4919d95699c217a208d16b2f7217862597c9d5d081c382680d0085e206ee60c',
        HERE/'rebuild.sh':'62505665eec91dd3513c1bc838a731d50c620ca2a2e5d09142ae64df07ad6e98',
        HERE/'replay.sh':'2951c2c03954a7a13a35774b19904b0474ea6fbf627a5a5f18e52746230d67f7',
        HERE/'plans.list':'c2f6291c5c640a39a7fa44a1008be7e86e4741a2f030381b4fe4e33567592999',
        BASE/'advance/audit_first.py':'53cdc3c4bd44560a8218a51e0f7ae6163d42fb2f9e0f487fe6848def4941a33a',
        BASE/'advance/evidence.json':'be93e45fd13753fd9207efc9577279aa8465d69c2260126f04e5d83922ba03de',
        BASE/'composite/evidence.json':'af4dc2729bf0f3e1e7ae91c43996754ea44138c7bab0217994d277c29a6b7c54',
        build/'flow':IMAGE,build/'unpack':UNPACK,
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
    return first.inputs(args[:-1],args[-1])


def splice(build):
    out = build/'borrowed.out'
    for key,source in [('table','table'),('handoff','main'),('helpers','main')]:
        data = (build/source).read_bytes()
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
        need((out/('table_edit' if key=='table' else key)).read_bytes()==b''.join(parts)+data[previous:],'splice')
    driver = (out/'handoff').read_bytes()+b''.join((HERE/(p+'.hia.inc')).read_bytes()
             for p in ['partial','routing','lower','finish','imports'])
    decoder = b''.join((HERE/(p+'.hia.inc')).read_bytes()
              for p in ['unpack','decode','scalar'])+(out/'helpers').read_bytes()
    need(driver==(out/'driver').read_bytes() and decoder==(out/'unpack.hepta').read_bytes(),'generated input')
    before = asm.assemble_program((build/'table').read_bytes())
    after = asm.assemble_program((out/'table_edit').read_bytes())
    delta = [f['name'] for f,g in zip(before.as_dict()['functions'],after.as_dict()['functions'],strict=True)
             if f!=g]
    need(delta==['dispatch','member'],'unexpected linker edit')
    return after.sha256,asm.assemble_program(decoder).sha256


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
                if n==201326592:
                    need(role=='outer/owner' and address(a)==leases['functions'],'function lease')
                    wire = b''
                elif n==134217728:
                    need(address(a)==leases['types'],'type dependency')
                    wire = b''
                else:
                    need(0<=n<=131072,'wire capacity')
                    wire = ct.string_at(a,n)
                size = entry(a,n,b,m,c,k)
                need(64<=size<=min(m,131072) and (not wire or wire==ct.string_at(a,n)),'native exchange')
                reply = ct.string_at(b,size)
                events.append((role,wire,reply))
                if role=='outer/render' and len(events)>4:
                    need(n==0 and struct.unpack_from('<8Q',reply)[1] in (0,1),'outer stream')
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
    tail = ['functions/terms','functions/render','functions/records']+['outer/owner']*3+['outer/render']
    need(sequence[:5]==header and sequence[-7:]==tail and len(set(leases.values()))==3,'stage order')
    need(struct.unpack_from('<8Q',events[-7][2])[1:4]==(2,0,2000),'terms handoff')
    payload = [data for role,wire,reply in events for data in (wire,reply) if data]
    wrapped = b'HIAPAS01'+b''.join(struct.pack('<Q',len(x))+x for x in payload)
    return wrapped,payload,len(events),sequence.count('composite-types')


def controls(previous,build,cwd):
    out = build/'borrowed.out'
    program = (out/'driver').read_bytes()
    header = program[:program.index(b'\nfn g0(')]
    bad = dict(missing=header+b'\n',order=program.replace(b'\nfn j0(',b'\nfn k0('),
               size=program.replace(b') 295103\n',b') 295102\n'),
               effects=program.replace(b'effects(read,write,trap) 282147',b'effects(alloc,read,write,trap) 282147'))
    for key,value in bad.items():
        need(value!=program,key)
        call(out/'link',value,cwd,2)
    call(previous/'borrowed.out/link',program,cwd,2)
    call(build/'borrowed',program,cwd,2)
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
        call(build/'flow',data,cwd,2)
        failures[name] = dict(input_sha256=digest(data),schema_refusal=refusal(verify_program,data))
    prior = {}
    for name in ('generic_owned_enum','cooperative_task'):
        for key,data in packets.audit_session.invalid_cases((ROOT/f'examples/hia_program/{name}.hepta').read_bytes()):
            call(build/'flow',data,cwd,2)
            prior[name+'.'+key] = digest(data)
    need(prior==json.loads((BASE/'calls/evidence.json').read_bytes())['controls']['inputs'],'old controls')
    before = json.loads((BASE/'advance/evidence.json').read_bytes())['controls']
    need(before['first_pass']==failures and before['prior']==prior,'first pass cases')
    late = raw.replace(b'"variant": "ok"',b'"variant": "xx"')
    need(digest(late)==before['late_error_sha256'] and refusal(verify_program,late)=='E_HIA_TYPE','late error')
    early = call(previous/'flow',late,cwd)
    call(build/'flow',late,cwd,2)
    tape = call(build/'flow',raw,cwd)
    for data in (b'P'+tape[:-1],b'F'+tape+b'x',b'X'+tape,b'P'+early):
        call(build/'unpack',data,cwd,2)
    return dict(declarations={k:digest(v) for k,v in bad.items()},prior=len(prior),first_pass=len(failures),
                late_now_refused=digest(late),stream_refusals=4)


def compare(owners,roles,build,replay,cwd,row,reference):
    name = row['name']
    stem = Path(name).stem
    raw = (ROOT/name).read_bytes()
    original = row['variant']=='original'
    if not original:
        raw = json.dumps(json.loads(raw),sort_keys=True).encode()
    need(digest(raw)==row['input_sha256'],'source')
    program = verify_program(raw)
    expected,payload,calls,services = capture(owners,roles,raw,program)
    tape = call(build/'flow',raw,cwd)
    need(tape==expected,'transcript')
    function = call(build/'unpack',b'F'+tape,cwd)
    tree,index = packets.detached_packet_index(payload[0])
    actual = packets.ObjectTokenDecoder(index).feed(payload[-8][64:],final=True)
    core = program.as_dict()
    need(actual==core['functions'][0]==json.loads(function),'first function')
    complete = struct.unpack_from('<Q',payload[-1],8)[0]==0
    need(complete==(len(tree[0]['functions'])==1),'document inventory')
    output = dict(name=name,variant=row['variant'],input_sha256=digest(raw),
                  function_sha256=digest(function),transcript_sha256=digest(tape),
                  calls=calls,services=services,payloads=len(payload),transcript_bytes=len(tape),
                  program_complete=complete)
    artifacts = {'input':raw,'bin':tape,'function.json':function}
    if complete:
        _,outer = packets.detached_packet_index(payload[2])
        handle, = struct.unpack_from('<Q',payload[-5],40)
        need(handle==1<<63 and handle not in outer,'bound object')
        outer[handle] = actual
        checked = packets.ObjectTokenDecoder(outer).feed(payload[-1][64:],final=True)
        data = call(build/'unpack',b'P'+tape,cwd)
        primitive = verify_program(data)
        need(json.loads(data)==checked==core and primitive.canonical_bytes==program.canonical_bytes,
             'full Core')
        assembly = call(build/'render',data,cwd)
        need(asm.assemble_program(assembly).canonical_bytes==program.canonical_bytes,'rendered assembly')
        product = call(build/'borrowed',assembly,cwd)
        need(digest(assembly)==reference['assembly_sha256'] and digest(product)==reference['product_sha256'],
             'baseline product')
        output.update(json_sha256=digest(data),core_sha256=primitive.sha256,assembly_sha256=digest(assembly),
                      product_sha256=digest(product),product_bytes=len(product))
        artifacts.update({'core.json':data,'hepta':assembly,'o':product})
    else:
        call(build/'unpack',b'P'+tape,cwd,2)
        need(not (replay/(stem+'.o')).exists(),'partial object')
    if original:
        for suffix,data in artifacts.items():
            need((replay/(stem+'.'+suffix)).read_bytes()==data,'standalone '+suffix)
        field,bad = invalid(stem,raw)
        reason = refusal(verify_program,bad)
        need(reason==reference['negative']['code'],'negative code')
        call(build/'flow',bad,cwd,2)
        output['negative'] = dict(field=field,code=reason,input_sha256=digest(bad))
    return output


def run(cold,pin,owners,direct,initial,session,registration,links,advance,build,replay):
    args = cold,pin,owners,direct,initial,session,registration,links,advance
    roles,custody = inputs(args,build)
    linker,decoder = splice(build)
    _,source = model(direct,build)
    reference = {v['name']:v for v in json.loads((BASE/'composite/evidence.json').read_bytes())['rows']}
    records = json.loads((BASE/'advance/evidence.json').read_bytes())['rows']
    with tempfile.TemporaryDirectory() as cwd:
        checks = controls(advance,build,cwd)
        rows = [compare(owners,roles,build,replay,cwd,row,reference[row['name']]) for row in records]
    need(len(rows)==10 and sum(r['program_complete'] for r in rows)==6 and
         inputs(args,build)==(roles,custody),'coverage')
    return dict(schema='hepta.hia.selfhost-capacity.first-function.v1',head=HEAD,cold_sha256=pin,
                driver_sha256=digest(Path(__file__).read_bytes()),controller=source,link_core_sha256=linker,
                unpack_core_sha256=decoder,controls=checks,rows=rows,default_changed=False)


if __name__=='__main__':
    cold,pin,*paths = sys.argv[1:]
    with patch.dict(os.environ,{'PATH':'/usr/bin:/bin'},clear=True):
        report = run(Path(cold).resolve(strict=True),pin,*(Path(p).resolve(strict=True) for p in paths))
    print(json.dumps(report,sort_keys=True,indent=2))
