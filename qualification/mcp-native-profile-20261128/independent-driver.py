from pathlib import Path
import os,sys,json,hashlib,subprocess,tarfile,time,gzip,shutil,traceback
os.umask(0o022)
b=Path('/Users/qianqi/work/hia-root-unified-cold-20261127-2ac5');repo=b/'http-native-profile-integration-v1/source';out=b/'mcp-native-profile-evidence-import-v1';out.mkdir(mode=0o700,exist_ok=False);(out/'driver.py').write_text(sys.argv[1]);start=time.monotonic();report={}
remote='/home/qq/hia-kernel-expanded18-union-20261128-2ac5/mcp-native-profile-complete-evidence-v1';capture=out/'capture';sha=lambda x:hashlib.sha256(x).hexdigest()
def exact_read(stream,count):
 result=bytearray()
 while len(result)<count:
  part=stream.read(count-len(result))
  assert part,'unexpected EOF';result.extend(part)
 return bytes(result)
try:
 p=subprocess.run(['scp','-qr','ai395:'+remote,str(capture)],capture_output=True,timeout=300);(out/'scp.stdout').write_bytes(p.stdout);(out/'scp.stderr').write_bytes(p.stderr);assert p.returncode==0,p.stderr
 terminal=json.loads((capture/'terminal.json').read_bytes());assert terminal['status']=='COMPLETE_EVIDENCE_CAPTURE_AND_FULL_READBACK_PASS'
 raw=(capture/'manifest.json').read_bytes();assert len(raw)==22580541 and sha(raw)=='640391b1477893abd5617bc4110cc339595e6dd7334b369199fe0f2e8d9915d1';assert gzip.decompress((capture/'manifest.json.gz').read_bytes())==raw
 manifest=json.loads(raw);assert manifest['schema']=='hepta.full-evidence-git-and-chunk-cas.v1';assert manifest['git_reference']['commit']=='c7e19fe852ca57b78c77441d3ad2969ac198860e'
 commit=manifest['git_reference']['commit'];assert subprocess.check_output(['git','rev-parse',commit+'^{tree}'],cwd=repo,text=True).strip()==manifest['git_reference']['tree']
 tree={}
 for item in subprocess.check_output(['git','ls-tree','-rz','--full-tree',commit],cwd=repo).split(b'\0'):
  if not item:continue
  header,name=item.split(b'\t',1);mode,kind,oid=header.decode().split();assert kind=='blob';tree[name.decode()]={'oid':oid,'mode':mode}
 objects=out/'verified-objects';objects.mkdir(mode=0o700);seen=set()
 for shard in manifest['shards']:
  p=capture/shard['name'];data=p.read_bytes();assert len(data)==shard['bytes']and sha(data)==shard['sha256']
  with tarfile.open(p,'r:gz')as tar:
   for item in tar:
    assert item.isfile()and item.name.startswith('objects/');oid=item.name.split('/')[1];assert len(oid)==64 and oid not in seen and oid in manifest['objects']
    data=tar.extractfile(item).read();assert len(data)==manifest['objects'][oid]['bytes']and sha(data)==oid and manifest['objects'][oid]['shard']==shard['name'];(objects/oid).write_bytes(data);seen.add(oid)
 assert seen==set(manifest['objects'])
 wanted=sorted({r['git_blob']for r in manifest['files'].values()if 'git_blob'in r});git_info={};process=subprocess.Popen(['git','cat-file','--batch'],cwd=repo,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 try:
  for oid in wanted:
   process.stdin.write((oid+'\n').encode());process.stdin.flush();header=process.stdout.readline().decode().split();assert header[0]==oid and header[1]=='blob';size=int(header[2]);content_sha=hashlib.sha256();object_sha=hashlib.sha1(b'blob '+str(size).encode()+b'\0');remaining=size
   while remaining:
    data=exact_read(process.stdout,min(32<<20,remaining));remaining-=len(data);content_sha.update(data);object_sha.update(data)
   assert exact_read(process.stdout,1)==b'\n'and object_sha.hexdigest()==oid
   git_info[oid]={'bytes':size,'sha256':content_sha.hexdigest()}
  process.stdin.close();assert process.wait(timeout=30)==0;assert not process.stderr.read()
 finally:
  if process.poll()is None:process.kill();process.wait()
 (out/'verified-git-objects.json').write_text(json.dumps(git_info,sort_keys=True,indent=2)+'\n')
 for logical,row in manifest['files'].items():
  if 'git_blob'in row:
   oid=row['git_blob'];assert tree[row['git_path']]['oid']==oid and git_info[oid]['bytes']==row['bytes']and git_info[oid]['sha256']==row['sha256'],logical
  else:
   h=hashlib.sha256();count=0
   for oid in row['chunks']:
    with(objects/oid).open('rb')as stream:
     while data:=stream.read(32<<20):count+=len(data);h.update(data)
   assert count==row['bytes']and h.hexdigest()==row['sha256'],logical
 def logical_bytes(name):
  row=manifest['files'][name]
  if 'git_blob'in row:data=subprocess.check_output(['git','cat-file','blob',row['git_blob']],cwd=repo)
  else:data=b''.join((objects/x).read_bytes()for x in row['chunks'])
  assert len(data)==row['bytes']and sha(data)==row['sha256'];return data
 sparse=[]
 for name in sorted(manifest['files']):
  if name.startswith('mcp-http-event-phase100-comparison-v2/case-')and name.endswith('/complete-state.json'):
   row=json.loads(logical_bytes(name));assert row['schema']=='hepta.complete-zero-default-buffer.v1'and row['default_byte']==0 and row['size']==402653184 and row['chunk_size']==65536
   pieces={x['offset']:x for x in row['nonzero_chunks']};assert len(pieces)==len(row['nonzero_chunks']);h=hashlib.sha256();zero=bytes(65536);parent=name.rsplit('/',1)[0]
   for offset in range(0,row['size'],row['chunk_size']):
    item=pieces.pop(offset,None)
    if item:
     packed=logical_bytes(parent+'/'+item['path']);assert sha(packed)==item['compressed_sha256'];data=gzip.decompress(packed);assert len(data)==item['bytes']==65536 and sha(data)==item['sha256'];h.update(data)
    else:h.update(zero)
   assert not pieces and h.hexdigest()==row['sha256'];sparse.append({'path':name,'bytes':row['size'],'sha256':row['sha256']})
 assert len(sparse)==44
 (out/'complete-event-buffer-reconstruction.json').write_text(json.dumps(sparse,sort_keys=True,indent=2)+'\n')
 result=json.loads(logical_bytes('mcp-native-profile-controls-v2/original393/result.json'));assert result['passed']and result['reported_tests']==393 and not result['timed_out']and result['all_original_test_modules_byte_identical']
 raw=logical_bytes('mcp-native-profile-controls-v2/original-current10-new17-Linux47.stderr');assert b'Ran 74 tests in 'in raw and b'\nOK\n'in raw and b'skipped='not in raw
 for role in ['stdio','http']:
  result=json.loads(logical_bytes('mcp-native-profile-controls-v2/literal-'+role+'/qualification.json'));assert result['passed']and result['passed_cases']==1191
 for scope in ['original-http-metadata-native-seeds','original-http-metadata-pinned-b3']:
  result=json.loads(logical_bytes('mcp-native-profile-controls-v2/'+scope+'/qualification.json'));assert result['passed']and result['passed_checks']==59
 before=json.loads(logical_bytes('mcp-native-profile-controls-v2/complete-source-before.json'));after=json.loads(logical_bytes('mcp-native-profile-controls-v2/complete-source-after.json'));assert before==after and len(before)==9393
 report={'status':'COMPLETE_EVIDENCE_INDEPENDENTLY_VERIFIED','logical_files':len(manifest['files']),'logical_bytes':sum(r['bytes']for r in manifest['files'].values()),'git_referenced_files':sum(1 for r in manifest['files'].values()if 'git_blob'in r),'verified_git_blobs':len(git_info),'verified_chunks':len(seen),'complete_event_buffer_snapshots':len(sparse),'complete_event_buffer_bytes':sum(r['bytes']for r in sparse),'manifest_sha256':'640391b1477893abd5617bc4110cc339595e6dd7334b369199fe0f2e8d9915d1','source_bytes_and_modes_unchanged':True,'seconds':time.monotonic()-start,'whole_release_qualified':False}
except BaseException as e:report={'status':'FAILED','error':repr(e),'traceback':traceback.format_exc(),'seconds':time.monotonic()-start};raise
finally:
 (out/'terminal.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps(report),flush=True)
