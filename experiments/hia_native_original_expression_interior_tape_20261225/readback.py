"""Offline independent original compiler span/table/control evidence readback."""
import ast,gzip,hashlib,json,pathlib,struct,sys
import wire
D,R,COMMON,PREV,COORDS,OLD_SOURCE,OLD_LEX=map(pathlib.Path,sys.argv[1:8]);sys.path.insert(0,str(R))
from hepta.hia_original_author_ast_relay import materialize
from hepta import hia_original_author_expression_frame as ex,hia_original_author_serializer_frame as sw
H=lambda b:hashlib.sha256(b).hexdigest()
pack=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def load(p,sha=None):
 b=p.read_bytes();raw=gzip.decompress(b);assert sha is None or H(raw)==sha
 return json.loads(raw),{'bytes':len(b),'sha256':H(b),'raw_bytes':len(raw),'raw_sha256':H(raw)}
report,ri=load(D/'actual-second/REPORT.json.gz');freeze,fi=load(D/'actual-second/FROZEN-CORPUS.json.gz',report['frozen_corpus_raw_sha256']);decfreeze,di=load(D/'actual-second/FROZEN-DECODER-CONTROLS.json.gz',report['frozen_decoder_controls_raw_sha256'])
runtime=json.loads((D/'actual-second/runtime.json').read_bytes());assert runtime['raw_sha256']==ri['raw_sha256'] and runtime['gzip_sha256']==ri['sha256']
assert report['status']=='PASS_ACTUAL_NATIVE_ORIGINAL_EXPRESSION_DESCRIPTOR_INTERIOR_SPAN_TAPE_DETACHED_EVENT_REPLAY' and report['live_Builder_selection'] is False
assert H((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())==report['source_support_sha256']=='81dadfa04e624305f6553b5e2934b107ec9c8032c27a73f9607d7da860fb5380'
original,_=load(COMMON,'47aa31c788b6ca5d0228b5b3bafea500a731e176752aff8770c233db9a89bc3e');parser=original['actual_parser_canonical_receipt'];roots=parser['parse']['expressions']
prev,_=load(PREV,'7e79cc9e6952c08791ff5c6883357ec92bff21ee868188981d4bc9bdaf13b9d9');previous=prev['actual_rows']
coords_bytes=COORDS.read_bytes();assert H(coords_bytes)=='d97c7d03f4e64b1c366f27f558543b8f6dc92084d5f2d897245f23beb2a08a9b'
coords=json.loads(coords_bytes)['coords'];assert H(pack(coords))=='f62ff8c948f8ca130c84527b9337912c638f237b767ea458c6b077c8ca82dc83'
source=OLD_SOURCE.read_bytes();lex=gzip.decompress(OLD_LEX.read_bytes());assert H(source)==report['source_sha256']=='42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71' and H(lex)=='66b7fe2a0f2947f85d86967208260360882a6a81c53f1f8756f453ca9dd2be5e'
def guards(row,b):
 assert row['guards_input_workspace_tail_exact'] is True and sha_len(b,row['output_capacity'],165)==row['actual_full_output_sha256'] and H(b'\x6b'*row['workspace_capacity'])==row['actual_workspace_sha256']
def sha_len(b,n,c):assert len(b)<=n;return H(b+bytes([c])*(n-len(b)))
rows=report['actual_roots'];assert len(rows)==len(roots)==len(previous)==2782
m={};total=0;maxbytes=0;totaltokens=0;root_chunks=0
for i,(x,a,b,(label,ph))in enumerate(zip(rows,roots,previous,freeze['root_entries'],strict=True)):
 assert x['ordinal']==i and x['label']==a['label']==b['label']==label
 request=bytes.fromhex(a['packet_hex']);result=bytes.fromhex(a['actual_output_hex']);p=wire.frame(request,result,source)
 assert H(p)==ph==x['actual_tape_frame_sha256'] and H(result)==x['fresh_parser_result_sha256']==a['actual_output_sha256']
 raw=bytes.fromhex(x['actual_native_span_tape_hex']);assert H(raw)==x['actual_native_span_tape_sha256'] and len(raw)==x['actual_native_span_tape_bytes']==x['status'];guards(x,raw)
 tape,spans=wire.decode(raw,result);oldraw=bytes.fromhex(b['actual_tape_hex']);assert H(oldraw)==b['actual_tape_sha256'] and raw[struct.unpack_from('<Q',raw,56)[0]:]==oldraw[64:]
 desc=[ex.decode(result[j:j+256])for j in range(64,len(result),256)]
 binding={};root=struct.unpack_from('<Q',result,16)[0];node=materialize(source,lex,desc,root,bindings=binding);byord={binding[id(n)]:n for n in ast.walk(node)if id(n)in binding}
 assert set(byord)==set(range(1,len(desc)+1)) and len(spans)==len(desc)==x['actual_descriptor_nodes']
 assert all(wire.relay((tape,spans),j)==tuple(sw.neutral_ast_tokens(n))for j,n in byord.items())
 assert x['actual_root_serializer_chunks']==a['actual_canonical_serializer_chunks'] and x['actual_root_canonical_sha256']==a['actual_canonical_ast_sha256']
 m[label]=((tape,spans),result,raw);total+=len(spans);maxbytes=max(maxbytes,len(raw));totaltokens+=len(tape);root_chunks+=len(x['actual_root_serializer_chunks'])
assert total==15575 and root_chunks==2784
ev=report['actual_detached_events'];assert len(ev)==len(coords)==len(parser['canonical_expression_events'])==4068
event_chunks=0
for i,(x,c,e)in enumerate(zip(ev,coords,parser['canonical_expression_events'],strict=True)):
 assert x['event_index']==c['event_index']==e['coordinate']==i and (x['root_label'],x['descriptor_ordinal'],x['root_ordinal'])==(c['root_label'],c['descriptor_ordinal'],c['root_ordinal'])
 d,result,raw=m[c['root_label']];ordinal=c['descriptor_ordinal'];assert H(result[64+256*(ordinal-1):64+256*ordinal])==c['raw_descriptor_sha256']
 assert x['native_span_tape_sha256']==H(raw) and x['actual_selected_native_tape_token_count']==len(wire.relay(d,ordinal))
 assert x['actual_before_serializer_chunks']==x['actual_after_serializer_chunks']==e['native_serializer_chunks']==c['original_serializer_chunks'] and x['actual_canonical_sha256']==e['canonical_ast_sha256']==c['original_canonical_sha256']
 assert x['actual_canonical_bytes']==e['canonical_ast_bytes']==c['original_canonical_bytes'];event_chunks+=len(x['actual_before_serializer_chunks'])+len(x['actual_after_serializer_chunks'])
assert event_chunks==8136 and sum(x['descriptor_ordinal']==x['root_ordinal']for x in ev)==2097
ref=report['actual_native_refusals'];assert len(ref)==len(freeze['controls'])==44
for x,c in zip(ref,freeze['controls'],strict=True):
 assert x['label']==c['label'] and x['packet_sha256']==c['packet_sha256']==H(bytes.fromhex(c['packet_hex'])) and x['status']==0xfffffffd and x['output_capacity']==c['capacity'] and x['workspace_capacity']==c['workspace'];guards(x,b'')
pos=report['actual_positive_controls'];assert len(pos)==4
for x in pos:
 i=x['root_ordinal_index'];b=m[roots[i]['label']][2];assert len(b)==x['status'];guards(x,b)
d,fresh,raw=m[decfreeze['root_label']];assert H(raw)==decfreeze['actual_native_span_tape_sha256']
negative=report['actual_detached_decoder_refusals'];assert len(negative)==22
def refuse(fn):
 try:fn()
 except (ValueError,struct.error):return
 raise AssertionError('unexpected offline detached decoder acceptance')
for x,c in zip(negative[:19],decfreeze['cases'],strict=True):
 b=bytes.fromhex(c['raw_hex']);assert x['label']==c['label'] and x['input_sha256']==c['sha256']==H(b) and x['refused'] is True;refuse(lambda:wire.decode(b,fresh))
for x,(label,ordn)in zip(negative[19:21],decfreeze['ordinal_cases'],strict=True):
 assert x['label']==label and x['input_sha256']==H(pack(ordn)) and x['refused'] is True;refuse(lambda:wire.relay(d,ordn))
for x,c in zip(negative[21:],decfreeze['descriptor_cases'],strict=True):
 victim=bytes.fromhex(c['raw_result_hex']);assert x['label']==c['label'] and x['input_sha256']==c['sha256']==H(victim) and x['refused'] is True;refuse(lambda:wire.decode(raw,victim))
built=json.loads((D/'built/BUILD.json').read_bytes());a=(D/'built/first.image.bin').read_bytes();b=(D/'built/repeat.image.bin').read_bytes();assert a==b and H(a)==report['native_image_sha256']==built['actual_image_sha256'] and H((D/'expression-span-tape.hepta').read_bytes())==report['native_source_sha256']==built['source_sha256']
out={'status':'PASS_INDEPENDENT_READBACK_ORIGINAL_EXPRESSION_NATIVE_SPAN_TAPE','report':ri,'frozen_corpus':fi,'decoder_controls':di,'actual_original_roots':len(rows),'actual_native_span_records':total,'actual_native_tape_tokens':totaltokens,'max_actual_native_span_tape_bytes':maxbytes,'actual_root_serializer_chunks':root_chunks,'detached_existing_event_coords':len(ev),'actual_detached_event_serializer_chunks':event_chunks,'actual_native_refusals':len(ref),'actual_positive_cap_controls':len(pos),'actual_detached_decoder_refusals':len(negative),'every_native_span_rechecked_old_AST_tape_exact':True,'every_actual_native_buffer_digest_reconstructed':True,'matching_current_cold':False,'live_Builder_selection':False,'runtime_execution':False,'default_changed':False}
print(json.dumps(out,sort_keys=True,indent=2))
