"""One finite ABI microbenchmark, not a language-wide performance claim."""
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import csv
import io
import json
import os
import platform
import random
import shutil
import statistics
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parent
SOURCE=Path('/tmp/hia-mcp-discovery-cec2f540')
HEAD='b01c3587d94d6d5383b11e138d0761c114bfb9bc'
sys.dont_write_bytecode=True
sys.path.insert(0,str(SOURCE))
from hepta.hia_program import verify_program
from hepta.hia_program_native import emit_program_machine, compile_program_machine
from tools.qualify_hia_program import block, constant, function, operation, ret
from tools.qualify_hia_machine_registers import explicit_plan


def write(name,value):
    (ROOT/name).write_text(json.dumps(value,indent=2)+'\n')


def command(argv):
    started=time.monotonic_ns()
    result=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=60)
    commands.append({'argv':argv,'elapsed_ns':str(time.monotonic_ns()-started),
                     'returncode':result.returncode,'stdout':result.stdout,'stderr':result.stderr})
    write('commands.json',commands)
    result.check_returncode()
    return result.stdout


def document(multiplication):
    params=[('x','u8')]
    if multiplication:
        ops=[constant('factor','u8',3),operation('int.mul.wrap',['x','factor'],[('product','u8')]),
             constant('one','u8',1),operation('int.add.wrap',['product','one'],[('answer','u8')])]
    else:
        ops=[operation('int.add.wrap',['x','x'],[('twice','u8')]),
             operation('int.add.wrap',['twice','x'],[('triple','u8')]),
             constant('one','u8',1),operation('int.add.wrap',['triple','one'],[('answer','u8')])]
    return {'schema':'hepta.hia.program.v1','module':'affine_benchmark',
            'functions':[function('affine',params,['u8'],[],[block('entry',params,ops,ret('answer'))])]}


if (ROOT/'OBSERVED.json').exists():
    raise SystemExit('preserve original measurement; no overwrite')
commands=[]
actual=subprocess.check_output(['git','rev-parse','HEAD'],cwd=SOURCE,text=True).strip()
assert actual==HEAD
subprocess.run(['git','diff','--quiet','HEAD'],cwd=SOURCE,check=True)
sources=('hepta/hia_program_native.py','hepta/hia_machine_plan.py','hepta/hia_machine_x64.py')
before={p:sha256((SOURCE/p).read_bytes()).hexdigest() for p in sources}
started_at=datetime.now(timezone.utc).isoformat()
variants=[]
for label,multiplication,plan_kind in (
    ('hia_add_canonical',False,None),('hia_mul_canonical',True,None),
    ('hia_mul_explicit_v3',True,'v3'),('hia_mul_explicit_v4',True,'v4')):
    program=verify_program(document(multiplication))
    plan=None
    if plan_kind=='v3':
        plan=explicit_plan(program,{'affine':{'x':'r12','factor':'r13','product':'r14','one':'r12','answer':'r13'}},compact=True)
    elif plan_kind=='v4':
        plan=explicit_plan(program,{'affine':{'x':'r8','factor':'r9','product':'rbx','one':'r8','answer':'r9'}},compact=True)
        plan['schema']='hepta.hia.agent.machine-plan.v4'
    image=emit_program_machine(program,machine_plan=plan)
    path=ROOT/(label+'.so')
    build_start=time.monotonic_ns()
    receipt=compile_program_machine(image,program=program,output=path,kind='shared',linker='ld',machine_plan=plan)
    elapsed=time.monotonic_ns()-build_start
    write(label+'.core.json',program.as_dict())
    write(label+'.plan.json',plan)
    write(label+'.receipt.json',receipt)
    (ROOT/(label+'.o')).write_bytes(image.object_bytes)
    assembly=command(['objdump','-d','--disassemble=affine',str(path)])
    (ROOT/(label+'.disassembly.txt')).write_text(assembly)
    variants.append({'label':label,'path':str(path),'core_sha256':program.sha256,
                     'text_bytes':len(image.text_bytes),'object_bytes':len(image.object_bytes),
                     'artifact_sha256':sha256(path.read_bytes()).hexdigest(),
                     'build_and_readback_elapsed_ns':str(elapsed),
                     'plan_profile':plan_kind,'independent_machine_refinement_performed':False})
cpp=ROOT/'cpp_gcc14_o3_lto.so'
command(['g++','-std=c++20','-O3','-flto','-march=x86-64','-mtune=generic','-fPIC','-shared',
         '-fno-exceptions','-fno-rtti',str(ROOT/'affine.cpp'),'-o',str(cpp)])
variants.append({'label':'cpp_gcc14_o3_lto','path':str(cpp),
                 'artifact_sha256':sha256(cpp.read_bytes()).hexdigest()})
(ROOT/'cpp_gcc14_o3_lto.disassembly.txt').write_text(command(['objdump','-d','--disassemble=affine',str(cpp)]))
command(['cc','-O3','-std=c11',str(ROOT/'driver.c'),'-ldl','-o',str(ROOT/'driver')])
cpus=sorted(os.sched_getaffinity(0)); selected=cpus[-1]
os.sched_setaffinity(0,{selected})
raw=command([str(ROOT/'driver'),*[v['path'] for v in variants]])
(ROOT/'measurements.csv').write_text(raw)
rows=list(csv.DictReader(io.StringIO(raw)))
assert len(rows)==31*len(variants)
by_round={int(row['round']):{} for row in rows}
for row in rows:
    by_round[int(row['round'])][int(row['variant'])]=int(row['elapsed_ns'])/int(row['calls'])
    rounds=int(row['calls']); x=(int(row['round'])*7+5)&255
    # This affine map has a 128-cycle for every u8 input; two million calls
    # are a multiple of 128. Validate measured results independently.
    expected=x
    for _ in range(rounds%256): expected=(3*expected+1)&255
    assert int(row['result'])==expected
control=len(variants)-1
rng=random.Random(729412)
for i,variant in enumerate(variants):
    values=[by_round[r][i] for r in sorted(by_round)]
    ratios=[by_round[r][i]/by_round[r][control] for r in sorted(by_round)]
    boot=sorted(statistics.median(rng.choices(ratios,k=len(ratios))) for _ in range(10000))
    variant.update(median_ns_per_call=statistics.median(values),min_ns_per_call=min(values),max_ns_per_call=max(values),
                   paired_median_ratio_to_cpp=statistics.median(ratios),paired_ratio_bootstrap_95_percent=[boot[249],boot[9749]])
after={p:sha256((SOURCE/p).read_bytes()).hexdigest() for p in sources}
assert before==after
subprocess.run(['git','diff','--quiet','HEAD'],cwd=SOURCE,check=True)
environment={'platform':platform.platform(),'python':platform.python_version(),'cpu_affinity':selected,
             'initial_available_cpus':cpus,'g++':command(['g++','--version']).splitlines()[0],
             'rustc_available':shutil.which('rustc'),'cc':command(['cc','--version']).splitlines()[0],
             'cpuinfo':Path('/proc/cpuinfo').read_text().split('\n\n')[0]}
write('environment.json',environment)
report={'schema':'hia-audit.affine-abi-microbenchmark.v1','source_head':HEAD,
        'started_at':started_at,'finished_at':datetime.now(timezone.utc).isoformat(),
        'source_sha256_before':before,'source_sha256_after':after,'source_stable':before==after,
        'semantic_domain':'u8 affine(x)=(3*x+1) modulo256; all256 inputs compared before timing for every actual loaded image',
        'timing_protocol':{'rounds':31,'calls_per_variant_round':2000000,'warmup_calls_each_measurement':200000,
                           'order':'deterministically shuffled each round; seed764391','driver':'same unresolved function-pointer ABI call loop for all variants',
                           'clock':'CLOCK_MONOTONIC_RAW','cpu':selected},
        'variants':variants,'rust_comparison_performed':False,'model_costs_complete':False,
        'limitations':['One small scalar ABI microbenchmark; not whole programs or a language-wide ranking.',
                       'The host CPU is pinned but not reserved; frequency and co-tenancy are uncontrolled.',
                       'Native outputs exhaustively checked on all u8 inputs; this is a finite observation, not a proof of ISA or compiler correctness.',
                       'Machine-plan v4 is a direct API candidate scope; it is not advertised as current MCP support.',
                       'Build, search, model, proof and deployment costs are not included in ns-per-call.',
                       'Rust compiler not available in this local environment; no Rust numbers fabricated.']}
write('OBSERVED.json',report)
manifest={p.name:{'bytes':p.stat().st_size,'sha256':sha256(p.read_bytes()).hexdigest()} for p in sorted(ROOT.iterdir()) if p.is_file() and p.name!='MANIFEST.json'}
write('MANIFEST.json',manifest)
print(json.dumps({'passed_semantics':True,'source_stable':True,'variants':variants},indent=2))
