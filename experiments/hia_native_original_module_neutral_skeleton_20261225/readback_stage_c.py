"""Independent offline actual Stage C readback, no compiler or native calls."""
import gzip,hashlib,json,pathlib,struct,sys
H=lambda b:hashlib.sha256(b).hexdigest()
P=pathlib.Path;D=P(sys.argv[1]);ROOT=D.parent
def load(p,sha=None):
 b=p.read_bytes();r=gzip.decompress(b);assert sha is None or H(r)==sha
 return json.loads(r),{'bytes':len(b),'sha256':H(b),'raw_bytes':len(r),'raw_sha256':H(r)}
r,ri=load(D/'actual-first/REPORT.json.gz','6760745ce62f60d199c0f29c51d972dfd919b4280bc486a1ae90efc18e91498f');f,fi=load(D/'actual-first/FROZEN-FRESH-INPUTS.json.gz');de,di=load(D/'actual-first/FROZEN-DETACHED-OUTPUT-REFUSALS.json.gz')
assert r['status']=='PASS_ACTUAL_CLOSED_ORIGINAL_MODULE_NEUTRAL_SKELETON_STANDALONE' and ri['sha256']=='ab246d3746aa39e8b97ed0da5c7bf582ebe0cb68d5cda59bf701fd446e80de0a'
a=json.loads((D/'APPROVED-ACTUAL-PREREG.json').read_bytes());b=json.loads((D/'actual-build/BUILD.json').read_bytes());src=(D/'actual-lowering/topology.hepta').read_bytes();im=(D/'actual-build/first.image.bin').read_bytes();assert im==(D/'actual-build/repeat.image.bin').read_bytes() and H(src)==b['source_sha256']==r['actual_native_source_sha256'] and H(im)==b['actual_image_sha256']==r['actual_native_image_sha256'] and H((D/'actual-build/BUILD.json').read_bytes())==a['actual_two_build_receipt_sha256']
old,_=load(P(a['prior_actual_common_report']),'47aa31c788b6ca5d0228b5b3bafea500a731e176752aff8770c233db9a89bc3e');parse=old['actual_parser_canonical_receipt'];w56,_=load(P(a['prior_actual_root_report']),'7e79cc9e6952c08791ff5c6883357ec92bff21ee868188981d4bc9bdaf13b9d9')
header=gzip.decompress((ROOT/'hia-wave21-native-author-module-structure-prep/actual312/actual-module-plan.bin.gz').read_bytes());lex=gzip.decompress((ROOT/'hia-wave20-native-author-lexer-prep/actual312/actual-original-token-ledger.bin.gz').read_bytes());source=(ROOT/'hia-wave20-native-author-lexer-prep/author-312.source').read_bytes()
assert H(header)=='58b1918130c916d6dd5ddb94a00321865e2e61b90702f678820d0004e636876b' and H(lex)=='66b7fe2a0f2947f85d86967208260360882a6a81c53f1f8756f453ca9dd2be5e' and H(source)==r['source_sha256']
magic=int.from_bytes(b'HIACTP01','little');ext=int.from_bytes(b'HIAEXT01','little');pack=lambda *x:struct.pack('<3Q',*x)
def u(b,p):return struct.unpack_from('<Q',b,p)[0]
def guards(rec,b,p):
 assert rec['input_sha256']==H(p) and rec['input_guards_tail_exact'] is True and rec['status']==(len(b)if b else 0xfffffffd)
 assert H(b+b'\xa5'*(rec['cap']-len(b)))==rec['full_output_sha256'] and H(b'\x6b'*rec['workspace'])==rec['workspace_sha256']
def packet(slot,st=b'',base=0,rows=b'',s=b''):
 return struct.pack('<16Q',magic,1,int(slot!=0),slot,len(header),len(st),base,len(rows)//32,len(rows),len(s),*([0]*6))+header+st+rows+s
def split(raw,role,slot):
 assert len(raw)>=64;mg,v,ro,sl,cnt,n,sp,z=struct.unpack_from('<8Q',raw);assert (mg,v,ro,sl,z)==(magic,1,role,slot,0) and n==len(raw)-64
 p=64;out=[];depth=0;refs=0
 for _ in range(cnt):
  k,x,y=struct.unpack_from('<3Q',raw,p);l=24+(x if k==3 else 0);assert p+l<=len(raw)
  if k in (1,2):assert x==y==0;depth+=1 if k==1 else -1;assert 0<=depth<=512
  elif k==3:assert x<=4096 and y==0
  elif k==4:assert x in (0,1) and (x==0 or y!=0)
  elif k==5:assert x==0 and y in (0,1)
  elif k==6:assert role==1 and x==slot and 1<=y<=512;refs+=1
  elif k==7:assert role==0 and 1<=x<=126 and y==0;refs+=1
  else:raise AssertionError(k)
  out.append((k,x,y,raw[p:p+l]));p+=l
 assert p==len(raw) and refs==sp and depth==0
 return out
def root_tokens(raw):
 assert u(raw,0)==ext and u(raw,8)==1 and u(raw,40)==len(raw)-64
 p=64;tokens=[]
 for _ in range(u(raw,32)):
  k,x,y=struct.unpack_from('<3Q',raw,p);assert k in (1,2,3,4,5);n=24+(x if k==3 else 0);assert p+n<=len(raw);tokens.append(raw[p:p+n]);p+=n
 assert p==len(raw) and tokens[0]==pack(1,0,0) and tokens[-1]==pack(2,0,0)
 return tuple(tokens[2:-1])
def neutral(v):
 if type(v)is str:
  b=v.encode('ascii');yield pack(3,len(b),0)+b
 elif type(v)is list:
  yield pack(1,0,0)
  if len(v)==2 and v[0]=='int':
   yield from neutral('int');n=int(v[1]);yield pack(4,int(n<0),abs(n))
  elif len(v)==2 and v[0]=='bool':
   yield from neutral('bool');yield pack(5,0,int(v[1]))
  else:
   for x in v:yield from neutral(x)
  yield pack(2,0,0)
 else:raise AssertionError('unexpected old canonical primitive')
mod=packet(0);assert H(mod)==f['module_sha256'];fp={};nroots=0
for slot,(row,x,chk)in enumerate(zip(f['header_rows'],parse['parse']['statements'],f['function_packets'],strict=True),1):
 m=struct.unpack_from('<48Q',header,64+384*(slot-1));assert row==[slot,m[0],m[5],m[5]-m[0]+1]
 st=bytes.fromhex(x['actual_output_hex']);assert H(st)==x['actual_output_sha256'];p=packet(slot,st,m[0],lex[64+32*m[0]:64+32*(m[5]+1)],source);assert chk==[slot,H(p),len(p)];fp[slot]=p
 nroots+=sum(u(st,64+128*i)!=6 for i in range(u(st,8)))
assert nroots==2782 and len(fp)==126 and max(x[-1]for x in f['header_rows'])==1981
roots={};nodes=0
for a0,x,y in zip(r['actual_root_rows'],parse['parse']['expressions'],w56['actual_rows'],strict=True):
 req=bytes.fromhex(x['packet_hex']);res=bytes.fromhex(x['actual_output_hex']);assert H(req)==a0['parser_request_sha256']==y['actual_original_parser_request_sha256'] and H(res)==a0['parser_result_sha256']==y['fresh_original_parser_result_sha256']
 st=u(req,72)&0xffffffff;end=u(req,64+32*(u(req,8)-1)+8)>>32;p=struct.pack('<8Q',ext,1,len(req),len(res),st,end-st,0,0)+req+res+source[st:end]
 raw=bytes.fromhex(a0['actual_root_tape_hex']);assert raw.hex()==y['actual_tape_hex'];guards(a0['receipt'],raw,p);nodes+=u(res,8)
 roots[a0['slot'],a0['statement_row']]=(root_tokens(raw),)
assert nodes==15575 and len(roots)==2782
expected=json.loads(P(a['detached_expected_skeletons']).read_bytes());prior={x['slot']:x for x in expected['functions']}
canonical=gzip.decompress((ROOT/'hia-wave23-native-author-expression-ast-prep/actual312/canonical-module.json.gz').read_bytes());assert H(canonical)=='f9d7a8839e586479ed6bf9bcad43966d00c787e9c12691c0bf7c4ed54f150bf6'
oracle=tuple(neutral(json.loads(canonical)));rawout={};first_tuple=None
for run in r['passes']:
 mr=bytes.fromhex(run['module_raw_hex']);guards(run['module_receipt'],mr,mod);assert H(mr[64:])==expected['module']['payload_sha256']
 fns={x['slot']:bytes.fromhex(x['actual_raw_hex'])for x in run['functions']};assert len(fns)==126
 for x in run['functions']:
  slot=x['slot'];raw=fns[slot];guards(x['actual'],raw,fp[slot]);assert H(raw[64:])==prior[slot]['payload_sha256'] and len(raw)==prior[slot]['predicted_output_bytes']
 tokens=[];seenf=set();seenr=set()
 for k,slot,b,v in split(mr,0,0):
  if k!=7:tokens.append(v);continue
  assert slot not in seenf;seenf.add(slot)
  for t,s,j,vv in split(fns[slot],1,slot):
   if t!=6:tokens.append(vv);continue
   assert (s,j)in roots and (s,j)not in seenr;seenr.add((s,j));tokens.extend(roots[s,j][0])
 assert seenf==set(fp) and seenr==set(roots) and tuple(tokens)==oracle
 assert run['serializer_chunks']==parse['canonical_module_chunks'] and len(run['serializer_chunks'])==518 and run['canonical_sha256']==H(canonical) and run['canonical_bytes']==len(canonical)
 if first_tuple is None:first_tuple=(mr,fns);rawout={H(mod):mr,**{H(fp[k]):v for k,v in fns.items()}}
 else:assert first_tuple==(mr,fns)
assert len(r['passes'])==2 and len(r['controls'])==len(f['negative'])==61
for x,y in zip(r['controls'],f['negative'],strict=True):
 p=bytes.fromhex(y['packet_hex']);assert x['label']==y['label'] and x['input_sha256']==y['packet_sha256']==H(p) and x['cap']==y['cap'] and x['workspace']==y['workspace'];guards(x,b'',p)
assert len(r['capacity_positives'])==len(f['positive'])==4
for x,(ph,c)in zip(r['capacity_positives'],f['positive'],strict=True):
 assert x['cap']==c and x['input_sha256']==ph
 p=mod if ph==H(mod) else next(v for v in fp.values()if H(v)==ph);guards(x,rawout[ph],p)
assert r['detached_output_refusals']==de and len(de)==21 and all(x['status']=='REFUSED_BEFORE_SERIALIZER'for x in de)
# Recheck each frozen malformed detached output via same isolated pure relay,
# independently of native report flag; never import native or execute compiler.
import importlib.util
spec=importlib.util.spec_from_file_location('stage_c_detached_reviewed_wire',D/'qualify_stage_c.reviewed.py');q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
mr,fns=first_tuple
for x in de:
 f0=dict(fns)
 for k,v in x['function_overrides'].items():f0[int(k)]=bytes.fromhex(v)
 for k in x['missing_slots']:f0.pop(k)
 m=bytes.fromhex(x['module_override_hex'])if x['module_override_hex']is not None else mr
 try:q.relay_skeletons(m,f0,roots)
 except (AssertionError,ValueError,struct.error):pass
 else:raise AssertionError('detached malformed relay accepted '+x['label'])
o={'status':'PASS_INDEPENDENT_READBACK_ACTUAL_STAGE_C_NATIVE_SKELETON_AND_ROOT_TAPE','actual_report':ri,'frozen_fresh_inputs':fi,'frozen_detached_outputs':di,'native_source_sha256':H(src),'native_image_sha256':H(im),'native_root_expressions':2782,'native_descriptor_nodes':nodes,'native_function_splices_each':126,'native_module_passes':2,'serializer_chunks_each':518,'canonical_bytes':len(canonical),'canonical_sha256':H(canonical),'all_selected_neutral_tokens_exact_independent_original_module':True,'every_original_native_buffer_hash_reconstructed':True,'actual_native_refusals':61,'actual_detached_output_refusals':21,'actual_capacity_positives':4,'max_original_corrected_lex_window':1981,'matching_current_cold':False,'live_installed_route':False,'default_changed':False,'runtime_execution':False}
print(json.dumps(o,sort_keys=True,indent=2))
