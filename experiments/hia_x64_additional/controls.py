"""Positive and negative boundary cases for the new native profile."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

if not __debug__:
    raise RuntimeError("assertions required")
ROOT,BIN = [Path(v).resolve(strict=True) for v in sys.argv[1:]]
sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program

HEADER = 'hia-asm.v1 hepta.hia.program.v8 example\nexports(outer)\n'
ACCEPTED, REJECTED = {}, {}


def call(name, source, ok=True, args=('hia-x64','elf')):
    data = source if isinstance(source,bytes) else source.encode()
    proc = subprocess.run([BIN/args[0],*args[1:]],input=data,capture_output=True,
                          env={'PATH':'/usr/bin:/bin','LC_ALL':'C'},timeout=100)
    assert name not in ACCEPTED and name not in REJECTED
    if ok:
        assert proc.returncode==0 and proc.stdout and not proc.stderr,(name,proc.returncode,proc.stderr)
        if args[0]=='hia-x64':
            assemble_program(data)
        ACCEPTED[name] = sha256(proc.stdout).hexdigest()
    else:
        assert proc.returncode in (2,3,64) and not proc.stdout,(name,proc.returncode,len(proc.stdout))
        REJECTED[name] = proc.returncode


def multiple(n):
    types=','.join(['u32']*n)
    values=','.join(['a']*n)
    outputs=','.join(f'y{i}:u32' for i in range(n))
    return HEADER+f'''fn many(a:u32) -> ({types}) effects() entry(m)
block m(a:u32)
  ret({values})
end
fn outer(x:u32) -> (u32) effects() entry(e)
block e(x:u32)
  {outputs} = call(x) {{"function":"many"}}
  ret(y{n-1})
end
'''


def slots(n,kind):
    inputs = ','.join(['x']*n)
    params = ','.join(f'p{i}:{kind}' for i in range(n))
    return HEADER+f'''fn outer(x:{kind}) -> ({kind}) effects() entry(start)
block start(x:{kind})
  jump done({inputs})
block done({params})
  ret(p{n-1})
end
'''


def shared(first,second,actual,reverse):
    leaf=f'''fn leaf(a:{first},b:{second}) -> (u32) effects() entry(body)
block body(a:{first},b:{second})
  zero:u32 = const() {{"value":0}}
  ret(zero)
end
'''
    parent=f'''fn probe(x:{actual}) -> (u32) effects() entry(start)
block start(x:{actual})
  result:u32 = call(x,x) {{"function":"leaf"}}
  ret(result)
end
'''
    return HEADER.split('exports(')[0]+((leaf+parent) if reverse else (parent+leaf))


def main():
    for n in (1,3,4,5,6):
        call('results_'+str(n),multiple(n),n<=5)
    call('result_count_mismatch',multiple(5).replace(',y4:u32','').replace('ret(y4)','ret(y3)'),False)
    call('wrong_last_type',multiple(5).replace('y4:u32','y4:u64'),False)
    for kind in ('usize','u8','u32','u64','i32','bool'):
        for n in (25,26):
            call(f'block_{kind}_{n}',slots(n,kind),n==25)
    call('block_type_mismatch',slots(25,'usize').replace('p24:usize','p24:u32'),False)
    for reverse in (True,False):
        for first,second,actual in [('readbuf','readbuf','readbuf'),('readbuf','readbuf','mutbuf'),
                                    ('readbuf','mutbuf','mutbuf'),('mutbuf','readbuf','mutbuf'),
                                    ('mutbuf','mutbuf','mutbuf'),('mutbuf','mutbuf','readbuf')]:
            label=f'loans_{first}_{second}_{actual}_{int(reverse)}'
            call(label,shared(first,second,actual,reverse),first==second=='readbuf',
                 ('hia-x64','exports','32','probe'))
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'hia_a64_x86_replay'))
    from cases import block, helper
    boundary = {
        'mutbuf_at_17':block(17,value='mutbuf'),
        'readbuf_at_25':block(25,value='readbuf'),
        'duplicate_mutbuf':block(25,duplicate=True),
        'edge_short':block(25,drop_operand=True),
        'edge_long':block(25,drop_param=True),
        'helper_17':helper(17),
        'call_17':helper(16,call=17),
        'entry_17':helper(16,entry=17),
        'signature_17':helper(17,call=16),
    }
    for label,data in boundary.items():
        call(label,data,False,('hia-x64','flat'))
    call('mutbuf_at_16',block(25,slot16='mutbuf'),True,('hia-x64','flat'))
    for formal,actual in [('readbuf','mutbuf'),('mutbuf','mutbuf'),('mutbuf','readbuf')]:
        single=shared(formal,formal,actual,False).replace(',b:'+formal,'').replace('call(x,x)','call(x)')
        call(f'single_{formal}_{actual}',single,formal!='mutbuf' or actual!='readbuf',
             ('hia-x64','exports','32','probe'))
    src=(ROOT/'examples/hia_program/counter.hepta').read_bytes()
    js=('hia-json-core','exports','8','increment')
    call('increment',src,args=js)
    call('not_a_core',b'{}',False,js)
    call('wrong_schema',src.replace(b'program.v1',b'program.v0'),False,js)
    call('duplicate_key',b'{"schema":"hepta.hia.program.v1",'+src[1:],False,js)
    call('not_json',b'xxx"hepta.hia.program.v1"',False,js)
    call('invalid_type',src.replace(b'"value": 1',b'"value": -1'),False,js)
    call('requires_exports',src,False,('hia-json-core','elf'))
    call('bad_mode',src,False,('hia-json-core','exec-wide'))
    call('bad_export',src,False,('hia-json-core','exports','1','wrong'))
    call('input_cap',src+b' '*(1048577-len(src)),False,js)
    for name,data in [('unknown',b'"hepta.hia.program.v0"'),('ambiguous',src+src),
                      ('absent',b'{}'),('escape',src+b'\\'),('short',b'"hepta.hia.program.v1')]:
        call('version_'+name,data,False,('version',))
    print(json.dumps(dict(accepted=ACCEPTED,refused=REJECTED),indent=2,sort_keys=True))


if __name__=='__main__':
    main()
