"""One actual read-only original author-source observer; no compiler or native invocation.
Trace original source_program text values without modifying the function or selecting output.
"""
if not __debug__:raise SystemExit('active assertions required')
import ast, gzip, hashlib, json, os, sys
from pathlib import Path
W=Path(__file__).resolve().parent;R=Path(sys.argv[1]).resolve();H=lambda b:hashlib.sha256(b).hexdigest()
assert sys.version_info[:3]==(3,12,16) and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
p=(W/'STATIC-PROVENANCE.json').read_bytes();assert H(p)=='074ac84ac693aa9a46b41fa0c93ac9cd860e0f6d7c6445cb6b5da6e0ef6fc478';proof=json.loads(p)
paths={'tools/generate_hia_selfhost.py':proof['generator_sha256'],'docs/HIA_SELFHOST_CORE_SUPPORT.json':'18de382b0be8a83cf41228b91f41576b79530c3ab758bba1395ab64ed1b17660'}
for c in proof['source_components']:
 if 'module' in c:paths[c['module']]=c['module_sha256']
for c in proof['extra_imported_producers_and_constants'].values():paths[c['module']]=c['sha256']
assert all(H((R/n).read_bytes())==v for n,v in paths.items())
D=W/'actual-original-pure-source-first';assert not D.exists();D.mkdir();sys.path.insert(0,str(R))
from tools import generate_hia_selfhost as gen
assert Path(gen.__file__).resolve()==R/'tools/generate_hia_selfhost.py' and Path(sys.modules[gen.keyword_source.__module__].__file__).resolve()==R/'tools/hia_selfhost_keywords.py' and Path(sys.modules[gen.effect_source.__module__].__file__).resolve()==R/'tools/hia_selfhost_effects.py'
def save(name,raw):
 f=D/name;z=gzip.compress(raw,mtime=0)
 with f.open('xb') as q:q.write(z);q.flush();os.fsync(q.fileno())
 return {'raw_bytes':len(raw),'raw_sha256':H(raw),'gzip_bytes':len(z),'gzip_sha256':H(z),'filename':name}
source_raw=gen.SOURCE.encode();kw=gen.keyword_source(gen.W).encode();eff=gen.effect_source(gen.W).encode();byte_helpers=gen.BYTE_WORD_IO_SOURCE.encode()
parts={'RAW-SOURCE-TEMPLATE.bin.gz':save('RAW-SOURCE-TEMPLATE.bin.gz',source_raw),'ACTUAL-KEYWORD-PRODUCER.bin.gz':save('ACTUAL-KEYWORD-PRODUCER.bin.gz',kw),'ACTUAL-EFFECT-PRODUCER.bin.gz':save('ACTUAL-EFFECT-PRODUCER.bin.gz',eff),'LEGACY-BYTE-HELPERS.bin.gz':save('LEGACY-BYTE-HELPERS.bin.gz',byte_helpers)}
assert source_raw.count(b'KEYWORD_FUNCTION')==1 and source_raw.count(eff)==1
keys=['FBASE','FSTRIDE','BBASE','BSTRIDE','VBASE','ARGS','FIXBASE','CBASE','CSTATE','CAPBASE','KBASE','CAPTMP','QBASE','ORIGINBASE','BLOCKORIGIN','MAX_INSTRUCTIONS','MAX_CORE_NODES','MAX_RELOCATIONS','TYPE_CODE_BIAS','SCHEMA_STATE','LITERAL_VALUES','LITERAL_FLAGS','RAX_VALUE','RAX_POSITION']
params={'keyword_order':list(gen.W.items()),'numeric_constant_order':[[k,getattr(gen,k)]for k in keys],'source_component_symbol_provenance_sha256':H(p),'original_support_sha256':paths['docs/HIA_SELFHOST_CORE_SUPPORT.json']};assert all(type(v) is int for _,v in params['keyword_order']+params['numeric_constant_order'])
parts['ACTUAL-PARAMETERS.json.gz']=save('ACTUAL-PARAMETERS.json.gz',json.dumps(params,sort_keys=True,separators=(',',':')).encode())
expected={'false':'42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71','true':'ec1b081f7c75ae9bd17f8177ec7f4bc1157fb93d311adc59866ddf0fedd84c9b'};observations={}
for legacy in (False,True):
 label='true' if legacy else 'false';rows=[];previous=None
 def record(frame,event):
  nonlocal_unused=None
  value=frame.f_locals.get('text')
  if type(value) is str:
   raw=value.encode();digest=H(raw)
   if not rows or rows[-1]['raw_sha256']!=digest:
    # Metadata is observation only; exact original text bytes are preserved.
    locals_observed={k:frame.f_locals[k]for k in ('k','v','key','at','count')if k in frame.f_locals and type(frame.f_locals[k]) in (str,int)}
    rows.append({'event':event,'next_line':frame.f_lineno,'local_metadata':locals_observed,'raw_sha256':digest,'raw_bytes':len(raw),'text':value})
  return record
 def trace(frame,event,arg):
  if frame.f_code is gen.source_program.__code__:
   if event in ('line','return'):record(frame,event)
   return trace
  return None
 sys.settrace(trace)
 try:result=gen.source_program(byte_word_io=legacy).encode()
 finally:sys.settrace(None)
 # Save actual observed raw data first, even if the historical comparison refuses.
 actual=save('ACTUAL-FINAL-'+label+'.bin.gz',result);trace_meta=save('ACTUAL-TRANSFORM-TRACE-'+label+'.json.gz',json.dumps(rows,sort_keys=True,separators=(',',':')).encode());observations[label]={'actual_output':actual,'actual_trace':trace_meta,'observed_distinct_text_states':len(rows),'last_trace_matches_actual':bool(rows and rows[-1]['raw_sha256']==H(result)),'actual_matches_prior_expected':H(result)==expected[label]}
 assert rows and rows[-1]['text'].encode()==result and H(result)==expected[label]
assert H(gzip.decompress((Path(sys.argv[2]).resolve()).read_bytes()))==observations['false']['actual_output']['raw_sha256']
assert all(H((R/n).read_bytes())==v for n,v in paths.items())
report={'status':'ACTUAL_ORIGINAL_PURE_SOURCE_PROVENANCE_AND_BOTH_OUTPUTS_EXACT','source_module_origin':str(Path(gen.__file__).resolve()),'exact_before_after_source_files':paths,'actual_raw_template_and_producer_parts':parts,'actual_keyword_count':len(gen.W),'actual_numeric_constant_count':len(keys),'actual_outputs':observations,'compiler_or_native_invoked':False,'default_changed':False,'native_rewrite_qualified':False}
q=D/'REPORT.json';q.write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps({'report_sha256':H(q.read_bytes()),'keyword_count':len(gen.W),'numeric_count':len(keys),'template':parts['RAW-SOURCE-TEMPLATE.bin.gz'],'keyword':parts['ACTUAL-KEYWORD-PRODUCER.bin.gz'],'effect':parts['ACTUAL-EFFECT-PRODUCER.bin.gz'],'actual_outputs':observations},sort_keys=True))
