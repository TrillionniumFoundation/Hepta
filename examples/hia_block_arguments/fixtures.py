"""Emit f0 input and expected bytes, with no mapped or executed machine code."""
from pathlib import Path
from hashlib import sha256
from struct import pack
import json,sys,subprocess

HEAD="1d4bfcaea9e2799c140d08c49f7ac9e2e4c31283"
LIMIT=1<<20
HERE=Path(__file__).resolve().parent
SOURCES={"cold":"experiments/hia_a64_cold/cold.hepta",
         "native":"experiments/hia_a64_native/native.hepta",
         "self":"experiments/hia_a64_self/compiler.hepta"}
MODES={0:"elf",1:"packet",2:"text",3:"object"}
def pin(raw):return sha256(raw).hexdigest()
def need(ok,message):
 if not ok: raise ValueError(message)

def load(root):
 root=Path(root).resolve()
 need(subprocess.check_output(["git","-C",root,"rev-parse","HEAD"]).decode().strip()==HEAD,"pinned producer")
 need(not subprocess.check_output(["git","-C",root,"status","--porcelain"]),"clean producer")
 x=root/'experiments'
 # Both historical directories define a module named qualify. Select the intended V9 module first.
 sys.path[:0]=[str(x/'hia_v9_arm64'),str(root)]
 import qualify
 need(Path(qualify.__file__).resolve()==x/'hia_v9_arm64/qualify.py',"use a fresh Python process")
 sys.path.insert(0,str(x/'hia_a64_cold'))
 import run_cold, native, packet, oracle
 for module,kind in ((run_cold,"cold"),(native,"native"),(packet,"self"),(oracle,"self")):
  need(Path(module.__file__).resolve().parent==x/('hia_a64_'+kind),"wrong reference module")
 return run_cold,native,packet,oracle

def examples(root,support=HERE/'support'):
 root=Path(root).resolve()
 cold,native,packet,oracle=load(root)
 rec=json.loads((root/'experiments/hia_a64_static/prepared.json').read_bytes())
 start,runtime=[(Path(support)/name).read_bytes() for name in ('start.o','runtime.o')]
 need(pin(start)==rec['files']['start.o'] and pin(runtime)==rec['files']['runtime.o'],"original support objects")
 for kind,path in SOURCES.items():
  compiler=(root/path).read_bytes()
  folder=(root/path).parent
  if kind=='self':
   runs=json.loads((folder/'results.json').read_bytes())['android']['runs']
  else:
   runs=json.loads((folder/'generations.json').read_bytes())
  common=(root/'examples/hia_bootstrap/selfhost.hepta').read_bytes()
  for task,src in (('own',compiler),('selfhost',common)):
   if kind=='self':
    unit=packet.admit(src)
    cases=[('text',unit.packet,oracle.reference(unit))]
   else:
    if kind=='cold':
     reference,_=cold.reference(src)
     request=lambda mode:cold.frame(src,mode)
    else:
     reference,_=native.stages(start,runtime,src)
     request=lambda mode:native.envelope(start,runtime,src,mode)
    cases=[(label,request(i),reference[i])for i,label in MODES.items()]
   for mode,data,expected in cases:
    matching=[(item['key'],r)for item in runs for r in item['rows']
        if r.get('input_sha256')==pin(data) and r.get('output_sha256')==pin(expected)
        and r['rc']==len(expected) and r['input_bytes']==len(data) and r['output_bytes']==len(expected)
        and r['area']==r['cap']==LIMIT and not r['full']]
    need(matching,f"original Android row not found for {kind} {task} {mode}")
    key,row=matching[0]
    yield kind+'-'+task+'-'+mode,dict(compiler=path,compiler_sha256=pin(compiler),task=task,
           subject_sha256=pin(src),mode=mode,input_bytes=len(data),input_sha256=pin(data),
           expected_sha256=pin(expected),expected_return=len(expected),output_capacity=LIMIT,
           workspace_capacity=LIMIT,output_fill=165,workspace_fill=row['fill'],retained_runner=key,
           retained_case=row['name']),data,expected

def main(root,dest,support):
 out=Path(dest).resolve()
 out.mkdir(mode=0o700)
 rows={}
 for key,meta,data,expected in examples(root,support):
  (out/(key+'.in')).write_bytes(data)
  (out/(key+'.out')).write_bytes(expected)
  wire=pack('<I5I',1,len(data),LIMIT,LIMIT,meta['workspace_fill'],0)+data
  (out/(key+'.observer')).write_bytes(wire)
  rows[key]=meta
  print(key,len(data),len(expected),meta['workspace_fill'],meta['retained_case'],flush=True)
 need(len(rows)==18,"complete fixtures")
 (out/'manifest.json').write_text(json.dumps(dict(head=HEAD,cases=rows),indent=2,sort_keys=True)+'\n')

if __name__=='__main__':main(*sys.argv[1:])
