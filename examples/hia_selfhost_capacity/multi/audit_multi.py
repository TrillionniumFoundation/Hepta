"""Replay all source functions and generated helpers and compare the exact machine output."""
from contextlib import ExitStack
import ctypes as ct
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path[:0] = [str(HERE),str(BASE)]
from bound_modules import model,asm,verify_program,digest,need,refusal,IMAGE,UNPACK
from lower import audit_lower as lower
from functions import audit_packets as packets
from composite.audit import execute,prepare,inspect_object_symbols,IMPORTS
from composite.audit import _INPUT_IMAGE_OBSERVERS,selectors,ROOT,HEAD,call,composite,invalid

HASHES = {'input':'5681cdb00ec31f498bc32f1f59f638f4b1639ff43af9af5419739f9d6a3ffe8d',
          'output':'d8cd4008f20ae3e473ea0b78aa576273a5b26604671ab0416ff21b64cffeb5a4'}


def inputs(args,build):
    pins = {
        HERE/'bound_modules.py':'cce9ace27481f1ef5f94107ad3b92389bfe6deed1d8ccd17000f44a07165f014',
        HERE/'rebuild.sh':'e8c64791983e9c50b286a296579414c85a3f50ed11efdefb229aced5f43812a4',
        HERE/'replay.sh':'db551fbf19cfd61f37de98d1c7d7268acaae63b74b6d47642dc35ce58a658907',
        HERE/'plans.list':'b1b67bdeec4b2ea5685c5c1c61932d16cdbcd120af71b22c5097c5f69d438173',
        BASE/'lower/audit_lower.py':'6678e87e334d4d608fc86e3e2eeb2274640bc7f7067f06812c6a7be7df9afa3a',
        BASE/'lower/evidence.json':'e6a6f1cddec4b5cf540de01f146317eab7684bba40e2c241ed7abda9d731e64e',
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
    return lower.inputs(args[:-1],args[-1])


def splice(build):
    out = build/'borrowed.out'
    bundle = (build/'unpack.hepta').read_bytes()+(build/'driver').read_bytes()
    need(bundle==(build/'bundle').read_bytes(),'decoder source')
    sources = [('table','table_edit',(build/'table_edit').read_bytes()),
               ('driver','handoff',(build/'driver').read_bytes()),
               ('decimal','decimal',bundle),('decode','decode',bundle)]
    for key,output,data in sources:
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
        need((out/output).read_bytes()==b''.join(parts)+data[previous:],'splice')
    driver = (out/'handoff').read_bytes()+(out/'decimal').read_bytes()+b''.join(
        (HERE/(p+'.hia.inc')).read_bytes() for p in ['outer','control','schema','wire','lease','imports'])
    decoder = (HERE/'unpack.hia.inc').read_bytes()+(out/'decode').read_bytes()
    need(driver==(out/'driver').read_bytes() and decoder==(out/'unpack.hepta').read_bytes(),'generated input')
    before = asm.assemble_program((build/'table_edit').read_bytes())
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
                if role=='task-helpers':
                    need(m==4194304 and k==2097152 and 'helper' not in leases,'helper capacity')
                    leases['helper'] = address(c)
                    need(len(set(leases.values()))==4,'distinct helper lease')
                elif role!='composite-types':
                    group = role.split('/')[0]
                    need(group in ('outer','functions') and m==65536,'dispatch')
                    need(k==(83886080 if group=='outer' else 201326592) and
                         leases.setdefault(group,address(c))==address(c),'work lease')
                if n==2097152:
                    need(role=='outer/owner' and address(a)==leases.pop('helper'),'helper transfer')
                    wire = b''
                elif n==201326592:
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
                    done = struct.unpack_from('<Q',reply,8)[0]==0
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
    return wrapped,payload,events


def controls(advance,previous,build,cwd):
    checks = lower.controls(advance,build,cwd)
    out = build/'borrowed.out'
    program = (out/'driver').read_bytes()
    call(previous/'borrowed.out/link',program,cwd,2)
    for data in [program[:program.index(b'fn z0(')],program.replace(b') 165516',b') 165515')]:
        need(data!=program,'helper binding')
        call(out/'link',data,cwd,2)
    raw = (ROOT/'examples/hia_program/cooperative_task.hepta').read_bytes()
    early = call(previous/'flow',raw,cwd)
    call(previous/'unpack',b'P'+early,cwd,2)
    call(build/'unpack',b'P'+early,cwd,2)
    tape = call(build/'flow',raw,cwd)
    need(tape.startswith(early),'first complete prefix')
    last = tape.rindex(b'HIAOTK01')
    handle = struct.pack('<Q',(1<<63)+1024)
    at = tape.index(handle,last)
    missing = tape[:at]+struct.pack('<Q',(1<<63)+1030)+tape[at+8:]
    repeated = tape[:at]+struct.pack('<Q',(1<<63)+1025)+tape[at+8:]
    user = tape[:at]+struct.pack('<Q',1<<63)+tape[at+8:]
    for data in (missing,repeated,user):
        call(build/'unpack',b'P'+data,cwd,2)
    refused = {}
    for action in ('task.create','task.join'):
        doc = json.loads(raw)
        stmt = next(op for fn in doc['functions'] for block in fn['blocks']
                    for op in block['ops'] if op['op']==action)
        stmt['args'] = ['absent']
        data = json.dumps(doc,separators=(',',':')).encode()
        reason = refusal(verify_program,data)
        call(previous/'flow',data,cwd)
        call(build/'flow',data,cwd,2)
        refused[action] = dict(code=reason,input_sha256=digest(data))
    checks.update(added_declarations=2,additional_stream_refusals=4,late_task_refusals=refused)
    return checks


def detached(payload,events):
    tree,source = packets.detached_packet_index(payload[0])
    _,outer = packets.detached_packet_index(payload[2])
    users,helpers = [],[]
    def add(value,items,offset):
        key = (1<<63)+offset+len(items)
        need(key not in outer and len(items)<64,'fresh handle')
        items.append(value)
        outer[key] = value
    pending = None
    for role,wire,reply in events:
        words = struct.unpack_from('<8Q',reply)
        if role=='functions/render' and words[1]==0:
            need(pending is None and words[3]==1 and words[7]==len(reply)-64,'complete function')
            pending = packets.ObjectTokenDecoder(source).feed(reply[64:],final=True)
        elif role=='task-helpers':
            need(pending is None and words[1]==0 and words[4]==len(reply)-64,'complete helper')
            helper = json.loads(reply[64:])['helper']
            need(helper['name']=='h2internal_'+str(words[3]),'helper name')
            pending = helper
        elif role=='outer/owner' and words[1] in (4,5):
            need(pending is not None,'lease without function')
            if words[1]==4:
                add(pending,users,0)
            else:
                add(pending,helpers,1024)
            need(outer[words[5]] is pending and words[6:]==(len(users),len(helpers)),'lease receipt')
            pending = None
    result = packets.ObjectTokenDecoder(outer).feed(payload[-1][64:],final=True)
    need(pending is None and result['functions']==users+helpers and
         len(users)==len(tree[0]['functions']),'outer objects')
    return result,len(users),len(helpers)


def renamed(owners,roles,build,cwd):
    raw = (ROOT/'examples/hia_program/cooperative_task.hepta').read_bytes()
    doc = json.loads(raw.replace(b'poll_owned',b'poll_component').replace(b'cancel_owned',b'cancel_job'))
    fns = doc['functions']
    fns[0],fns[1] = fns[1],fns[0]
    data = json.dumps(doc,separators=(',',':')).encode()
    program = verify_program(data)
    expected,payload,events = capture(owners,roles,data,program)
    tape = call(build/'flow',data,cwd)
    need(tape==expected,'renamed transcript')
    detached_core,users,helpers = detached(payload,events)
    core = call(build/'unpack',b'P'+tape,cwd)
    need(json.loads(core)==detached_core==program.as_dict() and
         verify_program(core).canonical_bytes==program.canonical_bytes,'renamed Core')
    text = call(build/'render',core,cwd)
    need(asm.assemble_program(text).canonical_bytes==program.canonical_bytes,'renamed assembly')
    product = call(build/'borrowed',text,cwd)
    need(digest(product)=='0e38016c008918bb95ef7e4791f6c92f760ec64a38f01b7bc47402c826b76343','renamed object')
    return dict(users=users,helpers=helpers,input_sha256=digest(data),transcript_sha256=digest(tape),
                assembly_sha256=digest(text),product_sha256=digest(product))


def exercise(cwd,raw,assembly,product,reference):
    source,core,selected,header,wire = prepare(raw,'elaborated-core',[])
    need(assembly==wire and not header and core.sha256==reference['core_sha256'],'direct comparison')
    table = inspect_object_symbols(product,'ELF64',62)
    need(table['defined']==selected.scalar_entrypoints and table['undefined']<=IMPORTS,'ELF contract')
    path = Path(cwd)/Path(reference['name']).with_suffix('.o').name
    image = path.with_suffix('.so')
    path.write_bytes(product)
    subprocess.run(['/usr/bin/ld','-shared','-z','noexecstack','-z','now','-o',image,path],
                   cwd=cwd,env={'PATH':'/usr/bin:/bin'},check=True,timeout=20)
    result = execute(image,source,selected)
    need(all(reference[k]==v for k,v in result.items()),'machine comparison')
    return result


def compare(owners,roles,build,replay,cwd,row,reference):
    name = row['name']
    stem = Path(name).stem
    raw = (ROOT/name).read_bytes()
    original = row['variant']=='original'
    if not original:
        raw = json.dumps(json.loads(raw),sort_keys=True).encode()
    need(digest(raw)==row['input_sha256'],'source')
    program = verify_program(raw)
    expected,payload,events = capture(owners,roles,raw,program)
    tape = call(build/'flow',raw,cwd)
    need(tape==expected and digest(tape[:row['transcript_bytes']])==row['transcript_sha256'],
         'transcript and previous prefix')
    function = call(build/'unpack',b'F'+tape,cwd)
    core = program.as_dict()
    need(core['functions'][0]==json.loads(function) and digest(function)==row['function_sha256'],
         'first function')
    checked,users,helpers = detached(payload,events)
    data = call(build/'unpack',b'P'+tape,cwd)
    primitive = verify_program(data)
    need(json.loads(data)==checked==core and primitive.canonical_bytes==program.canonical_bytes,
         'full Core')
    assembly = call(build/'render',data,cwd)
    need(asm.assemble_program(assembly).canonical_bytes==program.canonical_bytes,'rendered assembly')
    product = call(build/'borrowed',assembly,cwd)
    need(digest(assembly)==reference['assembly_sha256'] and digest(product)==reference['product_sha256'],
         'baseline product')
    output = dict(name=name,variant=row['variant'],input_sha256=digest(raw),users=users,helpers=helpers,
                  transcript_sha256=digest(tape),prefix_bytes=row['transcript_bytes'],
                  calls=len(events),services=sum(r=='composite-types' for r,w,v in events),
                  payloads=len(payload),transcript_bytes=len(tape),json_sha256=digest(data),
                  core_sha256=primitive.sha256,assembly_sha256=digest(assembly),
                  product_sha256=digest(product),product_bytes=len(product))
    artifacts = {'input':raw,'bin':tape,'function.json':function,'core.json':data,'hepta':assembly,'o':product}
    if original:
        for suffix,blob in artifacts.items():
            need((replay/(stem+'.'+suffix)).read_bytes()==blob,'standalone '+suffix)
        output['machine'] = exercise(cwd,raw,assembly,product,reference)
        field,bad = invalid(stem,raw)
        reason = refusal(verify_program,bad)
        need(reason==reference['negative']['code'],'negative code')
        call(build/'flow',bad,cwd,2)
        output['negative'] = dict(field=field,code=reason,input_sha256=digest(bad))
    return output


def run(cold,pin,owners,direct,initial,session,registration,links,advance,previous,build,replay):
    args = cold,pin,owners,direct,initial,session,registration,links,advance,previous
    roles,custody = inputs(args,build)
    linker,decoder = splice(build)
    _,source = model(direct,build)
    reference = {v['name']:v for v in json.loads((BASE/'composite/evidence.json').read_bytes())['rows']}
    records = json.loads((BASE/'lower/evidence.json').read_bytes())['rows']
    with tempfile.TemporaryDirectory() as cwd:
        checks = controls(advance,previous,build,cwd)
        checks['renamed'] = renamed(owners,roles,build,cwd)
        rows = [compare(owners,roles,build,replay,cwd,row,reference[row['name']]) for row in records]
    need(len(rows)==10 and sum(r['users'] for r in rows)==24 and sum(r['helpers'] for r in rows)==20
         and inputs(args,build)==(roles,custody),'coverage')
    return dict(schema='hepta.hia.selfhost-capacity.multiple-functions.v1',head=HEAD,cold_sha256=pin,
                driver_sha256=digest(Path(__file__).read_bytes()),controller=source,link_core_sha256=linker,
                unpack_core_sha256=decoder,controls=checks,rows=rows,default_changed=False)





if __name__=='__main__':
    cold,pin,*paths = sys.argv[1:]
    with patch.dict(os.environ,{'PATH':'/usr/bin:/bin'},clear=True):
        report = run(Path(cold).resolve(strict=True),pin,*(Path(p).resolve(strict=True) for p in paths))
    print(json.dumps(report,sort_keys=True,indent=2))
