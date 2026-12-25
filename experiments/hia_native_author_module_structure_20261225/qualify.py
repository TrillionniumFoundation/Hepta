"""Actual native module structure and typed function headers from exact Stage A token output."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,gzip,hashlib,json,struct,sys
from pathlib import Path
from schema import MAGIC,LEX_MAGIC,HEADER,ROW,decode
R,LEXDIR,IMAGE,SOURCE,OUT=map(lambda p:Path(p).resolve(),sys.argv[1:6]);sys.path.insert(0,str(R));from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_author_cache_native import _invoke
from tools.generate_hia_selfhost import source_program
sha=lambda b:hashlib.sha256(b).hexdigest();pack=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii');assert not OUT.exists();OUT.mkdir();v='312' if sys.version_info[:2]==(3,12) else '314';source=(LEXDIR/f'author-{v}.source').read_bytes();assert sha(source)=='42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71' and source_program(byte_word_io=False).encode('ascii')==source;original_ledger=gzip.decompress((LEXDIR/f'actual{v}/actual-original-token-ledger.bin.gz').read_bytes());assert sha(original_ledger)=='66b7fe2a0f2947f85d86967208260360882a6a81c53f1f8756f453ca9dd2be5e';prior=json.loads(gzip.decompress((LEXDIR/f'actual{v}/REPORT.json.gz').read_bytes()));lexer_image=(LEXDIR/'built-v2/first.image.bin').read_bytes();assert sha(lexer_image)=='f5857e74efdb6fe58486c8e24d7a44f47b28bde875f603ca77234cef69d02f03';image=IMAGE.read_bytes();native_source=SOURCE.read_bytes();owner=NativeHiaJsonImage(image,sha(image));owner._bind_manifest_source(sha(native_source));lexer=NativeHiaJsonImage(lexer_image,sha(lexer_image));lexer._bind_manifest_source(sha((LEXDIR/'lexer-v2.hepta').read_bytes()));positives=[];negatives=[]
def token(ledger,i):
 a,b,c,v=struct.unpack_from('<4Q',ledger,64+32*i);return {'kind':a&255,'sub':a>>8,'start':b&0xffffffff,'end':b>>32,'line':c&65535,'col':(c>>16)&65535,'end_line':(c>>32)&65535,'end_col':c>>48,'numeric':v}
def independent(data,ledger,rows):
 """Original CPython AST reference only after actual native module structure emitted."""
 mod=ast.parse(data.decode('ascii'));assert len(mod.body)==len(rows) and all(type(x) is ast.FunctionDef for x in mod.body);starts=[0]+[i+1 for i,c in enumerate(data) if c==10];records=[];tn=struct.unpack_from('<Q',ledger,8)[0];prev=1
 def raw(i):
  t=token(ledger,i);return data[t['start']:t['end']].decode('ascii')
 def pos(i):t=token(ledger,i);return (t['line'],t['col'],t['end_line'],t['end_col'])
 def skip(i):
  while i<tn and token(ledger,i)['kind'] in (7,8):i+=1
  return i
 for n,m in zip(mod.body,rows,strict=True):
  assert not n.decorator_list and not n.type_params and n.type_comment is None and not n.args.posonlyargs and n.args.vararg is None and not n.args.kwonlyargs and not n.args.kw_defaults and n.args.kwarg is None and not n.args.defaults
  assert m['def_token']==skip(prev) and raw(m['def_token'])=='def' and raw(m['name_token'])==n.name and raw(m['return_annotation_token'])==n.returns.id and raw(m['colon_token'])==':'
  assert m['source_start']==starts[n.lineno-1]+n.col_offset and m['source_end']==starts[n.end_lineno-1]+n.end_col_offset and m['start_position']==n.lineno+(n.col_offset<<16) and m['end_position']==n.end_lineno+(n.end_col_offset<<16)
  assert pos(m['def_token'])[:2]==(n.lineno,n.col_offset) and pos(m['last_code_token'])[2:]==(n.end_lineno,n.end_col_offset) and token(ledger,m['body_indent_token'])['kind']==5 and token(ledger,m['body_dedent_token'])['kind']==6 and m['body_indent_token']<m['first_code_token']<=m['last_code_token']<m['body_dedent_token'];assert m['parameter_count']==len(n.args.args)
  params=[]
  for a,p in zip(n.args.args,m['parameters'],strict=True):
   assert raw(p['name_token'])==a.arg and raw(p['annotation_token'])==a.annotation.id and pos(p['name_token'])[:2]==(a.lineno,a.col_offset) and pos(p['annotation_token'])==(a.annotation.lineno,a.annotation.col_offset,a.annotation.end_lineno,a.annotation.end_col_offset) and pos(p['annotation_token'])[2:]==(a.end_lineno,a.end_col_offset);params.append({'name':a.arg,'annotation':a.annotation.id,'name_position':pos(p['name_token']),'annotation_position':pos(p['annotation_token'])})
  depth=1;code=[]
  for i in range(m['body_indent_token']+1,m['body_dedent_token']+1):
   k=token(ledger,i)['kind'];depth+=int(k==5)-int(k==6);assert depth>=0 and (depth>0 or i==m['body_dedent_token'])
   if k in (1,2,3):code.append(i)
  assert depth==0 and code[0]==m['first_code_token'] and code[-1]==m['last_code_token'] and not any(token(ledger,i)['sub']==1 and token(ledger,i)['kind']==1 for i in code)
  assert pos(code[0])[:2]==(n.body[0].lineno,n.body[0].col_offset);prev=m['body_dedent_token']+1;records.append({'function':n.name,'returns':n.returns.id,'parameters':params,'source_position':[n.lineno,n.col_offset,n.end_lineno,n.end_col_offset],'native_header_body_range':m})
 assert skip(prev)==tn-1;return records

def positive(label,data,ledger,cap=1048576):
 status,out,work=_invoke(owner,image,ledger,cap,16);assert HEADER<=status<=cap,(label,status);assert out[status:]==b'\xa5'*(cap-status) and work==b'\x6b'*16;actual=out[:status];magic,n,size,tn,row,*z=struct.unpack_from('<8Q',actual);assert magic==MAGIC and size==len(data) and tn==struct.unpack_from('<Q',ledger,8)[0] and row==ROW and not any(z) and len(actual)==HEADER+ROW*n and 1<=n<=128;rows=[decode(actual[p:p+ROW]) for p in range(HEADER,len(actual),ROW)];records=independent(data,ledger,rows);positives.append({'label':label,'source_sha256':sha(data),'actual_input_ledger_sha256':sha(ledger),'actual_output_sha256':sha(actual),'actual_output_hex':actual.hex(),'actual_functions':n,'independent_header_records':records,'capacity':cap,'workspace_sha256':sha(work),'input_and_guards_unchanged':True});return actual

def lex(data):
 status,out,w=_invoke(lexer,lexer_image,data,1048576,16);assert 64<=status<=1048576 and out[status:]==b'\xa5'*(1048576-status) and w==b'\x6b'*16;return out[:status]
def refuse(label,ledger,cap=4096,work=16):
 status,out,w=_invoke(owner,image,ledger,cap,work);assert status==0xfffffffd and out==b'\xa5'*cap and w==b'\x6b'*work,(label,status);negatives.append({'label':label,'input_ledger_hex':ledger.hex(),'input_ledger_sha256':sha(ledger),'capacity':cap,'workspace':work,'status':status,'output_sha256':sha(out),'workspace_sha256':sha(w),'input_and_guards_unchanged':True})
try:
 actual=positive('complete_native_frozen_author_module',source,original_ledger);assert positives[0]['actual_functions']==126
 cases={'nested-layout':b'def f(x:u64) -> u64:\n    if x==0:\n        return 1\n    else:\n        while x>0:\n            x=x-1\n    return x\n','comments-blanks-layout':b'\n# top\ndef f(x:u64) -> u64:\n    # comment\n\n    if x:\n        # nested\n        return x # tail\n    # dedent after comment\n    return 0\n\n','parenthesis-logical-newlines':b'def f(x:u64) -> u64:\n    return (\n  x + (2 *\n            3) # continuation\n        )\n','closed-keyword-soft-name':b'def match(x:u64) -> u64:\n    return x\n','eof-multidedent':b'def f() -> u64:\n    if True:\n        if False:\n            return 0\n','multiline-header':b'def f(\n    a:u64,\n    b:bool\n) -> u64:\n    return a\n','two-functions':b'def a() -> u64:\n    return 1\n\n# between\ndef b(x:u64) -> u64:\n    return x\n','max-args':('def f('+','.join('a'+str(i)+':u64' for i in range(16))+') -> u64:\n    return a0\n').encode()}
 for name,data in cases.items():positive(name,data,lex(data),65536)
 valid=lex(b'def f(x:u64) -> u64:\n    return x\n');
 def mutate(b,word,value):q=bytearray(b);struct.pack_into('<Q',q,8*word,value);return bytes(q)
 for name,word,value in [('magic',0,0),('count-low',1,1),('count-high',1,32767),('source-size-zero',2,0),('source-size-high',2,1048577),('row-size',3,31),('reserved',4,1),('encoding-kind',8,1),('encoding-position',10,1),('token-kind-zero',12,0),('token-subtype-high',12,1+256*10),('token-numeric-on-name',15,1),('token-span-overflow',13,(1<<63)),('token-col-mismatch',14,0)]:refuse(name,mutate(valid,word,value))
 for name,data in [('missing-return-annotation',b'def f(x:u64):\n    return x\n'),('missing-param-annotation',b'def f(x) -> u64:\n    return x\n'),('trailing-comma',b'def f(x:u64,) -> u64:\n    return x\n'),('default-arg',b'def f(x:u64=1) -> u64:\n    return x\n'),('nested-def',b'def f() -> u64:\n    def g() -> u64:\n        return 1\n    return 0\n'),('top-level-assignment',b'x=1\n'),('empty-comment-module',b'# comment\n'),('top-level-expression',b'f()\n'),('non-name-return-annotation',b'def f() -> 1:\n    return 0\n'),('too-many-params',('def f('+','.join('a'+str(i)+':u64' for i in range(17))+') -> u64:\n    return a0\n').encode()),('no-indent',b'def f() -> u64:\nreturn 0\n'),('function-name-keyword',b'def if() -> u64:\n    return 0\n')]:refuse(name,lex(data))
 refuse('truncated',valid[:-1]);refuse('trailing',valid+b'\0');refuse('input-cap',valid+b'\0'*1048576);refuse('complete-original-capacity-short',original_ledger,len(actual)-1)
 for c in (0,63,64,447,1048577):refuse('capacity-'+str(c),valid,c)
 for w in (0,15,65):refuse('workspace-'+str(w),valid,4096,w)
finally:owner._mapping.close();lexer._mapping.close()
report={'status':'SCOPED_NATIVE_AUTHOR_MODULE_HEADER_STRUCTURE_ACTUAL_PASS','original_source_sha256':sha(source),'actual_original_lexer_ledger_sha256':sha(original_ledger),'native_module_source_sha256':sha(native_source),'native_module_image_sha256':sha(image),'actual_original_functions':126,'actual_original_output_sha256':sha(actual),'actual_positive_cases':len(positives),'actual_negative_cases':len(negatives),'actual_positive_records':positives,'actual_raw_refusals':negatives,'independent_ast_header_body_spans_exact':True,'statement_expression_body_ast_performed':False,'generic_python_admission':False,'current_cold_admission_inherited':False,'default_changed':False};raw=pack(report);(OUT/'REPORT.json.gz').write_bytes(gzip.compress(raw,mtime=0));(OUT/'actual-module-plan.bin.gz').write_bytes(gzip.compress(actual,mtime=0));(OUT/'runtime.json').write_text(json.dumps({'runtime':sys.version,'actual_raw_sha256':sha(raw),'stage_a_source_ledger_exact':True},sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ('actual_positive_records','actual_raw_refusals')},sort_keys=True));print('raw_sha256',sha(raw),'gzip_sha256',sha((OUT/'REPORT.json.gz').read_bytes()))
