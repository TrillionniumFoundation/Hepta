"""Exact already-measured leaf16 scalar descriptor: use existing bounded model.

No widening of the previous decoder or other paths. Conditional all-u64 result
and termination model only for the pinned finite object.
"""
from pathlib import Path
from hashlib import sha256
import json,sys
from check_exact_resource_machine import Reject,require,sha,inventory,verify,DESCRIPTOR_PIN
OBJECT='dc172c9691faea4f4cc276c7791704385aa6c8e5f4cd08d07a64e76c553c09f4'
TEXT='a98e87a384ffb39b93ae163ae0198809cb95f94b3f53f03c5afced9dc1fb3bc6'
DECODER='7802dd09d9523c542f3cfcebd2b6ad66331330205ea00899755adabe9a7d5d1e'

def main():
 import check_exact_resource_machine as model
 raw=Path(sys.argv[1]).read_bytes();desc=Path(sys.argv[2]).read_bytes()
 require(sha(raw)==OBJECT and len(raw)==86696 and sha(desc)==DESCRIPTOR_PIN and len(desc)==8559 and sha(Path(model.__file__).read_bytes())==DECODER,'exact observed leaf16 and unchanged earlier bounded decoder')
 text,sy=inventory(raw);require(sha(text)==TEXT and len(text)==85930,'exact actual native RX text')
 words=[int.from_bytes(desc[i:i+8].ljust(8,b'\0'),'little') for i in range(0,len(desc),8)]
 result=verify(text,sy,words)
 controls=[]
 for name,offset,before,after in [('unsigned-to-equality',0x99,0x92,0x94),('invalid-zero-to-one',0xd6,0,1),('unknown-opcode',0,0x55,0x90),('mid-instruction-branch',0xaa,0x21,0x22),('wrong-word',2093,0x7b,0x7a),('outside-frame-stack-store',0x83,0xff,0x80)]:
  require(text[offset]==before,'exact original mutant coordinate');m=bytearray(text);m[offset]=after
  try:verify(bytes(m),sy,words)
  except Reject as ex:controls.append({'case':name,'offset':offset,'old':before,'new':after,'rejected':True,'diagnostic':str(ex)})
  else:raise Reject(('unexpected mutated proof pass',name))
 report={'schema':'hepta.audit.measured-leaf16-exact-resource-machine-model.v1','source_candidate_sha256':'2fec4d9d01e1310516f7ea6a1a016fd37d50c64248c4e28573b3fe108b7e4dec','measured_report_sha256':'463796b47606bb6f7ee56255b032803dcb3ffa237d7b468f4f6a9355a5bec013','actual_object_sha256':OBJECT,'actual_object_bytes':len(raw),'actual_text_sha256':TEXT,'actual_text_bytes':len(text),'descriptor_sha256':DESCRIPTOR_PIN,'existing_bounded_model_sha256':DECODER,'existing_decoder_unmodified':True,'exports':{k:{'entry':v[0],'size':v[1]} for k,v in sy.items()},'result':result,'nonexecuted_mutations':controls,'all_mutations_refused':True,'prior_incumbent_model_for_comparison':{'max_path_steps':1512,'total_modeled_steps':1565481,'private_stack_bytes':10264,'object_text_bytes':78437},'scope':'conditional result and termination model for exact measured finite pure scalar resource leaf16 with valid mapped64KiB stack, SysV alignment, modeled x64 ISA; no other variant, general executable/security decoder, malicious pointer, asynchronous faults, whole language proof, installed authority or production activation'}
 Path(sys.argv[3]).write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps(report,sort_keys=True))
if __name__=='__main__':main()
