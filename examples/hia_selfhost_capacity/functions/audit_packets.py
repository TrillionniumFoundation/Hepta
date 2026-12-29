"""Match native registration with the two real constructor-to-lowering packets."""
from contextlib import ExitStack
import ctypes as ct
import json
import os
from pathlib import Path
import re
import struct
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0,str(BASE))
from parameters import audit_session
from composite.audit import (need,digest,ROOT,HEAD,asm,verify_program,call,composite,refusal,
                             _INPUT_IMAGE_OBSERVERS,selectors)
from hepta.hia_composite_function_tokens import ObjectTokenDecoder,detached_packet_index
from hepta.hia_instruction_policy_native import transport
from tools.hia_selfhost_capacity import count_nodes

IMAGES = {'envelope':'789739336029e91aefd271f2803740a78ed56f8a81aacfbb6f5323e7db155cee',
          'admission':'23f9e7eb5057039cb0f7220e946953d1cab272004369362e973ba6b403864c4d'}
SOURCES = {'envelope':'c85af1030f3cbccb1c856499bd1c160042665c58e723de92b1c74beb414dd4d8',
           'admission':'714d1afc2582539c45824b834a5fa927115dea81bc40cd3c0c200887b18b4b04'}


def inputs(cold,pin,owners,packet,first,session,build):
    roles,custody = audit_session.inputs(cold,pin,owners,packet,first,session)
    pins = {
        **{build/name:sha for name,sha in IMAGES.items()},
        **{build/('borrowed.'+name+'.hepta'):sha for name,sha in SOURCES.items()},
        HERE/'bind.hepta':'2909987c92106cb02883e9e4d162454ed76edbc3746e683fe14adc9323840331',
        HERE/'resize.hepta':'31489198f4dc3e6c490e8344bc92aeb92f157e53d1b0a696468e47f5d003faf2',
        HERE/'rebuild.sh':'7d06e7831d4941681c9d0c4a3b7869a2deb11f4815a0386465a0aca1ab482a82',
        BASE/'parameters/task.hia.inc':'3e337de81c681fd9b10b0b8f68e49efc50637f6fea4fb22576f41d7de99892e4',
        BASE/'parameters/audit_session.py':'05a093afb1e2abc99052882cf56f833ceddcd70e9addc67910f27571e08daa37',
        BASE/'parameters/evidence.json':'f29559813f65258825ef73668b5f922bfb445ffae852c0ad28a86c2fd63462a8',
    }
    for path,expected in pins.items():
        need(digest(path.read_bytes())==expected,'changed '+path.name)
    return roles,custody


def source_check(session,build):
    original = (session/'borrowed.session.hepta').read_bytes()
    edits = (HERE/'envelope.hia.inc').read_bytes()
    parts,last = [],0
    for _ in range(2):
        header,edits = edits.split(b'\n',1)
        left,right,size = map(int,header.split())
        need(last<=left<right<=len(original) and 0<size<=len(edits),'edit')
        parts.extend([original[last:left],edits[:size]])
        last,edits = right,edits[size:]
    src = b''.join(parts)+original[last:]
    need(not edits and src==(build/'borrowed.envelope.hepta').read_bytes(),'envelope')
    initial = asm.assemble_program(original).as_dict()
    final = asm.assemble_program(src)
    final_fns = final.as_dict()['functions']
    changed = [f['name'] for f,g in zip(initial['functions'],final_fns,strict=True) if f!=g]
    need(changed==['cycle'],'unexpected replacement')
    task = (BASE/'parameters/task.hia.inc').read_bytes()
    text = b''.join((HERE/(name+'.hia.inc')).read_bytes() for name in ['payload','registry','dispatch'])
    text += task[task.index(b'fn number('):]
    expected = []
    for module,prefix in [('composite_function_admit','a'),('composite_outer_owner','b')]:
        data = (ROOT/'examples/hia_bootstrap'/(module+'.hepta')).read_bytes()
        body = data.split(b'\n',1)[1]
        text += re.sub(rb'(?m)(?<=^fn )f(?=\d+\()|(?<="function":")f(?=\d+")',prefix.encode(),body)
        for fn in asm.assemble_program(data).as_dict()['functions']:
            fn['name'] = prefix+fn['name'][1:]
            for block in fn['blocks']:
                for op in block['ops']:
                    if op['op']=='call':
                        op['attrs']['function'] = prefix+op['attrs']['function'][1:]
            expected.append(fn)
    need(text==(build/'borrowed.admission.hepta').read_bytes(),'bound source')
    verified = asm.assemble_program(text)
    need(expected==verified.as_dict()['functions'][-len(expected):],'kernel body mismatch')
    result = {}
    for name,raw,core in [('envelope',src,final),('admission',text,verified)]:
        fns = core.as_dict()['functions']
        blocks = [block for fn in fns for block in fn['blocks']]
        result[name] = dict(source_sha256=SOURCES[name],image_sha256=IMAGES[name],
                            bytes=(build/name).stat().st_size,source_bytes=len(raw),lines=len(raw.splitlines()),
                            functions=len(fns),blocks=len(blocks),ops=sum(len(b['ops']) for b in blocks),
                            nodes=count_nodes(core.as_dict()),core_sha256=core.sha256)
    return result


def capture(owners,roles,raw,source):
    observed,wrapped = {},set()
    with ExitStack() as stack:
        def observe(path,src,schema,factory,image):
            role = roles[image.image_sha256]
            need(Path(path).resolve()==owners/role/'manifest.json','manifest role')
            if image in wrapped or role not in ('functions/admit','outer/owner'):
                return
            wrapped.add(image)
            original = image._entry
            def traced(a,n,b,m,c,k):
                if role in observed:
                    return original(a,n,b,m,c,k)
                need(0<n<=400092,'initial input extent')
                data = ct.string_at(a,n)
                result = original(a,n,b,m,c,k)
                need(result==64 and data==ct.string_at(a,n),'packet changed')
                observed[role] = data,ct.string_at(b,result)
                return result
            stack.enter_context(patch.object(image,'_entry',traced))
        stack.enter_context(patch.dict(os.environ,selectors(owners),clear=True))
        token = _INPUT_IMAGE_OBSERVERS.set((observe,))
        stack.callback(_INPUT_IMAGE_OBSERVERS.reset,token)
        checked = verify_program(composite.elaborate_program(json.loads(raw)))
        need(checked.canonical_bytes==source.canonical_bytes,'reference')
    return observed['functions/admit'],observed['outer/owner']


def terminal(transcript):
    at = 208
    while at<len(transcript):
        for i in range(6):
            size, = struct.unpack_from('<Q',transcript,at)
            at += 8
            packet = transcript[at:at+size]
            at += size
    need(at==len(transcript) and struct.unpack_from('<8Q',packet)[1:4]==(0,0,1),'terminal record')
    return packet


def compare(owners,roles,packet,session,build,cwd,row):
    raw = (ROOT/row['name']).read_bytes()
    if row['variant']=='sorted':
        raw = json.dumps(json.loads(raw),sort_keys=True).encode()
    need(digest(raw)==row['input_sha256'],'source')
    checked = verify_program(raw)
    body = call(packet/'packet',raw,cwd)
    transcript = call(session/'constructor',raw,cwd)
    need(digest(transcript)==row['transcript_sha256'],'prior calls')
    final = terminal(transcript)
    source = call(build/'envelope',raw,cwd)
    need(source==body+final,'envelope mismatch')
    tree,index = detached_packet_index(body)
    decoder = ObjectTokenDecoder(index)
    decoder.feed(final[64:],final=True)
    need(decoder.complete and decoder.root[3] is tree[0] and decoder.root[5]==[],'source identity')
    registry = [r[:3] for r in decoder.root[4]]
    need([r[3] for r in decoder.root[4]]==tree[0]['functions'],'function inventory')
    (fn,admit),(outer,owner) = capture(owners,roles,raw,checked)
    need(fn==transport([tree[0],registry,[],0,0,False,0]) and
         outer==transport([tree[0],registry,0,0,[],[]]),'independent serialization')
    expected = struct.pack('<QQ',len(fn),len(outer))+admit+owner+fn+outer
    product = call(build/'admission',source,cwd)
    need(product==expected,'native bytes')
    return dict(name=row['name'],variant=row['variant'],input_sha256=digest(raw),
                envelope_sha256=digest(source),product_sha256=digest(product),registry_rows=len(registry),
                functions_bytes=len(fn),outer_bytes=len(outer),product_bytes=len(product))


def controls(build,cwd):
    raw = (ROOT/'examples/hia_program/generic_owned_enum.hepta').read_bytes()
    data = call(build/'envelope',raw,cwd)
    at = 16+struct.unpack_from('<Q',data,8)[0]
    def change(index,value):
        buf = bytearray(data)
        struct.pack_into('<Q',buf,index,value)
        return bytes(buf)
    bad = dict(short=data[:60],missing=data[:at],trailing=data+b'x',truncated=data[:-1],
               legacy=change(at+112+8,1),stage=change(at+80+8,2),profile=change(at+96+8,4),
               registry=change(at+144+8,65),signature=change(at+160+8,3),
               reference=change(at+176+8,24),origins=change(len(data)-8,1))
    for key,case in bad.items():
        need(case!=data,'mutation '+key)
        call(build/'admission',case,cwd,2)
    for label,value in audit_session.invalid_cases(raw):
        call(build/'envelope',value,cwd,2)
    late = raw.replace(b'"variant": "ok"',b'"variant": "xx"')
    need(refusal(verify_program,late)=='E_HIA_TYPE','full verifier')
    message = call(build/'envelope',late,cwd)
    need(message!=data and call(build/'admission',message,cwd)!=call(build/'admission',data,cwd),
         'snapshot binding')
    return dict(refused={k:digest(v) for k,v in bad.items()},late_error_sha256=digest(late))


def run(cold,pin,owners,packet,first,session,build):
    roles,custody = inputs(cold,pin,owners,packet,first,session,build)
    programs = source_check(session,build)
    with tempfile.TemporaryDirectory() as cwd:
        probes = controls(build,cwd)
        records = json.loads((BASE/'parameters/evidence.json').read_bytes())['rows']
        rows = [compare(owners,roles,packet,session,build,cwd,row) for row in records]
    need(len(rows)==10 and inputs(cold,pin,owners,packet,first,session,build)==(roles,custody),'coverage')
    return dict(schema='hepta.hia.selfhost-capacity.registration.v1',head=HEAD,
                driver_sha256=digest(Path(__file__).read_bytes()),programs=programs,cold_sha256=pin,
                rows=rows,controls=probes,initialization_only=True,default_changed=False)


if __name__=='__main__':
    cold,pin,*paths = sys.argv[1:]
    with patch.dict(os.environ,{'PATH':'/usr/bin:/bin'},clear=True):
        report = run(Path(cold).resolve(strict=True),pin,*(Path(p).resolve(strict=True) for p in paths))
    print(json.dumps(report,sort_keys=True,indent=2))
