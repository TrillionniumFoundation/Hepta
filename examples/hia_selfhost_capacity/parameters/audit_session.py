"""Match the standalone HIA constructor with real cold-qualified component exchanges."""
from collections import Counter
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
sys.path.insert(0,str(BASE))
from continuation import replay
from composite.audit import (need,digest,ROOT,HEAD,asm,verify_program,call,composite,refusal,
                             _INPUT_IMAGE_OBSERVERS,selectors)
from hepta.hia_composite_function_tokens import ObjectTokenDecoder,detached_packet_index
from hepta.hia_instruction_policy_native import transport
from tools.hia_selfhost_capacity import count_nodes

IMAGE = '685effdf0d9f9a0cf0d1cdd050840f5a013c850de55c4a4b73da657d4dc0f876'
SOURCE = '4a5c6fd8d6e6934acd3fbd41d9f70122ef72a1e53c7deda08392c5fb1aeb36aa'
W = struct.Struct('<8Q')


def inputs(cold,pin,owners,previous,first,build):
    roles,custody = replay.inputs(cold,pin,owners,previous,first)
    pins = {
        build/'constructor':IMAGE,
        build/'borrowed.session.hepta':SOURCE,
        build/'borrowed.author.hepta':'64df1893647e2759450d7767c1b4cd9f16fe28374af5c32a7c1e27a37d826eee',
        HERE/'resize.hepta':'3fa22d1a6c771ab7147449eda789abc6db582f1b2e1f564fd2e35f32876f60e7',
        HERE/'rebuild.sh':'4528f5aa202ea647f50bc8da3f770a7c7c0d14e72bca528c2bff2357c9722e38',
        BASE/'borrowed/author.hepta':'6e222bbc5be6219fe5e278f03cf37a594a0fa0a4a192a77ebbf7140bb2190b13',
        BASE/'continuation/replay.py':'ab2291260f401d1c53f1a667bcd8f39ada09c319efd1faa16ffab40ed6ffd394',
        BASE/'continuation/evidence.json':'e1ada22681888c168698421535b082220662e540b13f09fbc5d96ab7e5e12a34',
    }
    for path,expected in pins.items():
        need(digest(path.read_bytes())==expected,'changed '+path.name)
    return roles,custody


def sources(first,build):
    raw = (first/'borrowed.shared.hepta').read_bytes()
    edits = (HERE/'edits.hia.inc').read_bytes()
    required = (BASE/'borrowed/author.hepta').read_bytes().replace(b'590832',str(len(raw)+len(edits)).encode())
    need(required.replace(b'588930',str(len(raw)).encode())==(build/'borrowed.author.hepta').read_bytes(),
         'splice author changes')
    last,parts,n = 0,[],0
    while edits:
        header,edits = edits.split(b'\n',1)
        left,right,length = map(int,header.split())
        need(last<=left<right<=len(raw) and 0<=length<=len(edits),'edit bounds')
        parts.extend([raw[last:left],edits[:length]])
        edits,last,n = edits[length:],right,n+1
    joined = b''.join(parts)+raw[last:]+b''.join((HERE/(name+'.hia.inc')).read_bytes()
                                               for name in ('advance','response','task'))
    need(joined==(build/'borrowed.session.hepta').read_bytes() and n==10,'assembly')
    original = asm.assemble_program(raw)
    verified = asm.assemble_program(joined)
    before = {f['name']:f for f in original.as_dict()['functions']}
    after = {f['name']:f for f in verified.as_dict()['functions']}
    changed = sorted(k for k,v in before.items() if after.get(k)!=v)
    need(changed==['begin','command','definitions','initialize','message','session'] and
         set(before)-set(after)=={'session'},'unchanged components')
    functions = list(after.values())
    blocks = [b for f in functions for b in f['blocks']]
    return dict(sha256=SOURCE,core_sha256=verified.sha256,lines=len(joined.splitlines()),source_bytes=len(joined),
                functions=len(functions),blocks=len(blocks),ops=sum(len(b['ops']) for b in blocks),
                nodes=count_nodes(verified.as_dict()),unchanged=len(before)-len(changed),changed=changed)


def reference(owners,roles,raw,source):
    events,wrapped = [],set()
    with ExitStack() as stack:
        def observe(path,src,schema,factory,image):
            role = roles[image.image_sha256]
            need(Path(path).resolve()==owners/role/'manifest.json','manifest role')
            if image in wrapped:
                return
            wrapped.add(image)
            original = image._entry
            def traced(a,n,b,m,c,k):
                if events and events[-1][0]=='constructor/render' and W.unpack_from(events[-1][2])[1]==0:
                    return original(a,n,b,m,c,k)
                need(0<=n<=1048576 or n==128<<20,'input extent')
                data = ct.string_at(a,n) if n<=1048576 else None
                result = original(a,n,b,m,c,k)
                need(0<result<=min(m,131072),'native extent')
                events.append((role,data,ct.string_at(b,result),ct.addressof(a),ct.addressof(c)))
                return result
            stack.enter_context(patch.object(image,'_entry',traced))
        stack.enter_context(patch.dict(os.environ,selectors(owners),clear=True))
        token = _INPUT_IMAGE_OBSERVERS.set((observe,))
        stack.callback(_INPUT_IMAGE_OBSERVERS.reset,token)
        doc = json.loads(raw)
        core = verify_program(composite.elaborate_program(doc))
        need(core.canonical_bytes==source.canonical_bytes,'full elaboration')
    first,init = events[:2]
    need(first[0]=='constructor/owner' and init[0]=='constructor/render' and
         first[1]==transport([doc,False]) and len(first[2])==64 and len(init[2])==144,'initial exchange')
    tree,index = detached_packet_index(first[1])
    transcript = bytearray(first[2]+init[2])
    calls,ops = len(events),Counter()
    need(calls%4==2 and 6<=calls<=1026,'event count')
    session = events[2][4]
    for i in range(2,calls,4):
        typed,ack,resumed,render = events[i:i+4]
        need([event[0] for event in events[i:i+4]]==['composite-types','constructor/owner',
             'constructor/owner','constructor/render'],'protocol order')
        need(session==typed[4]==resumed[3] and all(e[4]==first[4] for e in [init,ack,resumed,render]),
             'state custody')
        request = 1+(i-2)//4
        kind = W.unpack_from(events[i-1][2])[1]
        need(W.unpack_from(ack[1])[1:4]==(request,kind,0),'ack')
        command = json.loads(typed[1])
        need(command['op']=={1:'init',2:'parameters',3:'resolve',5:'task_protocol'}[kind],'command')
        ops[command['op']] += 1
        for blob in [typed[1],typed[2],ack[1],ack[2],resumed[2],render[2]]:
            transcript += struct.pack('<Q',len(blob))+blob
    terminal = W.unpack_from(events[-2][2])
    need(terminal[1:5]==(2,0,2000,3) and terminal[7]==0 and W.unpack_from(events[-1][2])[1]==0,
         'constructor completion')
    decoder = ObjectTokenDecoder(index)
    decoder.feed(events[-1][2][64:],final=True)
    final = decoder.root
    need(decoder.complete and final[:3]==[3,terminal[5],False] and final[3] is tree[0] and
         [row[0] for row in final[4]]==[fn['name'] for fn in doc['functions']],'complete registry')
    return bytes(transcript),ops,calls


def invalid_cases(raw):
    for change in ('input','output','effects','name','registry','duplicate'):
        doc = json.loads(raw)
        fn = doc['functions'][0]
        if change=='input':
            fn['params'][0]['type'] = 'Gone'
        elif change=='output':
            fn['returns'][0] = 'Gone'
        elif change=='effects':
            fn['effects'].append('gone')
        elif change=='name':
            fn['name'] = '0bad'
        elif change=='registry':
            tasks = [t for t in doc['types'] if t['kind']=='task']
            if not tasks:
                continue
            tasks[0]['poll'] = 'absent'
        elif change=='duplicate':
            fn['params'].append(fn['params'][0])
        yield change,json.dumps(doc,separators=(',',':')).encode()


def controls(first,tool,cwd):
    rows,counts = [],Counter()
    for p in json.loads((BASE/'composite/evidence.json').read_bytes())['rows']:
        raw = (ROOT/p['name']).read_bytes()
        for label,data in invalid_cases(raw):
            code = refusal(verify_program,data)
            call(first/'handoff',data,cwd,2 if label=='name' else 0)
            call(tool,data,cwd,2)
            counts['already_refused' if label=='name' else 'additional_refusals'] += 1
            rows.append([p['name'],label,code,digest(data)])
    raw = (ROOT/'examples/hia_program/generic_owned_enum.hepta').read_bytes()
    late = raw.replace(b'"variant": "ok"',b'"variant": "xx"')
    baseline = call(tool,raw,cwd)
    need(refusal(verify_program,late)=='E_HIA_TYPE' and baseline==call(tool,late,cwd),'post-constructor check')
    need(baseline==call(tool,raw.ljust(49920),cwd),'byte limit')
    for data in [raw.ljust(49921),raw.replace(b'composite.v1',b'composite.v4'),
                 (ROOT/'examples/hia_safe_core/scalar_add.core.hepta').read_bytes()]:
        verify_program(data)
        call(tool,data,cwd,2)
        counts['valid_outside_profile'] += 1
    need(counts['already_refused']==5 and counts['additional_refusals']==22,'controls')
    return dict(counts=counts,probes=rows,late_error_sha256=digest(late))


def run(cold,pin,owners,previous,first,build):
    roles,custody = inputs(cold,pin,owners,previous,first,build)
    source = sources(first,build)
    rows,totals,all_ops = [],Counter(),Counter()
    with tempfile.TemporaryDirectory() as cwd:
        probes = controls(first,build/'constructor',cwd)
        for p in json.loads((BASE/'continuation/evidence.json').read_bytes())['rows']:
            raw = (ROOT/p['name']).read_bytes()
            if p['variant']=='sorted':
                raw = json.dumps(json.loads(raw),sort_keys=True).encode()
            need(digest(raw)==p['input_sha256'],'original source')
            verified = verify_program(raw)
            expected,ops,calls = reference(owners,roles,raw,verified)
            actual = call(build/'constructor',raw,cwd)
            need(actual==expected,'whole exchange '+p['name'])
            rows.append(dict(name=p['name'],variant=p['variant'],input_sha256=digest(raw),commands=ops,
                             native_calls=calls,bytes=len(actual),transcript_sha256=digest(actual)))
            if p['variant']=='original':
                totals.update(files=1,calls=calls,rounds=sum(ops.values()))
                all_ops.update(ops)
    need(len(rows)==10 and totals['files']==5 and totals['rounds']==32 and
         inputs(cold,pin,owners,previous,first,build)==(roles,custody),'coverage or drift')
    return dict(schema='hepta.hia.selfhost-capacity.constructor.v1',head=HEAD,driver_sha256=digest(Path(__file__).read_bytes()),
                image_sha256=IMAGE,image_bytes=(build/'constructor').stat().st_size,cold_sha256=pin,source=source,
                original_counts=totals,original_commands=all_ops,controls=probes,rows=rows,
                constructor_only=True,default_changed=False)


if __name__=='__main__':
    cold,pin,*paths = sys.argv[1:]
    with patch.dict(os.environ,{'PATH':'/usr/bin:/bin'},clear=True):
        report = run(Path(cold).resolve(strict=True),pin,*(Path(p).resolve(strict=True) for p in paths))
    print(json.dumps(report,sort_keys=True,indent=2))
