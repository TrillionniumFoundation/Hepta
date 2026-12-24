"""Actual prior #1660 native finite tag8 and ordinary unchanged v1/v2 control."""
from pathlib import Path
import ctypes,json,hashlib,sys
from hepta.hia_agent_assembly import assemble_program
H=Path(__file__).resolve().parent;old=Path(sys.argv[1]).resolve();sha=lambda b:hashlib.sha256(b).hexdigest()
q=json.loads((old/'generate.json').read_bytes());assert sha((old/'generate.json').read_bytes())=='73005101435f56951a99b942d211a37c3ca6dedb036bed873d8bf3100f51bb19'
assert sha((old/'token-parser.so').read_bytes())==q['token_parser_linked_sha256']
lib=ctypes.CDLL(str(old/'token-parser.so'));start,step,finish=lib.token_start,lib.token_step,lib.token_finish
for fn,n in ((start,1),(step,3),(finish,3)):fn.argtypes=[ctypes.c_uint64]*n;fn.restype=ctypes.c_uint64
v1=(H/'internal.hepta').read_bytes();v2=(H/'internal-v2.hepta').read_bytes();assert assemble_program(v1).sha256==assemble_program(v2).sha256
cases=[]
for name,src in [('v1_exact',v1),('v2_short',v2),('v1_header_v2_short',v2.replace(b'hia-asm.v2',b'hia-asm.v1'))]:
 st=start(8);offset=None;count=0
 for i,b in enumerate(src):
  st=step(8,st,b);count+=1
  if not st:offset=i;break
 actual=finish(8,st,32);assert bool(actual)==(name=='v1_exact')
 try:ordinary={'accepted':True,'sha256':assemble_program(src).sha256}
 except ValueError as e:ordinary={'accepted':False,'error':str(e).split('\n')[0]}
 cases.append({'case':name,'source_sha256':sha(src),'old_actual_metadata':actual,'old_refusal_offset':offset,'actual_calls':count+2,'ordinary':ordinary})
assert start(11)==0
bad=v2.replace(b'entry(entry)',b'entry(*)',1)
try:assemble_program(bad)
except ValueError as e:err=str(e).split('\n')[0]
else:raise AssertionError('illegal function header admitted')
print(json.dumps({'actual_prior_1660_cases':cases,'old_tag11_refused':True,'ordinary_function_entry_star_refused':err,'old_linked_sha256':q['token_parser_linked_sha256'],'old_receipt_sha256':sha((old/'generate.json').read_bytes())},sort_keys=True,indent=2))
