"""Symbolically check the actual straight-line Core predicates on bounded reply buffers."""
from pathlib import Path
import json
import sys

import z3 as z

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/'shared')]
from prove import evaluate,word,WORD
from modules import model,asm,digest,need,MODULES


def verify(direct,build):
    need(digest((HERE.parent/'shared/prove.py').read_bytes())==
         '4e21be82c9f9f7213a45c151cacbbfe5c3deebc535efb09a94dd6692d766ae0c','evaluator')
    need(digest((HERE/'modules.py').read_bytes())==
         'c4919d95699c217a208d16b2f7217862597c9d5d081c382680d0085e206ee60c','model')
    document,source = model(direct,build)
    link = asm.assemble_program((build/'borrowed.out/table_edit').read_bytes())
    need(link.sha256=="49e337a1fecf3206ec2600d81b5651b130d7ada40b37cf6e1b764e252e9a02c5","linker")
    functions = {f['name']:f for f in document['functions']}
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
        need(depth<=1 and key in {'member','matches','direction','route','object_frame'},'function')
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
            elif instruction=='int.sub.wrap':
                env[dest] = args[0]-args[1]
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

    role = z.BitVec('role',64)
    routes = {(1,20,1000):3,(1,30,102):2,(2,21,101):1,(3,21,100):1,(3,2,2000):6,
              (1,2,110):4,(1,2,120):4}
    routes.update({(1,2,h):5 for h in (102,111,121,130,150)})
    choice = word(0)
    for (key,action,phase),move in routes.items():
        choice = z.If(z.And(role==key,read(1)==action,read(3)==phase),word(move),choice)
    selected,current,request = run('route',[words,n,role,serial,slots,previous])
    expected = z.If(z.Or(choice==4,choice==5),previous+1,previous)
    accepted = z.And(n==64,read(0)==magic(b'HIAFAD01'),read(2)==0,read(5)==slots,read(6)==expected,
                     read(7)==0,z.ULE(previous,512),z.ULE(expected,512),
                     z.ULE(serial,read(4)),z.ULE(read(4),8192))
    solve('kernel_and_request',z.Or(selected!=z.If(accepted,choice,word(0)),
                                   z.And(selected!=0,z.Or(current!=read(4),request!=read(6)))))
    for key in range(1,7):
        solve(f'transition_{key}',z.And(selected==key,read(6)==512),z.sat)
    for label,tag,low,high in [('function',b'HIAFNC01',6,7),('outer',b'HIAOTK01',4,4)]:
        mark = magic(tag)
        valid, = run('object_frame',[words,n,word(mark),serial,slots,previous,word(low),word(high)])
        fields = [mark,0,0,1,serial,slots,previous,n-64,6]
        intended = z.And(z.UGE(n,80),z.ULE(n,65536),z.UGE(read(9),low),z.ULE(read(9),high),
                         *[read(i)==v for i,v in enumerate(fields)])
        solve(label+'_envelope',valid!=intended)
        solve(label+'_reachable',z.And(valid,n==65536),z.sat)
    name,effect,offset,size = z.BitVecs('name effect offset size',64)
    member, = run('member',[name,effect,offset,size])
    cursor = 0
    rules = []
    for alias,module in MODULES:
        length = (direct/(module+'.hepta.flat')).stat().st_size-78
        rules.append(z.And(name==magic(alias.encode()),effect==14,offset==cursor,size==length))
        cursor += length
    solve('eleven_bindings',member!=z.Or(*rules))
    solve('final_module_reachable',z.And(member,rules[-1]),z.sat)
    need(not safety,'arithmetic scope')
    return dict(schema='hepta.hia.selfhost-capacity.lowering-checks.v1',
                local_document_sha256=source['local_document_sha256'],link_core_sha256=link.sha256,
                driver_sha256=digest(Path(__file__).read_bytes()),z3=z.get_version_string(),queries=results)


if __name__=='__main__':
    print(json.dumps(verify(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
