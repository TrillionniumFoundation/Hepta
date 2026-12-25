"""Actual exact current admitted B3 scoped keyword interval correctness, no timing verdict."""
import sys,pathlib,hashlib,json,tarfile,subprocess,struct,os,copy,gzip
P=pathlib.Path;home=P(__file__).resolve().parent;root=P('/tmp/hia24d-current/2017-cold.cold/source');sys.path[:0]=[str(home),str(root)]
from tools import qualify_hia_selfhost as legacy
from tools import build_hia_selfhost_keyword_bundle as builder
from tools import generate_hia_selfhost_keyword_modules as author
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine,_Owner,_View
sha=lambda raw:hashlib.sha256(raw).hexdigest();enc=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def need(ok,msg):
 if not ok:raise ValueError(msg)
def dump(q,x):q.write_text(json.dumps(x,sort_keys=True,indent=2)+'\n')
def load(q):return json.loads(q.read_bytes())
out=P(sys.argv[1]);out.mkdir();inputs=out/'original-inputs';inputs.mkdir();built=out/'compiled';built.mkdir();pre=home/'preflight-fixed';archive=P('/workspace/scratch/686d2b155c4e/hia-1702-cold-raw/1999-keyword-complete.tar.gz');b3=P('/tmp/hia24d-current/2017-cold.cold/qualification.evidence/B3.image.bin');cold=P('/tmp/hia24d-current/2017-cold.json')
before,classic,coldraw=builder.require_cold(b3,cold);need(sha(classic)=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96' and sha(coldraw)=='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f','exact current #2017 admitted B3/cold');need(sha(archive.read_bytes())=='c2a4edbf950f3ac80975f911459a9cc5e375af55540b3d53049d5ba80f382912','exact original #1999 keyword archive')
want={'initialization/observer-request.json','initialization/observations.json','initialization/qualification.json','independent-keyword-names-reference.json','independent-chain-reference.json','independent-signed-reference.json','independent-scalar-cast-reference.json','independent-capacity-reference.json'}
# Chain reference is generated in phase body rather than a top-level file; don't invent absent data.
want.remove('independent-chain-reference.json')
for k in ('initializer','semantic','packer','bundle'):want.add('B3-'+k+'.image.bin')
for kind in ('old','table'):
 for i in (0,3):want.add(f'initialization/probe-{kind}-{i}.image.bin')
for i in (0,3):want.add(f'initialization/probe-table-{i}.input.bin')
found={}
with tarfile.open(archive,'r|gz') as t:
 for m in t:
  if not m.isfile():continue
  k=m.name.removeprefix('./')
  if k in want:
   raw=t.extractfile(m).read();f=inputs/k.replace('/','-');f.write_bytes(raw);found[k]={'sha256':sha(raw),'bytes':len(raw),'path':str(f)}
need(set(found)==want,'exact original archived helper/observer/fixture input inventory '+str(want-set(found)));dump(out/'input-custody.json',found)
req=load(inputs/'initialization-observer-request.json');historic=load(inputs/'initialization-observations.json');old_init=load(inputs/'initialization-qualification.json');need(old_init['status']=='PASS' and all(old_init['checks'].values()) and len(req['cases'])==len(historic['cases'])==5113,'exact original 5113-case observation')
images_by_hash={v['sha256']:P(v['path']) for k,v in found.items() if k.endswith('.image.bin')};images_by_hash[sha(classic)]=b3
old_images={k:images_by_hash[v['sha256']] for k,v in req['images'].items()};need(all(sha(f.read_bytes())==req['images'][k]['sha256'] for k,f in old_images.items()),'actual original image identity inventory')
original_child=root/'tools/hia_selfhost_keyword_child.py';child_raw=original_child.read_bytes();need(old_init['observer_source_sha256']==sha(child_raw),'original observer unchanged current source')
# Explicit additional complete snapshots; every original operation and check retained.
s=child_raw.decode();instrument=s.replace('    after=w.raw\n    return {','    after=w.raw\n    full_extra={"complete_workspace_sha256":digest(after),"complete_output_sha256":digest(o.raw[:capacity]),"complete_source_sha256":digest(s.raw[:len(source)])}\n    if CAPTURE_FULL:\n        full_extra.update(complete_workspace_hex=after.hex(),complete_output_hex=o.raw[:capacity].hex(),complete_source_hex=s.raw[:len(source)].hex())\n    return {\n        **full_extra,');instrument=instrument.replace('INVALID=0xffffffff\n','INVALID=0xffffffff\nCAPTURE_FULL=False\n');instrument=instrument.replace('def main():\n','def main():\n    global CAPTURE_FULL\n');instrument=instrument.replace('    for case in request["cases"]:\n','    for case in request["cases"]:\n        CAPTURE_FULL=case.get("capture_full",False) is True\n');need(instrument!=s,'explicit snapshot instrumentation');extra=out/'complete-snapshot-observer.py';extra.write_text(instrument)
# Current actual admitted B3 compiles all original/candidate probe sources independently.
probe={};build_rows=[]
for side in ('old','new'):
 for kind in ('probe-0','probe-3','explicit-probe'):
  f=pre/(side+'-'+kind+'.hepta');path,r=legacy.compile_stage(built,side+'-'+kind,b3,f.read_bytes());probe[side,kind]=path;build_rows.append({'case':side+'-'+kind,'source_sha256':sha(f.read_bytes()),'image_sha256':sha(path.read_bytes()),'receipt':r})
for i in (0,3):
 need((pre/f'old-probe-{i}.hepta').read_bytes()==(inputs/f'initialization-probe-table-{i}.input.bin').read_bytes(),'old helper exact archived source')
 need(probe['old',f'probe-{i}'].read_bytes()==old_images[f'table-{i}'].read_bytes(),'fresh old helper actual compiled image differs from original')
dump(out/'helper-builds.json',build_rows)

def run_observer(name,images,cases,child,expected_exit=0):
 d=out/name;d.mkdir();output=d/'observations.json';request={'schema':req['schema'],'images':{k:{'path':str(v.resolve()),'sha256':sha(v.read_bytes())} for k,v in images.items()},'cases':cases,'output':str(output.resolve())};path=d/'request.json';dump(path,request)
 q=subprocess.run([sys.executable,'-I','-S','-B',str(child),str(path)],cwd=d,capture_output=True,timeout=20);(d/'stdout.log').write_bytes(q.stdout);(d/'stderr.log').write_bytes(q.stderr);need(q.returncode==expected_exit,'actual observer refusal/exit '+name+': '+str(q.returncode)+' '+q.stderr.decode(errors='replace')[-500:]);need(output.is_file(),'actual observation file missing '+name);r=load(output);need(r['status']=='OBSERVED' and r['image_sha256']=={k:v['sha256'] for k,v in request['images'].items()} and r['all_three_buffer_allocations_disjoint'] and r['forbidden_language_modules_loaded']==[],'actual observer loaded/disjoint custody');need(sha(output.read_bytes())==json.loads(q.stdout)['output_sha256'],'actual observation stdout/raw file custody');return r

def norm(r):return {**r,'image_sha256':None,'cases':[{k:v for k,v in x.items() if k!='native_elapsed_ns'} for x in r['cases']]}
full=[]
for side in ('old','new'):
 imgs={**old_images,**{f'table-{i}':probe[side,f'probe-{i}'] for i in (0,3)}};obs=run_observer('historical-5113-'+side,imgs,req['cases'],original_child);need(norm(obs)==norm(historic),'actual full original 5113 all non-timing observations differ '+side);full.append({'side':side,'cases':len(obs['cases']),'semantic_sha256':sha(enc(norm(obs))),'raw_sha256':sha((out/('historical-5113-'+side)/'observations.json').read_bytes())})
dump(out/'historical-observer-comparison.json',full)
# Explicit begin/size controls and complete output/workspace snapshots. Stable raw ordered inventory.
patterns=[0,1,65,96,127,128,129,192,223,224,237,240,244,254,255];cases=[]
def explicit(name,data,begin,size,**opts):
 payload=struct.pack('<QQ',begin,size)+data;cases.append({'id':name,'image':'probe','initializer':'initializer','source_hex':payload.hex(),'capacity':1,**opts})
for size in range(33):
 for byte in patterns:explicit(f'length-{size}-byte-{byte}',bytes([byte])*size,16,size,capture_full=(size,byte) in ((0,0),(8,128),(32,255)))
for byte in range(256):
 for size in (1,8,16,24,32):
  # Full raw byte substitutions at lane boundaries in a deterministic distinct-byte token.
  token=bytearray((65+i)%256 for i in range(size));token[-1]=byte;explicit(f'raw-{byte}-len-{size}',bytes(token),16,size)
for i,raw in enumerate((b'fn',b'block',b'global',b'\0fn',b'fn\0',b'\xff\xfe','汉字'.encode(),'é𝄞'.encode(),b'abc'*10+b'xx')):explicit('unicode-prefix-'+str(i),b'abc'+raw,19,len(raw))
for sz in (0,33,34,255,(1<<64)-1):explicit('size-guard-'+str(sz),b'',(1<<64)-1,sz)
# Original guarded malformed table edits and original workspace ABI boundary.
for i,(offset,value) in enumerate([(author.TABLE_START+j*8,author.table_bytes()[j*8]^1) for j in range(8)]+[(author.TABLE_START+author.HEADER_BYTES+8,99),(author.TABLE_START+author.HEADER_BYTES,0),(author.RECORD_START,255),(author.RECORD_START+8,0)]):explicit('malformed-table-'+str(i),b'fn',16,2,table_edits=[[offset,value]],workspace_fill=165)
for sz in (author.LIMIT-1,author.LIMIT,author.LIMIT+64):explicit('workspace-'+str(sz),b'fn',16,2,workspace_size=sz,workspace_fill=165,capture_full=sz!=author.LIMIT)
for i in range(16):cases.append({'id':'short-header-'+str(i),'image':'probe','initializer':'initializer','source_hex':(b'x'*i).hex(),'capacity':1})
# Full snapshot SHA on every case (and actual complete raw bytes on bounded marked cases). Split to preserve original ten-second CPU cap.
explicit_rows=[]
for start in range(0,len(cases),256):
 batch=cases[start:start+256];a=run_observer(f'explicit-{start}-old',{'probe':probe['old','explicit-probe'],'initializer':old_images['initializer']},batch,extra);b=run_observer(f'explicit-{start}-new',{'probe':probe['new','explicit-probe'],'initializer':old_images['initializer']},batch,extra);need(norm(a)==norm(b),'actual explicit full snapshot old/new differs '+str(start));explicit_rows.extend(a['cases'])
dump(out/'explicit-comparison.json',{'actual_case_count':len(explicit_rows),'all_complete_source_output_workspace_sha_equal':True,'full_raw_capture_cases':[r['id'] for r in explicit_rows if 'complete_workspace_hex' in r]})
# Independent original VM complete workspace/output check for all sizes on deterministic token.
def vm(checked,source,initial):
 machine=_Machine(checked,1_000_000,16<<20,None,256);owners=[_Owner(-1,bytearray(source)),_Owner(-2,bytearray(b'\xa5')),_Owner(-3,bytearray(initial))];entry=checked.as_dict()['functions'][0];v=machine.invoke(entry,[_View(owners[0],False),_View(owners[1],True),_View(owners[2],True)]);need(not machine.owners and not machine.chains and machine.loans_started==machine.loans_ended,'VM lifetime');return v,bytes(owners[0].data),bytes(owners[1].data),bytes(owners[2].data)
vm_old=assemble_program((pre/'old-explicit-probe.hepta').read_bytes());vm_new=assemble_program((pre/'new-explicit-probe.hepta').read_bytes());initial=bytearray(author.LIMIT);initial[author.TABLE_START:author.TABLE_END]=author.table_bytes();vmrows=[]
for size in range(33):
 token=bytes([65])*size;source=struct.pack('<QQ',16,size)+token;a=vm(vm_old,source,initial);b=vm(vm_new,source,initial);need(a==b,'independent VM complete output/workspace differs');vmrows.append({'size':size,'status':a[0],'source_sha256':sha(a[1]),'output_sha256':sha(a[2]),'workspace_sha256':sha(a[3])})
dump(out/'independent-vm.json',vmrows)
# Genuine original trap behavior under exact original stdlib child/prctl. Native-pack the actual old/new explicit helper bundles; unchanged initializer/packer.
trap_bundles={}
for side in ('old','new'):
 im={'initializer':old_images['initializer'],'semantic':probe[side,'explicit-probe'],'packer':old_images['packer']};q,r,ins,frame=builder.pack_components(built,side+'-trap-bundle',im);trap_bundles[side]=q
traps=[]
for begin,size,data in ((16,1,b''),(16,2,b'x'),(17,1,b'x'),((1<<64)-1,1,b'x'),((1<<64)-2,3,b'x'),(16,32,b'x'*31),(19,1,b'abc')):
 raw=struct.pack('<QQ',begin,size)+data;pair=[]
 for side in ('old','new'):
  r,b=legacy.invoke(built,f'trap-{len(traps)}-{side}',trap_bundles[side],raw,capacity=1,observe_trap_writes=True);need(r['status']=='child_failed' and r['returncode']<0 and b==b'\xa5' and r['shared_output_observation']['unchanged'],'actual expected trap/unchanged shared output');pair.append((r,b))
 need(pair[0][0]['returncode']==pair[1][0]['returncode'] and pair[0][1]==pair[1][1],'actual old/new trap difference');traps.append({'begin':begin,'size':size,'data_hex':data.hex(),'returncode':pair[0][0]['returncode'],'actual_shared_output_unchanged':True,'workspace_post_trap_not_available':True})
dump(out/'actual-traps.json',traps)
# Full candidate semantic image and native exact bundle composition; original old semantic fresh exact archived component.
compiler_sem={};bundles={};for_build=[]
for side in ('old','new'):
 source=(pre/(side+'-semantic.hepta')).read_bytes();image,r=legacy.compile_stage(built,side+'-semantic',b3,source);compiler_sem[side]=image;im={'initializer':old_images['initializer'],'semantic':image,'packer':old_images['packer']};bundle,receipt,inspection,frame_sha=builder.pack_components(built,side+'-compiler-bundle',im);bundles[side]=bundle;for_build.append({'side':side,'semantic_source_sha256':sha(source),'semantic_image_sha256':sha(image.read_bytes()),'bundle_sha256':sha(bundle.read_bytes()),'native_compile':r,'native_pack':receipt,'inspection':inspection,'frame_sha256':frame_sha})
need(compiler_sem['old'].read_bytes()==old_images['semantic'].read_bytes() and bundles['old'].read_bytes()==old_images['bundle'].read_bytes(),'actual old semantic and original bundle exact original archived identities');need(compiler_sem['new'].read_bytes()!=compiler_sem['old'].read_bytes() and bundles['new'].read_bytes()!=bundles['old'].read_bytes(),'candidate actual different image')
dump(out/'compiler-builds.json',for_build)
# Candidate own B2 actual all three component recurrence with original limits and pack after all, not current matching cold.
rebuilt={};recurrence=[]
for k,f in author.SOURCE_PATHS.items():
 src=(pre/'new-semantic.hepta').read_bytes() if k=='semantic' else (root/f).read_bytes();q,r=legacy.compile_stage(built,'new-B2-'+k,bundles['new'],src);expected=compiler_sem['new'] if k=='semantic' else old_images[k];need(q.read_bytes()==expected.read_bytes(),'candidate own component recurrence '+k);rebuilt[k]=q;recurrence.append(r)
q,r,ins,frame=builder.pack_components(built,'new-B2',rebuilt);need(q.read_bytes()==bundles['new'].read_bytes(),'candidate own B1/B2 bundle recurrence');dump(out/'candidate-own-recurrence.json',{'native_component_receipts':recurrence,'native_pack_receipt':r,'bundle_sha256':sha(q.read_bytes()),'scope':'actual candidate own original source B1/B2 only, no full matching cold'})
# Exact same ordinary current original names compiler inputs and refusal sources, plus representative other reference source cases and old/new own source.
names=load(inputs/'independent-keyword-names-reference.json')['ordinary'];compiler_cases=[];seen=set()
for row in names['cases']:
 if row['program'] in seen:continue
 seen.add(row['program']);raw=row['source'].encode();compiler_cases.append({'id':'names-flat-'+row['program'],'image':'compiler','source_hex':raw.hex(),'capture_full':len(compiler_cases)==0});compiler_cases.append({'id':'names-object-'+row['program'],'image':'compiler','source_hex':raw.replace(b'v8 selfhost\n',b'v8 selfhost_elf\n',1).hex()})
for row in names['refusals']:compiler_cases.append({'id':'names-refuse-'+row['id'],'image':'compiler','source_hex':row['source'].encode().hex(),'capture_full':len(compiler_cases)==104})
for f in ('independent-signed-reference.json','independent-scalar-cast-reference.json','independent-capacity-reference.json'):
 ref=load(inputs/f);found_src=[]
 # Only exact already archived source fields with explicit fixture names, no re-authoring.
 for k in ('cases','programs','refusals'):
  v=ref.get(k,[])
  if isinstance(v,list):
   for z in v:
    if isinstance(z,dict) and isinstance(z.get('source'),str):found_src.append(z['source'].encode())
 for i,raw in enumerate(found_src[:3]):compiler_cases.append({'id':f+'-'+str(i),'image':'compiler','source_hex':raw.hex()})
for k,raw in [('bytesum',(root/'examples/hia_bootstrap/bytesum.hepta').read_bytes()),('original-classic',(root/'examples/hia_bootstrap/selfhost.hepta').read_bytes()),('old-semantic',(pre/'old-semantic.hepta').read_bytes()),('new-semantic',(pre/'new-semantic.hepta').read_bytes())]:compiler_cases.append({'id':k,'image':'compiler','source_hex':raw.hex(),'capture_full':k=='bytesum'})
comp_rows=[]
for start in range(0,len(compiler_cases),24):
 batch=compiler_cases[start:start+24];a=run_observer(f'compiler-{start}-old',{'compiler':bundles['old']},batch,extra);b=run_observer(f'compiler-{start}-new',{'compiler':bundles['new']},batch,extra);need(norm(a)==norm(b),'actual same-input full compiler source/output/workspace differs '+str(start));comp_rows.extend(a['cases'])
need(builder.require_cold(b3,cold)==(before,classic,coldraw) and original_child.read_bytes()==child_raw,'original current frozen source/ B3/cold/observer unchanged')
summary={'status':'SCOPED_PURE_KEYWORD_INTERVAL_PACKING_CORRECTNESS_PASS','source_cold_sha256':sha(coldraw),'source_manifest_sha256':legacy._phase_manifest_digest(before),'historical_original_observer_cases_per_arm':5113,'explicit_full_snapshot_cases_per_arm':len(explicit_rows),'independent_VM_cases':len(vmrows),'actual_trap_pairs':len(traps),'actual_same_input_compiler_cases_per_arm':len(comp_rows),'ordinary_names_programs':len(seen),'candidate_own_B1_B2_recurrence':True,'source_semantic_sha256':for_build[0]['semantic_source_sha256'],'candidate_semantic_sha256':for_build[1]['semantic_source_sha256'],'original_bundle_sha256':for_build[0]['bundle_sha256'],'candidate_bundle_sha256':for_build[1]['bundle_sha256'],'original_full_keyword_qualified':False,'default_changed':False,'timed_A_B_performed':False,'authority':'DENY_ALL'};dump(out/'qualification.json',summary);print(json.dumps(summary,sort_keys=True))
