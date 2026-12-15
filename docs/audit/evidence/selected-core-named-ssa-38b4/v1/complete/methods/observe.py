from pathlib import Path
import hashlib, json, os, re, subprocess, sys, time

ROOT=Path('/dev/shm/hia-selected-ssa-proof-38b4')
EXPECTED_BASE={
 'HiaSelectedCore.lean':'6e3ead9a3b3dc54a9a0aaa1748b4efc3274bbe8a24387fdc5702cb2ef7059b4d',
 'HiaRegisterSafety.lean':'40f10041a8031f5f459d30229d42528b2f990d88c0035b5c6d31d76608f7b10a',
}
ALLOWED={'propext','Quot.sound','Classical.choice'}
def sha(b):return hashlib.sha256(b).hexdigest()
def snapshot():
 table=json.loads((ROOT/'TOOLCHAIN.json').read_bytes())
 values={}
 for name,pin in table['files'].items():
  raw=(ROOT/'toolchain'/name).read_bytes()
  assert len(raw)==pin['bytes'] and sha(raw)==pin['sha256'],name
  values[name]={'bytes':len(raw),'sha256':sha(raw)}
 raw=json.dumps(values,sort_keys=True,separators=(',',':')).encode()
 return {'files':len(values),'expanded_bytes':sum(v['bytes'] for v in values.values()),'manifest_sha256':sha(raw)}
def main():
 number=int(sys.argv[1])
 out=ROOT/('attempt-'+str(number).zfill(3))
 out.mkdir(mode=0o700,exist_ok=False)
 inputs={}
 parts=[]
 for name,expected in EXPECTED_BASE.items():
  raw=(ROOT/name).read_bytes();assert sha(raw)==expected
  inputs[name]={'bytes':len(raw),'sha256':sha(raw)}
  parts.append(raw.decode())
 current=(ROOT/'HiaNamedSelectedCore.lean').read_bytes()
 inputs['HiaNamedSelectedCore.lean']={'bytes':len(current),'sha256':sha(current)}
 source=current.decode()
 clean=re.sub(r'/\-.*?\-/','',source,flags=re.S)
 assert not re.search(r'\b(sorry|admit|axiom|unsafe|opaque|native_decide)\b',clean)
 names=['HiaSelectedCore.'+name for name in re.findall(r'^theorem (\w+)','\n'.join(parts),re.M)]
 names+=['HiaNamedSelectedCore.'+name for name in re.findall(r'^theorem (\w+)',source,re.M)]
 assert len(names)==len(set(names)) and 'HiaNamedSelectedCore.compile_correct' in names
 parts.append(source)
 parts.append('\n'.join('#print axioms '+n for n in names)+'\n')
 combined='\n'.join(parts).encode()
 (out/'input.lean').write_bytes(combined)
 (out/'HiaNamedSelectedCore.lean').write_bytes(current)
 before=snapshot()
 env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','LEAN_SYSROOT':str(ROOT/'toolchain')}
 argv=[str(ROOT/'toolchain/bin/lean'),str(out/'input.lean')]
 report={'schema':'hepta.audit.selected-ssa-lean-attempt.v1','attempt':number,'argv':argv,'environment':env,
         'timeout_seconds':60,'inputs':inputs,'input_lean_bytes':len(combined),'input_lean_sha256':sha(combined),
         'toolchain_before':before,'expected_theorems':names,'native_hia_execution':False,
         'native_decide_used':False,'python_exporter_proved':False,'json_parser_proved':False}
 start=time.monotonic_ns();stdout=b'';stderr=b''
 try:
  p=subprocess.run(argv,cwd=out,env=env,capture_output=True,timeout=60)
  stdout,stderr=p.stdout,p.stderr
  report['returncode']=p.returncode;report['timeout']=False
 except subprocess.TimeoutExpired as e:
  stdout,stderr=e.stdout or b'',e.stderr or b''
  report.update(returncode=None,timeout=True)
 finally:
  report['elapsed_ns']=str(time.monotonic_ns()-start)
  (out/'stdout').write_bytes(stdout);(out/'stderr').write_bytes(stderr)
  report['stdout']={'bytes':len(stdout),'sha256':sha(stdout)}
  report['stderr']={'bytes':len(stderr),'sha256':sha(stderr)}
  report['toolchain_after']=snapshot()
  report['source_after_unchanged']=all(sha((ROOT/name).read_bytes())==pin['sha256'] for name,pin in inputs.items())
 text=(stdout+stderr).decode('utf-8')
 dependencies={}
 for name,used in re.findall(r"^'([^']+)' depends on axioms: \[([^\]]*)\]$",text,re.M):
  assert name not in dependencies
  dependencies[name]=[x.strip() for x in used.split(',') if x.strip()]
 for name in re.findall(r"^'([^']+)' does not depend on any axioms$",text,re.M):
  assert name not in dependencies
  dependencies[name]=[]
 report['theorem_axioms']=dependencies
 report['passed']=report.get('returncode')==0 and not report['timeout'] and len(stdout)+len(stderr)<=1048576 and set(dependencies)==set(names) and all(set(a)<=ALLOWED for a in dependencies.values()) and 'error:' not in text and 'sorryAx' not in text and report['source_after_unchanged'] and report['toolchain_before']==report['toolchain_after']
 (out/'RESULT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
 print(json.dumps({'attempt':number,'passed':report['passed'],'returncode':report['returncode'],'elapsed_ns':report['elapsed_ns'],'theorems':len(dependencies),'directory':str(out)}))
 print(text)
 return 0 if report['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
