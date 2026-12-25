"""Source-only readback of existing actual W57/W56/old residual receipts."""
import collections,gzip,hashlib,json,pathlib,struct,sys
common,old,w56=map(pathlib.Path,sys.argv[1:4]);H=lambda b:hashlib.sha256(b).hexdigest();pack=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode('ascii')
def read(path,expected):
 b=gzip.decompress(path.read_bytes());assert H(b)==expected;return json.loads(b)
c=read(common,'47aa31c788b6ca5d0228b5b3bafea500a731e176752aff8770c233db9a89bc3e')['actual_parser_canonical_receipt']
r=read(old,'f8a61917cb8f84d035b884983a7444f1d1820c26c8fae5c25fe5ac6b57afe268')
t=read(w56,'7e79cc9e6952c08791ff5c6883357ec92bff21ee868188981d4bc9bdaf13b9d9')
roots=c['parse']['expressions'];bylabel={x['label']:x for x in roots};assert len(bylabel)==2782 and sum(x['native_nodes']for x in roots)==15575
events=c['canonical_expression_events'];visit_order=r['native_plan_visit_order'];assert len(events)==len(visit_order)==4068
coords=[];counts=collections.Counter();bykind=collections.Counter();occ=collections.Counter()
for i,(e,visit) in enumerate(zip(events,visit_order,strict=True)):
 v=r['actual_expression_visits'][visit];ref=v['expression_ref'];label='original:'+ref['function']+':'+str(ref['statement_row']);root=bylabel[label];raw=bytes.fromhex(root['actual_output_hex']);assert H(raw)==root['actual_output_sha256']
 n=ref['node'];assert 1<=n<=root['native_nodes']; d=raw[64+256*(n-1):64+256*n];kind=struct.unpack_from('<Q',d)[0]
 assert kind==ref['kind']in (3,4,6) and v['route']=='NATIVE_SELECTED' and v['native_plan_index']==i==e['coordinate'] and v['function']==ref['function']==e['scope']
 if n==root['native_root_node']:
  counts['root']+=1;assert e['canonical_ast_sha256']==root['actual_canonical_ast_sha256'] and e['canonical_ast_bytes']==root['actual_canonical_ast_bytes'] and e['native_serializer_chunks']==root['actual_canonical_serializer_chunks']
 else:counts['interior']+=1
 bykind[kind]+=1;occ[(label,n)]+=1
 coords.append({'event_index':i,'existing_visit_index':visit,'root_label':label,'descriptor_ordinal':n,'root_ordinal':root['native_root_node'],'raw_descriptor_sha256':H(d),'kind':kind,'original_canonical_sha256':e['canonical_ast_sha256'],'original_canonical_bytes':e['canonical_ast_bytes'],'original_serializer_chunks':e['native_serializer_chunks']})
assert len(occ)==4068 and bykind=={3:884,4:1105,6:2079}
a={'status':'SOURCE_ONLY_READBACK_AUTHENTIC_STAGE_B_EVENT_COORDINATES','actual_original_descriptor_roots':len(roots),'actual_original_descriptor_nodes':15575,'actual_existing_builder_events':len(events),'actual_root_vs_interior':dict(counts),'actual_unique_descriptor_coordinates':len(occ),'actual_events_by_kind':dict(bykind),'actual_one_pass_existing_serializer_chunks':sum(len(x['native_serializer_chunks'])for x in events),'actual_max_existing_builder_canonical_bytes':max(x['canonical_ast_bytes']for x in events),'actual_W56_max_tape_bytes_including_header':max(x['actual_tape_bytes']for x in t['actual_rows']),'actual_max_original_descriptor_nodes':max(x['native_nodes']for x in roots),'event_coords_raw_sha256':H(pack(coords)),'coords':coords,'prior_outputs_are_independent_reference_only':True,'no_native_or_Builder_execution':True}
raw=pack(a);sys.stdout.buffer.write(raw)
