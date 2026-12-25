"""Independent raw per-function packet/control topology and complete expression-range readback."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,gzip,hashlib,json,struct,sys
from pathlib import Path
from collections import Counter
D,L,M=map(Path,sys.argv[1:4]);sha=lambda b:hashlib.sha256(b).hexdigest();raw=[gzip.decompress((D/f'actual{v}/REPORT.json.gz').read_bytes()) for v in (312,314)];assert raw[0]==raw[1] and sha(raw[0])=='d59af50c3e4654aaee0650ffe831d38ec5038a8f42ee00ad4d31ed4bd39964d5';r=json.loads(raw[0]);src=(L/'author-312.source').read_bytes();lex=gzip.decompress((L/'actual312/actual-original-token-ledger.bin.gz').read_bytes());mod=gzip.decompress((M/'actual312/actual-module-plan.bin.gz').read_bytes());assert sha(src)==r['original_source_sha256'] and sha(lex)==r['original_lex_ledger_sha256'] and sha(mod)==r['original_module_plan_sha256'];module=ast.parse(src.decode('ascii'));assert len(module.body)==126
kinds=Counter();max_stmt=0;max_expr_tokens=0;max_expr_source_bytes=0;max_depth=0;total_code_tokens=0;total_packet_bytes=0;total_output_bytes=0;total_expr=0;total_stmts=0

def t(i):a,b,c,v=struct.unpack_from('<4Q',lex,64+32*i);return a&255,a>>8,b&0xffffffff,b>>32,c&0xffffffff,c>>32,v
for fidx,(f,case) in enumerate(zip(module.body,r['actual_positive_records'][:126],strict=True)):
 mid=struct.unpack_from('<48Q',mod,64+384*fidx);start,end=mid[4],mid[5];packet=bytes.fromhex(case['packet_hex']);out=bytes.fromhex(case['actual_output_hex']);magic,n,base,size,*reserved=struct.unpack_from('<8Q',packet);assert magic==int.from_bytes(b'HIASTM01','little') and n==end-start+1 and base==start and size==len(src) and not any(reserved) and packet[64:]==lex[64+32*start:64+32*(end+1)];h,count,tn,b,row,*z=struct.unpack_from('<8Q',out);assert h==magic and tn==n and b==base and row==128 and not any(z) and len(out)==64+128*count and sha(packet)==case['packet_sha256'] and sha(out)==case['actual_output_sha256']
 expected=[]
 def visit(body,parent=0,branch=0,depth=0):
  for stmt in body:
   k={ast.Assign:1,ast.Return:2,ast.Expr:3,ast.If:4,ast.While:5}[type(stmt)];owner=len(expected)+1;expected.append((k,stmt,parent,branch,depth,0))
   if k==4:
    visit(stmt.body,owner,1,depth+1)
    if stmt.orelse:expected.append((6,stmt,parent,branch,depth,owner));visit(stmt.orelse,owner,2,depth+1)
   if k==5:assert not stmt.orelse;visit(stmt.body,owner,3,depth+1)
 visit(f.body);assert count==len(expected)==case['actual_stmt_records'];seen=set();all_code={i for i in range(start+1,end) if t(i)[0] in (1,2,3)}
 for i,(k,stmt,parent,branch,depth,attach) in enumerate(expected):
  a=struct.unpack_from('<16Q',out,64+128*i);kind,st,en,x,y,target,nl,po,br,d,elseid,sa,sb,lp,rp,z=a;assert (kind,po,br,d,elseid)==(k,parent,branch,depth,attach) and z==0 and sa==t(st)[2] and sb==t(en)[3] and lp==t(st)[4] and rp==t(en)[5] and t(nl)[0]==4;assert all(j not in seen for j in range(st,en+1) if t(j)[0]<=3);seen.update(j for j in range(st,en+1) if t(j)[0]<=3)
  if k!=6:
   exp=stmt.value if k<=3 else stmt.test;segment=src[t(x)[2]:t(y)[3]].decode('ascii');assert ast.dump(ast.parse(segment,mode='eval').body,include_attributes=False)==ast.dump(exp,include_attributes=False);total_expr+=1;max_expr_tokens=max(max_expr_tokens,y-x+1);max_expr_source_bytes=max(max_expr_source_bytes,len(segment))
  else:assert x==y==target==0
  max_depth=max(max_depth,d);kinds[k]+=1
 assert seen==all_code;total_code_tokens+=len(seen);max_stmt=max(max_stmt,count);total_stmts+=count;total_packet_bytes+=len(packet);total_output_bytes+=len(out)
assert total_stmts==2851 and total_expr==2782
for c in r['actual_positive_records']:assert sha(bytes.fromhex(c['actual_output_hex']))==c['actual_output_sha256'] and sha(bytes.fromhex(c['packet_hex']))==c['packet_sha256'] and sha(b'\x6b'*16)==c['workspace_sha256']
for c in r['actual_raw_refusals']:assert c['status']==0xfffffffd and sha(bytes.fromhex(c['input_packet_hex']))==c['input_sha256'] and sha(b'\xa5'*c['capacity'])==c['output_sha256'] and sha(b'\x6b'*c['workspace'])==c['workspace_sha256'] and c['input_and_guards_unchanged']
assert len(r['actual_positive_records'])==131 and len(r['actual_raw_refusals'])==36;image=(D/'built/first.image.bin').read_bytes();assert image==(D/'built/repeat.image.bin').read_bytes() and sha(image)==r['native_image_sha256'];build=json.loads((D/'built/BUILD.json').read_bytes());assert build['first_receipt']['produced_sha256']==build['repeat_receipt']['produced_sha256']==sha(image)
result={'status':'INDEPENDENT_NATIVE_AUTHOR_STATEMENT_CONTROL_READBACK_PASS','actual_original_functions':126,'actual_original_statements_and_else_records':total_stmts,'actual_original_expression_ranges':total_expr,'actual_original_statement_kind_counts':dict(kinds),'complete_original_body_code_tokens_covered':total_code_tokens,'max_actual_statement_records_per_function':max_stmt,'max_actual_expression_lexical_tokens':max_expr_tokens,'max_actual_expression_raw_bytes':max_expr_source_bytes,'max_actual_control_depth':max_depth,'actual_original_packet_bytes':total_packet_bytes,'actual_original_output_bytes':total_output_bytes,'actual_raw_report_sha256':sha(raw[0]),'positive_cases':131,'raw_no_write_refusals':36,'native_image_sha256':sha(image),'expression_ast_node_parse_performed':False};p=D/'readback.json';p.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps(result,sort_keys=True));print('receipt_sha256',sha(p.read_bytes()))
