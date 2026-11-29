"""Isolated rejection of externally fabricated, uninitialized native methods."""
from pathlib import Path
import argparse,hashlib,json,subprocess,sys,time

def pin(p):
    b=Path(p).read_bytes();return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())

def qualify(extension,output):
    output.mkdir(mode=0o700,exist_ok=False);rows=[];started=time.monotonic_ns()
    cases=['T()','T.__new__(T)','object.__new__(T)','T().__name__',
           'T.__new__(T).__qualname__','object.__new__(T).__defaults__',
           'type("Forged",(T,),{})','copy.copy(f)','copy.deepcopy(f)','pickle.dumps(f)']
    for i,expression in enumerate(cases):
        code='''import importlib.util,resource,copy,pickle,json
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
spec=importlib.util.spec_from_file_location('_hia_verified_record_mechanical',EXTENSION)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
f=module.VerifiedProgram.__init__;T=type(f)
print('BEFORE_PRIVATE_CONSTRUCTION',flush=True)
try:
    result=eval(EXPRESSION)
except TypeError as error:
    print(json.dumps({'blocked':True,'error':str(error)}),flush=True)
else:
    raise AssertionError('uninitialized or unsupported mechanical method was constructed')
'''.replace('EXTENSION',repr(str(extension))).replace('EXPRESSION',repr(expression))
        path=output/(str(i)+'.py');path.write_text(code)
        process=subprocess.run([sys.executable,'-B',str(path)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10)
        for label,raw in (('stdout',process.stdout),('stderr',process.stderr)):(output/(str(i)+'.'+label)).write_bytes(raw)
        row=dict(expression=expression,returncode=process.returncode,source=pin(path),
                 stdout=pin(output/(str(i)+'.stdout')),stderr=pin(output/(str(i)+'.stderr')))
        rows.append(row)
        (output/'report.json').write_text(json.dumps(dict(schema='hepta.verified-record-private-construction.v1',passed=False,rows=rows),indent=2)+'\n')
        if process.returncode or process.stderr:raise AssertionError(row)
        reply=json.loads(process.stdout.splitlines()[-1]);assert reply['blocked'] is True
        row['reply']=reply
    report=dict(schema='hepta.verified-record-private-construction.v1',passed=True,rows=rows,
                python=sys.version,python_binary=pin(Path(sys.executable).resolve()),extension=pin(extension),
                isolated_processes=len(rows),all_reaped=True,wall_ns=time.monotonic_ns()-started)
    (output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps(dict(passed=True,isolated_processes=len(rows))),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('extension','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();qualify(a.extension,a.output)
