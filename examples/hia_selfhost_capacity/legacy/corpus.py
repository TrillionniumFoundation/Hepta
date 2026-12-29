"""Compare every unadorned source against the pinned exports-compiler transcript."""
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'shared'))
from controls import cases
from regress import ROOT, asm, authoring, verify_program, digest, need, loan_refusals, refusals, tail_refusals

NEW = 'a81d0766e4f47f09f5378ae19208d21871a9da70e61c0ea18a45add2644a3caa'
OLD = 'bab5af193ece2920751fc218a53bf71419ac7dc0c0b797fb1a89c372dfb7b825'


def run(candidate, delta, plans, selector):
    def git(*args):
        return subprocess.check_output(['git',*args], env={**os.environ,'GIT_OPTIONAL_LOCKS':'0'}).decode()

    def fingerprint(rows):
        return digest(json.dumps(rows,separators=(',',':')).encode())

    manifest = ROOT/'experiments/hia_wide_direct/native.list'
    expected = HERE.parent/'exports/coverage.json'
    audits = HERE.parent/'residual/audit.json'
    extra = HERE.parent/'delta.json'
    pins = {
        candidate:NEW,
        manifest:'f8cf254f984ac241abe9e12f7c1121a51418eccd9416b1f2c7aeb923b28497d0',
        audits:'de912b7332fc55ccebf8a024ac3b2e1eaf5a90de3f7db8811aa4f479a7490665',
        selector:'bd02cb0de4024846b51bfa5511a068c7742fe7317c3511ccf3279a49711dd815',
        extra:'935be282e7c148a654a881f79fd835a981ce15e94bdf145349aa312fa4d9ceae',
        HERE.parent/'shared/controls.json':'a715817b944284c4baa4e502d69ba42a31c8d8231adfdfa6fd29568111dd9006',
        expected:'29d161651ed5105e56e429c268b9c8fea8bd0b31dc0cb15039f785506eab0ca1',
    }
    before, history = (json.loads(path.read_bytes()) for path in (expected,audits))
    head = before['head']

    def verify():
        need(git('rev-parse','HEAD').strip()==head and not git('status','--porcelain'),'source snapshot')
        for path,pin in pins.items():
            need(digest(path.read_bytes())==pin,'input changed '+path.name)

    verify()
    need(before['compiler_sha256']==OLD,'prior compiler')
    permitted = {r['name']:r for r in history['rows'] if r['kind']=='assembly' and r['error']==45}
    names = git('ls-files','-z','--','*.hepta').split('\0')[:-1]
    additions = {p['name']:p for p in json.loads(extra.read_bytes())['added']}
    restored, observed, changed, counts = [], [], [], Counter()
    with tempfile.TemporaryDirectory() as cwd:
        def call(data, tool=candidate):
            result = subprocess.run([tool],input=data,capture_output=True,cwd=cwd,timeout=30,env={'PATH':''})
            need(not result.stderr and result.returncode in (0,2,3)
                 and bool(result.stdout)==(result.returncode==0),'native command')
            return result.returncode,result.stdout

        for i,name in enumerate(names+list(additions)):
            if i%100==0:
                print(i,counts,file=sys.stderr,flush=True)
            raw = (delta/name if name in additions else ROOT/name).read_bytes()
            data = raw
            is_json = raw.lstrip().startswith(b'{')
            if is_json:
                core = verify_program(raw)
                try:
                    data = asm.render_assembly(core).encode()
                except asm.HIAAssemblyRejected as exc:
                    need(exc.code=='E_HIA_ASSEMBLY_PROFILE','renderer')
                    counts['outside_assembly_profile'] += 1
                    restored.append((name,digest(raw),exc.code))
                    observed.append(restored[-1])
                    continue
            code,obj = call(data)
            if is_json:
                need(call(authoring(core,asm)[1].encode())==(code,obj),'v2 regression')
            if name in additions:
                need(digest(raw)==additions[name]['source_sha256'] and digest(obj)==additions[name]['product_sha256'],
                     'increment')
            if name in permitted:
                row = permitted[name]
                plan, = row['products']
                need(not code and row['sha256']==digest(raw) and digest(obj)==plan['sha256'],'v6 admission')
                restored.append((name,digest(raw),2,2,digest(b'')))
                changed.append(name)
                counts['assembly_v6_direct'] += 1
            else:
                restored.append((name,digest(raw),code,code,digest(obj)))
                counts[('json_' if is_json else 'assembly_')+('refused' if code else 'identical')] += 1
            observed.append((name,digest(raw),restored[-1][3],code,digest(obj)))

        need(fingerprint(restored)==before['records_sha256'],'unplanned change to the corpus')
        for row in history['rows']:
            for plan in row['products']:
                data = (plans/(plan['stem']+'.hepta')).read_bytes()
                code,obj = call(data)
                need(not code and digest(data)==plan['source'] and digest(obj)==plan['sha256'],'existing plan')
                counts['previous_plans_identical'] += 1
        for line in manifest.read_text().splitlines():
            name,abi,src,flat,elf = line.split()
            raw = (ROOT/'examples/hia_bootstrap'/(name+'.hepta')).read_bytes()
            need(digest(raw)==src,'MCP source')
            for tag,pin in ((b'f',flat),(b'o',elf)):
                code,frame = call((tag.upper() if abi=='HBR1' else tag)+raw,selector)
                status,obj = call(frame)
                need(not code and not status and digest(obj)==pin,'MCP product')
                counts['MCP_'+abi] += 1

        controls = {**loan_refusals(), **{k:r[0] for k,r in tail_refusals().items()},
                    **{r['id']:r['source'].encode() for r in refusals()}}
        need({k:digest(v) for k,v in controls.items()}==history['preserved_refusals'],'historical control')
        sample = ROOT/'formal/call_borrow_trace_cases/aliased_shared_mixed.hepta'
        shared = {k:v.encode() for k,v in cases(asm.render_assembly(verify_program(sample.read_bytes())))}
        recorded = json.loads((HERE.parent/'shared/controls.json').read_bytes())['controls']
        need({k:digest(v) for k,v in shared.items()}=={r['case']:r['sha256'] for r in recorded},'shared controls')
        for data in [*controls.values(),*shared.values()]:
            need(call(data)==(2,b''),'refusal changed')
            counts['preserved_refusals'] += 1

    verify()
    totals = before['counts'].copy()
    totals['assembly_refused'] -= 4
    totals['assembly_v6_direct'] = 4
    need(counts==totals and len(observed)==512 and len(changed)==len(permitted)==4,'coverage')
    return dict(schema='hepta.hia.selfhost-capacity.legacy-coverage.v1',head=head,counts=counts,changed=changed,
                records_sha256=fingerprint(observed),previous_records_sha256=fingerprint(restored),
                previous_sha256=OLD,compiler_sha256=NEW,outputs_executed=False,default_changed=False,
                driver_sha256=digest(Path(__file__).read_bytes()))


if __name__=='__main__':
    print(json.dumps(run(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),sort_keys=True,indent=2))
