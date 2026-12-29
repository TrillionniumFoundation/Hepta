"""One-request local Agent tool for a typed HIA edit and two independent ELF checks."""
from __future__ import annotations
import json
from pathlib import Path
import sys
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from prove import PIN,prove,read,digest
from hepta.hia_agent_assembly import HIAAssemblyRejected,assemble_program_with_map
from hepta.hia_optimization import verify_optimization
from hepta.hia_selfhost_scalar_shared import _admit

SCHEMA='hepta.hia.local-leaf-change.v1'
LIMIT=65536
NAMES=('original','candidate')
CLAIMS=dict(adoption_authorized=False,generated_program_executed=False,
            mcp_registered=False,net_benefit_proved=False)
TARGET='x86_64-unknown-linux-gnu'


class Refusal(ValueError):
    def __init__(self,code,**kw):
        self.fields=dict(status='rejected',code=code,**kw)
        super().__init__(code)


def check(condition,code,**fields):
    if not condition:
        raise Refusal(code,**fields)


def description():
    text=(HERE/'adjust.hepta').read_text(encoding='utf-8')
    baseline=text.replace('  delta:u8 = const 3\n  y:u8 = int.add.wrap(flipped,delta)',
        '  one:u8 = const 1\n  tmp:u8 = int.add.wrap(flipped,one)\n  two:u8 = const 2\n  y:u8 = int.add.wrap(tmp,two)')
    sample=dict(schema=SCHEMA,target=TARGET,assembler_sha256=PIN,original=baseline,candidate=text,
                original_sha256=digest(baseline.encode()))
    return dict(status='available',schema=SCHEMA,operation='verify_change',request_limit_bytes=LIMIT,
        source_limit_bytes=16384,scope='Explicit single-export pure u8 v8 leaf, Linux x86-64, GNU ld and Z3',
        syntax=['hia-asm.v1','hia-asm.v2'],example=sample,
        authorization='The caller proposes complete sources. The operator selects the pinned assembler.',
        **CLAIMS)


def unique(items):
    obj=dict(items)
    check(len(obj)==len(items),'duplicate_field')
    return obj


def parse(raw):
    check(type(raw) is bytes and 0<len(raw)<=LIMIT,'request_size')
    def invalid(_):
        raise Refusal('invalid_json')
    try:
        q=json.loads(raw.decode('utf-8'),object_pairs_hook=unique,parse_constant=invalid)
    except Refusal:
        raise
    except (ValueError,RecursionError):
        raise Refusal('invalid_json') from None
    keys={'schema','target','assembler_sha256','original_sha256',*NAMES}
    check(type(q) is dict and set(q)==keys and all(type(v) is str for v in q.values()),'request_shape')
    check(q['schema']==SCHEMA and q['target']==TARGET,'unsupported_profile')
    check(q['assembler_sha256']==PIN,'wrong_assembler')
    try:
        data={k:q[k].encode('utf-8') for k in NAMES}
    except UnicodeError:
        raise Refusal('invalid_utf8') from None
    check(all(0<len(v)<=16384 for v in data.values()),'source_size')
    check(digest(data['original'])==q['original_sha256'],'stale_original')
    return data


def verify(raw,assembler):
    data=parse(raw)
    cores={}
    for k,v in data.items():
        try:
            core,locations=assemble_program_with_map(v,source_name=k)
        except HIAAssemblyRejected as e:
            raise Refusal(e.code,side=k,phase=e.phase,line=e.line,column=e.column,
                          source_span=e.source_span,detail=str(e)[:512]) from None
        check(core.sha256==locations['core_sha256'] and digest(v)==locations['source_sha256'],'source_map')
        obj=core.as_dict()
        names=[fn['name'] for fn in obj['functions']]
        check(len(names)==1 and obj.get('exports')==names,'explicit_export_required',side=k,
              declared_functions=names[:8])
        try:
            _admit(core)
        except ValueError:
            raise Refusal('outside_leaf_profile',side=k) from None
        cores[k]=core
    check(digest(read(assembler))==PIN,'assembler_image_changed')
    row=verify_optimization(*[cores[k] for k in NAMES])
    check(row['status']=='verified','unproved_edit',verdict=row['status'],
          checks=[r['result'] for r in row['obligations']])
    check(row['base_sha256']==cores['original'].sha256 and
          row['candidate_sha256']==cores['candidate'].sha256,'unbound_edit')
    proofs={}
    with tempfile.TemporaryDirectory() as folder:
        for k,b in data.items():
            source=Path(folder)/(k+'.hepta')
            source.write_bytes(b)
            p=prove(assembler,source)
            check(p['source']==digest(b) and p['core']==cores[k].sha256 and p['assembler']==PIN,'stale_proof')
            proofs[k]=p
    return dict(status='verified',schema=SCHEMA,target=TARGET,proofs=proofs,
                core_queries=[r['smt2_sha256'] for r in row['obligations']],
                object_byte_delta=proofs['candidate']['object_bytes']-proofs['original']['object_bytes'],
                shared_byte_delta=proofs['candidate']['shared_bytes']-proofs['original']['shared_bytes'])


def main(argv):
    try:
        if argv==['describe']:
            result=description()
        else:
            check(len(argv)==2 and argv[0]=='verify','usage')
            result=verify(sys.stdin.buffer.read(LIMIT+1),Path(argv[1]))
    except Refusal as e:
        result=e.fields
    except (ValueError,OSError,RuntimeError,subprocess.SubprocessError) as e:
        result=dict(status='rejected',code='tool_or_proof_failure',kind=type(e).__name__)
    print(json.dumps({**result,**CLAIMS},sort_keys=True,ensure_ascii=True,allow_nan=False))
    return 2 if result['status']=='rejected' else 0


if __name__=='__main__':
    raise SystemExit(main(sys.argv[1:]))
