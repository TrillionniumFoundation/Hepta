"""Require byte-identical results on all existing inputs for the new tuple compiler."""
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0,str(BASE))
from legacy.corpus import (ROOT, asm, authoring, verify_program, digest, need,
                           loan_refusals, refusals, tail_refusals, cases, NEW as OLD)

NEW = 'f5f2049d94439e6f6a6d60358bd9b1fce4195705a3b58df893fa839b450e2ece'


def run(build, delta, plans, selector):
    def git(*args):
        return subprocess.check_output(['git',*args], env={**os.environ,'GIT_OPTIONAL_LOCKS':'0'}).decode()

    old,new = build/'legacy',build/'tuples'
    manifest = ROOT/'experiments/hia_wide_direct/native.list'
    pins = {
        old:OLD, new:NEW,
        manifest:'f8cf254f984ac241abe9e12f7c1121a51418eccd9416b1f2c7aeb923b28497d0',
        selector:'bd02cb0de4024846b51bfa5511a068c7742fe7317c3511ccf3279a49711dd815',
        BASE/'legacy/corpus.py':'a0b9e476c3559c764e2ce95bbfea79ff45a41d192179972b08f3763f79fadfbc',
        BASE/'legacy/coverage.json':'0f7ccfe741a215b84e2505293fb0e7dddb0982aba4b721138a04e651a1eadb4c',
        BASE/'legacy/execution.json':'ba9eaed512019cb4a2ba90518ba9331ccb2b182f6cfbbd7f9a5198b1dcd3ac47',
        BASE/'exports/execution.json':'4dfcc66e58f9d7cd921ab0b66dcc4a71baea668477aead1189ea76fd518a6123',
        BASE/'residual/audit.json':'de912b7332fc55ccebf8a024ac3b2e1eaf5a90de3f7db8811aa4f479a7490665',
        BASE/'delta.json':'935be282e7c148a654a881f79fd835a981ce15e94bdf145349aa312fa4d9ceae',
        BASE/'shared/controls.json':'a715817b944284c4baa4e502d69ba42a31c8d8231adfdfa6fd29568111dd9006',
    }
    before = json.loads((BASE/'legacy/coverage.json').read_bytes())
    previous = json.loads((BASE/'residual/audit.json').read_bytes())
    head = before['head']

    def verify():
        need(git('rev-parse','HEAD').strip()==head and not git('status','--porcelain'),'snapshot')
        for path,pin in pins.items():
            need(digest(path.read_bytes())==pin,'changed input '+path.name)

    verify()
    names = git('ls-files','-z','--','*.hepta').split('\0')[:-1]
    additions = {p['name']:p for p in json.loads((BASE/'delta.json').read_bytes())['added']}
    selected = {r['name']:r for r in json.loads((BASE/'exports/execution.json').read_bytes())['rows']}
    selected.update({r['name']:r for r in json.loads((BASE/'legacy/execution.json').read_bytes())['rows']
                     if r['explicit_selection']})
    plans_by_name = {r['name']: r['products'] for r in previous['rows']}
    rows,counts = [],Counter()
    with tempfile.TemporaryDirectory() as cwd:
        def call(tool,data):
            p = subprocess.run([tool],input=data,env={'PATH':''},cwd=cwd,capture_output=True,timeout=30)
            need(not p.stderr and p.returncode in (0,2,3) and bool(p.stdout)==(p.returncode==0),'native command')
            return p.returncode,p.stdout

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
                    rows.append((name,digest(raw),exc.code))
                    continue
            code,obj = call(new,data)
            need(call(old,data)==(code,obj),'unplanned difference '+name)
            if is_json:
                need(call(new,authoring(core,asm)[1].encode())==(code,obj),'v2 spelling')
            if name in selected:
                plan, = plans_by_name[name]
                wire = ('exports('+','.join(plan['exports'])+')\n').encode()+data
                status,product = call(new,wire)
                need(code==2 and not status and digest(wire)==selected[name]['wire'] and
                     digest(product)==selected[name]['sha256'],'explicit request')
                counts['previous_explicit'] += 1
            counts[('json_' if is_json else 'assembly_')+('refused' if code else 'identical')] += 1
            rows.append((name,digest(raw),code,code,digest(obj)))

        for group in plans_by_name.values():
            for p in group:
                data = (plans/(p['stem']+'.hepta')).read_bytes()
                code,obj = call(new,data)
                need(not code and digest(data)==p['source'] and digest(obj)==p['sha256'],'plan')
                counts['previous_plans_identical'] += 1
        for line in manifest.read_text().splitlines():
            name,abi,src,flat,elf = line.split()
            raw = (ROOT/'examples/hia_bootstrap'/(name+'.hepta')).read_bytes()
            need(digest(raw)==src,'MCP input')
            for tag,pin in ((b'f',flat),(b'o',elf)):
                code,frame = call(selector,(tag.upper() if abi=='HBR1' else tag)+raw)
                status,obj = call(new,frame)
                need(not code and not status and digest(obj)==pin,'MCP product')
                counts['MCP_'+abi] += 1
        negatives = {**loan_refusals(), **{k:r[0] for k,r in tail_refusals().items()},
                     **{r['id']:r['source'].encode() for r in refusals()}}
        need({k:digest(v) for k,v in negatives.items()}==previous['preserved_refusals'],'historical controls')
        sample = ROOT/'formal/call_borrow_trace_cases/aliased_shared_mixed.hepta'
        shared = {k:v.encode() for k,v in cases(asm.render_assembly(verify_program(sample.read_bytes())))}
        recorded = json.loads((BASE/'shared/controls.json').read_bytes())['controls']
        need({k:digest(v) for k,v in shared.items()}=={r['case']:r['sha256'] for r in recorded},'shared controls')
        for data in [*negatives.values(),*shared.values()]:
            need(call(new,data)==(2,b''),'refusal changed')
            counts['preserved_refusals'] += 1
    verify()
    expected = {**before['counts'],'previous_explicit':18}
    expected['assembly_identical'] += expected.pop('assembly_v6_direct')
    need(len(rows)==512 and counts==expected,'coverage')
    return dict(schema='hepta.hia.selfhost-capacity.tuples-coverage.v1',head=head,counts=counts,
                records_sha256=digest(json.dumps(rows,separators=(',',':')).encode()),previous_sha256=OLD,
                compiler_sha256=NEW,outputs_executed=False,default_changed=False,
                driver_sha256=digest(Path(__file__).read_bytes()))


if __name__=='__main__':
    print(json.dumps(run(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),sort_keys=True,indent=2))
