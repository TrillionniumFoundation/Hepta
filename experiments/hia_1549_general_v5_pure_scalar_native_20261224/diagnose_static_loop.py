"""Static diagnostic of exact objects, not a general decoder/proof."""
import hashlib,json,re,subprocess,sys
from pathlib import Path
d=Path(sys.argv[1]);q=json.loads((d/'qualification.json').read_bytes());result={}
for name in ('direct_default','v5_caller','v5_wide'):
 p=d/(name+'.o');digest=hashlib.sha256(p.read_bytes()).hexdigest();assert digest==q['rows'][name]['object_sha256']
 s=subprocess.check_output(['objdump','-d','--no-show-raw-insn',str(p)],text=True)
 b=s.split('<__hia_native_fn_1>:\n')[1].split('<sum_8>:\n')[0];rows=[]
 for l in b.splitlines():
  m=re.match(r'\s*([0-9a-f]+):\s+(\S+)\s*(.*)',l)
  if m:rows.append((int(m.group(1),16),m.group(2),m.group(3)))
 idx={x[0]:i for i,x in enumerate(rows)};back=[(a,int(v.split()[0],16)) for a,op,v in rows if op=='jmp' and int(v.split()[0],16)<a];assert len(back)==1
 end,start=back[0];pcs=[];pc=start
 while True:
  i=idx[pc];a,op,v=rows[i];pcs.append((a,op,v))
  assert len(pcs)<=100
  if a==end:break
  pc=int(v.split()[0],16) if op=='jmp' else rows[i+1][0]
 result[name]={'object_sha256':digest,'nonzero_loop_path_instruction_count':len(pcs),'stack_reference_instruction_count':sum('%rbp)' in v or '%rsp)' in v for a,op,v in pcs),'branch_edges':[(a,op,v) for a,op,v in pcs if op.startswith('j')],'all_path_offsets':[a for a,op,v in pcs],'scope':'one exact observed nonzero path; static objdump diagnosis, not actual cycles or whole code proof'}
print(json.dumps(result,sort_keys=True,separators=(',',':')))
