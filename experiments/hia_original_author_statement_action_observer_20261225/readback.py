import gzip,hashlib,json,struct
from pathlib import Path
from collections import Counter,defaultdict
d=Path(__file__).parent;w=d.parent;sha=lambda b:hashlib.sha256(b).hexdigest();pack=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
p=d/'actual312/REPORT.json.gz';raw=gzip.decompress(p.read_bytes());r=json.loads(raw);s=json.loads((d/'actual312/summary.json').read_text());assert sha(raw)==s['raw_sha256'] and sha(p.read_bytes())==s['gzip_sha256']
priorp=w/'hia-wave25-original-author-layout-compose-prep/actual-overlay312/REPORT.json.gz';priorraw=gzip.decompress(priorp.read_bytes());prior=json.loads(priorraw);assert sha(priorraw)==r['native_layout_prior_sha256']
assert r['native_expression_rows_by_statement']==prior['actual_parser_canonical_receipt']['parse']['expressions']
flags=bytes.fromhex(r['native_totality']['flags_hex']);assert sha(flags)==r['native_totality']['flags_sha256'];q=r['actual_global_totality_queries'];v=r['actual_visits'];assert len(q)==332 and len(v)==2700
refs={};nodes=defaultdict(int);expr_bytes=defaultdict(int)
for x in r['native_expr_bindings']:
 k=(x['function'],x['statement_row'],x['node']);assert k not in refs and flags[x['totality_node']-1]==x['actual_native_flag'];refs[k]=x;nodes[x['function']]+=1
assert len(refs)==15575
for x in r['native_expression_rows_by_statement']:
 _,f,i=x['label'].split(':');expr_bytes[f]+=len(bytes.fromhex(x['actual_output_hex']))
for i,x in enumerate(q):
 assert x['coordinate']==i and x['expression_total']==(flags[x['node']-1]==1)
 ref=x['expression_ref'];assert refs[(ref['function'],ref['statement_row'],ref['node'])]==ref
 assert x['classifier_direct_statement_query']==('statement_coordinate' in x)
 if x['classifier_direct_statement_query']:assert i in v[x['statement_coordinate']]['classifier_queries']
assert [{'node':q['node'],'expression_total':q['expression_total']} for q in q]==prior['actual_legacy_seven']['totality_receipt']['selected_builder_expression_queries']
kinds={'ASSIGN':1,'EXPR':3,'RETURN':2,'IF_ASSIGN_SELECT':4,'IF_BRANCH':4,'IF_GUARD_HELPER':4,'IF_RETURN_SELECT':4,'WHILE':5}
unique=set();counts=Counter();subset=[];nwhile=0;backedge=0;max_env=0;max_suite=0
for i,x in enumerate(v):
 assert x['coordinate']==i;ref=x['statement_ref'];key=(ref['function'],ref['row']);assert key not in unique;unique.add(key)
 st=bytes.fromhex(r['native_statement_rows_by_function'][ref['function']]);row=st[64+128*(ref['row']-1):64+128*ref['row']];assert row.hex()==ref['row_hex'] and x['current_suite_rows'][x['suite_index']]==ref['row']
 a=x['action'];counts[a]+=1
 assert x['before']['terminated']==(a=='STOP')
 if a!='STOP':assert struct.unpack_from('<Q',row)[0]==kinds[a]
 for j in x['classifier_queries']:assert q[j]['statement_coordinate']==i;subset.append(j)
 for field in ('before','after'):
  e=x[field]['ordered_env'];assert len(set(z[0] for z in e))==len(e);max_env=max(max_env,len(e))
 max_suite=max(max_suite,len(x['current_suite_rows']))
 if a=='WHILE':
  nwhile+=1;y=x['while_continuation'];assert y['actual_selected_backedge']==(not y['state']['terminated']);backedge+=y['actual_selected_backedge']
assert dict(sorted(counts.items()))==s['action_counts'] and len(subset)==len(set(subset))==70 and nwhile==68
assert r['original_raw_core_sha256']==prior['original_raw_core_sha256'] and r['original_final_core_sha256']==prior['original_final_core_sha256'] and r['original_author_sha256']==prior['original_final_author_sha256']
report={'status':'PASS_INDEPENDENT_ORIGINAL_STATEMENT_ACTION_READBACK','actual_unique_visits':len(unique),'action_counts':dict(sorted(counts.items())),'global_queries':len(q),'classifier_queries':len(subset),'nonclassifier_queries':len(q)-len(subset),'actual_classifier_queries_by_action':dict(sorted(Counter(v[q[j]['statement_coordinate']]['action'] for j in subset).items())),'actual_while_continuations':nwhile,'actual_while_backedges':backedge,'actual_max_ordered_env':max_env,'actual_max_suite_size':max_suite,'actual_max_native_expression_nodes_per_function':max(nodes.values()),'actual_max_native_expression_output_bytes_per_function':max(expr_bytes.values()),'actual_max_native_statement_output_bytes_per_function':max(len(bytes.fromhex(x)) for x in r['native_statement_rows_by_function'].values()),'actual_native_expression_bindings':len(refs),'raw_sha256':sha(raw),'gzip_sha256':sha(p.read_bytes()),'native_classifier_implemented':False}
print(json.dumps(report,sort_keys=True,indent=2))
