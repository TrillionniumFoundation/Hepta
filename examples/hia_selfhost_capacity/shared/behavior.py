"""Replay the unchanged Core against the explicit-plan observations."""
import ctypes as ct
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from regress import ROOT, PLANS, asm, verify_program, digest, need, authoring
sys.path.insert(0,str(PLANS))
from exercise import scalar


def run(build, plans):
    compiler = build/'candidate'
    pin = '985c475ae14676f75d1083a8b85ab1fe44a62e40deb700f47ad543e7d4c11bc6'
    evidence = (PLANS/'audit.json').read_bytes()
    previous = (PLANS/'execution.json').read_bytes()
    need(digest(compiler.read_bytes())==pin and digest(evidence)=='de912b7332fc55ccebf8a024ac3b2e1eaf5a90de3f7db8811aa4f479a7490665'
         and digest(previous)=='5faa0d788d4f0e556b8584a7bc07f254338744b804a061f95dd5928253505706', 'compiler or plans')
    history = json.loads(previous)
    need(digest((PLANS/'exercise.py').read_bytes())==history['driver_sha256']
         and digest(evidence)==history['audit_sha256'], 'execution evidence changed')
    trials = {r['stem']:r for r in history['trials']}
    rows = []
    with tempfile.TemporaryDirectory() as temp:
        def emit(data):
            p = subprocess.run([compiler],input=data,check=True,env={'PATH':''},cwd=temp,capture_output=True,timeout=30)
            need(not p.stderr and p.stdout,'clean object output')
            return p.stdout

        for record in json.loads(evidence)['rows']:
            if record['profile'] != 'shared':
                continue
            plan, = record['products']
            name, stem = record['name'], plan['stem']
            source = (ROOT/name).read_bytes()
            adapted = (plans/(stem+'.hepta')).read_bytes()
            need(digest(source)==record['sha256'] and digest(adapted)==plan['source'], 'source drift')
            core, control = verify_program(source), asm.assemble_program(adapted)
            need(core.sha256==record['core'] and control.sha256==plan['core'], 'different Core')
            v1,v2,_ = authoring(core,asm)
            data = emit(v1.encode())
            need(emit(v2.encode())==data, 'v2 differs')
            obj = Path(temp)/(stem+'.o')
            so = obj.with_suffix('.so')
            obj.write_bytes(data)
            subprocess.run(['/usr/bin/ld','-shared','-z','noexecstack','-z','now','-o',so,obj],cwd=temp,
                           check=True,timeout=20,env={'PATH':'/usr/bin:/bin'})
            result = scalar(ct.CDLL(str(so)),core,control,plan['exports'])
            trial = trials[stem]
            need(plan['sha256']==trial['sha256'] and all(result[k]==trial[k] for k in result),
                 'historical result, entry or trap count changed')
            rows.append(dict(name=name,core=core.sha256,sha256=digest(data),bytes=len(data),
                             read_calls=plan['shared_calls'],plan_bytes=plan['size'],**result))
    need(digest(compiler.read_bytes())==pin and len(rows)==11 and sum(r['cases'] for r in rows)==894, 'coverage')
    return dict(schema='hepta.hia.shared-behavior.v1', observations=rows,
                totals={k:sum(r[k] for r in rows) for k in ('bytes','plan_bytes','read_calls','cases','traps','entries')},
                compiler_sha256=pin, previous_sha256=digest(previous), driver_sha256=digest(Path(__file__).read_bytes()))


if __name__=='__main__':
    print(json.dumps(run(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),sort_keys=True,indent=2))
