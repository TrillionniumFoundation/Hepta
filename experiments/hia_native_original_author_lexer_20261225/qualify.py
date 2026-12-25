"""Actual historical native original-author lexer vs independent Python tokenizer."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,gzip,hashlib,io,json,struct,sys,tokenize,token,keyword
from collections import Counter
from pathlib import Path
from lexer_schema import MAGIC,HEADER,ROW,MAX_INPUT,MAX_OUTPUT,MAX_RECORDS,KIND,KEYWORD,OP,read_record
R,IMAGE,SOURCE,FROZEN,OUT=map(lambda p:Path(p).resolve(),sys.argv[1:6]);sys.path.insert(0,str(R));from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_author_cache_native import _invoke
from tools.generate_hia_selfhost import source_program
sha=lambda b:hashlib.sha256(b).hexdigest();pack=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii');assert not OUT.exists();OUT.mkdir();frozen=FROZEN.read_bytes();assert source_program(byte_word_io=False).encode('ascii')==frozen and sha(frozen)=='42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71';image=IMAGE.read_bytes();native_source=SOURCE.read_bytes();owner=NativeHiaJsonImage(image,sha(image));owner._bind_manifest_source(sha(native_source));positives=[];negatives=[]
def reference(data):
 """Independent tokenizer sees actual immutable source, never native output."""
 starts=[0]
 for i,v in enumerate(data):
  if v==10:starts.append(i+1)
 def offset(line,col):return 0 if line==0 else starts[line-1]+col
 ret=[]
 for t in tokenize.tokenize(io.BytesIO(data).readline):
  name=token.tok_name[t.type];kind=KIND[name];sub=0;value=0
  if name=='NAME':
   assert not keyword.iskeyword(t.string) or t.string in KEYWORD,t.string;sub=KEYWORD.get(t.string,0)
  elif name=='NUMBER':sub=2 if t.string.startswith('0x') else 1;value=int(t.string,16 if sub==2 else 10);assert 0<=value<1<<64
  elif name=='OP':sub=OP[t.string]
  l,c=t.start;el,ec=t.end;ret.append({'kind':kind,'subtype':sub,'start':offset(l,c),'end':offset(el,ec),'line':l,'col':c,'end_line':el,'end_col':ec,'numeric':value})
  if name=='ENCODING':assert t.string=='utf-8'
  else:assert data[offset(l,c):offset(el,ec)].decode('ascii')==t.string
 return ret

def positive(label,data,cap=MAX_OUTPUT):
 # Actual native call precedes independent reference analysis. No host decisions fed to native.
 status,out,work=_invoke(owner,image,data,cap,16);assert HEADER<=status<=cap,(label,status,len(data));assert out[status:]==b'\xa5'*(cap-status) and work==b'\x6b'*16
 actual=out[:status];magic,n,size,row,*z=struct.unpack_from('<8Q',actual);assert magic==MAGIC and size==len(data) and row==ROW and not any(z) and len(actual)==HEADER+ROW*n and n<=MAX_RECORDS
 records=[read_record(actual[p:p+ROW]) for p in range(HEADER,len(actual),ROW)];expected=reference(data)
 if records!=expected:
  for i,(x,y) in enumerate(zip(records,expected)):
   if x!=y:raise AssertionError((label,i,x,y,data[max(0,y['start']-20):y['end']+20]))
  raise AssertionError((label,'token count',len(records),len(expected)))
 kinds=Counter(x['kind'] for x in records);rec={'label':label,'input_sha256':sha(data),'input_bytes':len(data),'native_output_sha256':sha(actual),'native_output_bytes':len(actual),'native_token_count':n,'native_kind_counts':dict(kinds),'actual_output_hex':actual.hex(),'independent_tokenizer_record_sha256':sha(pack(expected)),'literal_hex_count':sum(x['kind']==KIND['NUMBER'] and x['subtype']==2 for x in records),'capacity':cap,'workspace_sha256':sha(work),'actual_input_output_guards_unchanged':True};positives.append(rec);return actual

def refuse(label,data,cap=256,work=16):
 status,out,w=_invoke(owner,image,data,cap,work);assert status==0xfffffffd and out==b'\xa5'*cap and w==b'\x6b'*work,(label,status,len(data));negatives.append({'label':label,'input_hex':data.hex(),'input_sha256':sha(data),'capacity':cap,'workspace':work,'native_status':status,'output_sha256':sha(out),'workspace_sha256':sha(w),'input_and_guards_unchanged':True})
try:
 actual=positive('exact_original_frozen_author_module',frozen);assert len(actual)==1039904 and positives[0]['native_token_count']==32495 and positives[0]['literal_hex_count']==25
 cases={
 'nested-layout':b'def f(x:u64) -> u64:\n    if x==0:\n        return 1\n    else:\n        while x>0:\n            x=x-1\n    return x\n',
 'comments-blanks-layout':b'\n# top\ndef f(x:u64) -> u64:\n    # comment\n\n    if x:\n        # nested\n        return x # tail\n    # dedent after comment\n    return 0\n\n',
 'parenthesis-logical-newlines':b'def f(x:u64) -> u64:\n    return (\n  x + (2 *\n            3) # continuation\n        )\n',
 'operator-and-keyword-inventory':b'def f(x:u64,y:u64) -> u64:\n    if x!=y and x<=y or x>=y:\n        x=(x&y)|(x^y)\n        x=x<<1\n        x=x>>1\n    if x<y:\n        x=x+y*y-x\n    if x==0:\n        return 1\n    return x\n',
 'decimal-hex-boundary':b'def f() -> u64:\n    x=18446744073709551615\n    y=0xffffffffffffffff\n    z=0x00\n    return x+y+z\n',
 'eof-multidedent':b'def f() -> u64:\n    if True:\n        if False:\n            return 0\n',
 'ascii-comment':b'# !;"[]\'\n\n',
 'closed-keyword-soft-name':b'def match(x:u64) -> u64:\n    return x\n',
 'name-boundary':b'def f() -> u64:\n    '+b'a'*128+b'=1\n    return 0\n',
 'space-after-token':b'def f() -> u64:   \n    return 0  \n',
 'indent-comment-nonmultiple':b'def f() -> u64:\n  # comment indentation ignored\n    return 0\n',
 }
 for name,raw in cases.items():positive(name,raw,65536)
 valid=b'def f() -> u64:\n    return 0\n'
 for label,raw in [('empty',b''),('missing-trailing-lf',valid[:-1]),('tab',b'def f():\n\treturn 0\n'),('crlf',b'def f():\r\n'),('nonascii',b'# \xc3\xa9\n'),('nul',b'# \0\n'),('unknown-quote',b'x="a"\n'),('unknown-bracket',b'x=[1]\n'),('unknown-dotted',b'x.a\n'),('unknown-semicolon',b'x=1;y=2\n'),('keyword-import',b'import x\n'),('keyword-class',b'class x\n'),('keyword-not',b'not x\n'),('keyword-none',b'None\n'),('float',b'x=1.0\n'),('leading-zero',b'x=01\n'),('numeric-suffix',b'x=1a\n'),('hex-missing-digit',b'x=0x\n'),('hex-nonhex',b'x=0xg\n'),('hex-uppercase-prefix',b'x=0X1\n'),('hex-uppercase-digit',b'x=0xA\n'),('decimal-overflow',b'x=18446744073709551616\n'),('hex-overflow',b'x=0x10000000000000000\n'),('name-over-bound',b'a'*129+b'\n'),('indent-jump',b'def f():\n        return 1\n'),('inconsistent-dedent',b'def f():\n    if True:\n        x=0\n  return x\n'),('unmatched-close',b'x=1)\n'),('unmatched-open',b'x=(1\n'),('paren-over-bound',b'('*129+b'1'+b')'*129+b'\n'),('unsupported-bang',b'x!y\n'),('unsupported-power',b'x**y\n'),('unsupported-plusassign',b'x+=y\n'),('unsupported-shiftassign',b'x<<=y\n'),('unsupported-walrus',b'x:=y\n'),('column-over-bound',b'#'+b'a'*65535+b'\n'),('token-cap',b'x\n'*16400),('input-cap',b' '*MAX_INPUT+b'\n')]:refuse(label,raw)
 for cap in (0,63,64,95,MAX_OUTPUT+1):refuse('output-cap-'+str(cap),valid,cap)
 refuse('actual-original-capacity-short',frozen,len(actual)-1)
 for w in (0,15,65):refuse('workspace-'+str(w),valid,256,w)
finally:owner._mapping.close()
report={'status':'SCOPED_NATIVE_ORIGINAL_AUTHOR_LEXER_ACTUAL_PASS','frozen_author_source_sha256':sha(frozen),'frozen_author_source_bytes':len(frozen),'native_lexer_source_sha256':sha(native_source),'actual_image_sha256':sha(image),'actual_author_token_records':positives[0]['native_token_count'],'actual_author_output_sha256':positives[0]['native_output_sha256'],'actual_positive_cases':len(positives),'actual_negative_cases':len(negatives),'actual_positive_records':positives,'actual_raw_refusals':negatives,'independent_tokenizer_exact':True,'current_cold_admission_inherited':False,'default_changed':False,'generic_python_or_user_program_admission':False,'structural_parser_performed':False};raw=pack(report);(OUT/'REPORT.json.gz').write_bytes(gzip.compress(raw,mtime=0));(OUT/'actual-original-token-ledger.bin.gz').write_bytes(gzip.compress(actual,mtime=0));(OUT/'runtime.json').write_text(json.dumps({'runtime':sys.version,'frozen_source_sha256':sha(frozen),'independent_tokenizer':'tokenize.tokenize','actual_orig_raw_sha256':sha(raw)},sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ('actual_positive_records','actual_raw_refusals')},sort_keys=True));print('raw_report_sha256',sha(raw),'gzip_sha256',sha((OUT/'REPORT.json.gz').read_bytes()))
