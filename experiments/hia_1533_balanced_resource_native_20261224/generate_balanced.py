"""Author an alternate finite pure scalar HIA descriptor source, no host codegen."""
from pathlib import Path
from hashlib import sha256
import json,sys
GROUP=128

def source(raw,leaf):
 if type(raw) is not bytes or len(raw)!=8559 or leaf not in (4,8,16):raise ValueError('exact bounded resource experiment')
 words=[int.from_bytes(raw[i:i+8].ljust(8,b'\0'),'little') for i in range(0,len(raw),8)]
 groups=[(i,min(i+GROUP,len(words))) for i in range(0,len(words),GROUP)]
 out=['hia-asm.v1 hepta.hia.program.v8 selected_plan_native_resource_v1','exports(source_plan_byte_length,source_plan_word_count,source_plan_word)']
 for name,v in [('source_plan_byte_length',len(raw)),('source_plan_word_count',len(words))]:
  out += [f'fn {name}() -> (u64) effects() entry(entry)','block entry()',f'  v:u64 = const() {{"value":{v}}}','  ret(v)','end']
 out += ['fn source_plan_word(index:u64) -> (u64) effects() entry(entry)','block entry(index:u64)',f'  count:u64 = const() {{"value":{len(words)}}}','  valid:bool = compare.lt(index,count)','  branch valid tree_0(index) invalid()','block invalid()','  zero:u64 = const() {"value":0}','  ret(zero)']
 nextid=1
 def top(lo,hi,node):
  nonlocal nextid
  ix=f'index_{node}';out.append(f'block tree_{node}({ix}:u64)')
  if hi-lo==1:
   v=f'value_{node}';out.extend([f'  {v}:u64 = call({ix}) {{"function":"group_{lo}"}}',f'  ret({v})']);return
  mid=(lo+hi)//2;left,right=nextid,nextid+1;nextid+=2
  out.extend([f'  pivot_{node}:u64 = const() {{"value":{groups[mid][0]}}}',f'  less_{node}:bool = compare.lt({ix},pivot_{node})',f'  branch less_{node} tree_{left}({ix}) tree_{right}({ix})']);top(lo,mid,left);top(mid,hi,right)
 top(0,len(groups),0);out.append('end')
 for group,(lo,hi) in enumerate(groups):
  out.append(f'fn group_{group}(index:u64) -> (u64) effects() entry(entry)');nextid=1
  def group_tree(a,b,node):
   nonlocal nextid
   label='entry' if node==0 else f'node_{node}';ix='index' if node==0 else f'ix_{node}'
   out.append(f'block {label}({ix}:u64)')
   if b-a<=leaf:
    acc=f'acc_{node}_0';out.append(f'  {acc}:u64 = const() {{"value":0}}')
    for j in range(a,b):
     k=f'k_{node}_{j}';w=f'w_{node}_{j}';e=f'e_{node}_{j}';v=f'acc_{node}_{j+1}'
     out.extend([f'  {k}:u64 = const() {{"value":{j}}}',f'  {w}:u64 = const() {{"value":{words[j]}}}',f'  {e}:bool = compare.eq({ix},{k})',f'  {v}:u64 = select({e},{w},{acc})']);acc=v
    out.append(f'  ret({acc})');return
   mid=(a+b)//2;left,right=nextid,nextid+1;nextid+=2
   out.extend([f'  pivot_{node}:u64 = const() {{"value":{mid}}}',f'  less_{node}:bool = compare.lt({ix},pivot_{node})',f'  branch less_{node} node_{left}({ix}) node_{right}({ix})']);group_tree(a,mid,left);group_tree(mid,b,right)
  group_tree(lo,hi,0);out.append('end')
 return ('\n'.join(out)+'\n').encode()

if __name__=='__main__':
 raw=Path(sys.argv[1]).read_bytes();dst=Path(sys.argv[2]);dst.mkdir(exist_ok=False)
 for size in (4,8,16):
  data=source(raw,size);path=dst/f'balanced-leaf{size}.hepta';path.write_bytes(data);print(json.dumps({'leaf':size,'source_bytes':len(data),'source_sha256':sha256(data).hexdigest(),'descriptor_sha256':sha256(raw).hexdigest()},sort_keys=True))
