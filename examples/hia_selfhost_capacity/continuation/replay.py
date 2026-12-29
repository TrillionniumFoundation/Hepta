"""Observe a fully qualified constructor's first exchange and compare standalone HIA transcripts."""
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
from composite import audit
from composite.audit import (need,digest,ROOT,HEAD,asm,verify_program,HIAProgramRejected,call,composite,
                             _INPUT_IMAGE_OBSERVERS,selectors)
from hepta.hia_composite_function_tokens import ObjectTokenDecoder,detached_packet_index
from hepta.hia_instruction_policy_native import transport
from tools.hia_selfhost_capacity import count_nodes

IMAGE = '6fb09c8ea7df650c9a8a90cc23a25abc270fae6d3bcc6ce4c877aff35b2a46ee'
SOURCE = '27f4abd62efb15e5eb402862f40635043d00e4fd7727adf53744723e1c5aa8cc'
HEADER = b'hia-asm.v1 hepta.hia.program.v9 selfhost_exec\n'


def inputs(cold,pin,owners,previous,build):
    roles,custody = audit.inputs(cold,pin,owners,previous)
    pins = {
        build/'handoff': IMAGE,
        build/'borrowed.shared.hepta': SOURCE,
        build/'borrowed.share':'fc343d8decb37f1f7cd599f25a0e0a1fa871ef55a0ae2ca2e06c2c16bc2609c7',
        build/'borrowed.author':'27421d03f71dd593e7a7b4fc66c4a12b59dde56bdab2cd9af0b99ce2902a2e32',
        build/'borrowed.merged':'87d9b96b138da15b766b7558ace7ca2c46afa58551f2dab4b0767eb682e25724',
        build/'borrowed.merged.hepta':'40dcbdc6a970dbe0eb3e38e783096d6172939dffe2b2549cacf2dca6a90a6ad5',
        HERE/'rebuild.sh':'8d7c79c74a426783451e8553b2e0cd2cb45e17b52716561147206d09c3acef80',
        HERE/'share.hepta':'51a951b0984e4dcd0947dc37911d2d070c5b2a00c47f2ccb63ffd729be4833f3',
        HERE/'author.hepta':'6f63500137aa8ac984aa6c7251689b84bf53b7287189b08abb6fc431a2430efc',
        BASE/'composite/audit.py':'e56365da0187baea3c6fc018dd0b8bd698f88023a2531d096f6dd12305416caf',
        BASE/'composite/evidence.json':'af4dc2729bf0f3e1e7ae91c43996754ea44138c7bab0217994d277c29a6b7c54',
    }
    for path,expected in pins.items():
        need(digest(path.read_bytes())==expected,'changed '+path.name)
    return roles,custody


def sources(previous,build,cwd):
    merged = (build/'borrowed.merged.hepta').read_bytes()
    shared = (build/'borrowed.shared.hepta').read_bytes()
    base = HEADER+b''.join((HERE/(name+'.hia.inc')).read_bytes() for name in ['entry','frames','serialize'])
    functions = []
    for module,prefix in [('borrowed.packet',b'f'),('composite_constructor_owner',b'c'),
                          ('composite_constructor_render',b'r'),('composite_types',b't')]:
        raw = (previous/(module+'.hepta')).read_bytes()
        original = asm.assemble_program(raw)
        body = raw.split(b'\n',1)[1]
        rebound = re.sub(rb'(?m)(?<=^fn )f(?=\d+\()|(?<="function":")f(?=\d+")',prefix,body)
        need(call(build/'borrowed.author',raw,cwd)==rebound,module)
        base += rebound
        for fn in original.as_dict()['functions']:
            def rename(name):
                return prefix.decode()+name[1:] if name.startswith('f') else name
            fn['name'] = rename(fn['name'])
            for block in fn['blocks']:
                for op in block['ops']:
                    if op['op']=='call':
                        op['attrs']['function'] = rename(op['attrs']['function'])
            functions.append(fn)
    need(base==merged,'HIA author')
    try:
        asm.assemble_program(merged)
    except asm.HIAAssemblyRejected as exc:
        need(exc.code=='E_HIA_ASSEMBLY_LIMIT' and len(merged.splitlines())>asm.MAX_LINES,'old line limit')
    else:
        raise ValueError('unshared control unexpectedly passed')
    core = asm.assemble_program(shared)
    doc = core.as_dict()
    driver = doc['functions'][:11]
    need(driver[-1]['name']=='plain' and functions[0]['name']=='packet','function order')
    aliases = {'t'+str(i):'f'+str(i-71) for i in range(84,93)}
    seen,checked = {},[]
    for fn in functions:
        key = fn['name']
        fn['name'] = aliases.get(key,key)
        for block in fn['blocks']:
            for op in block['ops']:
                if op['op']=='call':
                    old = op['attrs']['function']
                    op['attrs']['function'] = aliases.get(old,old)
        if key in aliases:
            need(fn==seen[fn['name']],'shared Core difference '+key)
            checked.append(key)
        else:
            need(key not in seen,'duplicate '+key)
            seen[key] = fn
    need(checked==list(aliases) and list(seen.values())==doc['functions'][11:],'Core readback')
    # Retain the label and length of both copies while changing one literal.
    for fragment in [b'\nfn f13(',b'\nfn t84(']:
        at = merged.index(b'{"value":',merged.index(fragment))+9
        changed = merged[:at]+bytes([48 if merged[at]!=48 else 49])+merged[at+1:]
        call(build/'borrowed.share',changed,cwd,2)
    fns = doc['functions']
    blocks = [b for fn in fns for b in fn['blocks']]
    return dict(source_sha256=SOURCE,aliases=aliases,functions=len(fns),blocks=len(blocks),
                ops=sum(len(b['ops']) for b in blocks),nodes=count_nodes(doc),core_sha256=core.sha256,
                lines=len(shared.splitlines()),previous_lines=len(merged.splitlines()),
                source_bytes=len(shared),previous_source_bytes=len(merged),disagreement_refused=2)


def observe_exchange(owners,roles,raw,source):
    """Read the actual first six native calls through the normal HIA protocol."""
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
                if len(events)>=6:
                    return original(a,n,b,m,c,k)
                need(0<=n<=65536 or n==128<<20,'first input extent')
                data = ct.string_at(a,n) if n<=65536 else None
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
        need(core.canonical_bytes==source.canonical_bytes,'complete reference')
    ctor,render,typed,ack,resume,params = events
    need([e[0] for e in events]==['constructor/owner','constructor/render','composite-types',
                                  'constructor/owner','constructor/owner','constructor/render'],'event order')
    need(ctor[1]==transport([doc,False]) and render[1]==params[1]==b'' and
         typed[4]==resume[3] and len({e[4] for e in events if e is not typed})==1,'custody')
    tree,index = detached_packet_index(ctor[1])
    commands = []
    for packet in [render[2],params[2]]:
        decoder = ObjectTokenDecoder(index)
        decoder.feed(packet[64:],final=True)
        need(decoder.complete,'complete token stream')
        commands.append(decoder.root)
    first,second = commands
    need(first[0]==1 and first[1] is tree[0]['types'] and second[0]==2 and
         second[1] is tree[0]['functions'][0]['params'],'first parameters')
    request = json.loads(typed[1])
    need(request==dict(op='init',definitions=first[1],recursive_chain=first[2],partial_records=first[3]),
         'typed service command')
    need([len(blob) for blob in (ctor[2],render[2],ack[1],ack[2],resume[2],params[2])]==
         [64,144,64,64,64,112],'record layout')
    return ctor[2]+render[2]+ack[1]+ack[2]+resume[2]+params[2]+typed[2]+typed[1]


def controls(build,cwd):
    raw = (ROOT/'examples/hia_program/generic_owned_enum.hepta').read_bytes()
    bad = dict(truncated=raw[:20],duplicate=raw.replace(b'{',b'{"schema":"a",',1),
               unknown=raw.replace(b'composite.v1',b'composite.v5'),
               kind=raw.replace(b'"enum"',b'"unknown"',1),quote=raw.replace(b'Choice',b'Cho\\"ce',1),
               length=raw.replace(b'Choice',b'X'*129,1))
    limited = dict(v4=raw.replace(b'composite.v1',b'composite.v4'),oversize=raw.ljust(49921),
                   primitive=(ROOT/'examples/hia_safe_core/scalar_add.core.hepta').read_bytes())
    refused = {}
    for name,data in {**bad,**limited}.items():
        need(data!=raw,'missing mutation '+name)
        if name in limited:
            verify_program(data)
            code = 'outside_profile'
        else:
            code = audit.refusal(verify_program,data)
        for tool in ('borrowed.merged','handoff'):
            call(build/tool,data,cwd,2)
        refused[name] = dict(sha256=digest(data),source=code)
    padded = call(build/'handoff',raw.ljust(49920),cwd)
    need(padded==call(build/'handoff',raw,cwd),'maximum input')
    # A function-body error occurs after this exchange. Equal transcripts must
    # never be treated as proof that the original or generated program is valid.
    later = raw.replace(b'"variant": "ok"',b'"variant": "xx"')
    need(audit.refusal(verify_program,later)=='E_HIA_TYPE' and
         call(build/'handoff',later,cwd)==padded,'late-check control')
    return dict(refused=refused,maximum_bytes=49920,later_error_sha256=digest(later))


def run(cold,pin,owners,previous,build):
    roles,custody = inputs(cold,pin,owners,previous,build)
    prior = json.loads((BASE/'composite/evidence.json').read_bytes())
    rows = []
    with tempfile.TemporaryDirectory() as cwd:
        linked = sources(previous,build,cwd)
        probes = controls(build,cwd)
        for p in prior['rows']:
            raw = (ROOT/p['name']).read_bytes()
            need(digest(raw)==p['raw_sha256'],'original input')
            for variant,data in [('original',raw),('sorted',json.dumps(json.loads(raw),sort_keys=True).encode())]:
                source = verify_program(data)
                need(source.sha256==p['core_sha256'],'original schema verification')
                reference = observe_exchange(owners,roles,data,source)
                actual = call(build/'handoff',data,cwd)
                need(actual==reference==call(build/'borrowed.merged',data,cwd),'native exchange')
                reply_bytes = 64+struct.unpack_from('<Q',actual,512+24)[0]
                rows.append(dict(name=p['name'],variant=variant,input_sha256=digest(data),
                                 transcript_sha256=digest(actual),transcript_bytes=len(actual),
                                 type_result_bytes=reply_bytes,request_bytes=len(actual)-512-reply_bytes))
    need(len(rows)==10 and inputs(cold,pin,owners,previous,build)==(roles,custody),'coverage or drift')
    return dict(schema='hepta.hia.selfhost-capacity.continuation.v1',head=HEAD,driver_sha256=digest(Path(__file__).read_bytes()),
                image_sha256=IMAGE,previous_bytes=(build/'borrowed.merged').stat().st_size,
                image_bytes=(build/'handoff').stat().st_size,cold_sha256=pin,source=linked,controls=probes,
                rows=rows,first_exchange_only=True,default_changed=False)


if __name__=='__main__':
    cold,pin,*paths = sys.argv[1:]
    with patch.dict(os.environ,{'PATH':'/usr/bin:/bin'},clear=True):
        report = run(Path(cold).resolve(strict=True),pin,*(Path(p).resolve(strict=True) for p in paths))
    print(json.dumps(report,sort_keys=True,indent=2))
