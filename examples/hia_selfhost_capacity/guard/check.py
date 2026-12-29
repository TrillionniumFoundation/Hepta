"""Independent comparison of the experimental aggregate and the unchanged release boundary."""
from copy import deepcopy
from pathlib import Path
import json
import os
import struct
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/'multi'),str(HERE.parent)]
from bound_modules import asm,calls,core,count_nodes,digest,model,need,refusal,share,verify_program
from composite.audit import ROOT
from tools.generate_hia_native_filter import template
from tools.generate_hia_core_admission_cli import STATE_BYTES,ARENA_BYTES

BUDGET = 1 << 20
STATE = 256 << 20
ARENA = (64 << 20) + 4096
ORIGINAL = '1c306778d03dac0e21b5027864b55d908126b7c9dcb152e5be2ac37d7062869b'


def read(path):
    return path.read_bytes()


def expect_cli(image,path,state,arena):
    header,hole = template(output_bytes=state,workspace_bytes=arena)
    expected = bytearray(header + image)
    struct.pack_into('<QQ',expected,96,len(expected),len(expected))
    struct.pack_into('<I',expected,hole,len(header)-hole-4)
    need(read(path)==bytes(expected),'ELF template, displacements and embedded application')


def inspect_candidates(verify,out):
    original = read(ROOT/'examples/hia_bootstrap/core_admission.hepta')
    source = read(out/'kernel.hepta')
    before = b'  v28:u64 = const() {"value":262144}\n  v29:u64 = call(v23,v27,v28) {"function":"f41"}'
    after = before.replace(b'262144',str(BUDGET).encode())
    need(original.count(before)==1 and original.replace(before,after)==source,
         'only the program_shape node parameter changed')
    small = read(verify/'borrowed.out/kernel')
    need(digest(small)=='f4141e33a2d7016cbe839b712999924b01b4784e8701b716592a5ff0e6a780ea',
         'original verifier kernel')
    large = read(out/'kernel')
    need(digest(read(out/'hia-verify-core'))==ORIGINAL,'fixed public verifier')
    expect_cli(small,out/'hia-verify-core',STATE_BYTES,ARENA_BYTES)
    expect_cli(large,out/'candidate',STATE,ARENA)
    need(128 + 4*BUDGET*24 + 4096*40 + BUDGET*120 <= STATE and
         64 + 56*BUDGET + (8<<20) <= ARENA, 'scratch capacities')
    for name in ('kernel','command','join','resize','kernel.author','command.author','frame_builder'):
        need(read(out/name)==read(out/'tuples.out'/name)==read(out/'borrowed.out'/name),
             'two stage outputs')
    return {name:asm.assemble_program(read(out/(name+'.hepta'))).sha256
            for name in ('kernel','command','join','resize','kernel.author','command.author','frame_builder')}


def check_calls(document):
    # Diagnostic comparison only. Never construct, cache or publish a VerifiedProgram.
    functions,blocks = core._reference_primitive_structure(document)
    interfaces = core._function_interfaces(functions)
    for name,fn in functions.items():
        core._verify_function(document['schema'],fn,blocks[name],interfaces)
    return len(functions)


def run(tool,wire,expected):
    process = subprocess.run([tool],input=wire,capture_output=True,env={'PATH':''},timeout=90)
    need(process.returncode==expected and not process.stderr and not process.stdout,'native result')


def audit(direct,multi,verify,out):
    sources = inspect_candidates(verify,out)
    controller,report = model(direct,multi)
    expected = deepcopy(controller)
    need(controller==json.loads(read(out/'controller.json')) and
         read(out/'controller.hepta') + read(HERE.parent/'multi/imports.hia.inc')==
         read(multi/'borrowed.out/driver'),'controller')
    layout = []
    for record in report['components']:
        alias = record['alias']
        source = read(direct/(record['module']+'.hepta'))
        need(source==read(out/(alias+'.hepta')) and source==
             read(ROOT/'examples/hia_bootstrap'/(record['module']+'.hepta')),'unchanged module')
        document = asm.assemble_program(source).as_dict()
        wire = read(out/(alias+'.json'))
        need(json.loads(wire)==document and verify_program(wire).sha256==record['core_sha256'],
             'provider declarations, bodies and schema')
        for path in ('candidate','hia-verify-core'):
            run(out/path,wire,0)
        definitions = document['functions']
        rename = {f['name']:(alias if i==0 else 'module'+alias+'_'+f['name'])
                  for i,f in enumerate(definitions)}
        sites = 0
        for fn in definitions:
            fn['name'] = rename[fn['name']]
            for op in calls(fn):
                op['function'] = rename[op['function']]
                sites += 1
        expected['functions'].extend(definitions)
        layout.append(dict(alias=alias,module=record['module'],functions=len(definitions),
                           calls=sites,external=len(record['calls']),core_sha256=record['core_sha256']))
    wire = read(out/'aggregate.json')
    actual = json.loads(wire)
    need(actual==expected and len(wire)<=8388608 and count_nodes(actual)==542082,
         'all declarations and original bodies')
    need(refusal(verify_program,wire)=='E_HIA_LIMIT' and
         refusal(verify_program,expected)=='E_HIA_LIMIT' and
         refusal(verify_program,share(expected)[0])=='E_HIA_LIMIT','unchanged release boundary')
    need(check_calls(actual)==745,'independent function diagnostics')
    run(out/'hia-verify-core',wire,3)
    run(out/'candidate',wire,0)
    controls = {}
    for label,edited in [('missing',expected['functions'][:-layout[-1]['functions']]),
                         ('duplicate',expected['functions'][:97+layout[0]['functions']]+expected['functions'][97:])]:
        data = read(out/(label+'.json'))
        document = json.loads(data)
        need(document==dict(expected,functions=edited),'control edit')
        reason = refusal(check_calls,document)
        run(out/'candidate',data,2)
        controls[label] = dict(sha256=digest(data),code=reason)
    return dict(schema='hepta.hia.selfhost-capacity.combined-check.v1',
                source_core_sha256=sources,layout=layout,original_cli_sha256=ORIGINAL,
                public_refusal='E_HIA_LIMIT',original_cli_exit=3,candidate_exit=0,
                private_cli_sha256=digest(read(out/'candidate')),new_node_budget=BUDGET,
                new_state_bytes=STATE,new_arena_bytes=ARENA,wire_bytes=len(wire),
                wire_sha256=digest(wire),nodes=count_nodes(actual),functions=len(actual['functions']),
                controls=controls,driver_sha256=digest(read(Path(__file__))),
                original_image_sha256=report['image_sha256'],aggregate_release_admitted=False,
                machine_code_equivalence_proven=False,default_changed=False)


if __name__=='__main__':
    with patch.dict(os.environ,{'PATH':'/usr/bin:/bin'},clear=True):
        result = audit(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
    print(json.dumps(result,indent=2,sort_keys=True))
