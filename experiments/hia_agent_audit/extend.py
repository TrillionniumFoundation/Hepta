"""Carry only byte-identical earlier fixtures and freshly assemble every added source."""
from pathlib import Path
import os
import subprocess
import sys
import json
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT),str(HERE.parent/'hia_a64_binding')]
from binding_inventory import INPUTS, MAP, blob, digest, checked, pin, record, need
from checked_binding import prepare, PRODUCT
from hepta import hia_agent_assembly as asm

HEAD='292fb2beb44fb09614ad31033f75978bf3bbd821'
LEGACY='a81d0766e4f47f09f5378ae19208d21871a9da70e61c0ea18a45add2644a3caa'
FUSED='9a30762e5d68da1394f36a8168df5eccfe21c99413d971ea38b131bc6d918e59'


def audit(folder,legacy,fused,arm,qemu):
    def git(*args):
        return subprocess.check_output(['git','-C',folder,*args],env={**os.environ,'GIT_OPTIONAL_LOCKS':'0'})
    def clean():
        need(git('rev-parse','HEAD').decode().strip()==HEAD and not git('status','--porcelain'),'source')
        for file,identity in [(legacy,LEGACY),(fused,FUSED),(arm,PRODUCT),(qemu,emulator)]:
            checked(file,identity)
    emulator=pin(qemu.read_bytes())
    clean()
    prior=folder/'experiments/hia_a64_binding/inventory.json'
    previous=json.loads(prior.read_bytes())
    old=json.loads((folder/'examples/hia_selfhost_capacity/legacy/coverage.json').read_bytes())
    need(old['compiler_sha256']==LEGACY and previous['assembler_sha256']==PRODUCT and
         previous['qemu_sha256']==emulator,'previous compilers')
    known=checked(folder/'experiments/hia_a64_copy/inputs.txt',INPUTS).decode().splitlines()
    inputs={s:blob((folder/s).read_bytes()) for s in known}
    need(len(inputs)==512 and digest(inputs)==MAP,'historical inputs')
    paths=set(git('ls-files','-z','--','*.hepta').decode().split('\0')[:-1])
    need(paths.issuperset(inputs),'removed source')
    rows=[]
    with TemporaryDirectory() as temp:
        def build(tool,data):
            p=subprocess.run([tool],input=data,cwd=temp,env={'PATH':''},capture_output=True,timeout=60)
            need(p.returncode==0 and not p.stderr and p.stdout[:4]==b'\x7fELF','x86 output')
            return p.stdout
        for name in sorted(paths-set(inputs)):
            print(name,file=sys.stderr,flush=True)
            src=(folder/name).read_bytes()
            core=asm.assemble_program(src)
            need(core.as_dict()['module']=='selfhost_exec','not an executable')
            canonical=asm.render_assembly(core).encode()
            need(asm.assemble_program(canonical).canonical_bytes==core.canonical_bytes,'render')
            obj=build(legacy,src)
            need(obj==build(legacy,canonical)==build(fused,src),'different x86 output')
            need(obj[18:20]==b'\x3e\0','x86 machine')
            response=subprocess.run([qemu,arm],input=src,cwd=temp,env={'PATH':''},capture_output=True,timeout=60)
            native=response.stdout
            need(not response.stderr and response.returncode in [0,2] and bool(native)==(response.returncode==0),
                 'ARM exit')
            try:
                expected=prepare(src)
            except ValueError as exc:
                state='unverified' if native else 'unsupported'
                reason=str(exc)[:100]
            else:
                need(native==expected and native[:4]==obj[:4] and native[18:20]==b'\xb7\0','ARM ELF')
                state='direct'
                reason=None
            print(state,reason,file=sys.stderr,flush=True)
            rows.append(dict(path=name,source=record(src),core=core.sha256,x86=record(obj),
                             arm64=record(native),arm64_status=state,reason=reason))
        need(not list(Path(temp).iterdir()),'working files')
    clean()
    x=old['counts']
    return dict(schema='hia.experimental.tracked-assembly-delta.v1',head=HEAD,tree=git('rev-parse','HEAD^{tree}').decode().strip(),
                tracked=len(paths),reused=len(inputs),previous_inputs=MAP,driver=pin(Path(__file__).read_bytes()),
                historical_x86_rows=old['records_sha256'],historical_arm64=pin(prior.read_bytes()),
                added=rows,x86=LEGACY,reference=FUSED,arm64=PRODUCT,qemu=emulator,
                assembly=len(paths)-previous['json_separate'],json_separate=previous['json_separate'],
                x86_direct=x['assembly_identical']+x['assembly_v6_direct']+len(rows),
                arm64_direct=previous['counts']['direct']+sum(row['arm64_status']=='direct' for row in rows),executed_products=False,
                fresh_full_rebuild=False,physical_arm64=False)


if __name__=='__main__':
    print(json.dumps(audit(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),sort_keys=True,indent=2))
