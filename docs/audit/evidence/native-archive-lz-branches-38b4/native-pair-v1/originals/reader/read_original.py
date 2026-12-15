"""Read the sole native archive A/B artifact. No product import or execution."""
from pathlib import Path,PurePosixPath
import argparse,ast,gzip,hashlib,io,json,stat,struct,traceback,zipfile

RUN=49588145136
JOB=152697704814
HEAD='83381f2d5819b141d3134afb615f8b1637b6eb3d'
SOURCE_HEAD='aa91273099b1b7e4b358d7e4e19bb2b3263753d3'
SOURCE_TREE='4631ffb3b1c0f1459361e0c22c1bf33d5c4dc94b'
OBSERVER='36be445d9f96efef996dde60832a60cc20ae9808'
CANDIDATE='e1fbdc0ed0fbbfc8cc7faf328194330401ed7467'

def need(value,message):
 if not value:raise ValueError(message)
def pin(raw):
 return dict(bytes=len(raw),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),sha256=hashlib.sha256(raw).hexdigest())
def wire(value):return (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
def checked_pin(raw,expected):
 need(pin(raw)==expected,'complete pin differs')
 return raw
def merkle(entries):
 root={}
 for e in entries:
  at=root;parts=e['path'].split('/')
  for part in parts[:-1]:at=at.setdefault(part,{})
  need(parts[-1] not in at,'duplicate source path')
  at[parts[-1]]=(e['mode'],e['git_blob'])
 def tree(d):
  parts=[]
  for name,value in sorted(d.items(),key=lambda x:(x[0]+('/' if isinstance(x[1],dict) else '')).encode()):
   mode,sha=('40000',tree(value)) if isinstance(value,dict) else value
   parts.append(mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(sha))
  raw=b''.join(parts)
  return hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
 return tree(root)
def archive_members(raw):
 need(raw[:8]==b'HIAQAR01' and len(raw)>=64,'archive header')
 count,nodes,plan_size=struct.unpack_from('<3Q',raw,8)
 at=64;members={}
 for _ in range(count):
  need(len(raw)-at>=176,'archive record extent')
  size_name,size=struct.unpack_from('<2Q',raw,at)
  need(1<=size_name<=127 and size<=len(raw)-at-176,'archive payload extent')
  name=raw[at+48:at+176]
  need(name[size_name:]==bytes(128-size_name),'archive name padding')
  name=name[:size_name].decode('ascii')
  need(name not in members,'duplicate archive member')
  payload=raw[at+176:at+176+size]
  need(hashlib.sha256(payload).digest()==raw[at+16:at+48],'archive member SHA')
  members[name]=payload;at+=176+size
 need(at==len(raw),'archive suffix')
 return dict(count=count,nodes=nodes,plan_size=plan_size,plan_sha256=raw[32:64].hex()),members
def bind_data_decoders(observer,decoder):
 need(pin(observer)['git_blob']==OBSERVER,'fixed observer for data functions')
 need(pin(decoder)['git_blob']=='5ee1ef7bf39559a083ce61c1777e4104442356b9','fixed independent data decoder')
 nodes=[n for n in ast.parse(observer).body if isinstance(n,ast.FunctionDef) and n.name in ('require','fingerprint','decode_journal')]
 data=[n for n in ast.parse(decoder).body if isinstance(n,ast.FunctionDef) and n.name=='decode']
 need(len(nodes)==3 and len(data)==1,'closed pure data function inventory')
 ns=dict(struct=struct,U64=(1<<64)-1,OLD=b'HIAQAZ01',NEW=b'HIAQAZ02',MAX_RAW=65504,MAX_ENCODED=65536)
 exec(compile(ast.Module(body=nodes+data,type_ignores=[]),'fixed_original_data_decoders','exec'),ns)
 return ns['decode'],ns['decode_journal']

def lz_coverage(raw):
 at=0;direct={}
 counts=dict(mode2_direct_frames=0,mode2_backref_frames=0,literal_tokens=0,match_tokens=0,literal_bytes=0,match_bytes=0,tail_matches_5_bytes=0,tail_matches_6_bytes=0,tail_matches_7_bytes=0)
 while at<len(raw):
  magic,size,payload,mode=struct.unpack_from('<8s3Q',raw,at)
  backref=magic==b'HIAQAZ03'
  if backref:
   prior,=struct.unpack_from('<Q',raw,at+32);encoded=direct[prior];extent=40
  else:
   extent=32+payload;encoded=raw[at:at+extent];direct[at]=encoded
  _,_,_,selected_mode=struct.unpack_from('<8s3Q',encoded)
  if selected_mode==2:
   counts['mode2_backref_frames' if backref else 'mode2_direct_frames']+=1
   pos=32
   while pos<len(encoded):
    remaining=len(encoded)-pos
    token,amount=struct.unpack_from('<BH',encoded,pos);pos+=3
    if token==0:
     counts['literal_tokens']+=1;counts['literal_bytes']+=amount;pos+=amount
    else:
     need(token==1 and amount>=8,'already decoded match')
     counts['match_tokens']+=1;counts['match_bytes']+=amount
     if remaining in (5,6,7):counts['tail_matches_'+str(remaining)+'_bytes']+=1
     pos+=2
   need(pos==len(encoded),'coverage complete validated token stream')
  at+=extent
 need(at==len(raw),'coverage complete validated journal')
 return counts

def safe_name(name):
 parts=PurePosixPath(name)
 need(not parts.is_absolute() and '\\' not in name and '\0' not in name and all(x not in ('.','..','') for x in parts.parts),'unsafe ZIP member')
 return name

p=argparse.ArgumentParser()
p.add_argument('--archive',required=True);p.add_argument('--artifact',required=True)
p.add_argument('--run',required=True);p.add_argument('--jobs',required=True)
p.add_argument('--decoder',required=True)
p.add_argument('--output',required=True)
args=p.parse_args()
out=Path(args.output)
need(not out.exists(),'new readback output required');out.mkdir(mode=0o700)
result=dict(schema='hepta.audit.native-archive-lz-artifact-readback.v1',passed=False,
 native_execution=False,product_execution=False,run=RUN,job=JOB,
 whole_cold_qualified=False,current_composition_qualified=False)
try:
 run=json.loads(Path(args.run).read_bytes());jobs=json.loads(Path(args.jobs).read_bytes())
 artifact=json.loads(Path(args.artifact).read_bytes())
 need(run['id']==RUN and run['head_sha']==HEAD and run['run_attempt']==1 and run['status']=='completed','fixed original completed run')
 selected=[j for j in jobs['jobs'] if j['id']==JOB]
 need(len(selected)==1 and selected[0]['status']=='completed','fixed original completed job')
 need(artifact['workflow_run']['id']==RUN and artifact['workflow_run']['head_sha']==HEAD and artifact['expired'] is False,'artifact run identity')
 need(artifact['name']=='native-archive-lz-branches-component-v1-'+str(RUN),'artifact name')
 raw_zip=Path(args.archive).read_bytes()
 need(len(raw_zip)==artifact['size_in_bytes'],'artifact byte count')
 digest=artifact.get('digest')
 if digest is not None:need(digest=='sha256:'+pin(raw_zip)['sha256'],'artifact API digest')
 result.update(archive=pin(raw_zip),official_run_conclusion=run['conclusion'],official_job_conclusion=selected[0]['conclusion'],artifact_id=artifact['id'])
 members={};inventory=[]
 with zipfile.ZipFile(io.BytesIO(raw_zip)) as z:
  for item in z.infolist():
   name=safe_name(item.filename)
   need(name not in members,'duplicate ZIP member')
   need(not item.flag_bits&1 and not stat.S_ISLNK(item.external_attr>>16),'encrypted/symlink ZIP member')
   value=z.read(item)
   need(len(value)==item.file_size,'ZIP uncompressed length')
   members[name]=value
   inventory.append(dict(path=name,crc32=item.CRC,compressed_bytes=item.compress_size,mode=item.external_attr>>16,**pin(value)))
 (out/'MANIFEST.json').write_bytes(wire(dict(archive=pin(raw_zip),members=inventory)))
 inputs_names=[n for n in members if n.endswith('INPUTS.json')]
 need(len(inputs_names)==1,'unique inputs record')
 base=inputs_names[0][:-len('INPUTS.json')]
 def original(name,required=True):
  raw=members.get(base+name)
  if required:need(raw is not None,'missing original '+name)
  return raw
 inputs=json.loads(original('INPUTS.json'))
 decoder_raw=Path(args.decoder).read_bytes()
 decode,decode_journal=bind_data_decoders(original('observe_component.py'),decoder_raw)
 need(inputs['source_head']==SOURCE_HEAD and inputs['source_tree']==SOURCE_TREE and inputs['runner_head']==HEAD and int(inputs['run_id'])==RUN,'original inputs binding')
 need(inputs['body_seconds']==180 and inputs['cleanup_seconds']==3 and inputs['compiler_seconds']==30,'original inputs budgets')
 need(pin(original('observe_component.py'))['git_blob']==OBSERVER,'original observer bytes')
 need(pin(original('CANDIDATE_ARCHIVE.hepta'))['git_blob']==CANDIDATE,'original candidate bytes')
 need(inputs['candidate']==pin(original('CANDIDATE_ARCHIVE.hepta')) and inputs['observer']==pin(original('observe_component.py')),'input pins')
 captures=original('originals/CAPTURES.jsonl',False)
 events=[];objects={};roles={}
 if captures is not None:
  for line in captures.splitlines():
   event=json.loads(line);name=event['object']
   need(name==event['raw']['git_blob']+'.gz','content-addressed object name')
   need(0<=event['raw']['bytes']<=64<<20,'readback object size bound')
   encoded=original('originals/objects/'+name)
   checked_pin(encoded,event['compressed'])
   if name not in objects:
    with gzip.GzipFile(fileobj=io.BytesIO(encoded)) as stream:value=stream.read(event['raw']['bytes']+1)
    checked_pin(value,event['raw']);objects[name]=event['raw']
   else:need(objects[name]==event['raw'],'object alias pin')
   events.append(event);roles.setdefault(event['role'],[]).append(event)
  def get_raw(p):
   name=p['git_blob']+'.gz'
   need(objects.get(name)==p,'requested original object missing')
   value=gzip.decompress(original('originals/objects/'+name))
   return checked_pin(value,p)
  def role_suffix(suffix):
   chosen=[e for e in events if e['role'].endswith(suffix)]
   need(len(chosen)==1,'unique capture role '+suffix)
   return get_raw(chosen[0]['raw'])
  custody_raw=original('originals/CUSTODY.json',False)
  if custody_raw is not None:
   custody=json.loads(custody_raw)
   need(custody['events']==len(events) and custody['unique_objects']==len(objects) and custody['manifest']==pin(captures) and custody['full_object_readback'] is True,'original custody summary')
   actual_encoded=sum(len(value) for name,value in members.items() if name.startswith(base+'originals/objects/') and not name.endswith('/'))
   need(custody['compressed_bytes']==actual_encoded and custody['raw_unique_bytes']==sum(p['bytes'] for p in objects.values()),'custody byte totals')
  result['custody']=dict(events=len(events),unique_objects=len(objects),raw_unique_bytes=sum(p['bytes'] for p in objects.values()),original_custody_present=custody_raw is not None)
 result['members']=dict(files=len(inventory),expanded_bytes=sum(x['bytes'] for x in inventory))
 outer_raw=original('originals/RESULT.json',False)
 component_raw=original('originals/COMPONENT-RESULT.json',False)
 outer=json.loads(outer_raw) if outer_raw is not None else None
 component=json.loads(component_raw) if component_raw is not None else None
 for name in ('INPUTS.json','INVOCATION-EXIT.json','invocation.stdout','invocation.stderr',
              'originals/RESULT.json','originals/COMPONENT-RESULT.json','originals/owner.json',
              'originals/owner.json.request.json','originals/component.stdout','originals/component.stderr',
              'originals/owner.json.stdout.log','originals/owner.json.stderr.log','originals/CUSTODY.json'):
  raw=original(name,False)
  if raw is not None:
   target=out/'selected'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
 result['outer_result']=None if outer_raw is None else pin(outer_raw)
 result['component_result']=None if component_raw is None else pin(component_raw)
 result['native_result']=None if outer is None or component is None else bool(outer.get('passed') and component.get('passed'))
 if outer is not None and component is not None:
  need(component['independent_codec_decoder']==pin(decoder_raw),'actual fixed independent decoder pin')
  need(outer['source_head']==SOURCE_HEAD and outer['source_tree']==SOURCE_TREE and component['source_head']==SOURCE_HEAD and component['source_tree']==SOURCE_TREE,'actual source binding')
  for doc in (outer,component):
   need(doc['body_seconds']==180 and doc['cleanup_seconds']==3 and doc['candidate_commit']=='50703155fb5593e5d402b62092489cd6e5bab40e','report fixed inputs')
  before_zip=role_suffix('/before.SOURCE.json.gz');after_zip=role_suffix('/after.SOURCE.json.gz')
  before_raw=gzip.decompress(before_zip);after_raw=gzip.decompress(after_zip)
  before=json.loads(before_raw);after=json.loads(after_raw)
  for snap in (before,after):
   need(snap['head']==SOURCE_HEAD and snap['tree']==SOURCE_TREE and snap['files']==11239 and snap['bytes']==704286500,'source map header')
   need(len(snap['entries'])==11239 and sum(e['bytes'] for e in snap['entries'])==704286500 and merkle(snap['entries'])==SOURCE_TREE,'complete source Git map')
   for entry in snap['entries']:
    state=entry['physical']
    need(len(state)==9 and all(type(v)is int for v in state) and state[5]==1 and state[6]==entry['bytes'] and stat.S_IMODE(state[2])==(int(entry['mode'],8)&0o777),'physical source entry')
  need(outer['before']['map']==pin(before_raw) and outer['after']['map']==pin(after_raw),'source report map pins')
  result['source_before_after_equal']=before==after
  result['source_map_pins']=dict(before=pin(before_raw),after=pin(after_raw))
  (out/'selected/before.SOURCE.json.gz').write_bytes(before_zip)
  (out/'selected/after.SOURCE.json.gz').write_bytes(after_zip)
  result['native_compiler_calls']=len(component['native_compiler_calls'])
  result['native_controls']=len(component['native_controls'])
  for i,call in enumerate(component['native_compiler_calls']):
   need(call['index']==i and call['timeout_seconds']==30,'compiler order/budget')
   for name in ('tool_pin','input','stdout','stderr'):
    if name in call:get_raw(call[name])
  for call in component['native_controls']:
   need(call['timeout_seconds']==183,'original native ceiling')
   for name in ('image','request','stdout','stderr','archive'):
    if name in call:get_raw(call[name])
  comparisons=[]
  for pair in component['pairs']:
   if set(pair['lanes'])!={'old','new'}:continue
   old,new=pair['lanes']['old'],pair['lanes']['new']
   if 'archive' not in old or 'archive' not in new:continue
   plan=role_suffix('/inputs/'+pair['name']+'.plan')
   old_journal=get_raw(old['physical_journal']);new_journal=get_raw(new['physical_journal'])
   logical,codec_counts=decode_journal(old_journal,decode)
   need(logical==get_raw(pair['expected_logical_journal']),'complete logical journal versus retained independent oracle')
   for lane in (old,new):
    need(pin(logical)==lane['logical_journal'] and all(lane[name]==value for name,value in codec_counts.items()),'recorded complete codec decode')
   coverage=lz_coverage(old_journal)
   old_receipt=get_raw(old['driver']['stdout']);new_receipt=get_raw(new['driver']['stdout'])
   old_archive=get_raw(old['archive']['archive']);new_archive=get_raw(new['archive']['archive'])
   old_seal=get_raw(old['archive']['stdout']);new_seal=get_raw(new['archive']['stdout'])
   need(old_journal==new_journal and old_receipt==new_receipt and old_archive==new_archive and old_seal==new_seal,'complete paired physical bytes')
   need(len(old_receipt)==64 and old_receipt[:8]==b'HIAQOK01' and struct.unpack_from('<3Q',old_receipt,8)==(pair['nodes'],len(plan),len(old_journal)) and old_receipt[32:]==hashlib.sha256(old_journal).digest(),'driver original receipt')
   header,payloads=archive_members(old_archive)
   need(header['nodes']==pair['nodes'] and header['plan_size']==len(plan) and header['plan_sha256']==hashlib.sha256(plan).hexdigest(),'archive plan binding')
   need(len(old_seal)==128 and old_seal[:8]==b'HIAQAS01' and struct.unpack_from('<3Q',old_seal,8)==(len(payloads),len(old_archive),pair['nodes']) and old_seal[32:64]==hashlib.sha256(plan).digest() and old_seal[64:96]==hashlib.sha256(old_journal).digest() and old_seal[96:]==hashlib.sha256(old_archive).digest(),'archive original receipt')
   for tag,lane in (('old',old),('new',new)):
    need({name:pin(raw) for name,raw in payloads.items()}==lane['archive']['members'],'complete recorded member map')
    for name,value in payloads.items():
     chosen=roles.get('driver-phase:'+pair['name']+'-'+tag+'/'+name,[])
     need(len(chosen)==1 and get_raw(chosen[0]['raw'])==value,'actual driver member')
    refusal=lane.get('changed_journal_refusal')
    if refusal is not None:need(refusal['returncode']==74 and get_raw(refusal['stdout'])==b'' and get_raw(refusal['stderr'])==b'' and get_raw(refusal['archive'])==b'','changed journal original rejection')
   comparisons.append(dict(name=pair['name'],nodes=pair['nodes'],order=pair['order'],same_physical_inputs_and_outputs=True,
    archive_old_ns=old['archive']['elapsed_ns'],archive_new_ns=new['archive']['elapsed_ns'],
    archive_old_over_new=old['archive']['elapsed_ns']/new['archive']['elapsed_ns'],
    driver_old_ns=old['driver']['elapsed_ns'],driver_new_ns=new['driver']['elapsed_ns'],
    physical_chunks=old['physical_chunks'],backrefs=old['backrefs'],physical_journal=pin(old_journal),
    archive=pin(old_archive),driver_receipt=pin(old_receipt),archive_receipt=pin(old_seal),logical_journal=pin(logical),lz_coverage=coverage))
  result['comparisons']=comparisons
  if result['native_result']:
   need(run['conclusion']=='success' and selected[0]['conclusion']=='success','official success differs')
   need(before==after and outer['source_bytes_modes_and_physical_unchanged'] is True,'success source equality')
   need(outer['component_result']==pin(component_raw),'component link')
   owner=outer['owner']
   need(owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==0 and owner['supervisor_returncode']==0 and owner['cleanup']['complete'] is True and owner['cleanup']['observed_echild'] is True,'original owner success')
   need(len(comparisons)==2 and len(component['native_controls'])==10,'complete finite controls')
   need(all(c.get('returncode')==0 and not c.get('timed_out',False) for c in component['native_compiler_calls']),'successful compiler calls')
 result['passed']=True
 result['scope']='Original ZIP/object/capture/source-map/receipt/member readback; native outcome is separate; timings include the original invocation wrapper.'
except BaseException:
 result['error']=traceback.format_exc()
finally:
 (out/'READBACK.json').write_bytes(wire(result))
 print(json.dumps(result,sort_keys=True,indent=2))
raise SystemExit(0 if result['passed'] else 1)
