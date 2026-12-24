"""Detached two-operand predicate source profile; Boolean/mask/order carriers are raw integer ABI."""
import re
from raw import CORE,TREE,PRED,TYPES,generate,sha,require,names
PROFILE='hia-numeric-compare.v1';N=r'[a-z][a-z0-9_]{0,31}'
class Refuse(ValueError):pass
def check(x,y):
 if not x:raise Refuse(y)
def parse(raw):
 check(type(raw)==bytes and len(raw)<=1024 and raw.endswith(b'\n') and all(x==10 or 32<=x<=126 for x in raw),'bounded_ascii_lf');lines=raw.decode().splitlines();check(len(lines)==7,'exact_seven_lines');m=re.fullmatch(re.escape(PROFILE)+r' (f32|f64|vec2f32|vec2f64)',lines[0]);check(m,'profile_type');typ=m[1];w,n,carrier=TYPES[typ];m=re.fullmatch(r'fn entry\(('+N+'):'+carrier+',('+N+'):'+carrier+r'\) -> (bool|mask2|order|order2)',lines[1]);check(m,'exact_signature');a,b,result=m.groups();check(a!=b,'duplicate_parameter');env={a:carrier,b:carrier};aliases=[];spans=[];offset=[0]
 for line in lines:offset.append(offset[-1]+len(line)+1)
 def span(i):return [offset[i],offset[i+1]-1]
 for i in (2,3):
  m=re.fullmatch('  ('+N+'):'+typ+r' = fp.from_bits\(('+N+r')\)',lines[i]);check(m,'from_bits_syntax');dst,src=m.groups();check(dst not in env and env.get(src)==carrier,'from_bits_type');env[dst]=typ;aliases.append((dst,src));spans.append(span(i))
 check({a,b}=={v for _,v in aliases},'both_carriers_used');m=re.fullmatch('  ('+N+r'):(bool|mask2|order|order2) = fp\.(eq|lt|le|gt|ge|unordered|raw_total_cmp)\(('+N+'),('+N+r')\)',lines[4]);check(m,'predicate_syntax');dst,t,op,x,y=m.groups();expected='order' if n==1 and op=='raw_total_cmp' else 'order2' if op=='raw_total_cmp' else 'bool' if n==1 else 'mask2';check(dst not in env and result==t==expected and x!=y and {x,y}=={v for v,_ in aliases},'predicate_operand_or_result_type');check(lines[5]==f'  ret({dst})' and lines[6]=='end','return');return {'type':typ,'width':w,'lanes':n,'carrier':carrier,'result':result,'params':[a,b],'aliases':aliases,'operand_order':[x,y],'operation':op,'source_sha256':sha(raw),'signature_span':span(1),'alias_spans':spans,'call_span':span(4),'return_span':span(5)}
def lower(raw):
 from hepta.hia_agent_assembly import assemble_program
 a=parse(raw);original=generate();old=assemble_program(original);w,n=a['width'],a['lanes'];pieces=2 if w==64 and n==2 else 1;scalar32=w==32 and n==1;ct='u32' if scalar32 else 'u64';pred,total,pairpred,pairtotal=names(w);op=a['operation'];callee=(total if n==1 else pairtotal) if op=='raw_total_cmp' else (pred if n==1 else pairpred)
 lines=original.decode().splitlines();lines[1]='exports(typed_entry0)';params=[f'p{i}_{j}' for i in range(2) for j in range(pieces)];sig=','.join(p+':'+ct for p in params);lines.extend([f'fn typed_entry0({sig}) -> (u64) effects(trap) entry(start)',f'block start({sig})']);mapping=[];env={}
 def emit(r,sp):lines.append('  '+r);mapping.append({'generated_line':len(lines),'typed_span':sp})
 for i,p in enumerate(a['params']):
  vals=[f'p{i}_{j}' for j in range(pieces)]
  if scalar32:
   v=f'v{i}';emit(f'{v}:u64 = int.cast({vals[0]}) {{"mode":"wrap"}}',a['signature_span']);vals=[v]
  env[p]=vals
 for (d,s),sp in zip(a['aliases'],a['alias_spans']):env[d]=env[s];mapping.append({'generated_line':None,'typed_span':sp,'alias_to_Core':env[d]})
 cargs=[v for p in a['operand_order'] for v in env[p]];emit('value:u64 = call('+','.join(cargs)+f') {{"function":"{callee}"}}',a['call_span'])
 if op=='raw_total_cmp':r='value'
 else:
  shift=PRED[op].bit_length()-1;sp=a['call_span'];emit(f'amount:u64 = const() {{"value":{shift}}}',sp);emit('one:u64 = const() {"value":1}',sp);emit('shifted:u64 = int.shr.checked(value,amount)',sp);emit('low:u64 = bit.and(shifted,one)',sp);r='low'
  if n==2:
   emit('eight:u64 = const() {"value":8}',sp);emit('upper:u64 = int.shr.checked(shifted,eight)',sp);emit('upperbit:u64 = bit.and(upper,one)',sp);emit('high:u64 = int.shl.checked(upperbit,one)',sp);emit('result:u64 = bit.or(low,high)',sp);r='result'
 emit('ret('+r+')',a['return_span']);lines.append('end');generated=('\n'.join(lines)+'\n').encode();checked=assemble_program(generated);prior={f['name']:f for f in old.as_dict()['functions']};new={f['name']:f for f in checked.as_dict()['functions']};require(len(prior)==10 and all(new.get(k)==v for k,v in prior.items()) and set(new)-set(prior)=={'typed_entry0'},'exact pure comparator functions retained');return a,generated,checked,{'raw_source_sha256':sha(original),'raw_core_sha256':sha(old.canonical_bytes),'raw_functions_retained':len(prior),'selected_callee':callee,'private_argument_words_per_carrier':pieces,'source_map':mapping,'generated_sha256':sha(generated),'generated_core_sha256':sha(checked.canonical_bytes),'ordinary_typed_admission':False}
