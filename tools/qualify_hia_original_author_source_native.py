"""Actual exact native closed original-source route, source/installed independent oracle."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,builtins,gzip,hashlib,json,sys,tokenize
from pathlib import Path
from unittest.mock import patch
R,P,MAP5,MAP6,PRIOR,STAGEB,STAGEST,OUT=map(lambda x:Path(x).resolve(),sys.argv[1:9])
assert not OUT.exists();OUT.mkdir(parents=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
pack=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
read=lambda p:json.loads(gzip.decompress(p.read_bytes()))
sys.path[:0]=[str(P),str(R)]
# Import actual package origin before author tools insert source root.
import hepta.hia_original_author_source_native as new
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_author_canonical_ast import canonical
from tools import generate_hia_selfhost as gen
assert Path(new.__file__).resolve().is_relative_to(P/'hepta') and Path(gen.__file__).resolve().is_relative_to(R/'tools')
v='312' if sys.version_info[:2]==(3,12) else '314';assert sys.version_info[:3] in ((3,12,16),(3,14,4))
pairs={**json.loads(MAP5.read_bytes()),**json.loads(MAP6.read_bytes())['selections']}
args={}
for key,p in pairs.items():
    m=Path(p['manifest']);assert sha(m.read_bytes())==p['manifest_sha256']
    args[key+'_manifest']=m;args[key+'_manifest_sha256']=p['manifest_sha256']
old=read(PRIOR/f'actual{v}/original-legacy-receipts.json.gz');oldcanon=read(PRIOR/f'actual{v}/canonical-receipt.json.gz');prior_parse=read(STAGEB/f'actual{v}/REPORT.json.gz');prior_stmt=read(STAGEST/f'actual{v}/REPORT.json.gz')
assert sha(gzip.decompress((PRIOR/f'actual{v}/original-legacy-receipts.json.gz').read_bytes()))==('ebb16741b6111f871271b7ac2ac28a319e7ba39a7724de3890754401d4a7be83' if v=='312' else 'd40bd7855f12f4eebb68cb7f777b681a823162895360f09c4ed49256f525be89')
calls=[];original_compile=builtins.compile
def forbidden(*a,**kw):
    calls.append('prohibited hosted parser/tokenizer');raise AssertionError(calls[-1])
def compile_guard(source,filename,mode,flags=0,*a,**kw):
    if flags & ast.PyCF_ONLY_AST: return forbidden()
    return original_compile(source,filename,mode,flags,*a,**kw)
# Warm solely the known source-generation substitutions, package modules and ctypes loader.
# Source selection still recomputes raw source and all eleven actual native owners fresh.
with patch.object(ast,'parse',forbidden),patch.object(tokenize,'tokenize',forbidden),patch.object(tokenize,'generate_tokens',forbidden),patch.object(builtins,'compile',compile_guard),patch('hepta.hia_author_canonical_ast.canonical',forbidden):
    result=gen.document_native_original_author_source(**args)
assert calls==[]
folded,names,tr,mr,er,lr,fr,cr,receipt=result
for key,value in [('native_totality',tr),('native_memo',mr),('native_expression',er),('native_liveness',lr),('native_forwarding',fr),('native_fold',cr)]:
    assert json.loads(pack(value))==old[key],key
assert tr['raw_author_core_sha256']=='d6cd67d02c481798f941c586a643486b2bb28f38ee574dd1f1b173ed0ed1f463'
assert sha(render_assembly(folded).encode())=='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35'
assert receipt['parse']['expressions']==prior_parse['actual_expression_records'][:2782]
for rr,ss in zip(receipt['parse']['statements'],prior_stmt['actual_positive_records'][:126],strict=True):
    assert rr=={k:ss[k] for k in rr}
assert receipt['canonical_module_chunks']==prior_parse['actual_full_module_serializer_chunks']
assert receipt['canonical_module_sha256']==oldcanon['canonical_module_sha256']
events=receipt['canonical_expression_events'];assert len(events)==er['actual_events']==4068 and len(oldcanon['canonical_event_ledger'])==4218
# Exact original synthetic observer corpus, deliberately separate from selected source.
# Independent Python fixture AST creation occurs outside the selected sentinel.
with new._Native('serializer',args['serializer_manifest'],args['serializer_manifest_sha256']) as owner,new._Expression(owner,manifest=args['expression_manifest'],manifest_sha256=args['expression_manifest_sha256']) as engine:
    def sample(s,ts,ss=None):return engine.plan(ast.parse(s,mode='eval').body,[(f'v{i}',t) for i,t in enumerate(ts)],{} if ss is None else ss,'synthetic')
    for token in ('+','-','*','&','|','^','<<','>>','==','!=','<','<=','>','>='):
        for t in ('u8','u16','u32','u64','usize','i8','i16','i32','i64','isize'):sample('a'+token+'b',[t,t])
    for s,ts in [('length(a)',['readbuf']),('byte(a,b)',['readbuf','u32']),('store(a,b,c)',['mutbuf','u32','u64']),('load_word(a,b)',['readbuf','usize']),('store_word(a,b,c)',['mutbuf','u64','u32']),('fill_range(a,b,c,d)',['mutbuf','u64','u64','u64']),('choose(a,b,c)',['bool','u64','u64'])]:sample(s,ts)
    sample('callee(a,b,c)',['u32','readbuf','u64'],{'callee':(['u64','readbuf','u8'],'u32')});sample('a()',[],{'a':([],'u64')});sample('f('+','.join(['a']*16)+')',['u64']*16,{'f':(['u64']*16,'u64')})
synthetic=engine.receipt();assert json.loads(pack(synthetic))==old['native_expression_synthetic'] and len(engine.native_records)==150
combined=events+[dict(r,coordinate=r['coordinate']+len(events)) for r in engine.native_records]
for a,b in zip(combined,oldcanon['canonical_event_ledger'],strict=True):
    for k in ('scope','coordinate','canonical_ast_sha256','canonical_ast_bytes'):assert a[k]==b[k],(k,a,b)
# Actual raw prior parser fixture and refusal controls, unchanged input/capacity/workspace.
parser_negative=[];parser_positive=[]
with new._Native('parser',args['parser_manifest'],args['parser_manifest_sha256']) as owner:
    for r in prior_parse['actual_expression_records'][2782:]:
        raw=owner.call(bytes.fromhex(r['packet_hex']),65536);assert raw.hex()==r['actual_output_hex'];parser_positive.append({'label':r['label'],'actual_output_sha256':sha(raw)})
    for r in prior_parse['actual_raw_refusals']:
        p=bytes.fromhex(r['packet_hex']);status,out,work=new._invoke(owner.owner,owner.image,p,r['capacity'],r['workspace']);assert status==r['status']==0xfffffffd and sha(out)==r['output_sha256'] and sha(work)==r['workspace_sha256'] and out==b'\xa5'*r['capacity'] and work==b'\x6b'*r['workspace'];parser_negative.append({'label':r['label'],'status':status,'packet_sha256':sha(p),'output_sha256':sha(out),'workspace_sha256':sha(work)})
assert len(parser_positive)==22 and len(parser_negative)==40
# Independent reference only after selected actual path; same exact ordinary author source.
source=gen.source_program(byte_word_io=False);ref=ast.parse(source)
assert sha(canonical(ref)[0])==receipt['canonical_module_sha256'] and gen.document()[0]==folded
neg=[]
def reject(label,fn):
    with patch.object(new._Native,'__enter__',forbidden):
        try:fn()
        except (ValueError,TypeError,OSError,KeyError) as e:neg.append({'label':label,'error':type(e).__name__})
        else:raise AssertionError(label)
reject('source-mutation',lambda:new.document_original_source(gen,source=source.encode()+b' ',**args))
for k in ('lexer','header','statement','parser','serializer'):
    bad={**args,k+'_manifest_sha256':'0'*64};reject(k+'-manifest-digest',lambda:new.document_original_source(gen,source=source.encode(),**bad))
assert calls==[]
report={'status':'PASS_NATIVE_ORIGINAL_AUTHOR_SOURCE_API','sentinel_calls':calls,'prior_parse_exact':True,'prior_statement_exact':True,'prior_canonical_exact':True,'legacy_per_runtime_exact':True,'author_sha256':sha(render_assembly(folded).encode()),'raw_core_sha256':tr['raw_author_core_sha256'],'actual_receipt':receipt,'actual_legacy':{'native_totality':tr,'native_memo':mr,'native_expression':er,'native_liveness':lr,'native_forwarding':fr,'native_fold':cr},'negative_pins':neg,'actual_synthetic_expression_legacy':synthetic,'actual_synthetic_canonical_records':engine.native_records,'actual_parser_positive_controls':parser_positive,'actual_parser_raw_refusals':parser_negative}
raw=pack(report)
(OUT/'REPORT.json.gz').write_bytes(gzip.compress(raw,mtime=0))
(OUT/'runtime.json').write_text(json.dumps({'python':sys.version,'actual_package_origin':str(Path(new.__file__).resolve()),'actual_generator_origin':str(Path(gen.__file__).resolve()),'raw_sha256':sha(raw),'compressed_sha256':sha((OUT/'REPORT.json.gz').read_bytes()),'raw_bytes':len(raw)},sort_keys=True,indent=2)+'\n')
print('PASS',v,'raw',sha(raw),'native calls',receipt['native_images'],'controls',len(neg),flush=True)
