"""Translate four pinned, one-block HIA functions into explicit byte semantics.

This is a checked source-data translation, not execution of HIA or a compiler.
The Lean model keeps wrapped 64-bit addresses, byte bounds and sequential stores.
Only literal shifts in [0, 64) are admitted; the HIA inputs are unsigned words.
"""
from pathlib import Path
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parent
SOURCE = Path('/workspace/scratch/38b49c2e4241/platform-private-offset-001/recovered/inputs/source/examples/hia_bootstrap/current_budgeted_core_object.hepta')

def pin(data):
    return {'bytes':len(data), 'sha256':hashlib.sha256(data).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()}

def physical(path):
    s=path.stat()
    return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]

def extract(source, name, lean_name, is_store):
    inputs='v0:mutbuf,v1:u64,v2:u64' if is_store else 'v0:mutbuf,v1:u64'
    signature=f'fn {name}({inputs}) -> (u64) effects(read,write,trap) entry(b0)'
    found=re.findall(r'^fn '+name+r'\(.*?^end\n',source,re.M|re.S)
    assert len(found)==1
    text=found[0]
    lines=text.splitlines()
    assert lines[:2]==[signature,f'block b0({inputs})'] and lines[-1]=='end'
    types={'v0':'mutbuf','v1':'u64'}
    if is_store:types['v2']='u64'
    literals={}
    result=[f'def {lean_name} (memory : Memory) (length v1'+(' v2' if is_store else '')+' : Nat) : Option (Memory × Nat) := do']
    instructions=[]
    stores=loads=returns=0
    for raw in lines[2:-1]:
        s=raw.strip()
        if s.startswith('ret('):
            m=re.fullmatch(r'ret\((v[0-9]+)\)',s);assert m
            v=m.group(1);assert types[v]=='u64'
            result.append(f'  pure (memory, {v})')
            instructions.append({'return':v});returns+=1
            continue
        assert returns==0
        m=re.fullmatch(r'(v[0-9]+:[a-z0-9]+|_) = ([a-z0-9.]+)\(([^)]*)\)(?: (\{.*\}))?',s);assert m,s
        target,op,argtext,attrtext=m.groups()
        args=argtext.split(',') if argtext else []
        attr=json.loads(attrtext) if attrtext else {}
        for arg in args:assert arg in types,(s,arg)
        dest,typ=target.split(':') if target!='_' else ('_','unit')
        assert dest=='_' or dest not in types
        item={'destination':dest,'type':typ,'operation':op,'arguments':args,'attributes':attr}
        if op=='buffer.store':
            assert dest=='_' and args[0]=='v0' and len(args)==3 and not attr
            assert [types[a] for a in args]==['mutbuf','usize','u8']
            expr=f'checkedStore memory length {args[1]} {args[2]}'
            result.append('  let memory ← '+expr);stores+=1
        elif op=='buffer.load':
            assert typ=='u8' and args[0]=='v0' and len(args)==2 and not attr
            assert [types[a] for a in args]==['mutbuf','usize']
            result.append(f'  let {dest} ← checkedLoad memory length {args[1]}');loads+=1
        else:
            if op=='const':
                assert typ=='u64' and not args and set(attr)=={'value'} and type(attr['value']) is int and 0<=attr['value']<2**64
                expr=str(attr['value']);literals[dest]=attr['value']
            elif op=='int.cast':
                assert attr=={'mode':'wrap'} and len(args)==1
                if typ=='usize':
                    assert types[args[0]]=='u64';expr=f'{args[0]} % modulus'
                elif typ=='u8':
                    assert types[args[0]]=='u64';expr=f'BitVec.ofNat 8 {args[0]}'
                else:
                    assert typ=='u64' and types[args[0]]=='u8';expr=f'{args[0]}.toNat'
            else:
                assert typ=='u64' and len(args)==2 and not attr and all(types[a]=='u64' for a in args)
                a,b=args
                if op=='int.add.wrap':expr=f'({a} + {b}) % modulus'
                elif op=='bit.and':expr=f'{a} &&& {b}'
                elif op=='bit.or':expr=f'{a} ||| {b}'
                elif op in ('int.shr.checked','int.shl.checked'):
                    assert b in literals and 0<=literals[b]<64
                    item['checked_shift_bound']=literals[b]
                    expr=f'{a} / 2^{b}' if op=='int.shr.checked' else f'({a} * 2^{b}) % modulus'
                else:raise ValueError(('unsupported instruction',s))
            result.append(f'  let {dest} : '+('Byte' if typ=='u8' else 'Nat')+' := '+expr)
        instructions.append(item)
        if dest!='_':types[dest]=typ
    expected=8 if name in ('f50','f51') else 4
    assert returns==1 and (stores,loads)==((expected,0) if is_store else (0,expected))
    assert not is_store or literals[instructions[-1]['return']]==0
    return {'name':name,'lean_name':lean_name,'source':text,'source_pin':pin(text.encode()),
            'instructions':instructions,'sequential_stores':stores,'sequential_loads':loads,
            'lean_definition':'\n'.join(result)+'\n'}

def main():
    before=physical(SOURCE);raw=SOURCE.read_bytes()
    assert pin(raw)['git_blob']=='0c6bcb83bd05cb1aceb4ac8f896ca919627108c3'
    fs=[extract(raw.decode(),*row) for row in [('f50','actualPut64',True),('f51','actualGet64',False),('f52','actualPut32',True),('f53','actualGet32',False)]]
    prefix='''import HiaF127LittleEndian

namespace HiaEmitterPrimitives
open HiaInitializationPrefix HiaPrivateHeaderWord32 HiaF127Machine HiaF127LittleEndian
set_option maxRecDepth 8192
set_option maxHeartbeats 200000

/- Explicit x86-64 buffer semantics for the four complete source functions.
Unsigned input words must be canonical when interpreting this model as HIA.
This models successful sequential operations; failed writes are not transactional.
The parser/extractor, compiler and actual ISA relation remain separate boundaries.
-/
def checkedStore (memory : Memory) (length address : Nat) (value : Byte) : Option Memory :=
  if address < length then some (HiaInitializationPrefix.write memory address value) else none

def checkedLoad (memory : Memory) (length address : Nat) : Option Byte :=
  if address < length then memory address else none

'''
    definitions=prefix+'\n'.join(f['lean_definition'] for f in fs)+'\nend HiaEmitterPrimitives\n'
    output=ROOT/'source/formal/HiaEmitterPrimitivesSource.lean'
    output.parent.mkdir(parents=True,exist_ok=True)
    assert not output.exists()
    output.write_text(definitions)
    result={'schema':'hepta.emitter.byte-source-extraction.v1','source_commit':'e3b71fa442da4b67fffe3ef33875f86c86098b13',
            'producer_source':pin(raw),'producer_physical_before':before,'producer_physical_after':physical(SOURCE),
            'generated_lean':pin(output.read_bytes()),'functions':fs,'passed':before==physical(SOURCE),
            'hia_or_native_calls':0,'source_parser_formally_verified':False,'full_compiler_refinement_proved':False}
    assert result['passed']
    (ROOT/'SOURCE_EXTRACTION.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'passed':True,'functions':len(fs),'generated_lean':result['generated_lean']}))

if __name__=='__main__':main()
