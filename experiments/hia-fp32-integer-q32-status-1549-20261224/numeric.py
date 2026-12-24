"""Detached typed FP32 integer/Q32 status-value bridge; no ordinary typed admission."""
import re
from raw import CORE,TREE,BASE32,CORE32,BASE64,CORE64,MODES,forward_name,reverse_names,construct,sha,require
PROFILE='hia-numeric-fp32-integer.v1';N=r'[a-z][a-z0-9_]{0,31}'
class Refuse(ValueError):pass
def check(x,y):
 if not x:raise Refuse(y)
def domains(m):return {'u64':('u64','u64bits'),'i64':('i64','i64bits'),'u64_q32':('uq32','u64q32bits'),'i64_q32':('iq32','i64q32bits')}[m]
def spec(direction):
 for m in MODES:
  d,c=domains(m);q='q32' if MODES[m][1] else 'integer'
  if direction==m+'_to_f32':return m,True,d,c,'f32','bits32','int.from_bits','fp.from_'+q+'.rne','fp.to_bits'
  if direction=='f32_to_'+m:return m,False,'f32','bits32',d+'_status',c+'_status_value','fp.from_bits','fp.to_'+q+'.rne.status','int.status_bits'
 raise Refuse('direction')
def parse(raw):
 check(type(raw)==bytes and len(raw)<=1024 and raw.endswith(b'\n') and all(x==10 or 32<=x<=126 for x in raw),'bounded_ascii_lf');lines=raw.decode().splitlines();check(len(lines)==7,'exact_seven_lines');m=re.fullmatch(re.escape(PROFILE)+r' ([a-z0-9_]+)',lines[0]);check(m,'profile');direction=m[1];mode,fwd,src,carrier,dst,out,op0,op1,op2=spec(direction);m=re.fullmatch(r'fn entry\(('+N+'):'+carrier+r'\) -> '+out,lines[1]);check(m,'signature');p=m[1];a=re.fullmatch('  ('+N+'):'+src+' = '+re.escape(op0)+r'\(('+N+r')\)',lines[2]);check(a and a[2]==p and a[1]!=p,'from_bits_syntax');b=re.fullmatch('  ('+N+'):'+dst+' = '+re.escape(op1)+r'\(('+N+r')\)',lines[3]);check(b and b[2]==a[1] and b[1] not in (p,a[1]),'explicit_round_mode_and_direction');c=re.fullmatch('  ('+N+'):'+out+' = '+re.escape(op2)+r'\(('+N+r')\)',lines[4]);check(c and c[2]==b[1] and c[1] not in (p,a[1],b[1]),'status_value_or_bits_encoding');check(lines[5]==f'  ret({c[1]})' and lines[6]=='end','return');positions=[0]
 for line in lines:positions.append(positions[-1]+len(line)+1)
 return {'direction':direction,'mode':mode,'forward':fwd,'input_carrier':carrier,'output_carrier':out,'source_type':src,'target_type':dst,'results':1 if fwd else 2,'source_sha256':sha(raw),'spans':[[positions[i],positions[i+1]-1] for i in range(6)]}
def lower(core,source,base):
 from hepta.hia_agent_assembly import assemble_program
 a=parse(source);origin,old=construct(core,base);lines=origin.decode().splitlines();exports=['typed_entry'+str(i) for i in range(a['results'])];lines[1]='exports('+','.join(exports)+')';maps=[];ct='u64' if a['forward'] else 'u32'
 for i,e in enumerate(exports):
  rt='u32' if a['forward'] or i==0 else 'u64';lines.extend([f'fn {e}(p:{ct}) -> ({rt}) effects(trap) entry(start)',f'block start(p:{ct})']);v='p'
  def emit(text,sp):lines.append('  '+text);maps.append({'export':e,'generated_line':len(lines),'typed_span':a['spans'][sp]})
  if not a['forward']:v='wide';emit('wide:u64 = int.cast(p) {"mode":"wrap"}',1)
  maps.append({'export':e,'generated_line':None,'typed_span':a['spans'][2],'alias_to_Core':[v]});target=forward_name(a['mode']) if a['forward'] else reverse_names(a['mode'])[i];coretype='u64' if a['forward'] or i==1 else 'u32';emit(f'value:{coretype} = call({v}) {{"function":"{target}"}}',3);maps.append({'export':e,'generated_line':None,'typed_span':a['spans'][4],'alias_to_Core':['value']});r='value'
  if a['forward']:emit('result:u32 = int.cast(value) {"mode":"wrap"}',5);r='result'
  emit('ret('+r+')',5);lines.append('end')
 generated=('\n'.join(lines)+'\n').encode();checked=assemble_program(generated);before={f['name']:f for f in old.as_dict()['functions']};after={f['name']:f for f in checked.as_dict()['functions']};require(len(before)==19 and all(after.get(k)==v for k,v in before.items()) and set(after)-set(before)==set(exports),'prior exact function identity');return a,generated,checked,{'raw_source_sha256':sha(origin),'raw_core_sha256':sha(old.canonical_bytes),'retained_functions':19,'exports':exports,'source_map':maps,'generated_sha256':sha(generated),'generated_core_sha256':sha(checked.canonical_bytes),'ordinary_typed_admission':False}
