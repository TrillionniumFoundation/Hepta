"""Explicit source-overlay full native keyword author composition, separate from matching-current cold."""
import argparse,ast,copy,gzip,hashlib,importlib.util,json,pathlib,sys,tarfile,time,struct
from unittest.mock import patch
from contextlib import ExitStack
P=pathlib.Path
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def require(ok,m):
 if not ok:raise ValueError(m)
def dump(p,x):p.write_text(json.dumps(x,sort_keys=True,indent=2)+'\n')
def load(p):return json.loads(p.read_bytes())
def raw_forward_reference(packet):
 magic,n,e,entry,*reserved=struct.unpack_from('<8Q',packet);blocks=[struct.unpack_from('<6Q',packet,64+48*i) for i in range(n)];base=64+48*n
 table=[list(struct.unpack_from('<19Q',packet,base+152*j)) for j in range(e)];active=[1]*n;count=0;workspace=b'\x6b'*152
 while True:
  cand={i:blocks[i][4] for i in range(n) if active[i] and i!=entry and blocks[i][2]==0 and blocks[i][3]==1 and table[blocks[i][4]][1]!=i}
  selected=None
  for i,j in cand.items():
   seen={i};target=table[j][1]
   while target in cand and target not in seen:
    seen.add(target);target=table[cand[target]][1]
   if target not in seen:selected=i;break
  if selected is None:break
  outbound=table[cand[selected]].copy();target=outbound[1];positions=outbound[3:3+outbound[2]]
  for row in table:
   if active[row[0]] and row[1]==selected:
    new=[row[3+p-1] for p in positions];padded=new+[0]*(16-len(new));row[1:]=[target,len(new),*padded]
    workspace=struct.pack('<16Q',*padded)+b'\x6b'*24
  active[selected]=0;count+=1
 return struct.pack('<4Q',magic,n,e,count)+struct.pack('<'+'Q'*n,*active)+b''.join(struct.pack('<19Q',*v) for v in table),workspace


def main(a):
 sys.path[:0]=[str(a.package),str(a.root)]
 from tools import generate_hia_selfhost_keyword_modules as original,generate_hia_selfhost as legacy,qualify_hia_selfhost as qualification_legacy
 from hepta import hia_author_liveness_native as live,hia_author_constant_fold_native as fold,hia_author_forwarding_native as forward
 from hepta.hia_program import verify_program
 from hepta.hia_agent_assembly import render_assembly,assemble_program
 from hepta import hia_author_liveness_frame as lf,hia_author_constant_fold_frame as ff,hia_author_forwarding_frame as fwf
 require(all(pathlib.Path(sys.modules[k].__file__).resolve().parent==a.package/'hepta' for k in ('hepta.hia_program','hepta.hia_agent_assembly','hepta.hia_author_liveness_frame','hepta.hia_author_constant_fold_frame','hepta.hia_author_forwarding_frame','hepta.hia_author_liveness_native','hepta.hia_author_constant_fold_native','hepta.hia_author_forwarding_native')),'actual installed original verifier/renderer and all selected package API/frame origins')
 require(pathlib.Path(original.__file__).resolve()==a.root/'tools/generate_hia_selfhost_keyword_modules.py','exact source origin original keyword generator')
 require(pathlib.Path(legacy.__file__).resolve()==a.root/'tools/generate_hia_selfhost.py' and pathlib.Path(live.__file__).resolve()==a.package/'hepta/hia_author_liveness_native.py' and pathlib.Path(fold.__file__).resolve()==a.package/'hepta/hia_author_constant_fold_native.py','exact source origins of selected APIs')
 src=pathlib.Path(original.__file__).read_bytes();require(sha(src)=='dfbc6a6ce1f59eb40ffdb10ea8c9bc0dfa0273f833635d4e0188b0c6f62501a2','exact registered full native developer keyword generator');candidate=original
 require(pathlib.Path(forward.__file__).resolve()==a.package/'hepta/hia_author_forwarding_native.py','exact registered forwarding source origin')
 baseline_b3=a.b3.read_bytes();cold=a.cold.read_bytes();cr=json.loads(cold);require(sha(baseline_b3)==live.COMPILER_SHA256==fold.COMPILER_SHA256 and sha(cold)=='48ab65ab654ec657431b6b583a2bb47bf7c38f059930461d1f2a62d441431eb7' and cr['status']=='COLD_SELFHOST_REPLAY_PASS' and cr['generation_sha256']==[sha(baseline_b3)]*3 and all(cr['checks'].values()),'actual historical current #1999 admitted B3 evidence, separate from selected #1953 manifest')
 lm,li=live._admit(a.live,'d724f80324b60a4492c3724cde1f7ecd7938dad6de7faa407adcd67adc6c7d8c');fm,fi=fold._admit(a.fold,'860682152f8314e50b2d6df72f81984a920fbacb982b980c7bfdbac325ff36bc')
 wm,wi=forward._admit(a.forward,'3e249705d95e7e1c0fb617dc57a89fce1a168f5b6da17063c1ef441fa136f911')
 selection={'liveness_manifest':a.live,'liveness_manifest_sha256':sha(lm),'forward_manifest':a.forward,'forward_manifest_sha256':sha(wm),'fold_manifest':a.fold,'fold_manifest_sha256':sha(fm)}
 watched=['tools/generate_hia_selfhost_keyword_modules.py','tools/generate_hia_selfhost.py','hepta/hia_author_liveness_native.py','hepta/hia_author_liveness_frame.py','hepta/hia_author_liveness_worklist.hepta','hepta/hia_author_constant_fold_native.py','hepta/hia_author_constant_fold_frame.py','hepta/hia_author_constant_fold.hepta','hepta/hia_author_forwarding.hepta','hepta/hia_author_forwarding_frame.py','hepta/hia_author_forwarding_native.py',*original.SOURCE_PATHS.values()]
 pins={k:sha((a.root/k).read_bytes()) for k in watched};package_pins={k:sha((a.package/k).read_bytes()) for k in watched if k.startswith('hepta/')};require(all(pins[k]==v for k,v in package_pins.items()),'exact installed native author package sources and API bytes equal source tree');a.output.mkdir();dump(a.output/'source-pins.json',pins)
 # Independent original default generator captures exact raw precompact, compact, and original hosted folded result. Default never receives selected manifest.
 originals={};actual={};raw_by_module={};compact_by_module={};fold_by_module={};host_compact=legacy.compact_authoring_cfg;host_fold=legacy.fold_authoring_constants
 def baseline_compact(doc,*args,**kw):
  require(not args and not kw,'ordinary default unexpectedly selected native manifest');m=doc['module'];raw_by_module[m]=copy.deepcopy(doc);r=host_compact(doc);compact_by_module[m]=copy.deepcopy(r);return r
 def baseline_fold(doc):
  m=doc['module'];require(doc==compact_by_module[m],'ordinary compact/fold handoff');r=host_fold(doc);fold_by_module[m]=copy.deepcopy(r);return r
 with patch.object(legacy,'compact_authoring_cfg',baseline_compact),patch.object(legacy,'fold_authoring_constants',baseline_fold):
  original_inventory=original.generate(check=True)
 require(len(raw_by_module)==len(compact_by_module)==len(fold_by_module)==3,'all 3 actual original author stages')
 for k,v in fold_by_module.items():originals[k]=v
 selected_raw={};selected_compact={};selected_docs={};live_raw=[];fold_raw=[];forward_raw=[];original_live_invoke=live._invoke;original_fold_invoke=fold._invoke;original_forward_invoke=forward._invoke;forward_original_api=forward.compact_authoring_cfg_native_forwarding;fold_original_api=fold.fold_authoring_constants_native
 def selected_compact_call(doc,*args,**kw):
  require(not args and kw=={'liveness_manifest':a.live,'liveness_manifest_sha256':sha(lm),'forward_manifest':a.forward,'forward_manifest_sha256':sha(wm)},'selected native liveness AND forwarding mandatory/no fallback');m=doc['module'];selected_raw[m]=copy.deepcopy(doc);require(doc==raw_by_module[m],'selected raw graph differs from original');r,live_receipts,forward_receipt=forward_original_api(doc,**kw);require(r==compact_by_module[m],'native owned liveness and forwarding compact result differs');selected_compact[m]=copy.deepcopy(r);return r,live_receipts,forward_receipt
 def selected_fold_call(doc,*,manifest,manifest_sha256):
  m=doc['module'];require(manifest==a.fold and manifest_sha256==sha(fm) and doc==selected_compact[m],'selected native fold exact handoff');r,receipt=fold_original_api(doc,manifest=manifest,manifest_sha256=manifest_sha256);require(r==fold_by_module[m],'selected actual native fold complete result differs');selected_docs[m]=copy.deepcopy(r);return r,receipt
 def live_capture(image,packet,cap,workspace,manifest_sha256):
  status,out,ws=original_live_invoke(image,packet,cap,workspace,manifest_sha256);require(image==li and manifest_sha256==sha(lm),'actual exact historical liveness image');live_raw.append((packet,status,out,ws));return status,out,ws
 def fold_capture(owner,image,packet,cap,workspace):
  status,out,ws=original_fold_invoke(owner,image,packet,cap,workspace);require(image==fi,'actual exact historical fold image');fold_raw.append((packet,status,out,ws));return status,out,ws
 def forward_capture(owner,image,packet,cap,workspace):
  status,out,ws=original_forward_invoke(owner,image,packet,cap,workspace);require(image==wi,'actual exact historical current-1999 forwarding image');forward_raw.append((packet,status,out,ws));return status,out,ws
 def fail(*args,**kw):raise AssertionError('selected hosted reference/fallback forbidden')
 with ExitStack() as stack:
  for module,name,replacement in ((legacy,'compact_authoring_cfg',fail),(legacy,'fold_authoring_constants',fail),(forward,'compact_authoring_cfg_native_forwarding',selected_compact_call),(forward,'_invoke',forward_capture),(live,'_invoke',live_capture),(fold,'_invoke',fold_capture),(fold,'fold_authoring_constants_native',selected_fold_call),(lf,'reference',fail),(lf,'original_keep',fail),(lf,'workspace_reference',fail)):
   stack.enter_context(patch.object(module,name,replacement))
  inv,sources,receipts=candidate.generate_native_liveness_forwarding_fold(root=a.root,**selection)
 require(inv==original_inventory and set(sources)==set(original.SOURCE_PATHS) and len(selected_docs)==3,'selected full inventory exact original')
 for k,b in sources.items():require(b==(a.root/original.SOURCE_PATHS[k]).read_bytes(),'selected exact original generated HIA source');(a.output/(k+'.hepta')).write_bytes(b)
 # Independent post-selection re-evaluation of every liveness raw frame/mask/full workspace and native folded block against the actual original default pass.
 direct_live=[];direct_fold=[];direct_forward=[];meta={};i=j=kf=0
 for component,module in (('initializer','selfhost_keyword_table'),('semantic','selfhost_keyword_core'),('packer','selfhost_keyword_bundle_packer')):
  r=receipts[component];rr=r['liveness'];fr=r['fold'];wr=r['forwarding'];rawdoc=raw_by_module[module];compact=verify_program(compact_by_module[module]).as_dict();expected=fold_by_module[module]
  require(len(rr)==len(rawdoc['functions']) and fr['actual_native_blocks']==sum(len(f['blocks']) for f in compact['functions']),'native every function and block counted')
  for f,receipt in zip(rawdoc['functions'],rr,strict=True):
   packet,status,out,ws=live_raw[i];i+=1;raw,binding=lf.build(f);require(raw==packet,'actual liveness frame independently exact original graph');n,model=lf.reference(raw,len(out),len(ws));require(n==status and out[:status]==model and out[status:]==b'\xa5'*(len(out)-status) and ws==lf.workspace_reference(raw,len(ws)),'actual full liveness output/scratch independent model');require(lf.native_keep(f,binding,out[:status])==lf.original_keep(f),'actual liveness mask independent original fixed point');require(receipt['function']==f['name'] and receipt['frame_sha256']==sha(packet) and receipt['result_sha256']==sha(out[:status]) and receipt['workspace_sha256']==sha(ws),'actual liveness receipt bound');direct_live.append({'component':component,'function':f['name'],'input_hex':packet.hex(),'return':status,'output_hex':out.hex(),'workspace_hex':ws.hex()})
  # Independent prior hosted liveness prune then exact numeric forwarding model over all raw graph records.
  pruned=verify_program(rawdoc).as_dict()
  for f in pruned['functions']:
   keep=lf.original_keep(f)
   for b in f['blocks']:
    for edge in fwf.edges(b):edge['args']=[edge['args'][ix] for ix in keep[edge['target']]]
    b['params']=[b['params'][ix] for ix in keep[b['id']]]
  verify_program(pruned);require(wr['actual_native_functions']==len(pruned['functions']),'native forwarding exactly every function')
  for f,expected_fn,receipt in zip(pruned['functions'],compact['functions'],wr['functions'],strict=True):
   packet,status,out,ws=forward_raw[kf];kf+=1;expected_packet,names,blocks,original_edges=fwf.frame(f);require(packet==expected_packet,'actual forwarding raw graph from independent original liveness prune');expected_bytes,expected_ws=raw_forward_reference(packet);require(status==len(expected_bytes) and out[:status]==expected_bytes and out[status:]==b'\xa5'*(len(out)-status) and ws==expected_ws,'complete actual forwarding raw output/full workspace independent graph model');decoded,removed=fwf.apply(f,names,blocks,original_edges,out[:status]);require(decoded==expected_fn and receipt['removed']==removed and receipt['function']==f['name'] and receipt['frame_sha256']==sha(packet) and receipt['result_sha256']==sha(out[:status]) and receipt['workspace_sha256']==sha(ws) and receipt['native_return']==status,'native forwarding receipt and complete original hosted compact function match');direct_forward.append({'component':component,'function':f['name'],'input_hex':packet.hex(),'return':status,'output_hex':out.hex(),'workspace_hex':ws.hex(),'removed':removed})
  for f,ef in zip(compact['functions'],expected['functions'],strict=True):
   require(f['name']==ef['name'],'original ordered function binding')
   for b,eb in zip(f['blocks'],ef['blocks'],strict=True):
    packet,status,out,ws=fold_raw[j];j+=1;raw,names,records=ff.frame(b);require(raw==packet,'actual fold frame independently exact compact graph');decoded,counts=ff.apply(b,names,records,out[:status]);require(decoded==eb,'actual native decision materialization differs from independent hosted original block');receipt=fr['blocks'][sum(len(q['blocks']) for q in compact['functions'][:compact['functions'].index(f)])+f['blocks'].index(b)];require(receipt['function']==f['name'] and receipt['block']==b['id'] and receipt['frame_sha256']==sha(packet) and receipt['result_sha256']==sha(out[:status]) and receipt['workspace_sha256']==sha(ws) and receipt['native_return']==status and receipt['counts']==counts,'actual fold receipt bound');direct_fold.append({'component':component,'function':f['name'],'block':b['id'],'input_hex':packet.hex(),'return':status,'output_hex':out.hex(),'workspace_hex':ws.hex()})
  meta[component]={'functions':len(rr),'blocks':fr['actual_native_blocks'],'raw_core_sha256':verify_program(rawdoc).sha256,'compact_core_sha256':verify_program(compact_by_module[module]).sha256,'folded_core_sha256':verify_program(expected).sha256,'source_sha256':sha(sources[component])}
 require(i==len(live_raw) and j==len(fold_raw) and kf==len(forward_raw)==i,'every actual selected native record independently consumed')
 # Independently compare actual new source-registration native raw witness against prior #2008 exact actual proof.
 prior=load(a.prior/'qualification.json');require(prior['status']=='SCOPED_EXPLICIT_KEYWORD_AUTHOR_NATIVE_LIVENESS_FOLD_PASS' and prior['actual_native_liveness_functions']==i and prior['actual_native_fold_blocks']==j,'exact prior scoped author proof inventory')
 require(prior['component_rows']==meta,'all current exact keyword Core/source identities equal prior')
 for k,rows in (('actual-native-liveness',direct_live),('actual-native-fold',direct_fold)):
  archived=(a.prior/(k+'.json.gz')).read_bytes();require(sha(archived)==prior['native_raw_payload_sha256'][k] and gzip.decompress(archived)==enc(rows),'entire actual native frame/output/workspace equals prior '+k)

 # Bind historical original current names oracle and exact modified semantic source from durable #1999 raw archive.
 expected_archive='c2a4edbf950f3ac80975f911459a9cc5e375af55540b3d53049d5ba80f382912';require(sha(a.archive.read_bytes())==expected_archive,'exact current #1999 durable raw archive');names_raw=modified=None
 with tarfile.open(a.archive,'r|gz') as t:
  for m in t:
   if not m.isfile():continue
   if m.name.endswith('/independent-keyword-names-reference.json') or m.name=='independent-keyword-names-reference.json':names_raw=t.extractfile(m).read()
   if m.name.endswith('/modified-selfhost.hepta') or m.name=='modified-selfhost.hepta':modified=t.extractfile(m).read()
   if names_raw is not None and modified is not None:break
 require(names_raw is not None and modified is not None and qualification_legacy.mutate_compiler(sources['semantic'])==modified,'exact current original modified semantic source')
 names=json.loads(names_raw);require(names['before_B1'] and set(names['components'])=={'original','modified'},'original current before-B1 component reference')
 names_rows=[]
 for label,values in names['components'].items():
  source_map={**sources,'semantic':modified} if label=='modified' else sources
  for k,v in values.items():
   raw=source_map[k];require(sha(raw)==v['canonical_source_sha256'] and assemble_program(raw).sha256==v['canonical_core_sha256'],'exact original name canonical binding');nrows=[]
   for kind,z in v['fixtures'].items():
    data=z['source'].encode();require(sha(data)==z['source_sha256'] and assemble_program(data).sha256==z['core_sha256'],'exact independent originally admitted name-only fixture Core');nrows.append({'kind':kind,'source_sha256':z['source_sha256'],'core_sha256':z['core_sha256']})
   names_rows.append({'label':label,'component':k,'canonical_source_sha256':v['canonical_source_sha256'],'canonical_core_sha256':v['canonical_core_sha256'],'fixtures':nrows})
 # Negative selected manifest and original Core boundary controls, no native entry allowed.
 invalid=[]
 def refusal(label,fun):
  try:fun()
  except (ValueError,OSError,TypeError) as e:invalid.append({'label':label,'type':type(e).__name__,'message':str(e)})
  else:raise AssertionError('invalid selection accepted '+label)
 def call(**options):return candidate.document_native_liveness_forwarding_fold('initializer',**{**selection,**options})
 with patch.object(live,'_invoke',fail),patch.object(fold,'_invoke',fail),patch.object(forward,'_invoke',fail),patch.object(legacy,'fold_authoring_constants',fail),patch.object(legacy,'compact_authoring_cfg',fail):
  refusal('missing-liveness-digest',lambda:call(liveness_manifest_sha256=None));refusal('wrong-liveness-digest',lambda:call(liveness_manifest_sha256='a'*64));refusal('missing-forward-digest',lambda:call(forward_manifest_sha256=None));refusal('wrong-forward-digest',lambda:call(forward_manifest_sha256='a'*64));refusal('missing-fold-digest',lambda:call(fold_manifest_sha256=None));refusal('wrong-fold-digest',lambda:call(fold_manifest_sha256='a'*64));refusal('unknown-component',lambda:candidate.document_native_liveness_forwarding_fold('not-a-component',**selection))
  bad=copy.deepcopy(raw_by_module['selfhost_keyword_table']);bad['functions'][0]['entry']='nonexistent';refusal('invalid-original-core-before-liveness',lambda:host_compact(bad,liveness_manifest=a.live,liveness_manifest_sha256=sha(lm),_liveness_receipts=[]));refusal('invalid-original-core-before-forward',lambda:forward.forward_authoring_cfg_native(bad,manifest=a.forward,manifest_sha256=sha(wm)));refusal('invalid-original-core-before-fold',lambda:fold_original_api(bad,manifest=a.fold,manifest_sha256=sha(fm)))
  for owner,manifest,image,digest,kind in ((live,lm,li,sha(lm),'liveness'),(fold,fm,fi,sha(fm),'fold'),(forward,wm,wi,sha(wm),'forwarding')):
   d=a.output/('negative-'+kind);d.mkdir();m=d/'manifest.json';m.write_bytes(manifest);img=d/owner.IMAGE_NAME;img.write_bytes(image[:-1]+bytes([image[-1]^1]));refusal(kind+'-changed-native-image',lambda owner=owner,m=m,digest=digest:owner._admit(m,digest));img.write_bytes(image);m.write_bytes(manifest.replace(b'{',b'{"schema":"duplicate",',1));refusal(kind+'-duplicate-json',lambda owner=owner,m=m:owner._admit(m,sha(m.read_bytes())))
 require(pins=={k:sha((a.root/k).read_bytes()) for k in watched} and a.b3.read_bytes()==baseline_b3 and a.cold.read_bytes()==cold and live._admit(a.live,sha(lm))==(lm,li) and fold._admit(a.fold,sha(fm))==(fm,fi) and forward._admit(a.forward,sha(wm))==(wm,wi),'source/image/cold custody unchanged')
 # Independently replay prior exact malformed native forwarding controls on same actual package-selected image.
 prior_forward=json.loads(gzip.decompress(a.forward_prior.read_bytes()));raw_refusals=[]
 owner=forward.NativeHiaJsonImage(wi,forward.IMAGE_SHA256)
 try:
  owner._bind_manifest_source(forward.SOURCE_SHA256)
  for z in prior_forward['actual_raw_refusals']:
   packet=bytes.fromhex(z['packet_hex']);status,out,ws=original_forward_invoke(owner,wi,packet,z['output_bytes'],z['workspace_bytes']);require(status==z['actual_status']==forward.INVALID and out==b'\xa5'*len(out) and ws==b'\x6b'*len(ws) and sha(out)==z['output_sha256'] and sha(ws)==z['workspace_sha256'],'actual forwarding prior malformed no-write control');raw_refusals.append({'name':z['name'],'input_hex':packet.hex(),'return':status,'output_hex':out.hex(),'workspace_hex':ws.hex()})
 finally:owner._mapping.close()
 require(len(raw_refusals)==29,'all original actual native forwarding raw refusals')
 prior_full=load(a.prior_forwarding/'qualification.json');require(prior_full['status']=='SCOPED_EXPLICIT_KEYWORD_AUTHOR_NATIVE_LIVENESS_FORWARDING_FOLD_PASS' and prior_full['actual_native_forwarding_functions']==kf and prior_full['actual_native_liveness_functions']==i and prior_full['actual_native_fold_blocks']==j and prior_full['component_rows']==meta,'exact prior #2015 actual full native developer proof identity')
 for key,rows in (('actual-native-liveness',direct_live),('actual-native-fold',direct_fold),('actual-native-forwarding',direct_forward),('actual-native-forwarding-raw-refusals',raw_refusals)):
  r=(a.prior_forwarding/(key+'.json.gz')).read_bytes();require(sha(r)==prior_full['native_raw_payload_sha256'][key] and gzip.decompress(r)==enc(rows),'registered full actual raw byte equivalence to prior #2015 '+key)

 # Preserve complete actual raw native frame/output/workspace in independent lossless gzip payload.
 for name,rows in (('actual-native-liveness',direct_live),('actual-native-fold',direct_fold),('actual-native-forwarding',direct_forward),('actual-native-forwarding-raw-refusals',raw_refusals)):
  raw=enc(rows);q=a.output/(name+'.json.gz');q.write_bytes(gzip.compress(raw,mtime=0));require(gzip.decompress(q.read_bytes())==raw,'lossless complete native raw '+name)
 out={'status':'SCOPED_EXPLICIT_KEYWORD_AUTHOR_NATIVE_LIVENESS_FORWARDING_FOLD_PASS','historical_developer_manifest_liveness_sha256':sha(lm),'historical_developer_manifest_fold_sha256':sha(fm),'exact_current_1999_classic_cold_sha256':sha(cold),'exact_current_1999_B3_sha256':sha(baseline_b3),'matching_current_cold_for_selected_manifests':False,'actual_native_liveness_functions':i,'actual_native_fold_blocks':j,'actual_native_forwarding_functions':kf,'actual_native_forwarding_raw_refusals':len(raw_refusals),'historical_developer_manifest_forwarding_sha256':sha(wm),'component_rows':meta,'selected_complete_receipts':receipts,'selected_all_source_and_inventory_equal_original':True,'original_full_core_verifier_before_after_retained':True,'selected_hosted_liveness_and_fold_fallback_forbidden':True,'host_forwarding_recomputed':False,'host_representation_retained':True,'names_reference_archive_sha256':expected_archive,'names_reference_sha256':sha(names_raw),'original_modified_semantic_source_sha256':sha(modified),'component_names_bindings':names_rows,'negative_controls':invalid,'default_changed':False,'runtime_authority':False,'source_pins':pins,'actual_package_origin':'isolated-installed','installed_package_source_pins':package_pins,'prior_exact_full_qualification_sha256':sha((a.prior/'qualification.json').read_bytes()),'prior_actual_native_raw_full_bytes_equal':True,'prior_full_2015_actual_raw_bytes_equal':True,'prior_full_2015_qualification_sha256':sha((a.prior_forwarding/'qualification.json').read_bytes()),'native_raw_payload_sha256':{k:sha((a.output/(k+'.json.gz')).read_bytes()) for k in ('actual-native-liveness','actual-native-fold','actual-native-forwarding','actual-native-forwarding-raw-refusals')}};dump(a.output/'qualification.json',out);print(json.dumps({k:v for k,v in out.items() if k not in ('selected_complete_receipts','source_pins','component_names_bindings')},sort_keys=True))
if __name__=='__main__':
 parser=argparse.ArgumentParser()
 for k in ('root','package','live','fold','forward','forward_prior','b3','cold','archive','prior','prior_forwarding','output'):parser.add_argument('--'+k,type=P,required=True)
 a=parser.parse_args()
 for k in ('root','package','live','fold','forward','forward_prior','b3','cold','archive','prior','prior_forwarding','output'):setattr(a,k,getattr(a,k).resolve())
 main(a)
