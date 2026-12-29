"""Symbolically check the actual straight-line Core predicates on bounded reply buffers."""
from pathlib import Path
import json
import sys

import z3 as z

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/'shared')]
from prove import evaluate,word,WORD
from whole import full,asm,digest,need,MODULES


def verify(direct,build):
    need(digest((HERE.parent/'shared/prove.py').read_bytes())==
         '4e21be82c9f9f7213a45c151cacbbfe5c3deebc535efb09a94dd6692d766ae0c','evaluator')
    need(digest((HERE/'whole.py').read_bytes())==
         'd8772a014f29be91b9da6a4dac1ab27f78d87954de7ae3b5139126b1569f85b4','model')
    core,_ = full(direct,build)
    link = asm.assemble_program((build/'borrowed.out/table').read_bytes())
    need(link.sha256=='fe8a28cc024f8533a02d8e18d6141314cc20feac8a3ffe1184acc7fcfb2575de','linker')
    functions = {f['name']:f for f in core.as_dict()['functions']}
    need('member' not in functions,'linker name')
    functions['member'], = [f for f in link.as_dict()['functions'] if f['name']=='member']
    results,safety = [],[]
    words = z.Array('reply',WORD,WORD)
    n,previous,serial,slots = z.BitVecs('size previous serial slots',64)

    def solve(label,test,want=z.unsat):
        solver = z.Solver()
        solver.set(timeout=15000)
        solver.add(test)
        status = solver.check()
        need(status==want,label+' '+str(status))
        results.append(dict(label=label,status=str(status)))

    def read(index):
        return z.Select(words,word(index*8))

    def run(key,values,depth=0):
        need(depth<=1 and key in {'member','matches','token','transition','stream'},'function')
        block, = functions[key]['blocks']
        env = {p['name']:v for p,v in zip(block['params'],values,strict=True)}
        for op in block['ops']:
            args = [env[v] for v in op['args']]
            instruction = op['op']
            dest = op['out'][0]['name']
            if instruction=='call':
                values = run(op['attrs']['function'],args,depth+1)
                for output,value in zip(op['out'],values,strict=True):
                    env[output['name']] = value
            elif instruction=='buffer.load.u64.le':
                src,at = args
                offset = z.simplify(at).as_long()
                need(src.eq(words) and offset%8==0 and 0<=offset<=104,'word bound')
                env[dest] = read(offset//8)
            elif instruction=='int.add.checked':
                safety.append(z.BVAddNoOverflow(*args,False))
                env[dest] = args[0]+args[1]
            elif instruction=='int.cast':
                need(op['attrs']=={'mode':'wrap'} and op['out'][0]['type']=='u64','cast')
                env[dest], = args
            else:
                need(instruction in {'const','compare.eq','compare.ge','compare.le',
                                     'int.add.wrap','bool.and','bool.or','select'},'unexpected operation')
                evaluate(op,env,None)
        term = block['term']
        need(term['op']=='ret','unexpected terminator')
        return [env[v] for v in term['values']]

    def magic(value):
        return int.from_bytes(value,'little')

    ok,done = run('transition',[words,n,previous,serial,slots])
    service = z.And(read(1)==2,z.Or(read(3)==2,read(3)==4),read(6)==previous+1)
    final = z.And(read(1)==10,read(3)==100,read(6)==previous)
    common = z.And(n==64,read(0)==magic(b'HIAFAD01'),read(2)==0,read(7)==0,
                   z.ULE(serial,read(4)),z.ULE(read(4),8192),z.ULE(slots,read(5)),z.ULE(read(5),32768),
                   z.ULE(previous,256),z.ULE(read(6),256))
    need(not safety,'unexpected arithmetic')
    solve('frame_and_request',z.Or(ok!=z.And(common,z.Or(service,final)),z.And(ok,done!=final)))
    solve('last_service_reachable',z.And(ok,previous==255,service),z.sat)
    solve('handoff_reachable',z.And(ok,previous==256,done),z.sat)

    for label,tag,kind in [('outer',b'HIAOTK01',1),('function',b'HIAFNC01',2)]:
        safety.clear()
        marker = magic(tag)
        valid, = run('stream',[words,n,word(marker),word(kind),serial,slots,previous])
        expected = [marker,kind,0,1,serial,slots,previous,48,5,2,2,kind,0]
        intended = z.And(n==112,z.UGE(read(13),48),*[read(i)==v for i,v in enumerate(expected)])
        # A checked overflow cannot produce a successful boolean.
        solve(label+'_token_stream',z.And(valid,*safety)!=intended)
        solve(label+'_reachable',z.And(valid,*safety,read(13)==128),z.sat)

    name,effect,offset,size = z.BitVecs('name effect offset size',64)
    member, = run('member',[name,effect,offset,size])
    cursor = 0
    rules = []
    for alias,module in MODULES:
        length = (direct/(module+'.hepta.flat')).stat().st_size-78
        rules.append(z.And(name==magic(alias.encode()),effect==14,offset==cursor,size==length))
        cursor += length
    solve('all_eight_positions',member!=z.Or(*rules))
    solve('final_module_reachable',z.And(member,rules[-1]),z.sat)
    return dict(schema='hepta.hia.selfhost-capacity.first-pass-checks.v1',core_sha256=core.sha256,
                link_core_sha256=link.sha256,driver_sha256=digest(Path(__file__).read_bytes()),
                z3=z.get_version_string(),queries=results)


if __name__=='__main__':
    print(json.dumps(verify(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
