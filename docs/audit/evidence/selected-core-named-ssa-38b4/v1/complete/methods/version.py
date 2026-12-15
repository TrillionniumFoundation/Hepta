from pathlib import Path
import hashlib,json,subprocess,os,time
root=Path('/dev/shm/hia-selected-ssa-proof-38b4')
tc=root/'toolchain'
record=json.loads((root/'TOOLCHAIN.json').read_bytes())
for name,pin in record['files'].items():
 raw=(tc/name).read_bytes()
 assert len(raw)==pin['bytes'] and hashlib.sha256(raw).hexdigest()==pin['sha256'],name
env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','LEAN_SYSROOT':str(tc)}
start=time.monotonic()
r=subprocess.run([str(tc/'bin/lean'),'--version'],env=env,cwd=root,capture_output=True,timeout=60)
out={'argv':[str(tc/'bin/lean'),'--version'],'environment':env,'returncode':r.returncode,'stdout':r.stdout.decode(),'stderr':r.stderr.decode(),'elapsed_seconds':time.monotonic()-start}
(root/'VERSION.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
print(json.dumps(out))
assert r.returncode==0 and b'4.19.0' in r.stdout
