from pathlib import Path
from hashlib import sha256
import sys,os,json,struct,ast,subprocess,time
import argparse
p=argparse.ArgumentParser(description="Normally compile and HIA-pack the complete Worker root successor and retained root controls.")
p.add_argument("--source",type=Path,default=Path(__file__).resolve().parents[1])
p.add_argument("--bootstrap",type=Path,required=True)
p.add_argument("--ordinary-compiler",type=Path,required=True)
p.add_argument("--output",type=Path,required=True)
args=p.parse_args();R=args.source.resolve();O=args.output;O.mkdir(mode=0o700)

sys.path.insert(0,str(R));sys.dont_write_bytecode=True
from tools.qualify_hia_mcp_request_history_seed import HistorySeeds
from tools.qualify_hia_selfhost import compile_stage,invoke
from tools.build_hia_source_build import _check_pack_output
from tools.generate_hia_native_filter import read_adapter_binding,verify_adapter
from tools.generate_hia_worker_flow_packer import adapter_source,MAGIC,FLOW,PORTS,PEERS
from tools.generate_hia_artifact_publication import document
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_worker_bootstrap_root_v1 as current
from tools import generate_hia_worker_bootstrap_flow as previous
def pin(raw):return {'bytes':len(raw),'sha256':sha256(raw).hexdigest()}
roots=args.bootstrap
seeds=HistorySeeds(R,roots,O/'construction')
compiler=args.ordinary_compiler
assert pin(compiler.read_bytes())['sha256']=='acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'
programs={'original':previous.program(),'current':current.program()}
base=current.program().replace('def bootstrap(', 'def full_bootstrap(',1)
probe=r'''
def root_probe(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) != 2048 or length(w) != 4096 or length(s) < 64:
        return 4294967293
    state = get(w, 0)
    if state == 0:
        return root_issue(o, w, 26, 28)
    if input_word(s, 0) != 3544420069952014664 or input_word(s, 8) != get(w, 8) or input_word(s, 16) != get(w, 16):
        return 4294967293
    if state == 8 and input_word(s, 24) == 0:
        if owned_directory(s) == False:
            return 4294967293
        put(w, 192, input_word(s, 32))
        put(w, 200, input_word(s, 72))
        put(w, 208, input_word(s, 80))
        return issue(o, w, 30, 17, 0, 0, 0, 0)
    if state == 30:
        if same_root(s, w) == False:
            return 4294967293
        return issue(o, w, 31, 5, 0, 0, 0, 0)
    return full_bootstrap(s, o, w)
'''
programs['root-probe']=probe+'\n'+base
sources={'original':(R/previous.SOURCE).read_bytes(),'current':(R/current.SOURCE).read_bytes(),'root-probe':render_assembly(document(programs['root-probe'],'worker_bootstrap_root_mechanical_probe')).encode()}
records={}
try:
 for name,source in sources.items():
  (O/(name+'.hepta')).write_bytes(source);(O/(name+'.pseudo.py')).write_text(programs[name])
  flat=seeds.compile(source,'div-word');(O/(name+'.flat')).write_bytes(flat)
  records[name]={'source':pin(source),'flat':pin(flat)}
  print('ROOT_POLICY_COMPILED',name,len(flat),flush=True)
 for name in ('current',):
  path,receipt=compile_stage(O,'ordinary-B3-'+name,compiler,sources[name]);records[name]['ordinary_B3']={'flat':pin(path.read_bytes()),'receipt':receipt}
  print('ORDINARY_B3_COMPILED',name,len(path.read_bytes()),flush=True)
 ps=(R/current.PACKER).read_bytes();packer=seeds.compile(ps,'div-word');pf=O/'current-packer.flat';pf.write_bytes(packer)
 path,receipt=compile_stage(O,'ordinary-B3-packer',compiler,ps)
 records['packer']={'source':pin(ps),'flat':pin(packer),'ordinary_B3':{'flat':pin(path.read_bytes()),'receipt':receipt}}
 ad=adapter_source(current.adapter_flow(),(R/PORTS).read_bytes(),kind='discovery-bootstrap',peers=(R/PEERS).read_bytes())
 binding=read_adapter_binding(ps,ad,calls=1)
 for name in ('current','root-probe'):
  code=(O/(name+'.flat')).read_bytes();frame=struct.pack('<2Q',MAGIC,len(code))+code
  receipt,packed=invoke(O,name+'-native-pack',pf,frame,capacity=1<<20)
  elf=_check_pack_output(receipt,packed,artifact=packer,source=frame,capacity=1<<20)
  verify_adapter(elf,code,binding,entries=(0,))
  target=O/(name+'.elf');target.write_bytes(elf);target.chmod(0o500)
  records[name]['elf']=pin(elf);records[name]['pack_receipt']=receipt
 report={'schema':'hepta.hia.worker-bootstrap-root-native-construction.v1','passed':True,'records':records,'normal_compile_and_HIA_pack':True,'original_sources_retained':True,'ordinary_B3_source_compile':True,'full_worker_qualified':False}
 (O/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
 print('ROOT_CONSTRUCTION_PASS',json.dumps({k:({x:v[x]for x in v if x in ('source','flat','elf')})for k,v in records.items()}),flush=True)
finally:seeds.save()
