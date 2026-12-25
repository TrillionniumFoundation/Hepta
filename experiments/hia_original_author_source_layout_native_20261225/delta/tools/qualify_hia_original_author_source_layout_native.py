"""Distinct explicit native original-source and eight-owner layout composition, P312 legacy profile."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,builtins,gzip,hashlib,json,sys,tokenize
from pathlib import Path
from unittest.mock import patch
R,P,MAP5,MAP6,JOIN,LAYOUT,PRIOR8,PRIOR_SOURCE,OUT=map(lambda x:Path(x).resolve(),sys.argv[1:10]);O=Path(sys.argv[10]).resolve() if len(sys.argv)==11 else None
assert sys.version_info[:3]==(3,12,16) and not OUT.exists();OUT.mkdir(parents=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
pack=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
read=lambda p:json.loads(gzip.decompress(p.read_bytes()))
sys.path[:0]=[str(P),str(R)]
if O is not None:
    assert R==P
    import hepta,tools
    hepta.__path__.insert(0,str(O/'hepta'));tools.__path__=[str(O/'tools'),*tools.__path__]
import hepta.hia_original_author_source_layout_native as new
from hepta import hia_original_author_source_native as source_owner
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_author_expression_plan_native import SELECTED_AST
from hepta.hia_program import verify_program
from tools import generate_hia_selfhost as gen
assert Path(new.__file__).resolve()==((O or P)/'hepta/hia_original_author_source_layout_native.py').resolve() and Path(gen.__file__).resolve()==((O or R)/'tools/generate_hia_selfhost.py').resolve()
pairs={**json.loads(MAP5.read_bytes()),**json.loads(MAP6.read_bytes())['selections']}
pairs.update(join={'manifest':str(JOIN),'manifest_sha256':sha(JOIN.read_bytes())},layout={'manifest':str(LAYOUT),'manifest_sha256':sha(LAYOUT.read_bytes())})
args={}
for key,p in pairs.items():
    m=Path(p['manifest']);assert sha(m.read_bytes())==p['manifest_sha256'];args[key+'_manifest']=m;args[key+'_manifest_sha256']=p['manifest_sha256']
assert len(pairs)==13
old8=read(PRIOR8);old_source=read(PRIOR_SOURCE)
assert sha(gzip.decompress(PRIOR8.read_bytes()))=='3a1a977dc0a91088e6d34c5982ed10aefcc631adad21de601db2cec0e2576272'
assert sha(gzip.decompress(PRIOR_SOURCE.read_bytes()))=='cf965b40bf55f1c6d5123a0d35818f45fa8ae0d0b04127644f10854009996fa2'
calls=[];original_compile=builtins.compile;original_expr=gen.Builder.expr
def forbidden(*a,**kw):
    calls.append('prohibited hosted author owner');raise AssertionError(calls[-1])
def compile_guard(source,filename,mode,flags=0,*a,**kw):
    if flags & ast.PyCF_ONLY_AST:return forbidden()
    return original_compile(source,filename,mode,flags,*a,**kw)
def original_control(self,e):
    if isinstance(e,SELECTED_AST):return forbidden()
    return original_expr(self,e)
with patch.object(ast,'parse',forbidden),patch.object(tokenize,'tokenize',forbidden),patch.object(tokenize,'generate_tokens',forbidden),patch.object(builtins,'compile',compile_guard),patch('hepta.hia_author_canonical_ast.canonical',forbidden),patch.multiple(gen.Builder,expr=original_control,total_scalar_expression=forbidden,op=forbidden,c=forbidden,_join_if_environment=forbidden,value=forbidden,param=forbidden,fresh=forbidden,jump=forbidden),patch.multiple(gen,total_scalar_functions=forbidden,compact_authoring_cfg=forbidden,fold_authoring_constants=forbidden):
    result=gen.document_native_original_author_source_layout(**args)
assert calls==[]
raw,folded,names,tr,mr,er,jr,lr,fr,cr,layout,receipt=result
receipts=dict(zip(('totality_receipt','memo_receipt','expression_receipt','join_receipts','liveness_receipts','forward_receipt','fold_receipt'),(tr,mr,er,jr,lr,fr,cr),strict=True))
assert all(json.loads(pack(v))==old8[k] for k,v in receipts.items())
assert json.loads(pack(layout))==old8['layout_receipt'] and layout['counts']=={'value':8590,'param':8990,'fresh':1651,'jump':693} and layout['native_calls']==19924 and layout['actual_functions']==126
for k in ('source_sha256','parse','canonical_module_sha256','canonical_module_bytes','canonical_module_chunks','canonical_expression_events','native_images','historical_compiler_sha256'):
    assert receipt[k]==old_source['actual_receipt'][k],k
original_raw,original_names=gen.document(compact=False);assert original_raw==raw and names==original_names and gen.document()[0]==folded
assert verify_program(raw).sha256==old8['actual_raw_core_sha256'] and verify_program(folded).sha256==old8['actual_final_core_sha256'] and sha(render_assembly(folded).encode())==old8['actual_final_assembly_sha256']
neg=[]
with patch.object(source_owner._Native,'__enter__',forbidden):
    for k in pairs:
        try:gen.document_native_original_author_source_layout(**{**args,k+'_manifest_sha256':'0'*64})
        except (ValueError,TypeError,OSError) as e:neg.append({'pin':k,'error':type(e).__name__})
        else:raise AssertionError(k)
assert calls==[] and len(neg)==13
for n,m in sys.modules.items():
    if (n=='hepta' or n.startswith('hepta.')) and hasattr(m,'__file__'):
        assert Path(m.__file__).resolve().is_relative_to(P/'hepta') or (O is not None and n=='hepta.hia_original_author_source_layout_native' and Path(m.__file__).resolve()==O/'hepta/hia_original_author_source_layout_native.py'),n
report={'status':'PASS_DISTINCT_NATIVE_ORIGINAL_SOURCE_LAYOUT_COMPOSITION','actual_parser_canonical_receipt':receipt,'actual_layout_receipt':layout,'actual_legacy_seven':receipts,'negative_pins':neg,'hosted_fallback_sentinel_calls':calls,'original_raw_core_sha256':verify_program(raw).sha256,'original_final_core_sha256':verify_program(folded).sha256,'original_final_author_sha256':sha(render_assembly(folded).encode()),'default_changed':False,'matching_current_cold':False}
b=pack(report);(OUT/'REPORT.json.gz').write_bytes(gzip.compress(b,mtime=0));(OUT/'runtime.json').write_text(json.dumps({'actual_package_origin':str(Path(new.__file__).resolve()),'actual_generator_origin':str(Path(gen.__file__).resolve()),'runtime':sys.version,'overlay_only':O is not None,'raw_sha256':sha(b),'compressed_sha256':sha((OUT/'REPORT.json.gz').read_bytes())},sort_keys=True,indent=2)+'\n');print('PASS',sha(b),'layout',layout['counts'])
