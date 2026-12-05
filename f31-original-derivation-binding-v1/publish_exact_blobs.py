"""Publish exact original delivery byte blobs only; do not publish any ref or execute artifacts."""
from pathlib import Path
import base64,hashlib,json,subprocess,sys,time
BASE=Path('/home/alex/HeptaRuntimeTasks/hia-f31-original-derivation-readback-a0c846c577cc-v1')
OUT=BASE/'git-blob-readback-v1'
REPO='TrillionniumFoundation/Hepta'
def pin(b):
 return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def write(p,b):
 with p.open('xb') as f:f.write(b)
 assert p.read_bytes()==b
def save(p,o):write(p,(json.dumps(o,sort_keys=True,indent=2)+'\n').encode())
def api(label,args):
 before=time.monotonic_ns()
 with (OUT/(label+'.stdout.json')).open('xb') as out,(OUT/(label+'.stderr')).open('xb') as err:
  r=subprocess.run(['/usr/bin/gh','api',*args],stdout=out,stderr=err,timeout=30,check=False)
 assert r.returncode==0,(label,r.returncode)
 return json.loads((OUT/(label+'.stdout.json')).read_bytes()),time.monotonic_ns()-before
def main():
 start=time.monotonic_ns();payload=sys.stdin.buffer.read();spec=json.loads(payload)
 assert spec['source_head']=='d21c6f7e9d1ff317a58124d03a3cc5c66e8ddd95'
 assert not OUT.exists();OUT.mkdir(mode=0o700)
 write(OUT/'input.json',payload);write(OUT/'publisher.py',Path(__file__).read_bytes())
 assert json.loads((BASE/'independent-binding-report.json').read_bytes())['passed'] is True
 assert json.loads((BASE/'frontend-full-byte-binding-report.json').read_bytes())['passed'] is True
 manifest=json.loads((BASE/'delivery-manifest.json').read_bytes());assert len(manifest['files'])==13
 paths={r['path'] for r in spec['changes']}
 assert paths=={'native/bootstrap/linux-x86_64/bin/hia-cold-build','native/bootstrap/linux-x86_64/bin/hia-cold-qualification-driver','native/bootstrap/linux-x86_64/manifest.json','native/frontend/linux-x86_64/bin/hia-native-distribution','native/frontend/linux-x86_64/manifest.json'}
 records=[]
 for i,row in enumerate(spec['changes']):
  path=row['path'];b=(BASE/'product'/path).read_bytes();actual=pin(b)
  assert actual=={'bytes':row['after']['size'],'sha256':row['after']['sha256'],'git_blob':row['after']['sha']}
  assert actual=={k:manifest['files'][path][k] for k in actual}
  request={'encoding':'base64','content':base64.b64encode(b).decode('ascii')}
  name='%02d'%i;req=OUT/(name+'.create-input.json');save(req,request)
  created,create_ns=api(name+'.create',['--method','POST','repos/'+REPO+'/git/blobs','--input',str(req)])
  assert created['sha']==actual['git_blob']
  fresh,read_ns=api(name+'.read',['repos/'+REPO+'/git/blobs/'+actual['git_blob']])
  assert fresh['encoding']=='base64' and fresh['sha']==actual['git_blob'] and fresh['size']==len(b)
  new=base64.b64decode(''.join(fresh['content'].splitlines()),validate=True)
  assert new==b and pin(new)==actual
  records.append({'path':path,**actual,'git_mode':row['after']['mode'],'create_elapsed_ns':create_ns,'fresh_elapsed_ns':read_ns,'complete_fresh_Git_bytes_equal_original_artifact':True})
 report={'schema':'hepta.d31.original-delivery-exact-blob-readback.v1','passed':True,
         'source_head':spec['source_head'],'source_tree':'159a3ebda4414976e4efcc07a54d77cb7290dd8e',
         'actual_original_artifact':{'id':15904897244,'zip_sha256':'7f54bc78c16064d74865b72a5804a4f4dc4bb59621040c65980caaee46983601'},
         'created_and_full_fresh_verified':records,'product_commit_created':False,'refs_published':False,
         'native_artifacts_executed':False,'elapsed_ns':time.monotonic_ns()-start}
 save(OUT/'report.json',report)
 print(json.dumps({'passed':True,'complete_blobs':len(records),'elapsed_ns':report['elapsed_ns'],'no_ref_publication':True}))
if __name__=='__main__':main()
