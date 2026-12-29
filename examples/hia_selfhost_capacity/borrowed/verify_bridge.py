"""Symbolic local selector and signature checks, plus exact emission under an f45 byte interface."""
import json
from pathlib import Path
import sys

import z3 as z

HERE = Path(__file__).resolve().parent
SHARED = HERE.parent/'shared'
sys.path.insert(0,str(SHARED))
from prove import evaluate, word, WORD
from regress import asm, digest, need

# Type codes from the pinned selfhost compiler, effect masks include read and trap.
PROFILES = [('bufread',(6,),3,10), ('bufpair',(6,7),3,14), ('bufseed',(6,7,3),3,14),
            ('bufat64',(6,2),3,10), ('bufedit',(7,2,4,5),3,14), ('bufword',(7,),1,14)]


def source(build):
    old = (build/'tuples.hepta').read_bytes()
    new = (build/'borrowed.hepta').read_bytes()
    need(digest(old)=='49eb80463ae50b284a7da21207dbf2b030018f8532f2f6f63923a6abebd84e8c'
         and digest(new)=='1a00c47abc4b952c9eaae959ef9e5b9833458d30db26f1ea82a34ec54df24715','source')
    anchors = {'f0':[('v418:','v419:')],'f13':[('v43:','v43:'),('v63:','v63:'),('v68:','v68:')],
               'f121':[('v118:','branch v123 ')],'has_selection':[('selected:','selected:')],
               'begin_header':[('token:','token:')],'end_header':[('branch permitted ','ok:')]}
    edits = (HERE/'edits.hia.inc').read_bytes()
    last,parts = 0,[]
    for fn,pairs in anchors.items():
        start = old.index(('\nfn '+fn+'(').encode())
        stop = old.index(b'\nend\n',start)
        for first,final in pairs:
            a,b = [('  '+key).encode() for key in (first,final)]
            header,edits = edits.split(b'\n',1)
            left,right,n = map(int,header.split())
            need(old.index(a,start,stop)==left and old.index(b'\n',old.index(b,left,stop))+1==right
                 and last<=left<right and 0<n<=len(edits),'edit location')
            parts.extend([old[last:left],edits[:n]])
            edits,last = edits[n:],right
    parts.extend([old[last:],(HERE/'admission.hia.inc').read_bytes(),(HERE/'emit.hia.inc').read_bytes()])
    need(not edits and b''.join(parts)==new,'author edits')
    before = asm.assemble_program(old).as_dict()['functions']
    core = asm.assemble_program(new)
    after = core.as_dict()['functions']
    changed = [f['name'] for f,g in zip(before,after[:-7],strict=True) if f!=g]
    need(changed==list(anchors) and [f['name'] for f in after[-7:]]==
         ['borrowed_mode','begin_borrow','finish_borrow','borrow_destination','borrow_signature',
          'borrow_arguments','borrow_result'],'unexpected Core changes')
    return core,changed,{f['name']:f for f in after}


def verify(build):
    core,changed,functions = source(build)
    need(digest((SHARED/'prove.py').read_bytes())=='4e21be82c9f9f7213a45c151cacbbfe5c3deebc535efb09a94dd6692d766ae0c',
         'operator model')
    queries = []
    def solve(label,query,expected=z.unsat):
        solver = z.Solver()
        solver.set(timeout=15000)
        solver.add(query)
        actual = solver.check()
        need(actual==expected,label+' '+str(actual))
        queries.append(dict(label=label,status=str(actual)))

    raw = object()
    output = bytearray()
    length,head,index,kind = z.BitVecs('length head index kind',64)
    mem = z.Array('fields',WORD,WORD)
    def call(name,args):
        if name=='f37':
            return z.Select(*args)
        if name=='f39':
            return z.Select(*args) & word(0xffffffff)
        if name=='borrowed_mode':
            return run(name,args)
        if name=='f45':
            need(args[0] is output and args[1].eq(emit_mem),'emitter state')
            n = z.simplify(args[3]).as_long()
            need(1<=n<=8,'write size')
            output.extend(z.simplify(args[2]).as_long().to_bytes(n,'little'))
            return word(0)
        raise ValueError('unsupported helper '+name)

    def run(fn,args,block='start',depth=0,event=None):
        # An event records terminal state changes, separately from the HIA return value.
        need(depth<10,'unexpected path')
        b, = [b for b in functions[fn]['blocks'] if b['id']==block]
        env = {p['name']:v for p,v in zip(b['params'],args,strict=True)}
        for op in b['ops']:
            name = op['op']
            helper = op['attrs']['function'] if name=='call' else None
            if name in ('buffer.len','buffer.load.u64.le'):
                need(env[op['args'][0]] is raw,'input buffer')
                if name=='buffer.load.u64.le':
                    need(block=='inspect' and z.simplify(env[op['args'][1]]).as_long()==0,'marker load')
                env[op['out'][0]['name']] = length if name=='buffer.len' else head
            elif helper in ('f35','f36'):
                values = [env[k] for k in op['args']]
                need(fn=='finish_borrow' and event is None and values[0].eq(mem),'unexpected effect')
                if helper=='f35':
                    need(z.simplify(values[1]).as_long()==68,'error code')
                    event = word(-1)
                else:
                    need(z.simplify(values[1]).as_long()==640,'selection field')
                    event = values[2]
                env[op['out'][0]['name']] = word(0)
            else:
                evaluate(op,env,call)
        term = b['term']
        if term['op']=='ret':
            value = env[term['values'][0]]
            if fn=='finish_borrow':
                need(z.is_true(z.simplify(value==0)),'finish status')
                return word(0) if event is None else event
            return value

        def edge(dest):
            return run(fn,[env[k] for k in dest['args']],dest['target'],depth+1,event)
        if term['op']=='jump':
            return edge(term)
        need(term['op']=='branch','terminator')
        cond = z.simplify(env[term['cond']])
        if z.is_true(cond):
            return edge(term['then'])
        if z.is_false(cond):
            return edge(term['else'])
        need(fn not in ('borrow_arguments','borrow_result'),'symbolic output')
        return z.If(cond,edge(term['then']),edge(term['else']))

    def marker(name):
        return int.from_bytes((name+'(').encode(),'little')
    exact = word(0)
    for i,(name,*_) in enumerate(PROFILES,1):
        exact = z.If(head==marker(name),word(i),exact)
    enough = z.UGE(length,8)
    active = run('borrowed_mode',[raw])
    solve('marker and length',active!=z.If(enough,exact,word(0)))
    solve('explicit or borrowed header',run('has_selection',[raw])!=
          z.And(enough,z.Or(exact!=0,head==marker('exports'))))
    for fn in ('borrowed_mode','has_selection'):
        block = functions[fn]['blocks'][0]
        need(block['term']['then']['target']=='inspect' and
             block['term']['else']['target'] in ('absent','empty'),'guard edge')
        env = {block['params'][0]['name']:raw}
        for op in block['ops']:
            if op['op']=='buffer.len':
                env[op['out'][0]['name']] = length
            else:
                evaluate(op,env,call)
        solve(fn+' load guard',env[block['term']['cond']]!=enough)

    mode,schema,names,phase = mem[1200],mem[1048568],mem[648],mem[48]&0xffffffff
    valid = z.And(names==1,z.Or(schema==9,z.And(schema==8,mode!=3)))
    solve('version and cardinality',z.And(z.ULE(mode,6),run('finish_borrow',[mem])!=
          z.If(mode==0,word(0),z.If(valid,word(2),word(-1)))))
    solve('phase destination',run('borrow_destination',[mem])!=
          z.If(z.And(mode!=0,phase!=0),mem[1010448+24],word(0)))
    need(1160+5*8==1200 and 1200+8<=4096 and 1010448+48<=1048568,'metadata layout')

    base = 4096+320*index
    actual = run('borrow_signature',[mem,base,kind])
    shapes = []
    for i,(name,types,ret,effects) in enumerate(PROFILES,1):
        spec = z.And(kind==i,mem[base+24]==len(types),mem[base+32]==ret,mem[base+184]==1,
                     mem[base+176]==effects,*[mem[base+48+8*j]==t for j,t in enumerate(types)])
        shapes.append(spec)
        solve(name+' reachable',z.And(index==191,spec,actual),z.sat)
    solve('all signatures',z.And(z.ULT(index,192),actual!=z.Or(*shapes)))
    solve('signature record region',z.And(z.ULT(index,192),z.Or(z.ULT(base,4096),z.UGT(base+192,65536))))

    # Execute the HIA f45 byte requests for all modes. The reference patterns are
    # x86-64 encodings. Matching bytes alone does not prove CPU execution semantics.
    checked = '4983f90873020f0b498b00'
    mutable = '488955c048894dc8'
    edit = '4883fe0a73020f0b0fb647093c017607b8ffffffffc9c3488945f00fb64708488945e0488b07488945d0'
    store = '488b55e0488b4de831f64839ce72020f0b88043248c1e80848ffc64883fe0872e9b808000000'
    arguments = ['', '', '', checked+'89c0488945e0', checked+'488945d0', edit+mutable, mutable]
    widths = []
    for i,expected in enumerate(arguments):
        emit_mem = z.Store(mem,word(1200),word(i))
        output.clear()
        run('borrow_arguments',[output,emit_mem])
        need(output.hex()==expected,'argument byte sequence')
        before = len(output)
        output.clear()
        run('borrow_result',[output,emit_mem])
        need(output.hex()==(store if i==6 else ''),'result byte sequence')
        widths.append([before,len(output)])
    return dict(schema='hepta.hia.selfhost-capacity.borrowed-queries.v1',core=core.sha256,changed=changed,
                functions=len(functions),blocks=sum(len(f['blocks']) for f in functions.values()),
                operations=sum(len(b['ops']) for f in functions.values() for b in f['blocks']),
                solver=z.get_version_string(),queries=queries,added_bytes_by_mode=widths,
                translation_proved=False,driver_sha256=digest(Path(__file__).read_bytes()))


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,indent=2))
