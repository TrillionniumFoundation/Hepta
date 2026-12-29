"""Verify the dispatch and all selected ELF identities independently of the large replay."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from replay import ROOT,PRIVATE,X86,QEMU,ARM,UNIT,emit,need,pin
from driver_source import assembly
from checked_unit import prepare

SOURCE='d4125428e3f940918c3eefb9446de93f9f4c1267343383a12366ca097d802b5a'
PREVIOUS='f9d01e8c9839636dac3d052a772b4d80df3fa4cd9c01bad66c0e08a8e19a4531'


def run(qemu,seed,x86,out):
    def fixed(path,expected):
        raw=path.read_bytes()
        need(pin(raw)==expected,'identity '+path.name)
        return raw
    fixed(qemu,QEMU)
    fixed(x86,X86)
    image=fixed(seed,UNIT)
    base=HERE.parent/'hia_a64_unit'
    old=json.loads(fixed(base/'observation.json',PREVIOUS))
    src=fixed(HERE/'driver.hepta',SOURCE)
    need(src==assembly(),'source generation')
    out.mkdir(mode=0o700)
    trace=[]
    def call(tool,data,status=0):
        rc,body=emit([tool] if tool in (x86,out/'x86-to-arm') else [qemu,tool],data,out)
        trace.append([tool.name,pin(data),rc,pin(body)])
        need(rc==status,str(trace[-1]))
        return body
    def install(label,body):
        path=out/label
        path.write_bytes(body)
        path.chmod(0o500)
        return path
    stage=seed
    for i in range(4):
        product=call(stage,src)
        need(pin(product)==ARM,'native generation')
        stage=install('stage'+str(i),product)
    need(call(stage,fixed(base/'unit.hepta',old['source']['sha256']))==image,'previous generation')
    bridge=install('x86-to-arm',call(x86,src))
    need(call(bridge,src)==product,'cross-host compiler')
    cases=Counter()
    sample={}
    for entry in old['cases']:
        kind=entry['kind']
        raw=fixed(ROOT/entry['path'],entry['input']['sha256'])
        expected=prepare(raw,kind=kind)
        need(pin(expected)==entry['output']['sha256'],entry['path']+' reference')
        packet=(PRIVATE if kind=='local' else b'')+raw
        need(call(stage,packet)==expected==call(bridge,packet),entry['path'])
        cases[kind]+=1
        sample.setdefault(kind,raw)
    local=sample['local']
    refused=[b'',PRIVATE,PRIVATE+PRIVATE+local,b'local-elf\r\n'+local,b'local-elf '+local,
             b'local-elf'+local,PRIVATE+sample['signed'],PRIVATE+sample['scalar'],PRIVATE+sample['exec'],
             PRIVATE+b'\x00'+local,PRIVATE+local[:48],PRIVATE+b'{}']
    for packet in refused:
        call(stage,packet,2)
        call(bridge,packet,2)
    fixed(seed,UNIT)
    fixed(x86,X86)
    fixed(qemu,QEMU)
    return dict(schema='hia.experimental.driver-qualification.v1',native=ARM,source=SOURCE,unit=UNIT,
                compiler=X86,bridge=pin(bridge.read_bytes()),generations=4,predecessor_equal=True,
                inputs=cases,negative=len(refused),calls=len(trace),trace=pin(json.dumps(trace).encode()),
                checker=pin(Path(__file__).read_bytes()),original_trial=PREVIOUS,
                checked_elf_identical=True,device_executed=False,corpus_executed=False)


if __name__=='__main__':
    print(json.dumps(run(*(Path(p).resolve() for p in sys.argv[1:])),sort_keys=True,indent=2))
