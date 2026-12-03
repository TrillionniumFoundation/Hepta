"""Actual native literal-use qualification; no whole-cold qualification is granted.

Run original and candidate emitters from four pinned independent native seeds,
then verify B2 == B3, independent raw-wire behavior, traps, and original refusal
bytes. The original admission and 180+3 cold gate are unchanged.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import ctypes
import itertools
import json
import mmap
import os
import resource
import signal
import struct
import sys
import traceback

ROOT=Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0,str(ROOT))
from tools.hia_seed_private_literals import HELPERS, private_literal_program as source_program
from tools.hia_seed_private_literal_controls import analyze, cases, graph_case, oracle_dead, scope
from tools import generate_hia_seed_cold_endian_shift_backend as author
from tools.generate_hia_worker_config_json import document
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.hia_native_seed_test_support import NativeSeeds

GUARD=b"\x91\xd3\x4a\x68"*4

def pin(raw):return dict(bytes=len(raw),sha256=sha256(raw).hexdigest())
def image(raw):return NativeHiaJsonImage(raw,sha256(raw).hexdigest())
def call(native,source,output,workspace):
 raws=source,output,workspace;buffers=[ctypes.create_string_buffer(GUARD+x+GUARD,len(x)+32) for x in raws];args=[]
 for b,raw in zip(buffers,raws):args.extend((ctypes.byref(b,16),len(raw)))
 result=native._entry(*args)
 assert all(b.raw[:16]==GUARD and b.raw[-16:]==GUARD for b in buffers)
 assert buffers[0].raw[16:-16]==source
 return result,*(b.raw[16:-16] for b in buffers)
def compiled(native,wire):
 result=call(native,wire,b'\xa5'*(1<<20),b'\x6d'*(1<<20))
 assert 0<result[0]<=1<<20,(result[0],pin(wire))
 assert result[2][result[0]:]==b'\xa5'*((1<<20)-result[0])
 return result[2][:result[0]]
def trapped(native):
 initial=bytes(range(256))*16;shared=mmap.mmap(-1,4096,flags=mmap.MAP_SHARED,prot=mmap.PROT_READ|mmap.PROT_WRITE);shared[:]=initial
 buf=(ctypes.c_char*4096).from_buffer(shared);child=os.fork()
 if child==0:
  resource.setrlimit(resource.RLIMIT_CORE,(0,0));signal.alarm(5)
  native._entry(ctypes.byref(buf,64),64,ctypes.byref(buf,512),64,ctypes.byref(buf,1024),64);os._exit(111)
 _,status=os.waitpid(child,0);assert os.WIFSIGNALED(status) and os.WTERMSIG(status)==signal.SIGILL,status
 assert shared[:]==initial;del buf;shared.close()
def qualify(bootstrap, output, *, original_component=False):
 out=Path(output).resolve();out.mkdir(mode=0o700,exist_ok=False)
 report=dict(schema='hepta.hia.private-literal-native-qualification.v1',profile='original-private-literal' if original_component else 'complete-composed-backend',passed=False,whole_cold_qualified=False,exhaustive_graphs=0,controls=[],mutants={},rejections=0)
 records=(out/'observations.jsonl').open('x',buffering=1);seeds=None
 def save():
  if seeds is not None:seeds.save()
  (out/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
 try:
  env=scope()
  for count in (1,2,3):
   options=[('read',),('kill',),('stop',)]+[('jump',i) for i in range(count)]+[('branch',i,j) for i in range(count) for j in range(count)]
   for nodes in itertools.product(options,repeat=count):
    w,at=graph_case(nodes);assert analyze(w,at,env)==int(oracle_dead(nodes)),nodes
    report['exhaustive_graphs']+=1
  controls=cases()
  for c in controls:assert analyze(c['wire'],c['literal'],env)==c['elide'],c['name']
  mutants={
   'return-read':('if private_literal_list_has(s,word(s,at+8),word(s,at+16),slot) != 0:','if 0 != 0:'),
   'resource-read':('if private_literal_list_has(s,word(s,at+16),word(s,at+24),slot) != 0:','if 0 != 0:'),
   'edge-read':('if private_literal_list_has(s,word(s,record+8),count,slot) != 0:','if 0 != 0:'),
   'branch-read':('if word(s,at+8) == slot:\n                    return 0','if 0 != 0:\n                    return 0'),
   'entry-guard':('if get(w,700000+((following-get(w,40))>>6)*8) != 0:','if 0 != 0:'),
   'width-guard':('if word(s,at+16) >= word(s,following+40):','if 0 != 0:')}
  for name,(before,after) in mutants.items():
   assert HELPERS.count(before)==1
   mutant=scope(HELPERS.replace(before,after));caught=[c['name'] for c in controls if analyze(c['wire'],c['literal'],mutant)!=c['elide']]
   assert caught,name;report['mutants'][name]=caught
  parent_py = author.word_read_program()
  parent_source = render_assembly(document(parent_py if original_component else author.liveness_direct_edge_program(), 'seed_cold_endian_shift_backend')).encode()
  final_source = (ROOT/'examples/hia_bootstrap/seed_cold_endian_shift_backend.hepta').read_bytes()
  assert final_source == render_assembly(document(author.program(), 'seed_cold_endian_shift_backend')).encode()
  source = render_assembly(document(source_program(parent_py), 'seed_cold_endian_shift_backend')).encode() if original_component else final_source
  report['current_component_source'] = pin(source)
  captured = {name:(ROOT/name).read_bytes() for name in ('tools/hia_seed_private_literals.py', 'tools/hia_seed_private_literal_controls.py', 'tools/qualify_hia_seed_private_literals.py', 'tools/hia_seed_composed_backend.py', 'tools/hia_seed_scalar_liveness.py', 'tools/generate_hia_seed_cold_endian_shift_backend.py', 'examples/hia_bootstrap/seed_cold_endian_shift_backend.hepta')}
  report['source_pins'] = {name:pin(raw) for name,raw in captured.items()}
  for bad in (parent_py+'\n',parent_py.replace('def generate(','def unknown_generate('),source_program(parent_py)):
   try:source_program(bad)
   except ValueError:pass
   else:raise AssertionError('changed source admitted')
  report['parent_mutations_rejected']=3
  seeds=NativeSeeds(ROOT,Path(bootstrap).resolve(),out/'construction')
  core=seeds.invoke(seeds.output/'hia-seed-assembly',source,'--agent-compact');projected=seeds.invoke(seeds.output/'hia-seed-projector',b'['+core+b',"f0",1]')
  parent=seeds.compile(parent_source,'v1');b1=seeds.invoke(seeds.output/'hia-seed-backend',projected)
  emitters=[image(parent),image(b1)];b2=compiled(emitters[-1],projected);emitters.append(image(b2));b3=compiled(emitters[-1],projected)
  assert b1!=b2 and b2==b3
  for name,raw in [('parent',parent),('B1',b1),('B2',b2),('B3',b3)]:
   (out/(name+'.flat')).write_bytes(raw);report[name]=pin(raw)
  report['B2_equals_B3']=True
  for c in controls:
   wire,_,_=c['wire'].pack();flats=[compiled(n,wire) for n in emitters];assert flats[1]==flats[2],c['name']
   if not c['elide']:assert flats[0]==flats[1],(c['name'],'fallback bytes')
   else:assert len(flats[1])<len(flats[0]),(c['name'],'missing elision')
   observations=[]
   for flat in flats[:2]:
    native=image(flat)
    if c['trap']:trapped(native);observations.append('SIGILL-before-writes')
    else:
     got=call(native,bytes(range(64)),b'\xa5'*64,b'\x6d'*64)
     assert got==(c['result']&0xffffffff,bytes(range(64)),c.get('output',b'\xa5'*64),b'\x6d'*64),(c['name'],got[0],c['result'])
     observations.append(got[0])
    native._mapping.close()
   assert observations[0]==observations[1]
   row=dict(name=c['name'],elided=bool(c['elide']),wire=pin(wire),parent=pin(flats[0]),candidate=pin(flats[1]),observation=observations[0],whole_buffers_canaries_equal=True)
   report['controls'].append(row);records.write(json.dumps(row,separators=(',',':'))+'\n')
  valid,start,end=controls[0]['wire'].pack()
  changes=[(0,0),(8,2),(8,2049),(16,0),(16,65),(24,len(valid)),(start,0),(start+8,16),(start+64+8,16),(start+128+40,7),(start+128+48,1)]
  invalid=[valid[:79],valid[:-1],valid+b'\0']
  for offset,value in changes:
   bad=bytearray(valid);struct.pack_into('<Q',bad,offset,value);invalid.append(bytes(bad))
  for wire in invalid:
   observations=[call(n,wire,b'\xa5'*(1<<20),b'\x6d'*(1<<20)) for n in emitters]
   assert observations[0]==observations[1]==observations[2]
   assert observations[0][0] in (4294967293,4294967295) and observations[0][2]==b'\xa5'*(1<<20)
   report['rejections']+=1
  assert all((ROOT/name).read_bytes()==raw for name,raw in captured.items())
  report['source_unchanged']=True
  report['observations']=pin((out/'observations.jsonl').read_bytes());report['passed']=True
  print('PRIVATE_LITERAL_NATIVE_PASS',report['exhaustive_graphs'],len(report['controls']),report['rejections'],report['B2'],flush=True)
 except BaseException:
  report['error']=traceback.format_exc();raise
 finally:records.close();save()
def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--bootstrap',type=Path,required=True)
 parser.add_argument('--output',type=Path,required=True)
 parser.add_argument('--original-component',action='store_true')
 args=parser.parse_args()
 qualify(args.bootstrap,args.output,original_component=args.original_component)

if __name__=='__main__':main()
