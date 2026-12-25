import ast,builtins,gzip,hashlib,json,sys,tokenize
from pathlib import Path
from unittest.mock import patch
W=Path(__file__).resolve().parent;ROOT=W.parent;R=ROOT/'hia-wave22-author-layout-branch-joint/source';sys.path[:0]=[str(W),str(R)]
from tools import generate_hia_selfhost as gen
from project_header_table import project
sha=lambda b:hashlib.sha256(b).hexdigest();source=gen.source_program(byte_word_io=False).encode('ascii');expected=ast.parse(source).body;names=gen._source_function_names(expected);sigs={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in expected};old_calls=[];original_compile=builtins.compile
def forbidden(*a,**kw):old_calls.append('hosted parser or function inventory');raise AssertionError(old_calls[-1])
def compile_guard(source,filename,mode,flags=0,*a,**kw):
 if flags&ast.PyCF_ONLY_AST:return forbidden()
 return original_compile(source,filename,mode,flags,*a,**kw)
rows=[];controls=[];first=None
for v in ('312','314'):
 L=ROOT/f'hia-wave20-native-author-lexer-prep/actual{v}/actual-original-token-ledger.bin.gz';H=ROOT/f'hia-wave21-native-author-module-structure-prep/actual{v}/actual-module-plan.bin.gz';lex=gzip.decompress(L.read_bytes());header=gzip.decompress(H.read_bytes())
 with patch.object(ast,'parse',forbidden),patch.object(tokenize,'tokenize',forbidden),patch.object(tokenize,'generate_tokens',forbidden),patch.object(builtins,'compile',compile_guard),patch.object(gen,'_source_function_names',forbidden):
  got=project(source,lex,header)
 assert got[0]==names and got[1]==sigs and len(got[2])==126 and old_calls==[]
 for row,n in zip(got[2],expected,strict=True):
  assert row['name']==n.name and row['return_type']==n.returns.id and row['param_names_types']==[(a.arg,a.annotation.id) for a in n.args.args]
 if first is not None:assert first==got
 first=got;rows.append({'native_lexer_sha256':sha(lex),'native_header_sha256':sha(header),'native_lexer_gzip_sha256':sha(L.read_bytes()),'native_header_gzip_sha256':sha(H.read_bytes()),'historical_capture_runtime':v})
 for label,args in [('source-one-bit',(source[:-1]+bytes([source[-1]^1]),lex,header)),('lex-one-bit',(source,lex[:-1]+bytes([lex[-1]^1]),header)),('header-one-bit',(source,lex,header[:-1]+bytes([header[-1]^1]))),('header-truncated',(source,lex,header[:-8])),('mutable-header',(source,lex,bytearray(header)))]:
  try:project(*args)
  except ValueError as e:controls.append({'runtime_capture':v,'label':label,'refusal':str(e)})
  else:raise AssertionError(label)
report={'status':'PASS_MECHANICAL_ORIGINAL_NATIVE_HEADER_FUNCTION_TABLE','current_source_tree':'e775f505b3db211c1ba75d929a3b7ac588cb14b4','current_source_support_sha256':sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()),'current_author_generator_sha256':sha(Path(gen.__file__).read_bytes()),'original_source_sha256':sha(source),'independent_captures':rows,'result_rows':first[2],'function_count':len(names),'total_parameters':sum(len(x[0]) for x in sigs.values()),'native_owner_new_execution_claimed':False,'native_header_actual_prior_bytes_only':True,'mechanical_host_projection':True,'hosted_fallback_sentinel_calls':old_calls,'negative_controls':controls,'default_changed':False,'matching_current_cold':False}
b=json.dumps(report,sort_keys=True,separators=(',',':')).encode();(W/'REPORT.json.gz').write_bytes(gzip.compress(b,mtime=0));print('PASS',len(names),report['total_parameters'],sha(b),len(controls))
