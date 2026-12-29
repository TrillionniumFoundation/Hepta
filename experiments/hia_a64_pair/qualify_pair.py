"""Rebuild the private ARM compiler, then compile a real cross-host HIA source generator."""
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from pair_source import assembly,src
from replay_both import ADDED,need,pin,PAIR,EMU,ROOT
from prove_slices import NAME,observe

SEED='4a1d148ab66da5500f4fa0dc188198dc3fd9afc8fbecbea08a4fa27e4ae0a4f4'
FORM='5f342a46858260cbaa2917fe4f63aeb1d591f2621e19755146409b020eb171c5'
FUSED='9a30762e5d68da1394f36a8168df5eccfe21c99413d971ea38b131bc6d918e59'
DEMO=b"""hia-asm.v2 hepta.hia.program.v9 selfhost_exec
fn split(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(*)
  z:usize = const 0
  x:u64 = buffer.load.u64.le(s,z)
  k:usize = buffer.len(s)
  first:u64,second:usize = call pair(x,k)
  b:u64 = int.cast(second) {"mode":"wrap"}
  step:usize = const 8
  _ = buffer.store.u64.le(o,z,first)
  _ = buffer.store.u64.le(o,step,b)
  length:u32 = const 16
  ret(length)
end
fn pair(v:u64,n:usize) -> (u64,usize) effects(read,write,trap) entry(body)
block body(*)
  one:u64 = const 1
  result:u64 = int.add.wrap(v,one)
  ret(result,n)
end
"""


def run(seed,qemu,layout,out):
    def checked(file,digest):
        data=file.read_bytes()
        need(pin(data)==digest,'identity '+file.name)
        return data
    checked(seed,SEED)
    checked(qemu,EMU)
    fused=layout/'hia-as'
    checked(fused,FUSED)
    def manifest(name):
        path=ROOT/'examples/hia_selfhost_capacity'/name
        return {row.split()[1]:row.split()[0] for row in path.read_text().splitlines()}
    inputs=manifest('input.sha256')
    products=manifest('output.sha256')
    out.mkdir(mode=0o700)
    trace=[]
    def install(name,data,identity):
        need(pin(data)==identity,'unexpected '+name)
        dest=out/name
        dest.write_bytes(data)
        dest.chmod(0o500)
        return dest
    def call(tool,raw,status=0,x86=False):
        command=[tool] if x86 else [qemu,tool]
        result=subprocess.run(command,capture_output=True,timeout=60,cwd=out,input=raw,env={'PATH':''})
        need(result.returncode==status and not result.stderr and (not status or not result.stdout),
             tool.name+' '+str(result.returncode)+' '+str(status))
        trace.append((tool.name,pin(raw),status,pin(result.stdout)))
        return result.stdout
    text=checked(HERE/'pair.hepta',FORM)
    need(assembly()==text,'author')
    tool=seed
    for i in range(4):
        tool=install('stage'+str(i),call(tool,text),PAIR)
    need(call(tool,(HERE.parent/'hia_a64_bool/bool.hepta').read_bytes())==seed.read_bytes(),'predecessor')
    # Match fixed generators and compare their outputs, without accepting externally supplied binaries.
    writer=checked(ROOT/NAME,inputs['author.hepta'])
    call(seed,writer,2)
    author=install('author',call(tool,writer),ADDED[NAME])
    segments={}
    for label,flag,source in [('layout.inc',b'C','selfhost.hepta'),('frontend.inc',b'E','assembly_v2_frontend.hepta')]:
        packet=flag+checked(layout/source,inputs[source])
        result=call(author,packet)
        need(result==checked(layout/label,products[label]),'cross-host source '+label)
        segments[label]=result
    combined=b''.join(checked(layout/k,inputs[k]) for k in ('entry.hia.inc','expand.hia.inc'))
    combined+=segments['layout.inc']+segments['frontend.inc']
    need(combined==checked(layout/'fused.hepta',products['fused.hepta']),'composed compiler')
    rebuilt=install('fused',call(fused,combined,x86=True),FUSED)
    need(call(rebuilt,combined,x86=True)==rebuilt.read_bytes(),'native fixed point')
    boolean=json.loads((HERE.parent/'hia_a64_bool/observation.json').read_bytes())
    for name in ('link','object'):
        file=HERE.parent/'hia_multi_leaf/native'/(name+'.hepta')
        install(name,call(tool,file.read_bytes()),boolean['tools'][name]['image']['sha256'])
    proof=observe(out)
    base=src.asm.assemble_program(DEMO)
    v1=src.asm.render_assembly(base).encode()
    test=call(tool,DEMO)
    need(test==call(tool,v1),'two spellings')
    reference=call(fused,DEMO,x86=True)
    cases=0
    # Only this fixed demonstration and previously pinned tools are executed.
    demo=install('pair',test,pin(test))
    ref=install('reference',reference,pin(reference))
    for n in (8,9,24,257,4096,1048576):
        for word in (0,1,255,2**31,2**63-1,2**63,2**64-1):
            data=word.to_bytes(8,'little')+bytes(n-8)
            expected=((word+1)%(1<<64)).to_bytes(8,'little')+n.to_bytes(8,'little')
            need(call(demo,data)==call(ref,data,x86=True)==expected,'two results')
            cases+=1
    call(demo,b'1234567',86)
    faults=[('first:u64,second:usize','first:u64,second:u64'),('first:u64,second:usize','first:u64,first:usize'),
            ('first:u64,second:usize','first:usize,second:usize'),('first:u64,second:usize','first:u64'),
            ('(u64,usize)','(usize,usize)'),('(u64,usize)','(u64,u64)'),
            ('(u64,usize)','(u64)'),('ret(result,n)','ret(n,result)'),
            ('ret(result,n)','ret(result)'),('ret(result,n)','ret(result,n,n)'),
            ('(u32) effects','(u64,usize) effects'),('call pair(x,k)','int.add.wrap(x,x)')]
    for old,new in faults:
        item=DEMO.decode().replace(old,new).encode()
        need(item!=DEMO,'fault anchor')
        call(tool,item,2)
    checked(seed,SEED)
    checked(tool,PAIR)
    checked(qemu,EMU)
    return dict(schema='hia.experimental.arm64-dual.v1',source=FORM,seed=SEED,compiler=PAIR,
                source_author=pin((HERE/'pair_source.py').read_bytes()),stages=4,emulator=EMU,
                whole_toolchain_on_arm=False,actual_device=False,driver=pin(Path(__file__).read_bytes()),
                calls=len(trace),trace=pin(json.dumps(trace,separators=(',',':')).encode()),
                author=ADDED[NAME],segments={k:pin(v) for k,v in segments.items()},fused_source=pin(combined),
                rebuilt_on_x86=FUSED,demo=pin(DEMO),demo_core=base.sha256,demo_image=pin(test),
                refusal_cases=len(faults),bounds_traps=1,paired_executions=cases,proof=proof)


if __name__=='__main__':
    print(json.dumps(run(*(Path(p).resolve() for p in sys.argv[1:])),sort_keys=True,indent=2))
