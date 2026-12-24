"""Detached numeric SSA and reversible exact kernel namespace composition."""
import copy,hashlib,json,re
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04';PROFILE='hia-numeric-unified.v1'
PINS={
'f32':('e741a8a2c78a9b4d063863fb3c5952c7978bcdbe','experiments/hia-true-width-binary32-divsqrt-1718-20261224/binary32_full.hepta','97d45e35d22911fc6ab3eb415a05c941ae2296302821258fec09e68736c1a7ed','264c66f184972402445f8b60149c7d061eb1de19a75d802c07bc6f195463506c'),
'f64':('d5bb880f08a168c916cda32fc13ca75b53c87d59','experiments/hia-binary64-coalesced-1549-20261224/binary64_coalesced.hepta','f97774b16b2d2f56424748ce29130ebdd702f1acb622ebf6daac5c878bf37aef','020fa5977e44e4b60ce8abab0d7fcb716adee2d5d003e1af24c2772302c815da'),
'fma64':('46c60c95702f0605181da25d89a682e0da592b7c','experiments/hia-binary64-fma-pure-bits-1549-20261224/binary64_fma.hepta','9a5031016df35c9d3f206fa9429c2cd4b78854badc40c81a39a20af4a862e47e','75bf0ef4a94dcba3458eadc39e233b0196230b5415c2c8298cb4484edc91e187'),
'cmp':('3f0746c5b1d7314bfd2c8c869fda11093d1b3ee3','experiments/hia-pure-numeric-comparison-1549-20261224/binary_numeric_compare.hepta','94bc1f8b7c3be828ff04659aec55f2d775a4976fa8a3429258e760a2edd4f945','d2f0f394eb636ea8c1a8ee8adf31375663328ba62e778e9ce180c486052fee98'),
'width':('fca6978ed4ef56c92ada67cac40667c57174c11f','experiments/hia-exact-fp-width-conversion-1549-20261224/numeric_width_conversion.hepta','47bc4d866fae4ddcfae225d2bc1473e87ca5ada6faa8aa0d8939470f7a4cbfec','7f0c5b7110fa2fd499ca7a4d7e5cb647dca8a42ee50ee9e8736f32e8dd9228aa'),
'int32':('0f8583e4c430b1ae09ad3ef7d7254960eb4036d5','experiments/hia-fp32-integer-q32-status-1549-20261224/binary32_integer_q32.hepta','03d93b253786edb87284ee8f6d8730c71b36a05613db0a6276aafb0d3b60419b','bee34de3327b704dd22dba6b54e782eadf01a30c095f753352e21c85365d9ff8'),
'int64':('a8b1b033f61a272cf51491cd2fec29ad4de48bb1','experiments/hia-binary64-integer-q32-1549-20261224/binary64_integer_q32.hepta','2cb8cd120e87751ca8230f4aa6a519fddfbdca92acb6a5b6c1de892a56a1b6dd','725607a45cffb2e65142081457aefa441288558f383c0b336197d0cbd948e269'),
'is64':('e496c26275bad5acb16a4af4b331e65df0fc299d','experiments/hia-binary64-rne-i64-1549-20261224/binary64_rne_i64.hepta','74f280ff2df544999bc10969ea993df163f183f9b9386724b9388ac3fd3602f9','fbe80baa3bec77d13ac741f88d8c22c2cc40bb98adfb34bf56d491cc8d88f3b2')}
FP={'f32':(32,1,'bits32'),'f64':(64,1,'bits64'),'vec2f32':(32,2,'bits2x32'),'vec2f64':(64,2,'bits2x64')};INT={'u64':('u64bits','u64',False,0),'i64':('i64bits','i64',True,0),'uq32':('u64q32bits','u64_q32',False,32),'iq32':('i64q32bits','i64_q32',True,32)}
FROM_FP={v[2]:k for k,v in FP.items()};FROM_INT={v[0]:k for k,v in INT.items()};RAW={**{v[2]:(2 if k=='vec2f64' else 1) for k,v in FP.items()},**{v[0]:1 for k,v in INT.items()},'bool':1,'mask2':1,'order':1,'order2':1,'status':1,**{v[0]+'_status_value':2 for k,v in INT.items()}};INPUT={k:v for k,v in RAW.items() if k in FROM_FP or k in FROM_INT};PRED={'eq':1,'lt':2,'le':4,'gt':8,'ge':16,'unordered':32};ARITH={'add':2,'sub':2,'mul':2,'div':2,'sqrt':1,'fma':3};WIDTH={'f32':'f64','f64':'f32','vec2f32':'vec2f64','vec2f64':'vec2f32'}
N=r'[a-z][a-z0-9_]{0,31}'
class Refuse(ValueError):pass
def req(x,y):
 if not x:raise Refuse(y)
def sha(b):return hashlib.sha256(b).hexdigest()
def parse(raw):
 req(type(raw)==bytes and 0<len(raw)<=8192 and raw.endswith(b'\n') and all(x==10 or 32<=x<=126 for x in raw),'bounded_ascii_lf');lines=raw.decode().splitlines();req(5<=len(lines)<=32 and lines[0]==PROFILE,'profile_or_line_count');m=re.fullmatch(r'fn entry\((.*?)\) -> \((.*?)\)',lines[1]);req(m,'signature');params=[]
 if m[1]:
  for item in m[1].split(','):
   p=re.fullmatch('('+N+r'):([a-z0-9_]+)',item);req(p and p[2] in INPUT,'raw_parameter_type');params.append((p[1],p[2]))
 returns=m[2].split(',');req(len(params)<=3 and len({x for x,_ in params})==len(params) and sum(INPUT[t] for _,t in params)<=6,'raw_parameter_budget');req(1<=len(returns)<=2 and all(t in RAW for t in returns) and sum(RAW[t] for t in returns)<=2,'raw_return_budget');env=dict(params);uses={k:0 for k,_ in params};rows=[];offset=[0];rev=[];status_routes={}
 for line in lines:offset.append(offset[-1]+len(line)+1)
 def span(i):return [offset[i],offset[i+1]-1]
 req(lines[-1]=='end','end');ret=re.fullmatch(r'  ret\((.*?)\)',lines[-2]);req(ret,'ret_syntax')
 for i,line in enumerate(lines[2:-2],2):
  m=re.fullmatch(r'  ('+N+r'):([a-z0-9_]+) = ([a-z0-9_.]+)\(([^()]*)\)',line);req(m,'instruction_syntax');name,t,op,arg=m.groups();args=arg.split(',');vals=[];req(name not in env,'ssa_duplicate');k=op.split('.')
  if op in ('fp.const_bits','int.const_bits'):
   if op=='fp.const_bits':req(t in FP,'FP_const_type');w,n,_=FP[t]
   else:req(t in INT,'integer_const_type');w,n=64,1
   req(len(args)==n and all(re.fullmatch('0x[0-9a-f]{'+str(w//4)+'}',a) for a in args),'exact_hex_literal');vals=[int(x,16) for x in args]
  else:
   req(all(x in env for x in args),'undefined_operand');at=[env[x] for x in args]
   if op=='fp.from_bits':req(len(at)==1 and at[0] in FROM_FP and t==FROM_FP[at[0]],'FP_from_bits_type')
   elif op=='fp.to_bits':req(len(at)==1 and at[0] in FP and t==FP[at[0]][2],'FP_to_bits_type')
   elif op=='int.from_bits':req(len(at)==1 and at[0] in FROM_INT and t==FROM_INT[at[0]],'integer_from_bits_type')
   elif op=='int.to_bits':req(len(at)==1 and at[0] in INT and t==INT[at[0]][0],'integer_to_bits_type')
   elif len(k)==3 and k[0]=='fp' and k[1] in ARITH and k[2]=='rne':req(t in FP and len(at)==ARITH[k[1]] and all(x==t for x in at),'exact_arithmetic_type_arity')
   elif len(k)==2 and k[0]=='fp' and k[1] in (*PRED,'raw_total_cmp'):
    req(len(at)==2 and at[0]==at[1] and at[0] in FP,'compare_operand_type');vector=FP[at[0]][1]==2;expected=('order2' if vector else 'order') if k[1]=='raw_total_cmp' else ('mask2' if vector else 'bool');req(t==expected,'compare_result_type')
   elif op in ('fp.widen.exact','fp.narrow.rne'):
    req(len(at)==1 and at[0] in FP and t==WIDTH[at[0]] and (FP[t][0]>FP[at[0]][0])==(op=='fp.widen.exact'),'explicit_width_direction')
   elif op in ('fp.from_integer.rne','fp.from_q32.rne'):
    req(len(at)==1 and at[0] in INT and t in ('f32','f64') and (INT[at[0]][3]==32)==(op=='fp.from_q32.rne'),'explicit_integer_mode')
   elif op in ('fp.to_integer.rne.status','fp.to_q32.rne.status'):
    req(len(at)==1 and at[0] in ('f32','f64') and t.endswith('_status') and t[:-7] in INT and (INT[t[:-7]][3]==32)==(op=='fp.to_q32.rne.status'),'explicit_reverse_mode_status');rev.append(name);req(len(rev)<=1,'one_reverse_status_per_program')
   elif op in ('int.status_bits','int.status','int.value_or_zero_bits'):
    req(len(at)==1 and at[0].endswith('_status') and at[0][:-7] in INT,'status_operand_type');c=INT[at[0][:-7]][0];expected=c+'_status_value' if op=='int.status_bits' else 'status' if op=='int.status' else c;req(t==expected,'status_result_type');status_routes[name]=(args[0],op)
   else:raise Refuse('unsupported_opcode_or_rounding')
   for x in args:uses[x]+=1
  env[name]=t;uses[name]=0;rows.append({'name':name,'type':t,'op':op,'args':args,'values':vals,'span':span(i)})
 names=ret[1].split(',');req(len(names)==len(returns) and [env.get(x) for x in names]==returns,'exact_return_type');req(len(set(names))==len(names),'distinct_return_values')
 for x in names:uses[x]+=1
 req(all(uses.values()),'unused_values');req(1<=len(rows)<=28,'bounded_ops')
 for origin in rev:req(any(v in names and r[0]==origin and r[1] in ('int.status','int.status_bits') for v,r in status_routes.items()),'reverse_status_must_be_returned')
 return {'profile':PROFILE,'params':params,'returns':returns,'return_values':names,'rows':rows,'source_sha256':sha(raw),'signature_span':span(1),'return_span':span(len(lines)-2)}

def load_modules(paths):
 from hepta.hia_agent_assembly import assemble_program
 req(set(paths)==set(PINS),'exact_module_set');out={}
 for k,(commit,path,h,c) in PINS.items():
  raw=paths[k].read_bytes();req(sha(raw)==h,'exact original source '+k);p=assemble_program(raw);req(sha(p.canonical_bytes)==c,'exact original Core '+k);funcs={f['name']:f for f in p.as_dict()['functions']};bodies={b[3:b.index(b'(')].decode():b for b in re.findall(rb'(?ms)^fn [a-zA-Z0-9_]+\(.*?^end\n',raw)};req(set(bodies)==set(funcs),'exact original function boundaries '+k);out[k]={'functions':funcs,'bodies':bodies,'source':h,'core':c,'commit':commit,'path':path}
 return out

def lower(raw,mods):
 from hepta.hia_agent_assembly import assemble_program
 ast=parse(raw);params=[];argnames={};outwords=sum(RAW[t] for t in ast['returns']);exports=[f'entry{i}' for i in range(outwords)];requested=set();wrappers=[];maps=[]
 for i,(p,t) in enumerate(ast['params']):
  argnames[p]=[f'p{i}_{j}' for j in range(INPUT[t])];params.extend((x,'u32' if t=='bits32' else 'u64') for x in argnames[p])
 sig=','.join(n+':'+t for n,t in params)
 def namespace(module,fn):return 'k'+module+'__'+fn
 def mode_forward(t,w):
  c,mode,s,scale=INT[t];return ('int'+str(w),{'u64':f'u64_to_binary{w}_bits','i64':f'i64_bits_to_binary{w}_bits','u64_q32':f'u64_q32_to_binary{w}_bits','i64_q32':f'i64_q32_to_binary{w}_bits'}[mode])
 def mode_reverse(t,w):
  mode=INT[t][1]
  if w==64 and mode=='i64':return ('is64','binary64_rne_i64_status','binary64_rne_i64_value','i64')
  return ('int'+str(w),f'binary{w}_rne_{mode}_status',f'binary{w}_rne_{mode}_bits' if INT[t][2] else f'binary{w}_rne_{mode}_value','u64')
 for index,export in enumerate(exports):
  lines=[f'fn {export}({sig}) -> (u64) effects(trap) entry(start)',f'block start({sig})'];env={};types=dict(ast['params']);counter=0;localmap=[]
  def fresh():
   nonlocal counter;counter+=1;return 'v'+str(counter)
  def emit(line,span):lines.append('  '+line);localmap.append({'wrapper_line':len(lines),'typed_span':span,'body_export':export})
  def const(v,sp):
   x=fresh();emit(f'{x}:u64 = const() {{"value":{v}}}',sp);return x
  def cast(v,sp):
   x=fresh();emit(f'{x}:u64 = int.cast({v}) {{"mode":"wrap"}}',sp);return x
  def binary(op,a,b,sp):
   x=fresh();emit(f'{x}:u64 = {op}({a},{b})',sp);return x
  def call(module,fn,args,sp,rt='u64'):
   req(fn in mods[module]['functions'],'missing pinned callee');requested.add((module,fn));x=fresh();emit(f'{x}:{rt} = call('+','.join(args)+f') {{"function":"{namespace(module,fn)}"}}',sp);return cast(x,sp) if rt!='u64' else x
  for p,t in ast['params']:env[p]=[cast(v,ast['signature_span']) if t=='bits32' else v for v in argnames[p]]
  for row in ast['rows']:
   name,t,op,args,sp=row['name'],row['type'],row['op'],row['args'],row['span'];a=[env[x] for x in args] if not row['values'] else [];k=op.split('.')
   if row['values']:
    vals=row['values'];result=[const(vals[0]|(vals[1]<<32),sp)] if t=='vec2f32' else [const(x,sp) for x in vals]
   elif op in ('fp.from_bits','fp.to_bits','int.from_bits','int.to_bits','int.status_bits'):result=a[0];localmap.append({'wrapper_line':None,'body_export':export,'typed_span':sp,'aliases':result})
   elif op in ('int.status','int.value_or_zero_bits'):result=[a[0][0 if op=='int.status' else 1]];localmap.append({'wrapper_line':None,'body_export':export,'typed_span':sp,'aliases':result})
   elif len(k)==3 and k[1] in ARITH:
    w,n,_=FP[t];opname=k[1]
    if w==32:target=('packed_' if n==2 else '')+'binary32_'+opname+'_bits' if opname!='fma' else ('packed_binary32_fma' if n==2 else 'fma32');result=[call('f32',target,[x[0] for x in a],sp)]
    else:target='binary64_'+opname+'_bits';module='fma64' if opname=='fma' else 'f64';result=[call(module,target,[x[j] for x in a],sp) for j in range(n)]
   elif len(k)==2 and k[1] in (*PRED,'raw_total_cmp'):
    w,n,_=FP[types[args[0]]];target=f'binary{w}_'+('pair_' if n==2 else '')+('raw_total_cmp' if k[1]=='raw_total_cmp' else 'predicates');v=call('cmp',target,[x for vals in a for x in vals],sp)
    if k[1]=='raw_total_cmp':result=[v]
    else:
     sh=const(PRED[k[1]].bit_length()-1,sp);one=const(1,sp);shifted=binary('int.shr.checked',v,sh,sp);lo=binary('bit.and',shifted,one,sp)
     if n==2:hi=binary('int.shr.checked',shifted,const(8,sp),sp);hi=binary('bit.and',hi,one,sp);hi=binary('int.shl.checked',hi,one,sp);lo=binary('bit.or',lo,hi,sp)
     result=[lo]
   elif op in ('fp.widen.exact','fp.narrow.rne'):
    source=types[args[0]]
    if source=='f32':targets=['binary32_widen_bits']
    elif source=='f64':targets=['binary64_narrow_bits']
    elif source=='vec2f32':targets=['binary32_pair_widen_lane0','binary32_pair_widen_lane1']
    else:targets=['binary64_pair_narrow_bits']
    result=[call('width',fn,a[0],sp) for fn in targets]
   elif op in ('fp.from_integer.rne','fp.from_q32.rne'):
    module,fn=mode_forward(types[args[0]],FP[t][0]);result=[call(module,fn,a[0],sp)]
   else:
    req(op in ('fp.to_integer.rne.status','fp.to_q32.rne.status'),'lowered operation');module,status,value,rt=mode_reverse(t[:-7],FP[types[args[0]]][0]);result=[call(module,status,a[0],sp,'u32'),call(module,value,a[0],sp,rt)]
   env[name]=result;types[name]=t
  returned=[v for r in ast['return_values'] for v in env[r]];req(len(returned)==outwords,'raw result ABI exact');emit('ret('+returned[index]+')',ast['return_span']);lines.append('end');wrappers.append((lines,localmap))
 # Select exact transitive call closure; never concatenate conflicting raw names.
 closure=set();todo=sorted(requested)
 while todo:
  module,fn=todo.pop()
  if (module,fn) in closure:continue
  closure.add((module,fn));f=mods[module]['functions'][fn]
  for b in f['blocks']:
   for ins in b['ops']:
    if ins['op']=='call':
     target=ins['attrs']['function'];req(target in mods[module]['functions'],'original module has unresolved foreign call');todo.append((module,target))
 req(len(closure)+len(exports)<=128,'selected_function_budget');bodies=[];inverse={};records=[]
 for module,fn in sorted(closure):
  old=mods[module]['bodies'][fn];f=mods[module]['functions'][fn];new=old.replace(('fn '+fn+'(').encode(),('fn '+namespace(module,fn)+'(').encode(),1)
  old_calls=[ins['attrs']['function'] for b in f['blocks'] for ins in b['ops'] if ins['op']=='call'];found=[]
  def replace(m):
   target=m[1].decode();found.append(target);req((module,target) in closure,'selected call closure');return b'{"function":"'+namespace(module,target).encode()+b'"}'
  new=re.sub(rb'\{"function":"([a-zA-Z0-9_]+)"\}',replace,new);req(found==old_calls,'source/canonical call order exact');undo=new.replace(('fn '+namespace(module,fn)+'(').encode(),('fn '+fn+'(').encode(),1);undo=re.sub(rb'\{"function":"k'+module.encode()+rb'__([a-zA-Z0-9_]+)"\}',lambda m:b'{"function":"'+m[1]+b'"}',undo);req(undo==old,'exact inverse source body');name=namespace(module,fn);inverse[name]=(module,fn);records.append({'module':module,'original_function':fn,'selected_function':name,'original_source_body_sha256':sha(old),'renamed_source_body_sha256':sha(new),'original_module_core_sha256':mods[module]['core']});bodies.append(new)
 header=('hia-asm.v1 hepta.hia.program.v8 unified_numeric_candidate\nexports('+','.join(exports)+')\n').encode();generated=header+b''.join(bodies);line_offset=len(generated.splitlines())
 for lines,lm in wrappers:
  for row in lm:row['generated_line']=None if row['wrapper_line'] is None else line_offset+row['wrapper_line'];maps.append(row)
  b=('\n'.join(lines)+'\n').encode();generated+=b;line_offset+=len(lines)
 checked=assemble_program(generated);actual={f['name']:f for f in checked.as_dict()['functions']};req(set(actual)==set(inverse)|set(exports),'exact canonical selected function set')
 for name,(module,fn) in inverse.items():
  f=copy.deepcopy(actual[name]);f['name']=fn
  for b in f['blocks']:
   for ins in b['ops']:
    if ins['op']=='call':
     k,target=inverse[ins['attrs']['function']];req(k==module,'no cross-kernel call injection');ins['attrs']['function']=target
  req(f==mods[module]['functions'][fn],'exact inverse canonical prior body')
 return ast,generated,checked,{'selected_kernels':records,'selected_roots':[list(x) for x in sorted(requested)],'selected_prior_function_count':len(closure),'exact_inverse_source_and_Core':True,'exports':exports,'input_raw_words':len(params),'output_raw_words':outwords,'source_map':maps,'generated_source_sha256':sha(generated),'generated_core_sha256':sha(checked.canonical_bytes),'ordinary_typed_admission':False}
