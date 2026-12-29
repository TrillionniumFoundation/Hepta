"""Compare original bytes, selected Core and all pinned historical products."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
PLANS = HERE.parent/'residual'
sys.path[:0] = [str(ROOT), str(ROOT/'experiments/hia_agent_audit')]
from authoring import authoring
from hepta import hia_agent_assembly as asm
from hepta.hia_program import verify_program
from hepta.hia_program_native import inspect_object_symbols, IMPORTS
from tools.hia_selfhost_loans import loan_refusals
from tools.hia_selfhost_returned_loans import refusals
from tools.hia_selfhost_tailcalls import tail_refusals


def need(test, issue):
    if not test:
        raise ValueError(issue)


def digest(data):
    return sha256(data).hexdigest()


def regress(wide, candidate, extra, products, out):
    def git(*args):
        return subprocess.check_output(['git', *args], env={**os.environ, 'GIT_OPTIONAL_LOCKS':'0'}).decode()

    manifest = ROOT/'experiments/hia_wide_direct/native.list'
    base = wide/'second'
    selector = wide/'selector'
    pins = {
        candidate: '985c475ae14676f75d1083a8b85ab1fe44a62e40deb700f47ad543e7d4c11bc6',
        base: '34c20c3745ac26b636b7bebbee3e528009af1b8a3736f6595298d5a7c2837c7c',
        selector: 'bd02cb0de4024846b51bfa5511a068c7742fe7317c3511ccf3279a49711dd815',
        PLANS/'audit.json': 'de912b7332fc55ccebf8a024ac3b2e1eaf5a90de3f7db8811aa4f479a7490665',
        HERE.parent/'delta.json': '935be282e7c148a654a881f79fd835a981ce15e94bdf145349aa312fa4d9ceae',
        manifest: 'f8cf254f984ac241abe9e12f7c1121a51418eccd9416b1f2c7aeb923b28497d0',
    }
    head = git('rev-parse','HEAD').strip()

    def check():
        need(not git('status','--porcelain') and git('rev-parse','HEAD').strip()==head, 'clean tree')
        for path, pin in pins.items():
            need(digest(path.read_bytes())==pin, 'input differs ' + path.name)

    check()
    need(not any(out.is_relative_to(p) for p in (ROOT,HERE,wide,products,extra)), 'external directory required')
    out.mkdir(mode=0o700)

    def call(tool, data):
        p = subprocess.run([tool], input=data, env={'PATH':''}, cwd=out, capture_output=True, timeout=30)
        need(not p.stderr and p.returncode in (0,2,3) and bool(p.stdout)==(p.returncode==0), 'command contract')
        return p.returncode, p.stdout

    history = json.loads((PLANS/'audit.json').read_bytes())
    delta = json.loads((HERE.parent/'delta.json').read_bytes())
    need(delta['parser_head'] == head, 'run on the recorded clean checkout')
    selected = {row['name']:row for row in history['rows'] if row['profile']=='shared'}
    counts, rows, changed = Counter(), [], []
    names = git('ls-files','-z','--','*.hepta').split('\0')[:-1]
    increments = {entry['name']:entry for entry in delta['added']}
    for i, name in enumerate(names + list(increments)):
        if i%50 == 0:
            print(i, counts, file=sys.stderr, flush=True)
        increment = name in increments
        raw = (extra/name if increment else ROOT/name).read_bytes()
        is_json = raw.lstrip().startswith(b'{')
        src = raw
        if is_json:
            core = verify_program(raw)
            try:
                src = asm.render_assembly(core).encode()
            except asm.HIAAssemblyRejected as exc:
                need(exc.code=='E_HIA_ASSEMBLY_PROFILE', 'unexpected renderer refusal')
                counts['outside_assembly_profile'] += 1
                rows.append((name,digest(raw),exc.code))
                continue
        old = call(base,src)
        new = call(candidate,src)
        if is_json:
            short = authoring(core,asm)[1].encode()
            need(old==call(base,short) and new==call(candidate,short), 'compact spelling differs')
        if increment:
            entry = increments[name]
            need(digest(raw)==entry['source_sha256'] and digest(new[1])==entry['product_sha256'], 'addition')
        if name in selected:
            prior = selected[name]
            need(old==(2,b'') and not new[0] and digest(raw)==prior['sha256']
                 and core.sha256==prior['core'] and prior['error']==16, name)
            table = inspect_object_symbols(new[1], 'ELF64', 62)
            need(table['defined']==set(core.as_dict()['exports']) and table['undefined']<=IMPORTS, 'ABI')
            stem = prior['products'][0]['stem']
            (out/(stem+'.o')).write_bytes(new[1])
            changed.append(dict(name=name,stem=stem,core=core.sha256,source=digest(src),v2=digest(short),
                                bytes=len(new[1]),sha256=digest(new[1]),previous=old[0]))
            counts['direct_shared'] += 1
        else:
            need(old==new, 'unexpected difference ' + name)
            counts[('json_' if is_json else 'assembly_') + ('refused' if old[0] else 'identical')] += 1
        rows.append((name,digest(raw),old[0],new[0],digest(new[1])))
    need(len(changed)==len(selected)==11, 'shared program coverage')
    for row in history['rows']:
        for plan in row['products']:
            data = (products/(plan['stem'] + '.hepta')).read_bytes()
            status, result = call(candidate,data)
            need(digest(data)==plan['source'] and not status and digest(result)==plan['sha256'], 'plan differs')
            counts['previous_plans_identical'] += 1
    print('checking native manifest', file=sys.stderr, flush=True)
    for line in manifest.read_text().splitlines():
        name, profile, source, flat, obj = line.split()
        raw = (ROOT/'examples/hia_bootstrap'/(name+'.hepta')).read_bytes()
        need(digest(raw)==source, 'native source')
        for mode, pin in (('f',flat),('o',obj)):
            code, request = call(selector,(mode.upper() if profile=='HBR1' else mode).encode()+raw)
            status, result = call(candidate,request)
            need(not code and not status and digest(result)==pin, 'MCP product differs')
            counts['MCP_'+profile] += 1
    negative = {**loan_refusals(), **{k:r[0] for k,r in tail_refusals().items()},
                **{r['id']:r['source'].encode() for r in refusals()}}
    need({k:digest(v) for k,v in negative.items()}==history['preserved_refusals'], 'negative history')
    for name, data in negative.items():
        need(call(candidate,data)==(2,b'')==call(base,data), 'refusal changed ' + name)
        counts['historical_refusals'] += 1
    check()
    return dict(schema='hepta.hia.selfhost-capacity.shared.v1', head=head, counts=counts, changed=changed,
                candidate_sha256=pins[candidate], baseline_sha256=pins[base], previous_sha256=pins[PLANS/'audit.json'],
                driver_sha256=digest(Path(__file__).read_bytes()), outputs_executed=False, default_changed=False,
                records_sha256=digest(json.dumps(rows,separators=(',',':')).encode()))


if __name__=='__main__':
    print(json.dumps(regress(*(Path(p).resolve() for p in sys.argv[1:])),sort_keys=True,indent=2))
