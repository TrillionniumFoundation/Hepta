"""Independent raw graph/liveness/forwarding workspace readback, no native execution."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import gzip,hashlib,json,struct,sys
from pathlib import Path
from copy import deepcopy
R,D=map(lambda x:Path(x).resolve(),sys.argv[1:3]);sys.path.insert(0,str(R))
from tools.generate_hia_selfhost import document,compact_authoring_cfg,fold_authoring_constants
from tools.hia_selfhost_contract import validate_contract
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from hepta.hia_author_liveness_frame import build,reference,workspace_reference,original_keep,native_keep
from relay import frame,apply,edges
from fixtures import controls
sha=lambda b:hashlib.sha256(b).hexdigest();raw=gzip.decompress((D/'REPORT.json.gz').read_bytes());report=json.loads(raw);contract=validate_contract(R)
assert sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())==report['build']['current_support_sha256'];image=(D/'built/first.image.bin').read_bytes();assert sha(image)==report['build']['actual_image_sha256'] and image==(D/'built/repeat.image.bin').read_bytes()
# Independent numeric graph semantics: canonical candidates enumerated using original
# insertion order and explicit seen set. Entire dead/live edge table and last scratch
# substitution are reconstructed, not only final transformed graph.
def raw_reference(packet):
 magic,n,e,entry,*reserved=struct.unpack_from('<8Q',packet);blocks=[struct.unpack_from('<6Q',packet,64+48*i) for i in range(n)];base=64+48*n
 table=[list(struct.unpack_from('<19Q',packet,base+152*j)) for j in range(e)];active=[1]*n;count=0;workspace=b'\x6b'*152
 while True:
  cand={i:blocks[i][4] for i in range(n) if active[i] and i!=entry and blocks[i][2]==0 and blocks[i][3]==1 and table[blocks[i][4]][1]!=i}
  selected=None
  for i,j in cand.items():
   seen={i};target=table[j][1]
   while target in cand and target not in seen:
    seen.add(target);target=table[cand[target]][1]
   if target not in seen:selected=i;break
  if selected is None:break
  outbound=table[cand[selected]].copy();target=outbound[1];positions=outbound[3:3+outbound[2]]
  for row in table:
   if active[row[0]] and row[1]==selected:
    new=[row[3+p-1] for p in positions];padded=new+[0]*(16-len(new));row[1:]=[target,len(new),*padded]
    workspace=struct.pack('<16Q',*padded)+b'\x6b'*24
  active[selected]=0;count+=1
 return struct.pack('<4Q',magic,n,e,count)+struct.pack('<'+'Q'*n,*active)+b''.join(struct.pack('<19Q',*v) for v in table),workspace

def verify(doc,label,it):
 verify_program(doc);out=deepcopy(doc)
 for i,f in enumerate(out['functions']):
  receipt=next(it);assert (receipt['label'],receipt['function'])==(label,f['name']);lr=receipt['native_liveness_receipt']
  packet,binding=build(f);n=len(binding);cap=32+n+17;ws=(2*n+1)*8+24;status,result=reference(packet,cap,ws)
  assert status==32+n and lr['frame_sha256']==sha(packet) and lr['result_sha256']==sha(result) and lr['workspace_sha256']==sha(workspace_reference(packet,ws))
  keep=original_keep(f);assert keep==native_keep(f,binding,result)
  for b in f['blocks']:
   for e in edges(b):e['args']=[e['args'][j] for j in keep[e['target']]]
   b['params']=[b['params'][j] for j in keep[b['id']]]
  packet,names,br,er=frame(f);assert sha(packet)==receipt['frame_sha256'];expected,workspace=raw_reference(packet);actual=bytes.fromhex(receipt['actual_output_hex'])
  assert actual==expected and sha(actual)==receipt['actual_output_sha256'] and sha(workspace)==receipt['actual_workspace_sha256'] and len(actual)==receipt['native_return']
  transformed,removed=apply(f,names,br,er,actual);out['functions'][i]=transformed;assert removed==receipt['removed']
 verify_program(out);assert out==compact_authoring_cfg(doc);return out
it=iter(report['actual_rows']);author,_=document(compact=False);out=verify(author,'author',it);verify(controls(),'controls',it);assert next(it,None) is None
actual=render_assembly(fold_authoring_constants(out)).encode();assert actual==(R/'examples/hia_bootstrap/selfhost.hepta').read_bytes() and sha(actual)==report['final_author_sha256']
for n in report['actual_raw_refusals']:
 assert n['actual_status']==0xfffffffd and n['input_and_guards_unchanged'] and n['output_sha256']==sha(b'\xa5'*n['output_bytes']) and n['workspace_sha256']==sha(b'\x6b'*n['workspace_bytes'])
assert validate_contract(R)==contract
print(json.dumps({'raw_report_sha256':sha(raw),'all_function_liveness_frame_output_workspace_exact':len(report['actual_rows']),'full_raw_forwarding_output_workspace_exact':True,'final_author_sha256':sha(actual),'actual_raw_negative_count':len(report['actual_raw_refusals']),'initial_invalid_original_entry_refusal_retained':report['initial_invalid_original_entry_refusal'],'matching_current_cold':False},sort_keys=True))
