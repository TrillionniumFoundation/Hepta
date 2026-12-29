"""Check the local tool on both proofs and a closed set of input/identity controls."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
CLAIMS=('adoption_authorized','net_benefit_proved','generated_program_executed','mcp_registered')


def require(ok,label):
    if not ok:
        raise ValueError(label)


def encode(value):
    return json.dumps(value,sort_keys=True,separators=(',',':')).encode()


def run(assembler):
    def invoke(sub,raw=b'',exit_code=0):
        p=subprocess.run([sys.executable,'-IB',HERE/'tool.py',*sub],input=raw,timeout=90,capture_output=True)
        require(p.returncode==exit_code and not p.stderr,'unexpected exit '+str(p.returncode)+' '+str(p.stdout[:240]))
        r=json.loads(p.stdout)
        require(all(r[k] is False for k in CLAIMS),'unexpected authority')
        return r
    help=invoke(['describe'])
    q=help['example']
    cmd=['verify',assembler]
    before=q['original']
    after=q['candidate']
    original=invoke(cmd,encode(q))
    reference=json.loads((HERE/'change.json').read_bytes())
    require(original['status']=='verified' and original['core_queries']==[reference['proof']]
        and original['proofs']==dict(original=reference['before'],candidate=reference['after'])
        and original['object_byte_delta']==-24 and original['shared_byte_delta']==0,'positive edit')
    sample=encode(q)
    rows={}
    cases=[
        ('unknown',encode(dict(q,program='extra')),'request_shape'),
        ('duplicate',b'{"target":"a",'+sample[1:],'duplicate_field'),
        ('size',b' '*65537,'request_size'),
        ('source',encode(dict(q,candidate=' '*16385)),'source_size'),
        ('json',b'{"source":','invalid_json'),
        ('target',encode(dict(q,target='other')),'unsupported_profile'),
        ('pin',encode(dict(q,assembler_sha256='0'*64)),'wrong_assembler'),
        ('stale',encode(dict(q,original=before+'\n')),'stale_original'),
        ('missing_export',encode(dict(q,candidate=after.replace('exports(adjust)\n',''))),'explicit_export_required'),
        ('syntax',encode(dict(q,candidate=after.replace('const 3','const 0255'))),'E_HIA_ASSEMBLY'),
        ('ssa',encode(dict(q,candidate=after.replace('ret(y)','ret(absent)'))),'E_HIA_SSA'),
        ('wrong_answer',encode(dict(q,candidate=after.replace('const 3','const 4'))),'unproved_edit')]
    for name,raw,reason in cases:
        r=invoke(cmd,raw,2)
        require(r['status']=='rejected' and r['code']==reason and 'proofs' not in r,name+' '+str(r))
        if name in ('syntax','ssa'):
            require(r['side']=='candidate' and r['line']==(7 if name=='syntax' else 9)
                    and r['column']>0 and r['source_span']['line']==r['line'],'location')
        if name=='wrong_answer':
            require('sat' in r['checks'],'counterexample')
        rows[name]=r
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'changed'
        path.write_bytes(Path(assembler).read_bytes()+b'x')
        rows['changed']=invoke(['verify',path],sample,2)
        require(rows['changed']['code']=='assembler_image_changed','pin check')
    return dict(example_sha256=sha256(sample).hexdigest(),positive=original,controls=rows,
        sources={n:sha256((HERE/n).read_bytes()).hexdigest() for n in ['tool.py','check_tool.py']})


if __name__=='__main__':
    print(json.dumps(run(sys.argv[1]),sort_keys=True,indent=2))
