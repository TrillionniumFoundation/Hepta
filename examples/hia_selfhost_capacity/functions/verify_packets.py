"""Check HIA terminal/control frame predicates for bounded source and reply extents."""
from pathlib import Path
import json
import sys

import z3 as z

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/'shared')]
from prove import evaluate,word,WORD
from audit_packets import SOURCES,asm,digest,need


def verify(build):
    raw = (build/'borrowed.admission.hepta').read_bytes()
    need(digest(raw)==SOURCES['admission'] and digest((HERE.parent/'shared/prove.py').read_bytes())==
         '4e21be82c9f9f7213a45c151cacbbfe5c3deebc535efb09a94dd6692d766ae0c','sources')
    core = asm.assemble_program(raw)
    functions = {f['name']:f for f in core.as_dict()['functions']}
    words = z.Array('read_words',WORD,WORD)
    extent,magic = z.BitVecs('length expected_magic',64)
    result = []

    def solve(label,query,want=z.unsat):
        solver = z.Solver()
        solver.set(timeout=10000)
        solver.add(query)
        actual = solver.check()
        need(actual==want,label+' '+str(actual))
        result.append(dict(label=label,status=str(actual)))

    def read(offset):
        return z.Select(words,word(offset))

    def run(name,args,block='start',depth=0):
        need(depth<=16,'iteration bound')
        code, = [b for b in functions[name]['blocks'] if b['id']==block]
        env = {p['name']:value for p,value in zip(code['params'],args,strict=True)}
        for op in code['ops']:
            values = [env[k] for k in op['args']]
            key = op['out'][0]['name']
            instruction = op['op']
            if instruction=='buffer.load.u64.le':
                source,at = values
                pos = z.simplify(at).as_long()
                need(source.eq(words) and pos%8==0 and pos<=(56 if name=='ready' else 136),'aligned read')
                env[key] = read(pos)
            elif instruction=='int.add.checked':
                need(z.is_true(z.simplify(z.BVAddNoOverflow(*values,False))),'offset addition')
                env[key] = values[0]+values[1]
            elif instruction=='int.sub.checked':
                need(values[0].eq(extent) and values[1].as_long()==64,'header subtraction')
                env[key] = values[0]-values[1]
            elif instruction=='int.cast':
                need(op['attrs']=={'mode':'wrap'} and op['out'][0]['type']=='u64','cast')
                env[key] = values[0]
            elif instruction=='call':
                # All token reads are within a frame whose minimum size is 176 bytes.
                source,at,tag = values
                pos = z.simplify(at).as_long()
                need(op['attrs']['function']=='token' and source.eq(words) and
                     pos%16==0 and pos<=128,'token read')
                env[key] = z.If(read(pos)==tag,read(pos+8),word(-1))
            elif instruction=='compare.gt':
                env[key] = z.UGT(*values)
            else:
                need(instruction in {'const','compare.eq','compare.ge','compare.le','bool.and'},'unsupported')
                evaluate(op,env,None)
        term = code['term']
        if term['op']=='ret':
            return env[term['values'][0]]
        need(term['op']=='branch','branch')
        def follow(edge):
            return run(name,[env[k] for k in edge['args']],edge['target'],depth+1)
        condition = z.simplify(env[term['cond']])
        if z.is_true(condition):
            return follow(term['then'])
        if z.is_false(condition):
            return follow(term['else'])
        return z.If(condition,follow(term['then']),follow(term['else']))

    bounded = z.And(z.UGE(extent,176),z.ULE(extent,65536))
    fields = [int.from_bytes(b'HIACTK01','little'),0,0,1,0,0,read(48),extent-64,5,6,2,3,2,read(104),3,0,0,24]
    expected = z.And(*[read(8*i)==item for i,item in enumerate(fields)],z.UGE(read(48),1),z.ULE(read(48),256),
                     z.UGE(read(104),1),z.ULE(read(104),3))
    observed = run('terminal',[words,word(0),extent])
    solve('constructor_terminal',z.And(bounded,expected!=observed))
    solve('constructor_terminal_reachable',z.And(observed,extent==65536,read(48)==256,read(104)==3),z.sat)
    reply = run('ready',[words,extent,magic])
    valid = z.And(extent==64,read(0)==magic,*[read(i)==0 for i in range(8,64,8)])
    solve('registration_reply',reply!=valid)
    solve('registration_reply_reachable',z.And(reply,magic==int.from_bytes(b'HIAFAD01','little')),z.sat)
    return dict(schema='hepta.hia.selfhost-capacity.registration-frames.v1',core_sha256=core.sha256,
                driver_sha256=digest(Path(__file__).read_bytes()),z3=z.get_version_string(),queries=result)


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1])),sort_keys=True,indent=2))
