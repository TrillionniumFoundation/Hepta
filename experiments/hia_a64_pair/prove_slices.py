"""Check the private two-result transfer and bool.not on fixed ARM64 instruction slices."""
from pathlib import Path
from struct import unpack_from
import json
import sys

import z3

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
from replay_both import ADDED,need,pin
from pair_source import src

NAME='examples/hia_selfhost_capacity/author.hepta'
IMAGES={'object':'13700','link':'21980'}


def observe(out):
    image=(out/'author').read_bytes()
    raw=(ROOT/NAME).read_bytes()
    need(pin(image)==ADDED[NAME] and pin(raw)=='285522c6181e5f41049e74e96ba474c810c5d5715f1b631b27738136217cf433',
         'author identity')
    core=src.asm.assemble_program(raw)
    functions={f['name']:f for f in core.as_dict()['functions']}
    def position(fn,name):
        names=[v['name'] for block in functions[fn]['blocks']
               for v in block['params']+[result for op in block['ops'] for result in op['out']]]
        need(names.count(name)==1,'unique slot')
        return 1024+16*names.index(name)
    origin=[position('decimal',v) for v in ('answer','after')]
    destination=[position('layout',v) for v in ('v3','after3')]
    need(all(v%16==0 and 1024<=v<=32752 for v in origin+destination),'within fixed frames')
    inputs=z3.BitVecs('answer after',64)
    offset=10464
    site=14676
    loads=unpack_from('<5I',image,offset)
    writes=unpack_from('<7I',image,site)
    need(loads[2:]==(0x910003bf,0xa8c17bfd,0xd65f03c0),'return through frame record')
    need(writes[0]>>26==37 and writes[1]==0xaa0003e9 and writes[4]==0x91000610,'BL, MOV, ADD')
    displacement=(((writes[0]&0x3ffffff)^0x2000000)-0x2000000)*4
    need(site+displacement==9416,'call destination')
    def location(word,opcode):
        need(word&0xffc003e0==opcode|0x3e0,'64 bit SP-relative transfer')
        return word&31,((word>>10)&4095)*8
    def transfer(sequence):
        callee=z3.Array('callee',z3.IntSort(),z3.BitVecSort(64))
        caller=z3.Array('caller',z3.IntSort(),z3.BitVecSort(64))
        for p,x in zip(origin,inputs,strict=True):
            callee=z3.Store(callee,p,x)
        regs={31:z3.BitVecVal(0,64)}
        for word in loads[:2]:
            target,p=location(word,0xf9400000)
            regs[target]=callee[p]
        regs[9]=regs[0]
        final=caller
        touched=[]
        for i in (2,3,5,6):
            reg,p=location(sequence[i],0xf9000000)
            touched.append(p)
            final=z3.Store(final,p,regs[reg])
        need(sorted(touched)==sorted(destination+[p+8 for p in destination]),'write footprint')
        diff=[]
        for p,x in zip(destination,inputs,strict=True):
            diff.extend([final[p]!=x,final[p+8]!=0])
        k=z3.Int('other_word')
        diff.append(z3.And(*(k!=p for p in touched),final[k]!=caller[k]))
        return z3.Or(diff)
    rows=[]
    def query(name,condition,expected):
        s=z3.Solver()
        s.set(timeout=5000)
        s.add(condition)
        identity=pin(s.to_smt2().encode())
        result=s.check()
        need(result==expected,'proof '+name)
        rows.append(dict(name=name,status=str(result),query=identity))
    query('unequal values reachable',inputs[0]!=inputs[1],z3.sat)
    query('data, high words or other slots differ',transfer(writes),z3.unsat)
    altered=list(writes)
    altered[2]=(altered[2]&~31)|9
    query('using the first return twice is distinguishable',
          z3.And(inputs[0]==0,inputs[1]==1,transfer(altered)),z3.sat)
    bool_record=json.loads((HERE.parent/'hia_a64_bool/observation.json').read_bytes())
    for name,v in IMAGES.items():
        details=bool_record['tools'][name]
        b=(out/name).read_bytes()
        need(pin(b)==details['image']['sha256'] and [int(v)]==details['offsets'],'bool site')
        test,cset=unpack_from('<2I',b,int(v))
        need(test==0xea09013f and cset==0x9a9f17e9,'TST X9,X9 and CSET X9,EQ')
        x=z3.BitVec('bool_'+name,64)
        result=z3.If((x&x)==0,z3.BitVecVal(1,64),z3.BitVecVal(0,64))
        query(name+' wrong negation or non-boolean',z3.And(z3.ULE(x,1),
              z3.Or(result!=(x^1),z3.UGT(result,1))),z3.unsat)
    return dict(schema='hia.experimental.arm64-private-pair-slices.v1',driver=pin(Path(__file__).read_bytes()),
                image=pin(image),core=core.sha256,loads=list(loads),caller=list(writes),source_frame=origin,
                target_frame=destination,queries=rows,z3=z3.get_version_string(),full_translation=False,
                ignores_call_body=True,executed_mutation=False)


if __name__=='__main__':
    print(json.dumps(observe(Path(sys.argv[1])),sort_keys=True,indent=2))
