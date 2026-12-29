"""Recheck all bare inputs, plans and refusals against the block compiler."""
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SHARED = HERE.parent/'shared'
sys.path.insert(0, str(SHARED))
from controls import cases
from regress import ROOT, asm, authoring, verify_program, digest, need, loan_refusals, refusals, tail_refusals

OLD = 'fe2a1129b0334ed084eec210c46f0af8204d586deb499277add5803c8d576b23'
NEW = 'bab5af193ece2920751fc218a53bf71419ac7dc0c0b797fb1a89c372dfb7b825'


def check(old, new, delta, plans, selector):
    def git(*args):
        return subprocess.check_output(['git', *args], env={**os.environ,'GIT_OPTIONAL_LOCKS':'0'}).decode()

    manifest = ROOT/'experiments/hia_wide_direct/native.list'
    historical = HERE.parent/'residual/audit.json'
    extra = HERE.parent/'delta.json'
    report = HERE.parent/'blocks/coverage.json'
    pins = {
        old:OLD, new:NEW,
        manifest:'f8cf254f984ac241abe9e12f7c1121a51418eccd9416b1f2c7aeb923b28497d0',
        historical:'de912b7332fc55ccebf8a024ac3b2e1eaf5a90de3f7db8811aa4f479a7490665',
        selector:'bd02cb0de4024846b51bfa5511a068c7742fe7317c3511ccf3279a49711dd815',
        extra:'935be282e7c148a654a881f79fd835a981ce15e94bdf145349aa312fa4d9ceae',
        report:'fce9f1fbe831f72aa10ad31fa9187e677cfb7ec3121c62d092f0c4fb7679d37a',
        SHARED/'controls.json':'a715817b944284c4baa4e502d69ba42a31c8d8231adfdfa6fd29568111dd9006',
    }
    head = json.loads(report.read_bytes())['head']
    def verify():
        need(git('rev-parse','HEAD').strip()==head and not git('status','--porcelain'), 'clean recorded source')
        for path, pin in pins.items():
            need(digest(path.read_bytes())==pin,'input changed '+path.name)

    verify()
    prior = json.loads(historical.read_bytes())
    wide = {r['path']:r for r in json.loads(report.read_bytes())['changed']}
    original = git('ls-files','-z','--','*.hepta').split('\0')[:-1]
    additions = {p['name']:p for p in json.loads(extra.read_bytes())['added']}
    rows, counts = [], Counter()
    with tempfile.TemporaryDirectory() as cwd:
        def call(tool, raw):
            p = subprocess.run([tool], cwd=cwd, input=raw, capture_output=True, env={'PATH':''}, timeout=30)
            need(not p.stderr and p.returncode in (0,2,3) and bool(p.stdout)==(p.returncode==0),'command contract')
            return p.returncode, p.stdout

        for i, name in enumerate(original+list(additions)):
            if i%100==0:
                print(i,counts,file=sys.stderr,flush=True)
            raw = (delta/name if name in additions else ROOT/name).read_bytes()
            src = raw
            core = None
            if raw.lstrip().startswith(b'{'):
                core = verify_program(raw)
                try:
                    src = asm.render_assembly(core).encode()
                except asm.HIAAssemblyRejected as exc:
                    need(exc.code=='E_HIA_ASSEMBLY_PROFILE','renderer')
                    counts['outside_assembly_profile'] += 1
                    rows.append((name,digest(raw),exc.code))
                    continue
            base = call(old,src)
            result = call(new,src)
            if name in additions:
                need(digest(raw)==additions[name]['source_sha256'] and digest(result[1])==additions[name]['product_sha256'],
                     'increment')
            need(base==result, 'unexpected difference '+name)
            if core is not None or name in wide:
                short = authoring(core or asm.assemble_program(src),asm)[1].encode()
                need(call(old,short)==base and call(new,short)==result, 'v2 regression')
                if name in wide:
                    need(digest(short)==wide[name]['v2'] and digest(result[1])==wide[name]['sha256'],'wide')
            counts[('json_' if core is not None else 'assembly_')+('refused' if result[0] else 'identical')] += 1
            rows.append((name,digest(raw),base[0],result[0],digest(result[1])))

        for record in prior['rows']:
            for plan in record['products']:
                data = (plans/(plan['stem']+'.hepta')).read_bytes()
                code, output = call(new,data)
                need(digest(data)==plan['source'] and not code and digest(output)==plan['sha256'],'explicit plan')
                counts['previous_plans_identical'] += 1
        for line in manifest.read_text().splitlines():
            name, abi, source, flat, obj = line.split()
            raw = (ROOT/'examples/hia_bootstrap'/(name+'.hepta')).read_bytes()
            need(digest(raw)==source, 'MCP input')
            for mode, pin in (('f',flat),('o',obj)):
                code, frame = call(selector,(mode.upper() if abi=='HBR1' else mode).encode()+raw)
                status, result = call(new,frame)
                need(not code and not status and digest(result)==pin, 'MCP bytes')
                counts['MCP_'+abi] += 1

        controls = {**loan_refusals(), **{k:r[0] for k,r in tail_refusals().items()},
                    **{r['id']:r['source'].encode() for r in refusals()}}
        need({k:digest(v) for k,v in controls.items()}==prior['preserved_refusals'],'loan controls')
        sample = ROOT/'formal/call_borrow_trace_cases/aliased_shared_mixed.hepta'
        shared = {k:t.encode() for k,t in cases(asm.render_assembly(verify_program(sample.read_bytes())))}
        expected = json.loads((SHARED/'controls.json').read_bytes())['controls']
        need({k:digest(v) for k,v in shared.items()}=={r['case']:r['sha256'] for r in expected},'shared controls')
        for data in list(controls.values()) + list(shared.values()):
            need(call(new,data)==call(old,data)==(2,b''),'negative changed')
            counts['preserved_refusals'] += 1
    verify()
    expected = json.loads(report.read_bytes())['counts']
    expected['assembly_identical'] += expected.pop('direct_extra_blocks')
    need(len(rows)==512 and dict(counts)==expected,'coverage')
    return dict(schema='hepta.hia.selfhost-capacity.exports-coverage.v1',head=head,counts=counts,
                records_sha256=digest(json.dumps(rows,separators=(',',':')).encode()),outputs_executed=False,
                previous_sha256=OLD,compiler_sha256=NEW,default_changed=False,driver_sha256=digest(Path(__file__).read_bytes()))


if __name__=='__main__':
    print(json.dumps(check(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),indent=2,sort_keys=True))
