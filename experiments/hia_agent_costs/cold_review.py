"""Time separate local client launches. Do not activate or execute a candidate."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
from importlib.metadata import version
import platform
import subprocess
import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
BRIDGE=HERE.parents[1]/'examples/hia_assembler/agent_bridge'
FORECAST='16cc333550643ce2ce7ad8928b2418ff23382314d6d54fc932da418e0146e7a6'
PORTFOLIO='6305c73601dea7d3e2e1dd6fcfd9ce12c68c50eb12a563c314bf0032626fae92'
TIMING='5239800094d2a71e3e03876285a4f8304c73acaf5497a9892e53681be7479662'
ORDER=('mixed','all','independent','focused','switch','unknown')


def pin(data):
    return sha256(data).hexdigest()


def check(ok,label):
    if not ok:
        raise ValueError(label)


def read(name,expected):
    raw=(HERE/name).read_bytes()
    check(pin(raw)==expected,name)
    return json.loads(raw)


def launch(assembler):
    forecast=read('forecast.json',FORECAST)['forecasts']
    portfolio=read('portfolio.json',PORTFOLIO)
    fused,=[r for r in portfolio['records'] if r['compiler']=='fused']
    expected={r['key']:r for r in fused['results']}
    script=BRIDGE/'portfolio.py'
    def tools():
        check(pin(script.read_bytes())==portfolio['client'] and
              pin(assembler.read_bytes())==fused['assembler'],'client or assembler')
    tools()
    rows=[]
    for index,order in enumerate((ORDER,ORDER[::-1],ORDER[3:]+ORDER[:3])):
        for k in order:
            job=forecast[k]['request']
            data=json.dumps(job,sort_keys=True,separators=(',',':')).encode()
            with tempfile.TemporaryDirectory() as tmp:
                cmd=[sys.executable,'-IB',script,'--assembler',assembler]
                t0=time.monotonic_ns()
                r=subprocess.run(cmd,capture_output=True,timeout=90,cwd=tmp,input=data,env={'PATH':''})
                duration=time.monotonic_ns()-t0
                check(not r.returncode and not r.stderr and not any(Path(tmp).iterdir()),
                      k+' '+str(r.returncode)+' '+r.stderr.decode(errors='replace')[-300:])
            record=json.loads(r.stdout)
            result,=record['results']
            check(not record['adoption_authorized'] and not record['generated_code_executed'] and
                  not record['performance_improvement_proved'] and record['assembler']==fused['assembler'] and
                  record['observations']==TIMING and result['key']=='proposal' and result['request']==pin(data),k)
            for obj in result['objects']:
                body=b64decode(obj.pop('object_base64'),validate=True)
                check(pin(body)==obj['subject']['object_sha256'],'bytes')
            check(dict(result,key=k)==expected[k] and record['requests']==2+len(result['objects']),k)
            row=dict(key=k,round=index,time_ns=duration,output=pin(r.stdout),requests=record['requests'],
                     wire=record['wire'],objects=len(result['objects']),mask=result['assessment']['mask'])
            rows.append(row)
            print(index,k,duration,row['objects'],file=sys.stderr,flush=True)
    tools()
    cpu=next(v.split(':',1)[1].strip() for v in Path('/proc/cpuinfo').read_text().splitlines()
             if v.startswith('model name'))
    return dict(schema='hia.experimental.cold-review-times.v1',time='monotonic_ns',cpu=cpu,
                python=platform.python_version(),mcp=version('mcp'),z3=version('z3-solver'),
                target=read('mix-summary.json',TIMING)['cpu'],rows=rows,cli=portfolio['client'],
                forecast=FORECAST,portfolio=PORTFOLIO,call_time=TIMING,assembler=fused['assembler'],
                timer=pin(Path(__file__).read_bytes()),generated_code_executed=False,activated=False,
                process_cold=True,os_cache_flushed=False,exclusive_cpu=False)


if __name__=='__main__':
    print(json.dumps(launch(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,indent=2))
