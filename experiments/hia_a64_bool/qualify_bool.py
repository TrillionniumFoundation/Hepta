"""Qualify a named ARM64 compiler and replay x86-64 emission on that compiler."""
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
sys.path.insert(0,str(HERE))
from author_bool import assembly,oracle,src,need
from checked_export import PRODUCT
from qualify_arm import pin,checked,record

NATIVE='4a1d148ab66da5500f4fa0dc188198dc3fd9afc8fbecbea08a4fa27e4ae0a4f4'
REQUESTS={
    'object':('hia_multi_leaf/native/object.hepta','11037fa3a446cadae8ad311c96b2f98c49b2817ac17063fde75436945442d5ba'),
    'link':('hia_multi_leaf/native/link.hepta','a059d089f50ff0c25ae634b4a3b1d84875b104a15e536636893df7a61a01535c'),
    'score':('hia_agent_costs/score.hepta','c4865742cb570c9f5b3db7ebe53b30ad30780f4255e60baa0d4d09e827ab951d'),
}
SAMPLE=b"""hia-asm.v2 hepta.hia.program.v9 selfhost_exec
fn invert(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(*)
  zero:usize = const 0
  x:u8 = buffer.load(s,zero)
  mark:u8 = const 128
  lt:bool = compare.lt(x,mark)
  flip:bool = bool.not(lt)
  lo:u8 = const 0
  hi:u8 = const 1
  b:u8 = select(flip,hi,lo)
  _ = buffer.store(o,zero,b)
  length:u32 = const 1
  ret(length)
end
"""


def run(earlier,qemu,out):
    qpin=pin(qemu.read_bytes())
    checked(earlier,PRODUCT)
    source=(HERE/'bool.hepta').read_bytes()
    need(assembly()==source,'author')
    old=BASE/'hia_a64_export'
    comparison=BASE/'hia_multi_leaf/native/links.json'
    links=json.loads(checked(comparison,'2a3041aed4440beca6ba8e26febfd737043f50bbb9d150840de2ee63e42913d5'))
    forecast=BASE/'hia_agent_costs/forecast.json'
    initial=json.loads(checked(forecast,'16cc333550643ce2ce7ad8928b2418ff23382314d6d54fc932da418e0146e7a6'))
    out.mkdir(mode=0o700)
    commands={'previous':(earlier,PRODUCT)}
    trace=[]
    def install(name,image,identity):
        need(pin(image)==identity,'unexpected executable '+name)
        file=out/name
        file.write_bytes(image)
        file.chmod(0o500)
        commands[name]=file,identity
    def call(name,raw,status=0):
        tool,p=commands[name]
        checked(tool,p)
        proc=subprocess.run([qemu,tool],input=raw,cwd=out,capture_output=True,timeout=60,env={'PATH':''})
        need(proc.returncode==status and not proc.stderr and (status==0 or not proc.stdout),name+' exit')
        checked(tool,p)
        trace.append([name,pin(raw),status,pin(proc.stdout)])
        return proc.stdout
    parent='previous'
    for i in range(4):
        stage='stage'+str(i)
        install(stage,call(parent,source),NATIVE)
        parent=stage
    need(pin(call(parent,(old/'export.hepta').read_bytes()))==PRODUCT,'recover')
    controls=[]
    # Exercise the numbered and named readers. Both must produce the same example.
    numbered=SAMPLE
    import re
    for i,name in enumerate(('s','o','w','zero','x','mark','lt','flip','lo','hi','b','length')):
        numbered=re.sub(rb'(?<!\.)\b'+name.encode()+rb'\b',('v'+str(i)).encode(),numbered)
    numbered=numbered.replace(b'invert',b'f0').replace(b'start',b'b0')
    expected,offsets=oracle(SAMPLE)
    need(len(offsets)==1,'sample sites')
    for raw in (SAMPLE,numbered):
        src.asm.assemble_program(raw)
        need(call(parent,raw)==expected,'sample bytes')
        call('previous',raw,2)
    install('sample',expected,pin(expected))
    for v in range(256):
        need(call('sample',bytes([v]))==bytes([int(v>=128)]),'threshold')
    for oldtext,newtext in ((b'not(lt)',b'not()'),(b'not(lt)',b'not(x)'),(b'not(lt)',b'not(lt,lt)'),
                            (b'flip:bool',b'flip:u8'),(b'not(lt)',b'not(unknown)')):
        raw=SAMPLE.replace(oldtext,newtext)
        call(parent,raw,2)
        controls.append(pin(raw))
    tools={}
    for label,(location,identity) in REQUESTS.items():
        raw=(BASE/location).read_bytes()
        core=src.asm.assemble_program(raw)
        reference,patches=oracle(raw)
        actual=call(parent,raw)
        need(reference==actual,'reference bytes')
        if patches:
            call('previous',raw,2)
        else:
            need(call('previous',raw)==actual,'unchanged')
        install(label,actual,identity)
        tools[label]=dict(source=pin(raw),core=core.sha256,image=record(actual),offsets=patches)
    scores={}
    for label,case in initial['forecasts'].items():
        if not case['score']:
            continue
        request=case['request']
        packet=pack('<8s3Q',b'HIACOST1',request['max_changes'],request['budget_ns'],request['fixed_ns'])
        for i,program in enumerate(initial['calibration']['programs']):
            rates=program['observed_min_saving_ns']
            packet+=pack('<5Q',request['chain_batches'][i],request['free_batches'][i],
                         rates['chain'],rates['free'],request['incremental_ns'][i])
        answer=call('score',packet)
        need(len(answer)==1024 and pin(answer)==case['score'],'cross CPU scores')
        scores[label]=pin(answer)
    need(len(scores)==10,'complete prices')
    for row in links['rows']:
        obj=call('object',(row['plan']+':combine').encode('ascii'))
        need(pin(obj)==row['fold']['object'],'object')
        lib=call('link',obj)
        need(pin(lib)==row['fold']['image'],'shared image')
    for packet in (b'',b'a+b:',b'a+x:combine',b'a+b:0'):
        call('object',packet,2)
    for packet in (b'',obj[:-1],obj+b'x',b'Z'+obj[1:]):
        call('link',packet,2)
    checked(qemu,qpin)
    return dict(schema='hia.experimental.a64-bool-trial.v1',driver=pin(Path(__file__).read_bytes()),
                author=pin((HERE/'author_bool.py').read_bytes()),source=record(source),
                sample=record(SAMPLE),sample_site=offsets[0],controls=controls,threshold_calls=256,
                previous=PRODUCT,stages=[commands['stage'+str(i)][1] for i in range(4)],
                calls=len(trace),trace=pin(json.dumps(trace,separators=(',',':')).encode()),
                tools=tools,scores=scores,qemu=qpin,forecast=pin(forecast.read_bytes()),
                links=pin(comparison.read_bytes()),x86_64_objects=len(links['rows']),x86_64_images=len(links['rows']),
                x86_64_code_executed=False,real_phone=False,selected=False)


if __name__=='__main__':
    print(json.dumps(run(*(Path(p).resolve() for p in sys.argv[1:])),sort_keys=True,indent=2))
