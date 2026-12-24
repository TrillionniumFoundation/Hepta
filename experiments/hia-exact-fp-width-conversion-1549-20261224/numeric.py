"""Detached typed exact width-cast profile; explicit raw scalar/pair carriers."""
import re
from raw import CORE,TREE,construct,sha,require,BASE_SHA,BASE_CORE
PROFILE='hia-numeric-width-cast.v1';TYPES={'f32_to_f64':('f32','f64','bits32','bits64',1,1,'widen.exact'),'f64_to_f32':('f64','f32','bits64','bits32',1,1,'narrow.rne'),'vec2f32_to_vec2f64':('vec2f32','vec2f64','bits2x32','bits2x64',1,2,'widen.exact'),'vec2f64_to_vec2f32':('vec2f64','vec2f32','bits2x64','bits2x32',2,1,'narrow.rne')}
N=r'[a-z][a-z0-9_]{0,31}'
class Refuse(ValueError):pass
def check(x,y):
 if not x:raise Refuse(y)
def parse(raw):
 check(type(raw)==bytes and len(raw)<=1024 and raw.endswith(b'\n') and all(x==10 or 32<=x<=126 for x in raw),'bounded_ascii_lf');lines=raw.decode().splitlines();check(len(lines)==7,'exact_seven_lines');m=re.fullmatch(re.escape(PROFILE)+' ('+'|'.join(TYPES)+')',lines[0]);check(m,'profile_type');direction=m[1];src,dst,carrier,out,words,results,op=TYPES[direction];m=re.fullmatch('fn entry\\(('+N+'):'+carrier+r'\) -> '+out,lines[1]);check(m,'signature');p=m[1];a=re.fullmatch('  ('+N+'):'+src+r' = fp.from_bits\(('+N+r')\)',lines[2]);check(a and a[2]==p and a[1]!=p,'from_bits');b=re.fullmatch('  ('+N+'):'+dst+' = fp\\.'+re.escape(op)+r'\(('+N+r')\)',lines[3]);check(b and b[2]==a[1] and b[1] not in (p,a[1]),'explicit_width_operation');c=re.fullmatch('  ('+N+'):'+out+r' = fp.to_bits\(('+N+r')\)',lines[4]);check(c and c[2]==b[1] and c[1] not in (p,a[1],b[1]),'to_bits');check(lines[5]==f'  ret({c[1]})' and lines[6]=='end','return');offset=[0]
 for line in lines:offset.append(offset[-1]+len(line)+1)
 return {'direction':direction,'source_type':src,'target_type':dst,'carrier':carrier,'result_carrier':out,'words':words,'results':results,'operation':op,'source_sha256':sha(raw),'spans':[[offset[i],offset[i+1]-1] for i in range(6)]}
def lower(raw,base):
 from hepta.hia_agent_assembly import assemble_program
 a=parse(raw);origin,old=construct(base);lines=origin.decode().splitlines();exports=['typed_entry'+str(i) for i in range(a['results'])];lines[1]='exports('+','.join(exports)+')';maps=[];ct='u32' if a['direction']=='f32_to_f64' else 'u64';rt='u32' if a['direction']=='f64_to_f32' else 'u64'
 for lane,e in enumerate(exports):
  vals=[f'p{i}' for i in range(a['words'])];sig=','.join(v+':'+ct for v in vals);lines.extend([f'fn {e}({sig}) -> ({rt}) effects(trap) entry(start)',f'block start({sig})'])
  def emit(x,i):lines.append('  '+x);maps.append({'export':e,'generated_line':len(lines),'typed_span':a['spans'][i]})
  if ct=='u32':emit('wide:u64 = int.cast(p0) {"mode":"wrap"}',1);vals=['wide']
  maps.append({'export':e,'generated_line':None,'typed_span':a['spans'][2],'alias_to_Core':vals});direction=a['direction'];target='binary32_widen_bits' if direction=='f32_to_f64' else 'binary64_narrow_bits' if direction=='f64_to_f32' else 'binary32_pair_widen_lane'+str(lane) if direction=='vec2f32_to_vec2f64' else 'binary64_pair_narrow_bits';emit('value:u64 = call('+','.join(vals)+f') {{"function":"{target}"}}',3);maps.append({'export':e,'generated_line':None,'typed_span':a['spans'][4],'alias_to_Core':['value']});r='value'
  if rt=='u32':emit('result:u32 = int.cast(value) {"mode":"wrap"}',5);r='result'
  emit('ret('+r+')',5);lines.append('end')
 generated=('\n'.join(lines)+'\n').encode();checked=assemble_program(generated);prev={f['name']:f for f in old.as_dict()['functions']};now={f['name']:f for f in checked.as_dict()['functions']};require(len(prev)==10 and all(now.get(k)==v for k,v in prev.items()) and set(now)-set(prev)==set(exports),'exact prior width function identity');return a,generated,checked,{'prior_raw_source':BASE_SHA,'prior_raw_core':BASE_CORE,'width_source_sha256':sha(origin),'width_core_sha256':sha(old.canonical_bytes),'retained_width_functions':len(prev),'exports':exports,'source_map':maps,'generated_sha256':sha(generated),'generated_core_sha256':sha(checked.canonical_bytes),'ordinary_typed_admission':False}
