"""Detached finite grammar: one explicit FMA; no ordinary admission or ABI authority."""
import hashlib,json,re,subprocess
CORE='50fa70272c8f5528172b644b21d3d5630890e451'
TREE='7525e5bbc2edd81efe5c127950244954aa06df04'
PROFILE='hia-numeric-fma.v1'
TYPES={'f32':('bits32',32,1),'f64':('bits64',64,1),'vec2f32':('bits2x32',32,2),'vec2f64':('bits2x64',64,2)}
KERNELS={32:('28e3fa7c5eff5a51c92629bb015230b3c005c715','experiments/hia-binary32-packed-fma-pure-1549-20261224/','binary32_packed_fma.hepta','1cce78bdfb6e514ac3fa03cdc86e444f5d3b008e5570ade61824103db0ad61a6'),64:('46c60c95702f0605181da25d89a682e0da592b7c','experiments/hia-binary64-fma-pure-bits-1549-20261224/','binary64_fma.hepta','9a5031016df35c9d3f206fa9429c2cd4b78854badc40c81a39a20af4a862e47e')}
NAME=r'[a-z][a-z0-9_]{0,31}'
class Refuse(ValueError): pass
def require(test,why):
 if not test:raise Refuse(why)
def git(core,*args):return subprocess.check_output(['git','-C',str(core),*args])
def sha(raw):return hashlib.sha256(raw).hexdigest()
def parse(raw):
 require(type(raw)==bytes and 0<len(raw)<=4096,'source_size')
 require(raw.endswith(b'\n') and all(x==10 or 32<=x<=126 for x in raw),'ascii_lf_only')
 lines=raw.decode('ascii').splitlines();require(5<=len(lines)<=16,'line_count')
 match=re.fullmatch(re.escape(PROFILE)+r' (f32|f64|vec2f32|vec2f64)',lines[0]);require(match,'profile_type')
 typ=match[1];carrier,width,lanes=TYPES[typ]
 match=re.fullmatch(r'fn entry\((.*?)\) -> '+carrier,lines[1]);require(match,'signature')
 params=[]
 if match[1]:
  for part in match[1].split(','):
   p=re.fullmatch(f'({NAME}):{carrier}',part);require(p,'parameter_type');params.append(p[1])
 require(len(params)<=3 and len(set(params))==len(params),'parameter_count_or_duplicate')
 env={p:carrier for p in params};spans=[];rows=[];uses={p:0 for p in params};offsets=[0]
 for line in lines:offsets.append(offsets[-1]+len(line)+1)
 def span(i):return [offsets[i],offsets[i+1]-1]
 require(lines[-1]=='end','end')
 ret=re.fullmatch(r'  ret\(('+NAME+r')\)',lines[-2]);require(ret,'return');fmas=0;tos=0
 for i,line in enumerate(lines[2:-2],2):
  m=re.fullmatch(r'  ('+NAME+r'):([a-z0-9]+) = (fp\.const_bits|fp\.from_bits|fp\.fma\.rne|fp\.to_bits)\(([^()]*)\)',line);require(m,'instruction_syntax')
  name,dst,op,rawargs=m.groups();require(name not in env,'ssa_duplicate');args=rawargs.split(',');values=[]
  if op=='fp.const_bits':
   require(dst==typ and len(args)==lanes and all(re.fullmatch('0x[0-9a-f]{'+str(width//4)+'}',v) for v in args),'constant_exact_bits');values=[int(v,16) for v in args]
  else:
   expect=carrier if op=='fp.from_bits' else typ
   require(len(args)==(3 if op=='fp.fma.rne' else 1) and all(env.get(x)==expect for x in args),'operand_type_or_undefined')
   require(dst==(carrier if op=='fp.to_bits' else typ),'result_type')
   for x in args:uses[x]+=1
   fmas+=op=='fp.fma.rne';tos+=op=='fp.to_bits'
   if op=='fp.to_bits':require(rows and next((r['op'] for r in rows if r['name']==args[0]),None)=='fp.fma.rne','to_bits_requires_fma_result')
  env[name]=dst;uses[name]=0;rows.append({'name':name,'type':dst,'op':op,'args':args,'values':values,'span':span(i)})
 r=ret[1];require(env.get(r)==carrier and next((x['op'] for x in rows if x['name']==r),None)=='fp.to_bits' and fmas==tos==1,'one_fma_return_only');uses[r]+=1
 require(all(uses.values()),'unused_values');require(rows[-1]['name']==r,'final_to_bits');return {'profile':PROFILE,'type':typ,'carrier':carrier,'width':width,'lanes':lanes,'params':params,'rows':rows,'return':r,'source_sha256':sha(raw),'signature_span':span(1),'return_span':span(len(lines)-2)}
def kernel_source(core,width):
 ref,prefix,path,h=KERNELS[width];raw=git(core,'show',ref+':'+prefix+path);require(sha(raw)==h,'original_kernel_pin');return raw
def lower(core,raw):
 from hepta.hia_agent_assembly import assemble_program
 ast=parse(raw);typ=ast['type'];width=ast['width'];lanes=ast['lanes'];pieces=2 if typ=='vec2f64' else 1
 # All carriers enter private GPR interfaces; scalar32 uses exact u32.
 coretype='u32' if typ=='f32' else 'u64';kernel=kernel_source(core,width);original=assemble_program(kernel)
 target='fma32' if typ=='f32' else 'packed_binary32_fma' if typ=='vec2f32' else 'binary64_fma_bits'
 exports=['typed_entry'+str(i) for i in range(pieces)]
 lines=kernel.decode('ascii').splitlines();lines[1]='exports('+','.join(exports)+')';mapping=[]
 for lane,export in enumerate(exports):
  args=[f'p{i}_{j}' for i in range(len(ast['params'])) for j in range(pieces)];sig=','.join(f'{x}:{coretype}' for x in args);lines.extend([f'fn {export}({sig}) -> ({coretype}) effects(trap) entry(start)',f'block start({sig})'])
  env={};em=[];n=0
  def emit(op,span):
   lines.append('  '+op);mapping.append({'export':export,'generated_line':len(lines),'typed_span':span})
  def new():
   nonlocal n;n+=1;return f'n{n}'
  for i,p in enumerate(ast['params']):
   v=f'p{i}_{lane}';
   if coretype=='u32':
    w=new();emit(f'{w}:u64 = int.cast({v}) {{"mode":"wrap"}}',ast['signature_span']);v=w
   env[p]=v
  for row in ast['rows']:
   name=row['name'];op=row['op'];args=row['args'];span=row['span']
   if op=='fp.const_bits':
    vals=row['values'];value=vals[0]|(vals[1]<<32) if typ=='vec2f32' else vals[lane] if pieces==2 else vals[0];v=new();emit(f'{v}:u64 = const() {{"value":{value}}}',span)
   elif op=='fp.fma.rne':
    v=new();a=','.join(env[x] for x in args);emit(f'{v}:u64 = call({a}) {{"function":"{target}"}}',span)
   else:
    v=env[args[0]];mapping.append({'export':export,'typed_span':span,'alias_to_core_value':v,'generated_line':None})
   env[name]=v
  r=env[ast['return']]
  if coretype=='u32':
   v=new();emit(f'{v}:u32 = int.cast({r}) {{"mode":"wrap"}}',ast['return_span']);r=v
  emit(f'ret({r})',ast['return_span']);lines.append('end')
 generated=('\n'.join(lines)+'\n').encode();checked=assemble_program(generated)
 old={f['name']:f for f in original.as_dict()['functions']};new={f['name']:f for f in checked.as_dict()['functions']};require(all(new.get(k)==v for k,v in old.items()) and set(new)-set(old)==set(exports),'kernel_canonical_function_identity')
 return ast,generated,checked,{'original_kernel_sha256':sha(kernel),'original_kernel_core_sha256':sha(original.canonical_bytes),'identical_original_functions':len(old),'exports':exports,'private_core_type':coretype,'words_per_argument':pieces,'target_kernel':target,'source_map':mapping,'generated_sha256':sha(generated),'generated_core_sha256':sha(checked.canonical_bytes),'ordinary_typed_admission':False}
