"""Publish only the five already-authored exact source blobs; never execute product code."""
import base64,hashlib,json,os,stat,subprocess,time,traceback
from pathlib import Path
BASE=Path('/home/alex/HeptaRuntimeTasks/hia-d30-cold-private-dictionary-source-a0c846c577cc-v1')
OUT=BASE/'actual-five-git-blobs-v1'
EXPECTED={'docs/HIA_SELFHOST_CORE_SUPPORT.json':'4c1dc2dafb2e81a04de7c80ce6d2031ff0c8f49c','examples/hia_bootstrap/cold_qualification_driver.hepta':'d14a6eb11ab9fefd7db348af5f43e2ff1d694f94','tests/test_hia_cold_codec_loops.py':'fc7feef64bc7e06bc5d395acdac62ac13f513455','tools/generate_hia_cold_qualification_driver.py':'f4bf56b69ceb0f3c1081c65174f625541bcae69f','tools/hia_cold_codec_loops.py':'349c07e50f5b61bbdb00aaaa015e7bb0549d7b2a'}
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def rawfile(path):
 a=path.lstat();assert stat.S_ISREG(a.st_mode) and a.st_nlink==1 and not path.is_symlink()
 raw=path.read_bytes();z=path.lstat()
 assert (a.st_dev,a.st_ino,a.st_mode,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_mode,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
 assert len(raw)==a.st_size
 return raw
def api(method,path,data=None):
 argv=['/usr/bin/gh','api','--method',method,'repos/TrillionniumFoundation/Hepta/'+path]
 if data is not None:argv+=['--input','-']
 r=subprocess.run(argv,input=None if data is None else json.dumps(data).encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30,check=False)
 assert r.returncode==0,{'path':path,'returncode':r.returncode,'stderr':r.stderr.decode(errors='replace')}
 return json.loads(r.stdout)
def main():
 OUT.mkdir(mode=0o700,exist_ok=False);beg=time.monotonic_ns()
 result={'schema':'hepta.d30.actual-five-source-data-git-export.v1','passed':False,'data_only':True,'native_or_tests_executed':False,'product_ref_created':False,'rows':[]}
 try:
  raw=rawfile(BASE/'source-authoring-v2/evidence/candidate-source-changes.json')
  assert pin(raw)=={'bytes':2289467,'sha256':'ef36f70681c588af204568fe40552490bf7016ab75065225be25330632cbc05f','git_blob':'2dcfae3271885e03b9a7dc3d7db5b86c3a9f378a'}
  result['actual_native_packet']=pin(raw);packet=json.loads(raw)
  assert {r['path']for r in packet['changed']}==set(EXPECTED) and len(packet['changed'])==5
  for row in packet['changed']:
   name=row['path'];body=base64.b64decode(row['after_base64'],validate=True);identity=pin(body)
   assert identity=={k:row['after'][k]for k in identity} and identity['git_blob']==EXPECTED[name]
   assert rawfile(BASE/'source'/name)==body
   made=api('POST','git/blobs',{'encoding':'base64','content':base64.b64encode(body).decode('ascii')})
   assert made['sha']==identity['git_blob']
   fresh=api('GET','git/blobs/'+identity['git_blob'])
   assert fresh['encoding']=='base64' and fresh['size']==len(body)
   actual=base64.b64decode(''.join(fresh['content'].split()),validate=True)
   assert actual==body and pin(actual)==identity
   result['rows'].append({'path':name,**identity,'full_created_and_fresh_bytes_equal':True,'mode':row['mode']})
  result['passed']=True
 except BaseException:
  result['error']=traceback.format_exc();raise
 finally:
  result['elapsed_ns']=time.monotonic_ns()-beg
  body=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
  with(OUT/'report.json').open('xb')as f:assert f.write(body)==len(body)
  assert rawfile(OUT/'report.json')==body
  print(json.dumps({'passed':result['passed'],'report':pin(body),'path':str(OUT/'report.json'),'native_or_tests_executed':False},sort_keys=True))
if __name__=='__main__':main()
