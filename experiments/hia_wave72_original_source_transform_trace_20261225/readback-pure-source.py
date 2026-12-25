"""Independent original source trace readback; no project import, compile or native execution."""
from pathlib import Path
import ast,gzip,hashlib,json,re
W=Path(__file__).resolve().parent;D=W/'actual-original-pure-source-first';H=lambda b:hashlib.sha256(b).hexdigest()
rraw=(D/'REPORT.json').read_bytes();assert H(rraw)=='c067ef0cae7add1252bce96d6bcecf3773396229e0406f1eb42b4a59b5f26cd6';r=json.loads(rraw);assert r['status']=='ACTUAL_ORIGINAL_PURE_SOURCE_PROVENANCE_AND_BOTH_OUTPUTS_EXACT' and not r['compiler_or_native_invoked'] and not r['native_rewrite_qualified']
def verified(meta):
 z=(D/meta['filename']).read_bytes();b=gzip.decompress(z);assert (len(z),H(z),len(b),H(b))==(meta['gzip_bytes'],meta['gzip_sha256'],meta['raw_bytes'],meta['raw_sha256']);return b
parts={k:verified(v)for k,v in r['actual_raw_template_and_producer_parts'].items()};template=parts['RAW-SOURCE-TEMPLATE.bin.gz'].decode();keyword=parts['ACTUAL-KEYWORD-PRODUCER.bin.gz'].decode();effect=parts['ACTUAL-EFFECT-PRODUCER.bin.gz'].decode();legacy=parts['LEGACY-BYTE-HELPERS.bin.gz'].decode();params=json.loads(parts['ACTUAL-PARAMETERS.json.gz']);words=params['keyword_order'];constants=params['numeric_constant_order'];c=dict(constants)
assert len(words)==len({x[0]for x in words})==103 and len(constants)==len(c)==24 and template.count(effect)==1 and template.count('KEYWORD_FUNCTION')==1
results={}
for label in ('false','true'):
 old=r['actual_outputs'][label];trace=json.loads(verified(old['actual_trace']));actual=verified(old['actual_output']);assert len(trace)==old['observed_distinct_text_states'];observed=[];ops=[];text=template
 def apply(new,kind,detail,n):
  global text
  raw=new.encode();prior=text.encode();text=new;ops.append({'kind':kind,'rule':detail,'matches':n,'input_sha256':H(prior),'output_sha256':H(raw),'output_bytes':len(raw)})
  if raw!=prior:observed.append(raw)
 def lit(a,b,kind):apply(text.replace(a,b),kind,{'old':a,'new':b},text.count(a))
 lit('KEYWORD_FUNCTION',keyword,'keyword-body')
 if label=='true':
  for n in ast.parse(legacy).body:
   replacement=ast.get_source_segment(legacy,n)+'\n\n';pat=re.compile(rf'(?ms)^def {n.name}\(.*?(?=^def |\Z)');m=pat.search(text);assert m is not None
   apply(text[:m.start()]+replacement+text[m.end():],'legacy-helper',{'name':n.name},1)
 for k,v in words:lit('@'+k+'@',str(v),'keyword-number')
 for k,v in constants:lit(k,str(v),'numeric-constant')
 for at in (32,48,64,72,232):
  lit(f'get(w, {at})',f'byte(w, {at})','private-byte-read');lit(f'put(w, {at},',f'store(w, {at},','private-byte-write')
 for at in (0,8,24,40,56,80,88,96,104,112,120,136,224,240,248):
  lit(f'get(w, {at})',f'state_get32(w, {at})','private-word-read');lit(f'put(w, {at},',f'state_put32(w, {at},','private-word-write')
 for at in (264,360,432):lit(f'get(w, {at})',f'byte(w, {at})','private-extra-read')
 def pattern(base,tail,kind):
  prefix=f'get(w, {base} + ';pat=re.compile(re.escape(prefix)+r'([A-Za-z_][A-Za-z_0-9]*)'+re.escape(tail)+r'\)');matches=list(pat.finditer(text));last=0;parts=[]
  for m in matches:parts.extend((text[last:m.start()],f'byte(w, {base} + '+m.group(1)+tail+')'));last=m.end()
  parts.append(text[last:]);apply(''.join(parts),kind,{'base':base,'tail':tail},len(matches))
 pattern(c['VBASE'],' * 16','private-value-pattern');pattern(c['CAPBASE'],' * 24 + 16','private-capability-pattern')
 assert text.encode()==actual and len(observed)==len(trace)
 for got,t in zip(observed,trace,strict=True):assert got==t['text'].encode() and H(got)==t['raw_sha256'] and len(got)==t['raw_bytes']
 results[label]={'all_distinct_actual_text_states_exact':len(observed),'all_ordered_rule_applications':len(ops),'replacement_match_count':sum(x['matches']for x in ops),'final_sha256':H(actual),'ordered_rule_witness':ops}
summary={'status':'PASS_INDEPENDENT_ORIGINAL_PURE_SOURCE_TRACE_READBACK','original_observer_report_sha256':H(rraw),'all_actual_raw_artifacts_exact':True,'actual_false':results['false'],'actual_legacy_true':results['true'],'native_source_transform_qualified':False,'default_changed':False}
f=D/'INDEPENDENT-TRACE-READBACK.json';assert not f.exists();f.write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n');print(json.dumps({'sha256':H(f.read_bytes()),'false':{k:v for k,v in results['false'].items()if k!='ordered_rule_witness'},'true':{k:v for k,v in results['true'].items()if k!='ordered_rule_witness'}},sort_keys=True))
