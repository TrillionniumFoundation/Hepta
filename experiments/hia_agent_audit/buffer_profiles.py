"""Select the original, explicit borrowed-buffer interfaces for the remaining programs."""
from hashlib import sha256
import ctypes as ct
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

root = Path(sys.argv[1]).resolve(strict=True)
here = Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import build_program_machine, emit_program_machine

def need(ok,detail):
    if not ok:
        raise ValueError(detail)

def git(*args):
    return subprocess.check_output(['git','-C',root,*args]).decode().strip()

def digest(data):
    return sha256(data).hexdigest()

SCANNERS = ('benchmarks/hia_source_scan/scan.hepta','benchmarks/hia_source_scan/scan_batch.hepta',
            'benchmarks/hia_source_scan/scan_word.hepta','benchmarks/hia_source_scan_plan/scan128.hepta')
TASKS = 'experiments/hia_state_workloads/tasks.hepta'

def check_bytes(out, name, export):
    key,limit = export
    program = (root/name).parent
    if key=='patch_f32':
        data = json.loads((program/'SYNTHETIC_FIXTURE.json').read_bytes())['cases']
        cases = [(bytes.fromhex(c['patch_hex']),bytes.fromhex(c['payload_hex']),
                  c['status'],bytes.fromhex(c['expected_hex'])) for c in data]
    elif key=='program_read_bias':
        data = json.loads((program/'FIXTURE.private.json').read_bytes())['cases']
        cases = [(bytes.fromhex(c['input_hex']),b'\xa5'*c['output_length'],
                  c['expected_status'],bytes.fromhex(c['expected_hex'])) for c in data]
    elif key=='affine159_q96':
        data = json.loads((program.parent/'FIXTURE.private.json').read_bytes())['rows']
        cases = [(bytes.fromhex(c['input_hex']),b'\xa5'*232,0,
                  bytes.fromhex(c['expected_hex'])) for c in data]
    else:
        raise ValueError('unexpected entry')
    lib = ct.CDLL(str(out))
    fn = getattr(lib,key)
    fn.argtypes = ct.c_void_p,ct.c_uint64,ct.c_void_p,ct.c_uint64
    fn.restype = ct.c_uint64
    padding = b'\x7e'*32
    for raw,before,code,after in cases:
        need(max(len(raw),len(before))<=limit and
             len(after)==(200 if key=='affine159_q96' else len(before)), 'fixture extent')
        x = ct.create_string_buffer(padding+raw+padding)
        y = ct.create_string_buffer(padding+before+padding)
        status = fn(ct.byref(x,len(padding)),len(raw),ct.byref(y,len(padding)),len(before))
        need(status==code and x.raw==padding+raw+padding+b'\0',key+' status or input')
        need(y.raw.startswith(padding+after) and y.raw.endswith(padding+b'\0'),key+' output')
        if status:
            need(y.raw==padding+before+padding+b'\0',key+' refusal')
    return len(cases)

def build(folder):
    recorded = json.loads((here/'alternate-1d4bfca.json').read_bytes())
    head = git('rev-parse','HEAD')
    need(head==recorded['head'] and not git('status','--porcelain'), 'source')
    scan = runpy.run_path(str(root/'benchmarks/hia_source_scan/run.py'))
    tasks = runpy.run_path(str(root/'experiments/hia_state_workloads/cases.py'))
    exports = {p:tuple((k,scan['EXTENT']) for k in scan['KERNELS']) for p in SCANNERS}
    exports.update({
        TASKS:tuple((k,tasks['LIMIT']) for k in tasks['STRIDES']),
        'examples/hia_f32_patch/patch_f32.hepta':(('patch_f32',131072),),
        'examples/hia_maxmargin_q53/reference/affine159.hepta':(('affine159_q96',8192),),
        'examples/hia_read_bias_constructor/read_bias_q48.hepta':(('program_read_bias',8192),)
    })
    pending = {r['path']:r for r in recorded['rows'] if r['hosted']['status']=='refused'}
    need(set(pending)==set(exports), 'workload inventory')
    rows=[]
    for i,(name,plan) in enumerate(exports.items()):
        raw = (root/name).read_bytes()
        program = assemble_program(raw)
        need(program.sha256==pending[name]['core_sha256'] and digest(raw)==pending[name]['sha256'],name)
        image = emit_program_machine(program,foreign_buffer_exports=plan)
        out = folder/(str(i)+'.so')
        result = build_program_machine(program,out,foreign_buffer_exports=plan)
        need(image.sha256==digest(image.object_bytes)==result['object_sha256'] and
             result['artifact_sha256']==digest(out.read_bytes()) and result['core_sha256']==program.sha256
             and image.core_sha256==program.sha256, 'different build')
        calls = 0
        if name in SCANNERS:
            lib = ct.CDLL(str(out))
            functions={}
            for key in scan['KERNELS']:
                fn = getattr(lib,key)
                fn.argtypes,fn.restype = (ct.c_void_p,ct.c_uint64),ct.c_uint64
                functions[name,key]=fn
            calls = scan['controls'](functions)
        elif name==TASKS:
            calls = tasks['controls'](out)
        else:
            calls = check_bytes(out,name,plan[0])
        need(calls>0,'missing controls')
        rows.append(dict(path=name,core_sha256=program.sha256,object_sha256=image.sha256,
                         shared_sha256=result['artifact_sha256'],foreign_buffer_exports=plan,
                         original_control_count=calls))
    need(not git('status','--porcelain') and head==git('rev-parse','HEAD'), 'source changed')
    return dict(head=head,rows=rows,
        scope='Hosted direct machine emitter with separately selected buffer contracts. Inputs are unchanged. Direct ABI tests only. The affine fixture checks the first 200 semantic bytes of a 232-byte output.')

with tempfile.TemporaryDirectory() as temp:
    print(json.dumps(build(Path(temp)),indent=2,sort_keys=True))
