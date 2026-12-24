"""Detached fixed binary32 scalar/pair arithmetic source profile; no ordinary HIA admission."""
import hashlib,re,subprocess
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04'
PROFILE='hia-numeric-binary32-full.v1'
TYPES={'f32':('bits32',1),'vec2f32':('bits2x32',2)}
OPS={n:(1 if n=='sqrt' else 2,'binary32_'+n+'_bits') for n in ('add','sub','mul','div','sqrt')}
from raw import construct,PRIOR_SOURCE_SHA,PRIOR_CORE_SHA
NAME=r'[a-z][a-z0-9_]{0,31}'
class Refuse(ValueError):pass
def require(x,y):
 if not x:raise Refuse(y)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(core,*a):return subprocess.check_output(['git','-C',str(core),*a])
def parse(raw):
 require(type(raw)==bytes and 0<len(raw)<=4096,'source_size');require(raw.endswith(b'\n') and all(x==10 or 32<=x<=126 for x in raw),'ascii_lf_only');lines=raw.decode().splitlines();require(5<=len(lines)<=16,'line_count')
 m=re.fullmatch(re.escape(PROFILE)+r' (f32|vec2f32)',lines[0]);require(m,'profile_type');typ=m[1];carrier,lanes=TYPES[typ]
 m=re.fullmatch(r'fn entry\((.*?)\) -> '+carrier,lines[1]);require(m,'signature');params=[]
 if m[1]:
  for item in m[1].split(','):
   q=re.fullmatch('('+NAME+'):'+carrier,item);require(q,'parameter_type');params.append(q[1])
 require(len(params)<=3 and len(params)==len(set(params)),'parameter_count_or_duplicate');env={p:carrier for p in params};uses={p:0 for p in params};rows=[];offset=[0]
 for line in lines:offset.append(offset[-1]+len(line)+1)
 def span(i):return [offset[i],offset[i+1]-1]
 require(lines[-1]=='end','end');ret=re.fullmatch('  ret\\(('+NAME+r')\)',lines[-2]);require(ret,'return');arithmetic=0;to=0
 for i,line in enumerate(lines[2:-2],2):
  m=re.fullmatch(r'  ('+NAME+r'):([a-z0-9]+) = fp\.(const_bits|from_bits|to_bits|(?:add|sub|mul|div|sqrt)\.rne)\(([^()]*)\)',line);require(m,'instruction_syntax');name,kind,op,argstr=m.groups();args=argstr.split(',');values=[];require(name not in env,'ssa_duplicate')
  if op=='const_bits':
   require(kind==typ and len(args)==lanes and all(re.fullmatch('0x[0-9a-f]{8}',v) for v in args),'constant_exact_bits');values=[int(v,16) for v in args]
  else:
   opname=op.split('.')[0];source=carrier if op=='from_bits' else typ;arity=OPS[opname][0] if opname in OPS else 1;require(len(args)==arity and all(env.get(x)==source for x in args),'operand_type_or_undefined');require(kind==(carrier if op=='to_bits' else typ),'result_type')
   for v in args:uses[v]+=1
   arithmetic+=opname in OPS;to+=op=='to_bits'
   if op=='to_bits':require(next((r['op'].split('.')[0] for r in rows if r['name']==args[0]),None) in OPS,'to_bits_requires_arithmetic_result')
  env[name]=kind;uses[name]=0;rows.append({'name':name,'type':kind,'op':op,'args':args,'values':values,'span':span(i)})
 r=ret[1];require(1<=arithmetic<=5 and to==1 and env.get(r)==carrier and rows[-1]['name']==r and rows[-1]['op']=='to_bits','bounded_arithmetic_and_final_return');uses[r]+=1;require(all(uses.values()),'unused_values');return {'profile':PROFILE,'type':typ,'carrier':carrier,'lanes':lanes,'params':params,'rows':rows,'arithmetic_count':arithmetic,'return':r,'source_sha256':sha(raw),'signature_span':span(1),'return_span':span(len(lines)-2)}
def lower(core,raw,base):
 from hepta.hia_agent_assembly import assemble_program
 a=parse(raw);kernel,old=construct(base);lines=kernel.decode().splitlines();export='typed_entry0';lines[1]='exports('+export+')';mapping=[];scalar=a['type']=='f32';ct='u32' if scalar else 'u64'
 args=[f'p{i}' for i in range(len(a['params']))];sig=','.join(x+':'+ct for x in args);lines.extend([f'fn {export}({sig}) -> ({ct}) effects(trap) entry(start)',f'block start({sig})']);env={};counter=0
 def emit(v,s):lines.append('  '+v);mapping.append({'export':export,'generated_line':len(lines),'typed_span':s})
 def new():
  nonlocal counter;counter+=1;return f'n{counter}'
 for i,p in enumerate(a['params']):
  v=f'p{i}'
  if scalar:
   v=new();emit(f'{v}:u64 = int.cast(p{i}) {{"mode":"wrap"}}',a['signature_span'])
  env[p]=v
 for row in a['rows']:
  op=row['op'];sp=row['span'];name=row['name'];args=row['args'];key=op.split('.')[0]
  if op=='const_bits':
   v=new();vals=row['values'];value=vals[0] if scalar else vals[0]|(vals[1]<<32);emit(f'{v}:u64 = const() {{"value":{value}}}',sp)
  elif key in OPS:
   v=new();target=('' if scalar else 'packed_')+OPS[key][1];emit(f'{v}:u64 = call('+','.join(env[x] for x in args)+f') {{"function":"{target}"}}',sp)
  else:
   v=env[args[0]];mapping.append({'export':export,'generated_line':None,'typed_span':sp,'alias_to_core_value':v})
  env[name]=v
 r=env[a['return']]
 if scalar:
  v=new();emit(f'{v}:u32 = int.cast({r}) {{"mode":"wrap"}}',a['return_span']);r=v
 emit(f'ret({r})',a['return_span']);lines.append('end');generated=('\n'.join(lines)+'\n').encode();checked=assemble_program(generated);prior={f['name']:f for f in old.as_dict()['functions']};now={f['name']:f for f in checked.as_dict()['functions']};require(len(prior)==23 and all(now.get(k)==v for k,v in prior.items()) and set(now)-set(prior)=={export},'canonical raw helper identity');return a,generated,checked,{'original_raw_sha256':PRIOR_SOURCE_SHA,'original_raw_core_sha256':PRIOR_CORE_SHA,'raw_source_sha256':sha(kernel),'raw_core_sha256':sha(old.canonical_bytes),'identical_original_raw_functions':23,'exports':[export],'words_per_argument':1,'source_map':mapping,'generated_sha256':sha(generated),'generated_core_sha256':sha(checked.canonical_bytes),'ordinary_typed_admission':False}
