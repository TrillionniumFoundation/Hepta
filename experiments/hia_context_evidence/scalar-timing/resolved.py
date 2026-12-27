"""Time only selected source rewrites against the same Compiler and Core references."""
import base64, json, sys, zlib
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import run as core
from run import check,sha

CANDIDATES=HERE.parent/'scalar-fallback/fallback.json'
PIN='102ac8db48045565d0b8512f4b9600ae3a743f296c4cbe9c72762dfcd27b699f'
RUN='ff788204fadf02a1cdee253b15d23147d72da6c619376a62b996d5eec2b6e8d1'
TAGS={'resolved':['hia','rust','cpp'],'increment':['hia','stage1','previous']}

def selected(mode):
    check(sha((HERE/'run.py').read_bytes())==RUN and mode in TAGS)
    check(sha(core.REPORT.read_bytes())==core.PROOF and sha(core.SOURCE.read_bytes())==core.CAMPAIGN)
    data=CANDIDATES.read_bytes()
    check(sha(data)==PIN)
    sys.path.insert(0,str(core.REPORT.parent))
    import arithmetic
    original=[x for x in json.loads(core.SOURCE.read_bytes())['cases'] if x['mode']=='automatic']
    check(sha((HERE/'revised.py').read_bytes())=='fdc0ab786b4fae042e9cf4547fb26f2a17bae28c620f191a6c4dad424ce21206')
    import revised
    proofs=revised.selected("paired")
    total=0
    for old,src,v in zip(proofs,original,json.loads(data)['cases'],strict=True):
        check(old['name']==v['name']==src['case'] and old['source_sha256']==v['original_source_sha256'])
        proof=v['original_core_proof']
        check(proof['core_sha256']==old['canonical_core_sha256'] and proof['entry']==old['name'])
        queries=v['direct_return_differences']
        check(set(queries)==({'original','candidate'} if v['changed'] else {'original'}))
        for q in queries.values():
            check(q['cvc5_direct']==q['cvc5_text']==q['z3_text']=='unsat' and
                  q['source_and_machine_ast_equal_to_query'] is True and sha(q['smt2'].encode())==q['smt2_sha256'])
        check([x['result'] for x in proof['checks']]==['sat']+['unsat']*4)
        body=bytes.fromhex(v['candidate_assessment']['text_hex'])
        img=zlib.decompress(base64.b64decode(v['image_zlib_base64'],validate=True))
        bound=proof['image_binding']
        offset=bound['linked_text_file_offset']
        check(bound['linked_text_sha256']==sha(body) and bound['final_image_sha256']==sha(img))
        check(bound['entry_symbol']==v['name'] and not bound['relocations'] and not bound['dynamic_imports'])
        check(img[offset:offset+len(body)]==body and len(body)==v['selected_bytes']==proof['text_bytes'])
        n,p=arithmetic.source(src)
        check(n==old['arguments'] and arithmetic.prove(body,n,p)['instructions']==proof['instructions'])
        before=old['functions']['previous']
        stage1=old['functions']['hia']
        prior=bytes.fromhex(stage1['body_hex'])
        check(len(prior)==v['previous_bytes'] and before['body_bytes']==v['initial_bytes'])
        if v['original_held_record'] is not None:
            check(prior.hex()==before['body_hex'] and len(body)<len(prior) and
                  sha(body)==v['original_held_record']['draft_text_sha256'])
            total+=1
        else:
            check(prior==body)
        check((len(body)<before['body_bytes'])==v['changed'])
        check(v['changed'] or before['body_hex']==body.hex())
        old['functions']['stage1']=stage1
        old['functions']['hia']={'body_hex':body.hex()}
    check(total==8)
    return proofs

def run(cpus,mode):
    import tempfile
    check(sys.flags.isolated and sys.dont_write_bytecode)
    check(len(cpus)==len(set(cpus))==2 and set(cpus)<=core.os.sched_getaffinity(0))
    replay=json.loads(core.cmd([sys.executable,'-I','-B',core.REPORT.parent/'compare.py','replay',core.REPORT],HERE))
    check(replay['report_sha256']==core.PROOF and replay['summary']['functions_proved']==141)
    proofs=selected(mode)
    source=[x for x in json.loads(core.SOURCE.read_bytes())['cases'] if x['mode']=='automatic']
    core.LANG=TAGS[mode]
    pre,expected=core.fixture(proofs,source)
    result=dict(schema='hia.u64.resolved-timing.v1',mode=mode,cpus=cpus,
                raw_columns=['trial','case','lang','wall_ns','thread_ns','switches','checksum'],
                languages=core.LANG,case_names=[p['name'] for p in proofs],calls=core.COUNT,
                cpu_model=next(s.split(':',1)[1].strip() for s in Path('/proc/cpuinfo').read_text().splitlines() if s.startswith('model name')),
                rounds_per_layout=core.ROUNDS,campaign_sha256=core.CAMPAIGN,report_sha256=core.PROOF,
                measure_sha256=sha((HERE/'measure.c').read_bytes()),run_sha256=RUN,selected_sha256=PIN,
                revised_sha256=sha(Path(__file__).read_bytes()),gcc=core.cmd(['/usr/bin/gcc','--version'],HERE).splitlines()[0],
                flags=core.FLAGS,layouts=[])
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        (root/'measure.c').write_bytes((HERE/'measure.c').read_bytes())
        for layout in range(3):
            order=core.plan(layout)
            header='\n'.join(pre+['#define TRIALS '+str(len(order)),'static const unsigned schedule[][4]='+core.matrix(order)+';',''])
            (root/'fixed.h').write_text(header)
            asm,entries=core.emit(proofs,layout)
            (root/'bodies.S').write_text(asm)
            core.cmd(['/usr/bin/gcc',*core.FLAGS,'measure.c','bodies.S','-o','time'],root)
            bound=core.validate(root,entries)
            cap=dict(layout=layout,header_sha256=sha(header.encode()),assembly_sha256=sha(asm.encode()),image=bound,runs=[])
            for cpu in (cpus if layout!=1 else cpus[::-1]):
                rows=[list(map(int,l.split())) for l in core.cmd([root/'time',str(cpu)],root).splitlines()]
                check(len(rows)==len(order)*3 and core.validate(root,entries)==bound)
                for j,(trial,i,k,ns,thread,cs,total) in enumerate(rows):
                    check(trial==j//3 and i==order[trial][0] and k==order[trial][j%3+1])
                    check(ns>0 and thread>0 and cs>=0 and total==sum(expected[i])*(core.COUNT//256)&core.MASK)
                cap['runs'].append(dict(cpu=cpu,rows=rows))
            result['layouts'].append(cap)
    return result

if __name__=='__main__':
    print(json.dumps(run([int(v) for v in sys.argv[2:]],sys.argv[1]),sort_keys=True,separators=(',',':')))
