"""Independently compare the exact existing CLI, the public checker, and selected module outputs."""
from collections import Counter
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path[:0] = [str(BASE/'multi'),str(BASE)]
from bound_modules import asm,digest,need,verify_program,refusal
from composite.audit import ROOT,admit
from tools.build_hia_core_admission_cli import build as build_reference
from tools.hia_word_memory_cases import foreign_program,owned_program
from tests.test_hia_core_admission_native import VALID,wire,borrowed_owner

VERIFY = '1c306778d03dac0e21b5027864b55d908126b7c9dcb152e5be2ac37d7062869b'
APP = 'f4141e33a2d7016cbe839b712999924b01b4784e8701b716592a5ff0e6a780ea'
PACK = '63444ce0d4c400ff35243718e44995c2fdeaacf814344dad78503e14d6dc7383'
PINS = {'primitive':'f06b718644c062df7770877a9e3d41938158053699aeea4790f0b57e199337e7',
        'historical':'eb998497aed189e5bc456d1b73dbd1e23390808785d676972fe0534019fbc570',
        'multi':'b1b67bdeec4b2ea5685c5c1c61932d16cdbcd120af71b22c5097c5f69d438173'}


def check(tool,data,status=0):
    process = subprocess.run([tool],input=data,capture_output=True,env={'PATH':''},timeout=45)
    need(not process.stderr and not process.stdout and process.returncode==status,'admission exit')


def validate(direct,run,cold,pin):
    compiler,sources = admit(cold,pin)
    for path in ('core_admission.hepta','core_admission_cli_packer.hepta'):
        rel = 'examples/hia_bootstrap/'+path
        need(digest((direct/path).read_bytes())==sources[rel] and
             (direct/path).read_bytes()==(ROOT/rel).read_bytes(),'cold source')
    need(digest((direct/'hia-verify-core').read_bytes())==VERIFY and
         (direct/'hia-verify-core').read_bytes()==(run/'hia-verify-core').read_bytes(),'verifier')
    author = asm.assemble_program((HERE/'author.hepta').read_bytes())
    for compiler_name in ('tuples','borrowed'):
        folder = direct/(compiler_name+'.out')
        image = (folder/'kernel').read_bytes()
        pack = (folder/'flat').read_bytes()
        need(digest(image)==APP and digest(pack)==PACK,'original images')
        request = b'HIACV001'+len(image).to_bytes(8,'little')+image
        need(request==(folder/'frame').read_bytes(),'frame')
        source = (direct/'core_admission_cli_packer.hepta').read_bytes()
        expected = source.replace(b' core_admission_cli_packer\n',b' selfhost_exec\n',1)
        need(expected==(folder/'command.hepta').read_bytes(),'packer header')
        need(digest((folder/'verify').read_bytes())==VERIFY,'output')
    with tempfile.TemporaryDirectory() as td:
        reference = build_reference(Path(td)/'reference',compiler,cold)
        need(reference.read_bytes()==(direct/'hia-verify-core').read_bytes(),'official cold builder')
    return dict(compiler_sha256=digest(compiler.read_bytes()),author_core=author.sha256,
                cold_sha256=pin,command_sha256=VERIFY,application_sha256=APP,packer_sha256=PACK)


def controls(tool):
    checks = {}
    for case,doc in [('valid',VALID),('borrowed_owner',borrowed_owner()),
                     ('owned',owned_program()),('foreign',foreign_program())]:
        raw = wire(doc)
        accepted = case!='borrowed_owner'
        check(tool,raw,0 if accepted else 2)
        result = verify_program(raw).sha256 if accepted else refusal(verify_program,raw)
        checks[case] = result
        if case in ('owned','foreign'):
            for version in (6,7,8):
                label = case+'-v'+str(version)
                data = wire(dict(doc,schema='hepta.hia.program.v'+str(version)))
                checks[label] = refusal(verify_program,data)
                check(tool,data,2)
    return checks


def audit(cold,pin,direct,run):
    tool = direct/'hia-verify-core'
    custody = validate(direct,run,cold,pin)
    controls_checked = controls(tool)
    rows,schemas = [],Counter()
    for role,expected in PINS.items():
        plans = (BASE/role/'plans.list').read_bytes()
        need(digest(plans)==expected and plans==(run/'checked'/role/'plans.list').read_bytes() and
             plans==(run/'replay'/role/'plans.list').read_bytes(),'plans')
        for index,line in enumerate(plans.decode().splitlines()):
            name,source,*rest = line.split()
            stem = Path(name).stem
            raw = (run/'programs'/name).read_bytes()
            need(digest(raw)==source and raw==(ROOT/name).read_bytes(),'unmodified input')
            program = verify_program(raw)
            schemas[json.loads(raw)['schema']] += 1
            staged = run/'replay'/role
            if role=='multi':
                check(tool,raw,2)
                data = (run/'cores'/(stem+'.core.json')).read_bytes()
                need((staged/(stem+'.input')).read_bytes()==raw and
                     (staged/(stem+'.core.json')).read_bytes()==data and digest(data)==rest[2],
                     'preflight bytes')
                need(verify_program(data).canonical_bytes==program.canonical_bytes,'independent lowering')
                product = staged/(stem+'.o')
            else:
                data = raw
                need((staged/(str(index)+'.raw')).read_bytes()==raw,'selected bytes')
                product = staged/(str(index)+'.product')
            check(tool,data)
            need(digest(product.read_bytes())==rest[-1],'product')
            rows.append(' '.join([role,name,source,digest(data)]))
    blob = ('\n'.join(rows)+'\n').encode()
    need(blob==(run/'admitted.list').read_bytes() and len(rows)==56,'inventory')
    need(custody['command_sha256']==digest(tool.read_bytes()),'verifier changed')
    return dict(schema='hepta.hia.selfhost-capacity.native-core-guards.v1',
                custody=custody,source_schemas=schemas,controls=controls_checked,plans=PINS,
                original_primitive_checked=51,composite_elaboration_checked=5,
                primitive_checker_rejected_composite_source=5,products=56,
                admitted_sha256=digest(blob),driver_sha256=digest(Path(__file__).read_bytes()),
                default_changed=False,composite_source_verified_by_native_primitive_checker=False)


if __name__=='__main__':
    cold,pin,build,run = sys.argv[1:]
    with patch.dict(os.environ,{'PATH':'/usr/bin:/bin'},clear=True):
        result = audit(Path(cold).resolve(strict=True),pin,
                       Path(build).resolve(strict=True),Path(run).resolve(strict=True))
    print(json.dumps(result,sort_keys=True,indent=2))
