from pathlib import Path
import urllib.request,ssl,hashlib,json,os,time
root=Path('/dev/shm/hia-selected-ssa-proof-38b4')
target=root/'lean-4.19.0-linux.tar.zst'
expected_bytes=343842845
expected_sha='6fe3ce97a58f44e2b3567d455b994eacec5bfe9ae7774f2a573444480ba813fe'
url='https://github.com/leanprover/lean4/releases/download/v4.19.0/lean-4.19.0-linux.tar.zst'
ctx=ssl.create_default_context(cafile='/opt/codex/browser-runtime/acs-proxy-ca-bundle.pem')
started=time.monotonic()
sha=hashlib.sha256();total=0
req=urllib.request.Request(url,headers={'User-Agent':'Hepta-readonly-proof-toolchain'})
with urllib.request.urlopen(req,context=ctx,timeout=45) as response, target.open('xb') as out:
 while True:
  b=response.read(1048576)
  if not b: break
  total+=len(b)
  if total>expected_bytes: raise RuntimeError('archive extent exceeded')
  sha.update(b);out.write(b)
 out.flush();os.fsync(out.fileno())
result={'url':url,'bytes':total,'sha256':sha.hexdigest(),'elapsed_seconds':time.monotonic()-started,'verified':total==expected_bytes and sha.hexdigest()==expected_sha}
(root/'DOWNLOAD.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(json.dumps(result))
if not result['verified']: raise RuntimeError('archive identity mismatch')
