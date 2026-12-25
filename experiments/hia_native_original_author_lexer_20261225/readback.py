"""Independent exact original source and native lexical binary readback, no native execution."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import gzip,hashlib,io,json,struct,sys,tokenize,token
from pathlib import Path
from collections import Counter
D=Path(sys.argv[1]);sha=lambda b:hashlib.sha256(b).hexdigest();f=[(D/f'author-{v}.source').read_bytes() for v in (312,314)];assert f[0]==f[1] and sha(f[0])=='42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71';data=f[0];p=[D/'actual312',D/'actual314'];raw=[gzip.decompress((x/'REPORT.json.gz').read_bytes()) for x in p];assert raw[0]==raw[1] and sha(raw[0])=='b61e19b4f38ac5e3ed631adb1197ee096658f66d4a6fe8be6bd8691684f08084';r=json.loads(raw[0]);ledgers=[gzip.decompress((x/'actual-original-token-ledger.bin.gz').read_bytes()) for x in p];assert ledgers[0]==ledgers[1] and sha(ledgers[0])=='66b7fe2a0f2947f85d86967208260360882a6a81c53f1f8756f453ca9dd2be5e';L=ledgers[0];m,n,size,row,*z=struct.unpack_from('<8Q',L);assert m==int.from_bytes(b'HIALEX01','little') and n==32495 and size==109674 and row==32 and not any(z) and len(L)==64+32*n==1039904
# Independent explicit token vocabulary and original line-offset calculation.
names=(None,'NAME','NUMBER','OP','NEWLINE','INDENT','DEDENT','NL','COMMENT','ENDMARKER','ENCODING');keywords=(None,'def','return','if','else','while','and','or','True','False');ops=(None,'(',')',':',',','=','+','-','*','&','|','^','<','>','->','==','!=','<=','>=','<<','>>');starts=[0]+[i+1 for i,v in enumerate(data) if v==10];toks=list(tokenize.tokenize(io.BytesIO(data).readline));assert len(toks)==n;counts=Counter();keywords_count=Counter();ops_count=Counter();hexc=0;numeric_max=0;depth=0;max_indent=0;paren=0;max_paren=0
for i,t in enumerate(toks):
 a,b,c,v=struct.unpack_from('<4Q',L,64+32*i);kind=a&255;sub=a>>8;start=b&0xffffffff;end=b>>32;l=c&65535;col=(c>>16)&65535;el=(c>>32)&65535;ec=c>>48;name=names[kind];assert name==token.tok_name[t.type] and (l,col)==t.start and (el,ec)==t.end
 if name=='ENCODING':assert (start,end,l,col,el,ec)==(0,0,0,0,0,0) and t.string=='utf-8'
 else:assert start==starts[l-1]+col and end==starts[el-1]+ec and data[start:end].decode('ascii')==t.string
 if name=='NAME':assert sub==(keywords.index(t.string) if t.string in keywords else 0) and v==0;keywords_count[t.string]+=int(sub!=0)
 elif name=='NUMBER':assert sub==(2 if t.string.startswith('0x') else 1) and v==int(t.string,16 if sub==2 else 10);hexc+=int(sub==2);numeric_max=max(numeric_max,v)
 elif name=='OP':assert ops[sub]==t.string and v==0;ops_count[t.string]+=1;paren+=1 if t.string=='(' else -1 if t.string==')' else 0;assert paren>=0;max_paren=max(paren,max_paren)
 else:assert sub==v==0
 if name=='INDENT':depth+=1;max_indent=max(max_indent,depth)
 if name=='DEDENT':depth-=1;assert depth>=0
 counts[name]+=1
assert depth==paren==0 and hexc==25 and sum(counts.values())==32495
assert r['actual_positive_records'][0]['actual_output_hex']==L.hex() and r['actual_author_output_sha256']==sha(L) and len(r['actual_positive_records'])==12 and len(r['actual_raw_refusals'])==46
for x in r['actual_positive_records']:
 o=bytes.fromhex(x['actual_output_hex']);assert sha(o)==x['native_output_sha256'] and len(o)==x['native_output_bytes'] and sha(b'\x6b'*16)==x['workspace_sha256'] and x['actual_input_output_guards_unchanged']
for x in r['actual_raw_refusals']:
 assert sha(bytes.fromhex(x['input_hex']))==x['input_sha256'] and x['native_status']==0xfffffffd and x['output_sha256']==sha(b'\xa5'*x['capacity']) and x['workspace_sha256']==sha(b'\x6b'*x['workspace']) and x['input_and_guards_unchanged']
b=(D/'built-v2/first.image.bin').read_bytes();assert b==(D/'built-v2/repeat.image.bin').read_bytes() and sha(b)==r['actual_image_sha256'];build=json.loads((D/'built-v2/BUILD.json').read_bytes());assert build['first_receipt']['produced_sha256']==build['repeat_receipt']['produced_sha256']==sha(b) and sha((D/'lexer-v2.hepta').read_bytes())==r['native_lexer_source_sha256']==build['source_sha256']
report={'status':'INDEPENDENT_COMPLETE_NATIVE_AUTHOR_LEXER_READBACK_PASS','source_sha256':sha(data),'source_bytes':len(data),'actual_raw_output_sha256':sha(L),'actual_raw_output_bytes':len(L),'actual_token_records':n,'raw_report_sha256':sha(raw[0]),'both_runtime_raw_exact':True,'token_counts':dict(counts),'hex_literals':hexc,'max_numeric_value':numeric_max,'max_indentation_levels':max_indent,'max_parenthesis_depth':max_paren,'positive_cases':12,'native_raw_no_write_refusals':46,'actual_native_image_sha256':sha(b),'structural_parser_performed':False,'generic_python_admission':False};o=D/'readback.json';o.write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps(report,sort_keys=True));print('receipt_sha256',sha(o.read_bytes()))
