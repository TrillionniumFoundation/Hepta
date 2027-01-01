import hashlib,json,tarfile,zipfile
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parent
BASE=Path('/home/agent/HeptaRuntimeTasks/hia-root-a79e-retained-library-originals')
ARCHIVE=BASE/'HIA_b931_db57_Linux_Combined_Release_53147431744.zip'
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def git(kind,b):return hashlib.sha1(kind.encode()+b' '+str(len(b)).encode()+b'\0'+b).hexdigest()
def verify(b,ref):
 p=pin(b);assert p['bytes']==ref['bytes'] and p['sha256']==ref['sha256'];return p
class Measured:
 def __init__(self,stream):self.stream=stream;self.size=0;self.hash=hashlib.sha256()
 def read(self,n=-1):
  b=self.stream.read(n);self.size+=len(b);self.hash.update(b);return b
with zipfile.ZipFile(ARCHIVE) as outer:
 assert set(outer.namelist())=={'archive.json','manifest.json','hepta-core-runtime-release.tar.gz'}
 archive=json.loads(outer.read('archive.json'));manifest_raw=outer.read('manifest.json');verify(manifest_raw,archive['manifest']);manifest=json.loads(manifest_raw)
 assert manifest['sources']=={'hepta':{'commit':'b9319740f37d115735655490a5f3a89a5132cd19','tree':'a12e52ce85da0ad483b8fc8b68351335323bb7b7'},'runtime':{'commit':'db57d18fba2ea3b3cee3cc5a97ab5467a6d32d2f','tree':'824f47f15aaee9ebba5dbaea51cb1bfe33318734'}}
 expected=manifest['files'];assert len(expected)==13993 and archive['members']==13994
 selected={'manifest.json','qualification/source-before.json','qualification/formal-admission.json','qualification/cold.json','qualification/language.json','qualification/language.assertions.json','qualification/mcp.json','config/hia-source-pair.json','src/mcp/hia_tool_catalog.json','core/source/docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json'}
 captured={};observed={};core={}
 with outer.open('hepta-core-runtime-release.tar.gz') as compressed:
  measured=Measured(compressed)
  with tarfile.open(fileobj=measured,mode='r|gz') as tar:
   for member in tar:
    path=PurePosixPath(member.name)
    assert not path.is_absolute() and '..' not in path.parts and path.parts[0]=='hepta-core-runtime'
    name='/'.join(path.parts[1:]);assert name and name not in observed
    assert member.isfile() and member.linkname=='' and member.uid==member.gid==0
    if name!='manifest.json':
     ref=expected[name];assert member.size==ref['bytes'] and member.mode==int(ref['mode'],8),(name,'size/mode')
    else:assert member.size==len(manifest_raw)
    hasher=hashlib.sha256();blob=hashlib.sha1(b'blob '+str(member.size).encode()+b'\0');size=0;parts=[];prefix=b''
    f=tar.extractfile(member);assert f is not None
    with f:
     while True:
      b=f.read(1048576)
      if not b:break
      if len(prefix)<64:prefix=(prefix+b)[:64]
      hasher.update(b);blob.update(b);size+=len(b)
      if name in selected:parts.append(b)
    assert size==member.size
    row={'bytes':size,'sha256':hasher.hexdigest(),'mode':format(member.mode,'04o')}
    if name=='manifest.json':assert b''.join(parts)==manifest_raw
    else:assert row==expected[name],name
    observed[name]=row
    if name in selected:captured[name]=b''.join(parts)
    if name.startswith('core/source/'):
     relative=name[len('core/source/'):]
     core[relative]={'path':relative,'bytes':size,'sha256':row['sha256'],'git_blob':blob.hexdigest(),'mode':'100755' if member.mode & 0o111 else '100644'}
    if name in ('bin/hepta-runtime','bin/hepta-runtime-jobctl'):
     assert prefix[:6]==b'\x7fELF\x02\x01' and int.from_bytes(prefix[18:20],'little')==62
    if len(observed)%4000==0:print(json.dumps({'package_members_hashed':len(observed),'core_files_hashed':len(core)}),flush=True)
  while measured.read(1048576):pass
 assert measured.size==archive['archive']['bytes']==227107181
 assert measured.hash.hexdigest()==archive['archive']['sha256']=='f2da4f14db5ad682d52e3ae755ec7de4cb7b0930d7a0f348364deb4f53eff307'
 assert set(observed)==set(expected)|{'manifest.json'} and len(observed)==13994
 assert len(core)==7452 and sum(r['bytes'] for r in core.values())==301410124
 tree={}
 for path,row in core.items():
  parts=path.split('/');at=tree
  for part in parts[:-1]:at=at.setdefault(part,{})
  assert parts[-1] not in at;at[parts[-1]]=(row['mode'],row['git_blob'])
 def tree_sha(node):
  rows=[]
  for name,value in node.items():
   if isinstance(value,dict):mode='40000';sha=tree_sha(value);order=(name+'/').encode()
   else:mode,sha=value;order=name.encode()
   rows.append((order,mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(sha)))
  return git('tree',b''.join(body for _,body in sorted(rows)))
 actual_core_tree=tree_sha(tree);assert actual_core_tree=='a12e52ce85da0ad483b8fc8b68351335323bb7b7'
 assert captured['core/source/docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json']==captured['src/mcp/hia_tool_catalog.json']
 verify(captured['qualification/source-before.json'],manifest['source_manifest'])
 for kind,name in [('cold','qualification/cold.json'),('formal','qualification/formal-admission.json'),('language','qualification/language.json'),('language_assertions','qualification/language.assertions.json'),('mcp','qualification/mcp.json')]:
  verify(captured[name],manifest['qualification'][kind])
 outdir=ROOT/'release-selected-originals';outdir.mkdir(exist_ok=True)
 refs={}
 for name,b in captured.items():
  filename=name.replace('/','__');(outdir/filename).write_bytes(b);refs[name]={'local_name':filename,**pin(b)}
 (ROOT/'release-selected-originals-index.json').write_text(json.dumps(refs,sort_keys=True,indent=2)+'\n')
 review={'schema':'hepta.audit.b931-db57-complete-package-byte-root-review.v1','status':'PASS_ALL_PACKAGE_BYTES_MODES_AND_COMPLETE_CORE_TREE',
  'archive_id':18407944603,'run_id':53147431744,'run_attempt':1,'source_pair':manifest['sources'],
  'outer_zip':{'bytes':237471020,'sha256':'1717002dbce516f44d9a8f3b2cdc3c03887a294eab3eae0ed64f369e25f709a9'},
  'gzip':archive['archive'],'manifest':archive['manifest'],'verified_members':len(observed),'verified_member_bytes':sum(r['bytes'] for r in observed.values()),
  'core_files_read_completely':len(core),'core_bytes_read_completely':sum(r['bytes'] for r in core.values()),'computed_core_tree':actual_core_tree,
  'runtime_binary':observed['bin/hepta-runtime'],'jobctl_binary':observed['bin/hepta-runtime-jobctl'],'cold_B3':observed['core/cold-B3.bin'],
  'full_source_catalog_bytes_identical':True,'original_qualification_pins_matched':True,'scope':manifest['scope'],
  'new_binary_execution':False,'new_service_installation':False,'runtime_source_metadata_is_not_a_claim_that_all_runtime_sources_are_shipped':True}
 (ROOT/'release-combined-package-root-review.json').write_text(json.dumps(review,sort_keys=True,indent=2)+'\n')
 print(json.dumps(review),flush=True)
