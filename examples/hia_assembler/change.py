"""Hold the export ABI fixed, check an agent edit, then verify both exact ELF files."""
import json
from pathlib import Path
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from prove import assemble_program,digest,prove,read,require
from hepta.hia_optimization import require_verified,verify_optimization


def explicit(data):
    lines=data.splitlines(keepends=True)
    require(lines[0]==b'hia-asm.v2 hepta.hia.program.v8 offsets\n' and
            lines[1].startswith(b'fn adjust('),'unrecognized source')
    return b''.join([lines[0],b'exports(adjust)\n',*lines[1:]])


def check(assembler):
    donor=HERE.parent/'hia_optimized_leaf'
    raw=[read(donor/(k+'.hepta')) for k in ('original','candidate')]
    before,after=map(explicit,raw)
    require(after==read(HERE/'adjust.hepta'),'standalone example changed')
    original,proposed=map(assemble_program,(before,after))
    decision=require_verified(original,proposed)
    require(decision['status']=='verified' and len(decision['obligations'])==1
        and decision['obligations'][0]['result']=='unsat','rewrite')
    control=verify_optimization(original,assemble_program(after.replace(b'const 3\n',b'const 4\n')))
    require(control['status']!='verified' and any(r['result']=='sat' for r in control['obligations']),
        'different function must not pass')
    with tempfile.TemporaryDirectory() as folder:
        base=Path(folder)/'original.hepta'
        base.write_bytes(before)
        old=prove(assembler,base)
        new=prove(assembler,HERE/'adjust.hepta')
    require(old['core']==decision['base_sha256'] and new['core']==decision['candidate_sha256']
        and old['object_sha256']!=new['object_sha256'] and old['shared_sha256']!=new['shared_sha256'],
        'unbound transformation')
    return dict(driver=digest(read(HERE/'change.py')),inputs=list(map(digest,raw)),before=old,after=new,
        proof=decision['obligations'][0]['smt2_sha256'],control=control['status'],
        control_result='sat',unchanged_public_abi=True,unmodified_sources_admitted=False)


if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1])),sort_keys=True,indent=2))
