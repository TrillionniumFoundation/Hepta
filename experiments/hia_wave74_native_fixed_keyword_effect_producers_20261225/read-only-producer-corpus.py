"""Exact old producer literal/input provenance and independent fixed text witness.
No original project imports, no compiler or native invocation.
"""
from pathlib import Path
import ast,gzip,json,hashlib,struct,sys
W=Path(__file__).resolve().parent;R=Path(sys.argv[1]).resolve();D=W.parent/'hia-wave72-native-fixed-source-transforms-prep/actual-original-pure-source-first';H=lambda b:hashlib.sha256(b).hexdigest()
rraw=(D/'REPORT.json').read_bytes();assert H(rraw)=='a0af43967fb18bad026ea5f8dc2798e50d6808387c8ccfe19e01c6205aa36537';r=json.loads(rraw)
def actual(n):
 m=r['actual_raw_template_and_producer_parts'][n];z=(D/n).read_bytes();b=gzip.decompress(z);assert H(z)==m['gzip_sha256'] and H(b)==m['raw_sha256'] and len(b)==m['raw_bytes'];return b
p=json.loads(actual('ACTUAL-PARAMETERS.json.gz'));kw=p['keyword_order'];assert len(kw)==103 and [v for _,v in kw]==list(range(300,403));word=dict(kw)
kp=R/'tools/hia_selfhost_keywords.py';ep=R/'tools/hia_selfhost_effects.py';kb=kp.read_bytes();eb=ep.read_bytes();assert H(kb)=='3ec18841224e11909c7c6e73cf58047ca9fbc7e7f84599cc918a7a56571583bd' and H(eb)=='f4b0724bc8aa756e5a2e640bc25e7fd25bd8541512835cef6e161df519bf0a6d'
k=ast.parse(kb.decode());e=ast.parse(eb.decode());kf=next(n for n in k.body if isinstance(n,ast.FunctionDef) and n.name=='keyword_source');pre_node=kf.body[0];assert isinstance(pre_node,ast.Assign);pre=ast.literal_eval(pre_node.value);assert type(pre) is list and all(type(x)is str for x in pre)
def literal(t,name):
 n=next(x for x in t.body if isinstance(x,ast.Assign) and any(isinstance(a,ast.Name)and a.id==name for a in x.targets));return ast.literal_eval(n.value)
base=literal(e,'SOURCE').encode();masks=literal(e,'OPERATION_EFFECTS');assert type(masks)is dict and set(masks)<=word.keys() and all(type(x)is int and 0<=x<=15 for x in masks.values());
# Independent exact formula, old function not imported/executed.
lines=list(pre);lengths=sorted({len(k.encode('ascii'))for k,v in kw});buckets=[]
for n in lengths:
 entries=[];lines.append(f'    if size == {n}:')
 for k,v in kw:
  raw=k.encode('ascii')
  if len(raw)!=n:continue
  qs=[int.from_bytes(raw[i:i+8].ljust(8,b'\0'),'little')for i in range(0,n,8)];cond=' and '.join(f'{c} == {q}' for c,q in zip('abcd',qs));lines.append(f'        result = choose({cond}, {v}, result)');entries.append({'keyword':k,'id':v,'occupied_words':qs})
 lines.append('        return result');buckets.append({'length':n,'count':len(entries),'entries':entries})
lines.append('    return result');new_kw=('\n'.join(lines)+'\n').encode();assert new_kw==actual('ACTUAL-KEYWORD-PRODUCER.bin.gz')
begin=word['const'];stop=max([word['chain.head_mut']]+[word[k]for k in masks]);effect_ids={word[k]:v for k,v in masks.items()};lines=['def instruction_effects(op:u64) -> u64:'];groups=[]
for i in range(begin,stop+1,16):
 j=min(i+15,stop);bits=0
 for token in range(j,i-1,-1):bits=(bits<<4)|effect_ids.get(token,0)
 lines.extend([f'    if op >= {i} and op <= {j}:',f'        return ({bits} >> ((op - {i}) * 4)) & 15']);groups.append({'first':i,'last':j,'packed':bits})
lines.append('    return 0');new_eff=base+b'\n'+('\n'.join(lines)+'\n').encode();assert new_eff==actual('ACTUAL-EFFECT-PRODUCER.bin.gz')
# Mechanical raw vocabulary and effect mask records, detached witnesses not selected output.
table=b''.join(struct.pack('<2Q32s',v,len(k),k.encode().ljust(32,b'\0'))for k,v in kw);effect_table=b''.join(struct.pack('<2Q',word[k],v)for k,v in masks.items())
report={'status':'INDEPENDENT_ORIGINAL_KEYWORD_EFFECT_TEXT_WITNESSES_EXACT_NO_NATIVE','actual_original_report_sha256':H(rraw),'original_keyword_module_sha256':H(kb),'original_effect_module_sha256':H(eb),'actual_keyword_output_sha256':H(new_kw),'actual_keyword_output_bytes':len(new_kw),'actual_effect_output_sha256':H(new_eff),'actual_effect_output_bytes':len(new_eff),'keyword_table_sha256':H(table),'keyword_table_bytes':len(table),'keyword_count':len(kw),'keyword_length_bucket_count':len(lengths),'keyword_length_buckets':buckets,'keyword_max_len':max(lengths),'keyword_prelude_lines':len(pre),'effect_base_bytes':len(base),'effect_base_sha256':H(base),'effect_mask_table_sha256':H(effect_table),'effect_mask_count':len(masks),'effect_groups':groups,'effect_first_token':begin,'effect_last_token':stop,'native_execution':False}
for name,data in [('RAW-ORIGINAL-KEYWORD-TABLE.bin',table),('RAW-ORIGINAL-EFFECT-MASK-TABLE.bin',effect_table),('FIXED-ORIGINAL-KEYWORD-PRELUDE.bin',('\n'.join(pre)+'\n').encode()),('FIXED-ORIGINAL-EFFECT-LITERAL.bin',base),('PRODUCER-WITNESSES.json',json.dumps(report,sort_keys=True,indent=2).encode()+b'\n')]:
 f=W/name;assert not f.exists();f.write_bytes(data);print(name,len(data),H(data))
print(json.dumps({k:v for k,v in report.items()if k not in ('keyword_length_buckets','effect_groups')},sort_keys=True))
