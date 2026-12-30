"""All 21 previously emitted ELF objects among the 441 v1/v2 pairs."""
import json

from hepta.hia_program_runtime import _Machine, _Owner, _View
from hepta.hia_agent_assembly import assemble_program


def require(test, reason):
    if not test:
        raise ValueError(reason)


def word(n):
    return n.to_bytes(8,'little')


def read_caller(h, probe, name, args, expected, views):
    """Independently account for every instruction and the guarded frame."""
    body, names, calls = h.parts(probe)
    require(names == {'hia_probe':0} and calls == [(135 if views == 2 else 140,name)],'wrong view ABI')
    a,b,c,after,key = args
    hx = bytes.fromhex
    code = hx('53 4883ec40 48b8')+word(key)+hx('48890424 48bb')+word(0x6f8c2b5d4e7a1391)
    for d in [8,24,40,56]:
        code += hx('48895c24')+bytes([d])
    for d,value in zip([16,32,48],[a,b,c],strict=True):
        code += hx('48b8')+word(value)+hx('48894424')+bytes([d])
    code += hx('488d7c2410 48be')+word(8)+hx('488d542420 48b9')+word(8)
    code += hx('49b8')+word(key) if views == 2 else hx('4c8d442430 49b9')+word(8)
    code += hx('e800000000 48ba')+word(expected)+hx('4839d0 0f85')+int(115).to_bytes(4,'little')
    values = [a,after,c] if views == 2 else [a,b,after]
    for d,jump in zip([8,16,24,32,40,48,56],[104,83,72,51,40,19,8],strict=True):
        if d % 16 == 0:
            code += hx('48ba')+word(values[d//16-1])+hx('48395424')
        else:
            code += hx('48395c24')
        code += bytes([d])+hx('0f85')+jump.to_bytes(4,'little')
    code += hx('31c0 4883c440 5bc3 48b8')+word(1)+hx('4883c440 5bc3')
    require(code == body,'view caller readback failed')


def perform_views(runner, obj, ref, fn, controls):
    name = fn['name']
    types = tuple(p['type'] for p in fn['params'])
    require(types in [('readbuf','mutbuf'),('readbuf','mutbuf','u32'),
                      ('readbuf','readbuf','mutbuf','usize')],'unexpected signature')
    initial = [b'{"n":1}\n',bytes(8),bytes(8)]
    owners = [_Owner(-i-1,bytearray(block)) for i,block in enumerate(initial)]
    count = 3 if len(types) == 4 else 2
    key = 0
    args = [_View(owner, i == count-1) for i,owner in enumerate(owners[:count])]
    if len(types) > count:
        args.append(key)
    machine = _Machine(ref,100000,1<<20,None,32)
    values = machine.invoke(fn,args)
    require(len(values) == 1 and all(o.active and len(o.data) == 8 for o in owners), 'bad VM views')
    require(all(bytes(o.data) == start for i,(o,start) in enumerate(zip(owners,initial,strict=True))
                if i != count-1), 'unexpected VM write')
    after = bytes(owners[count-1].data)
    abi = [int.from_bytes(b,'little') for b in initial+[after]]+[key]
    receipt = runner.run(obj,name,abi,values[0],times=count,caller='hia-views')
    if name in ('json_marks','r17_gemm2x128'):
        abi[3] ^= 1 << 40
        wrong = runner.run(obj,name,abi,values[0],1,times=count,caller='hia-views')
        controls.append(dict(name=name,changed_output_bit=40,**wrong))
    return dict(caller='views', views=count, input=initial[0].hex(), other_initial_bytes='zero',
                output=after.hex(), expected=values[0], arguments=[key] if len(types)>count else [], **receipt)


def scalar_args(name):
    if name.startswith('ascii_'):
        return [65]
    if name in ('add64','mul64'):
        return [0x3ff0000000000000,0x4000000000000000]
    if name in ('shrjam','mish_log32_shrjam_r46_v1','multiply_high','target'):
        return [7,3]
    if name == 'pack64':
        return [0,1023,0]
    if name == 'clamp':
        return [8,1,5]
    if name == 'envelope':
        return [7,2,3,1]
    if name in ('hia_region_fold','hia_region_byte'):
        return [77,4]
    if name in ('encode_q48','hia_portable_u8_added','affine'):
        return [17]
    raise ValueError(name)


def paired(run, root, ledger, tool, helpers):
    frame, pinned, digest, simple_oracle, borrowed_case = helpers
    rows = [json.loads(s) for s in ledger.splitlines()]
    require(len(rows) == 441,'wrong ledger')
    out,controls = [],[]
    for item in rows:
        mode = item['command']
        if mode[0] not in ('elf','v6-elf','exports'):
            continue
        source = pinned(root / item['path'],item['v1_sha256'])
        ref = assemble_program(source)
        obj = run.h.tool(tool,frame(mode)+source)
        require(digest(obj) == item['sha256'] and len(obj) == item['bytes'],'wrong text object')
        _,defs,calls = run.h.parts(obj)
        expected_names = mode[2].split(',') if mode[0] == 'exports' else ref.as_dict()['exports']
        require(sorted(defs) == sorted(expected_names) and not calls,'unexpected text exports')
        fns = {f['name']:f for f in ref.as_dict()['functions']}
        cases = []
        for name in sorted(defs):
            fn = fns[name]
            types = [p['type'] for p in fn['params']]
            if name in ref.scalar_entrypoints:
                args = scalar_args(name)
                value,_ = simple_oracle(ref,name,args)
                abi_value = value if value >= 0 else value + (1<<64)
                require(0 <= abi_value < 1<<64 and (value >= 0 or fn['returns'] == ['i64']),
                        (name,value,'outside scalar probe profile'))
                receipt = run.run(obj,name,args,abi_value)
                match = dict(caller='scalar',arguments=args,expected=value,**receipt)
            elif types in (['readbuf'],['readbuf','usize','usize']):
                args = [0,8] if len(types)>1 else []
                match = dict(caller='borrowed',**borrowed_case(run.run,obj,ref,fn,name,args))
            else:
                match = perform_views(run,obj,ref,fn,controls)
            cases.append(dict(name=name,**match))
            run.counts['text_'+match['caller']+'_matches'] += 1
        out.append(dict(path=item['path'], source=item['v1_sha256'], object=item['sha256'],cases=cases))
    require(len(out) == 21 and len(controls) == 2,'missing text cases')
    return dict(selected=out,wrong_output_controls=controls)
