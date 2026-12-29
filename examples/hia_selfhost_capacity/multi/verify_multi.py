"""Symbolically check the actual straight-line Core predicates on bounded reply buffers."""
from pathlib import Path
import json
import sys

import z3 as z

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/'shared')]
from prove import evaluate,word,WORD
from bound_modules import model,asm,digest,need,MODULES


def verify(direct,build):
    need(digest((HERE.parent/'shared/prove.py').read_bytes())==
         '4e21be82c9f9f7213a45c151cacbbfe5c3deebc535efb09a94dd6692d766ae0c','evaluator')
    need(digest((HERE/'bound_modules.py').read_bytes())==
         'cce9ace27481f1ef5f94107ad3b92389bfe6deed1d8ccd17000f44a07165f014','model')
    document,source = model(direct,build)
    link = asm.assemble_program((build/'borrowed.out/table_edit').read_bytes())
    need(link.sha256=="051eab051d575d24038af91cb76c2b989924d890b2a8e2e0edfda221418a0da9","linker")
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

    stage = z.Array('stage',WORD,WORD)
    writes = []
    def run(key,values,depth=0):
        need(depth<=2 and key in {'member','matches','direction','route','object_frame','extended','operation'},'function')
        block, = functions[key]['blocks']
        env = {p['name']:v for p,v in zip(block['params'],values,strict=True)}
        for op in block['ops']:
            args = [env[v] for v in op['args']]
            instruction = op['op']
            if instruction=='buffer.store.u64.le':
                target,at,value = args
                need(key=='operation' and target.eq(stage) and z.simplify(at).as_long()==780072,
                     'sole operation store')
                writes.append(value)
                continue
            dest = op['out'][0]['name']
            if instruction=='call':
                values = run(op['attrs']['function'],args,depth+1)
                for output,value in zip(op['out'],values,strict=True):
                    env[output['name']] = value
            elif instruction=='buffer.load.u64.le':
                src,at = args
                offset = z.simplify(at).as_long()
                need(src.eq(words) and offset%8==0 and 0<=offset<=(144 if key=='operation' else 104),'word bound')
                env[dest] = read(offset//8)
            elif instruction=='bit.and':
                env[dest] = args[0]&args[1]
            elif instruction=='int.sub.wrap':
                env[dest] = args[0]-args[1]
            elif instruction=='int.add.checked':
                safety.append(z.BVAddNoOverflow(*args,False))
                env[dest] = args[0]+args[1]
            elif instruction=='int.cast':
                need(op['attrs']=={'mode':'wrap'} and op['out'][0]['type']=='u64','cast')
                env[dest], = args
            else:
                need(instruction in {'const','compare.eq','compare.ge','compare.le','compare.lt',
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
    for move,phases in [(7,(201,210,220)),(8,(200,202)),(9,(190,211)),(10,(212,))]:
        routes.update({(2,2,h):move for h in phases})
    choice = word(0)
    for (key,action,phase),move in routes.items():
        choice = z.If(z.And(role==key,read(1)==action,read(3)==phase),word(move),choice)
    selected,current,request = run('route',[words,n,role,serial,slots,previous])
    expected = z.If(z.Or(choice==4,choice==5,z.UGE(choice,7)),previous+1,previous)
    accepted = z.And(n==64,read(0)==magic(b'HIAFAD01'),read(2)==0,read(5)==slots,read(6)==expected,
                     read(7)==0,z.ULE(previous,512),z.ULE(expected,512),
                     z.ULE(serial,read(4)),z.ULE(read(4),8192))
    solve('kernel_and_request',z.Or(selected!=z.If(accepted,choice,word(0)),
                                   z.And(selected!=0,z.Or(current!=read(4),request!=read(6)))))
    for key in range(1,11):
        solve(f'transition_{key}',z.And(selected==key,read(6)==512),z.sat)
    for label,tag,low,high in [('function',b'HIAFNC01',6,7),('outer',b'HIAOTK01',4,4)]:
        mark = magic(tag)
        valid, = run('object_frame',[words,n,word(mark),serial,slots,previous,word(low),word(high)])
        fields = [mark,0,0,1,serial,slots,previous,n-64,6]
        intended = z.And(z.UGE(n,80),z.ULE(n,65536),z.UGE(read(9),low),z.ULE(read(9),high),
                         *[read(i)==v for i,v in enumerate(fields)])
        solve(label+'_envelope',valid!=intended)
        solve(label+'_reachable',z.And(valid,n==65536),z.sat)
    length = z.BitVec('operation_length',64)
    assigned, = run('operation',[words,stage,length])
    actual, = writes
    want = word(5)
    for code,name in enumerate([b'start',b'poll',b'cancel',b'join',b'close']):
        match = z.And(length==len(name),
                      *[z.Extract(j*8+7,j*8,read(18))==v for j,v in enumerate(name)])
        want = z.If(match,word(code),want)
        solve(name.decode()+'_reachable',z.And(match,assigned,actual==code),z.sat)
    solve('operation_code',z.Or(actual!=want,assigned!=(want!=5)))
    name,effect,offset,size = z.BitVecs('name effect offset size',64)
    member, = run('member',[name,effect,offset,size])
    cursor = 0
    rules = []
    for alias,module in MODULES:
        length = (direct/(module+'.hepta.flat')).stat().st_size-78
        rules.append(z.And(name==magic(alias.encode()),effect==14,offset==cursor,size==length))
        cursor += length
    solve('twelve_bindings',member!=z.Or(*rules))
    solve('final_module_reachable',z.And(member,rules[-1]),z.sat)
    need(not safety,'arithmetic scope')
    return dict(schema='hepta.hia.selfhost-capacity.multi-checks.v1',
                local_document_sha256=source['local_document_sha256'],link_core_sha256=link.sha256,
                driver_sha256=digest(Path(__file__).read_bytes()),z3=z.get_version_string(),queries=results)


if __name__=='__main__':
    print(json.dumps(verify(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
