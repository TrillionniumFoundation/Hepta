"""Independent complete binary module/header/body range readback."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,gzip,hashlib,json,struct,sys
from pathlib import Path
D,L=map(Path,sys.argv[1:3]);sha=lambda b:hashlib.sha256(b).hexdigest();ps=[D/'actual312',D/'actual314'];raw=[gzip.decompress((p/'REPORT.json.gz').read_bytes()) for p in ps];assert raw[0]==raw[1] and sha(raw[0])=='656f6f2550983dc4b29bde0ba82c8c5f5e208c94096a7a8802db0da4768eec3e';r=json.loads(raw[0]);ledgers=[gzip.decompress((p/'actual-module-plan.bin.gz').read_bytes()) for p in ps];assert ledgers[0]==ledgers[1] and sha(ledgers[0])=='58b1918130c916d6dd5ddb94a00321865e2e61b90702f678820d0004e636876b';m=ledgers[0];src=(L/'author-312.source').read_bytes();assert src==(L/'author-314.source').read_bytes() and sha(src)=='42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71';lex=gzip.decompress((L/'actual312/actual-original-token-ledger.bin.gz').read_bytes());assert sha(lex)=='66b7fe2a0f2947f85d86967208260360882a6a81c53f1f8756f453ca9dd2be5e';magic,n,size,tn,row,*reserved=struct.unpack_from('<8Q',m);assert magic==int.from_bytes(b'HIAMOD01','little') and n==126 and size==len(src) and tn==32495 and row==384 and not any(reserved) and len(m)==64+384*n
module=ast.parse(src.decode('ascii'));assert len(module.body)==n;starts=[0]+[i+1 for i,v in enumerate(src) if v==10]
def t(i):
 a,b,c,v=struct.unpack_from('<4Q',lex,64+32*i);return a&255,a>>8,b&0xffffffff,b>>32,c&0xffffffff,c>>32,v
def spelling(i):v=t(i);return src[v[2]:v[3]].decode('ascii')
prev=1;args_total=0;max_args=0;max_body_tokens=0;max_function_tokens=0;max_source_bytes=0
for i,node in enumerate(module.body):
 v=struct.unpack_from('<48Q',m,64+384*i);df,name,ret,colon,indent,dedent,first,last,argc,a,b,lp,rp,z1,z2,z3=v[:16];assert not(z1 or z2 or z3) and not any(v[16+argc*2:])
 while t(prev)[0] in (7,8):prev+=1
 assert prev==df and spelling(df)=='def' and spelling(name)==node.name and spelling(ret)==node.returns.id and spelling(colon)==':' and argc==len(node.args.args);assert a==starts[node.lineno-1]+node.col_offset and b==starts[node.end_lineno-1]+node.end_col_offset;assert lp==(node.lineno|node.col_offset<<16) and rp==(node.end_lineno|node.end_col_offset<<16);assert t(df)[2]==a and t(last)[3]==b;assert t(indent)[0]==5 and t(dedent)[0]==6 and df<name<ret<colon<indent<first<=last<dedent
 depth=1;code=[]
 for j in range(indent+1,dedent+1):
  k=t(j)[0];depth+=(k==5)-(k==6);assert depth>=0 and (depth>0 or j==dedent)
  if k<=3:code.append(j)
 assert code[0]==first and code[-1]==last and depth==0
 for j,p in enumerate(node.args.args):
  aidx,tidx=v[16+2*j:18+2*j];assert spelling(aidx)==p.arg and spelling(tidx)==p.annotation.id and t(aidx)[4]==p.lineno|p.col_offset<<16 and t(tidx)[5]==p.end_lineno|p.end_col_offset<<16
 args_total+=argc;max_args=max(max_args,argc);max_body_tokens=max(max_body_tokens,dedent-indent-1);max_function_tokens=max(max_function_tokens,dedent-df+1);max_source_bytes=max(max_source_bytes,b-a);prev=dedent+1
while t(prev)[0] in (7,8):prev+=1
assert prev==tn-1 and t(prev)[0]==9
for x in r['actual_positive_records']:assert sha(bytes.fromhex(x['actual_output_hex']))==x['actual_output_sha256'] and sha(b'\x6b'*16)==x['workspace_sha256'] and x['input_and_guards_unchanged']
for x in r['actual_raw_refusals']:assert sha(bytes.fromhex(x['input_ledger_hex']))==x['input_ledger_sha256'] and x['output_sha256']==sha(b'\xa5'*x['capacity']) and x['workspace_sha256']==sha(b'\x6b'*x['workspace']) and x['status']==0xfffffffd and x['input_and_guards_unchanged']
assert len(r['actual_positive_records'])==9 and len(r['actual_raw_refusals'])==38;im=(D/'built/first.image.bin').read_bytes();assert im==(D/'built/repeat.image.bin').read_bytes() and sha(im)==r['native_module_image_sha256'];build=json.loads((D/'built/BUILD.json').read_bytes());assert build['first_receipt']['produced_sha256']==build['repeat_receipt']['produced_sha256']==sha(im)
report={'status':'INDEPENDENT_FULL_NATIVE_AUTHOR_MODULE_HEADER_STRUCTURE_READBACK_PASS','actual_original_functions':126,'actual_native_ordered_parameters':args_total,'max_actual_arguments':max_args,'max_function_token_records':max_function_tokens,'max_body_token_records':max_body_tokens,'max_original_function_source_bytes':max_source_bytes,'complete_module_token_coverage':True,'actual_original_module_output_bytes':len(m),'actual_original_module_output_sha256':sha(m),'actual_raw_report_sha256':sha(raw[0]),'actual_positive_cases':9,'actual_raw_refusals':38,'actual_native_module_image_sha256':sha(im),'actual_body_statement_expression_ast_not_performed':True};out=D/'readback.json';out.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps(report,sort_keys=True));print('receipt_sha256',sha(out.read_bytes()))
