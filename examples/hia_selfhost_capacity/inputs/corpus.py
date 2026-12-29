"""Reproduce the frozen repository corpus and compare the checked request profile.

Run at the clean frozen source root. Machine outputs from the corpus are never run.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import os
import runpy
import subprocess
import sys
from unittest.mock import patch

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
HEAD = '12e3f4f69129d92593fc5a3c87b5bb4a3cd3e992'
OLD = 'a49088eea26bf418875932a3e25ed1085d860d9d1f26beca1cf4ac95e5680223'
NEW = 'd04c5c85ca8b1b59562b926c718cdc263867fd23e9cda82b30b97e43b7a29995'
PINS = {
    'delta.json': '935be282e7c148a654a881f79fd835a981ce15e94bdf145349aa312fa4d9ceae',
    'legacy/execution.json': 'ba9eaed512019cb4a2ba90518ba9331ccb2b182f6cfbbd7f9a5198b1dcd3ac47',
    'exports/execution.json': '4dfcc66e58f9d7cd921ab0b66dcc4a71baea668477aead1189ea76fd518a6123',
    'borrowed/plans.json': '8811dd3a3569bb7671799ae5da1333d37b93fd71f13a71148fd08ac074a7a25d',
    'borrowed/coverage.json': '61e7636ba457274c36dbe24dfe2fdeb265437469c1886622e6ef9bd66388d5d0',
    'residual/audit.json': 'de912b7332fc55ccebf8a024ac3b2e1eaf5a90de3f7db8811aa4f479a7490665',
    'shared/controls.json': 'a715817b944284c4baa4e502d69ba42a31c8d8231adfdfa6fd29568111dd9006',
    'legacy/corpus.py': 'a0b9e476c3559c764e2ce95bbfea79ff45a41d192179972b08f3763f79fadfbc',
    'shared/controls.py': '94b160fb2e18498ba65b786b7495a10793cb5deb95207122e1ecfe9d52dc7144',
    'shared/regress.py': 'ad90a39d74cc906dc3e74cb806f9fde7bd1bb3b8325653750c7fc281dea03814',
}


def digest(raw):
    return sha256(raw).hexdigest()


def record(items):
    return digest(json.dumps(items, separators=(',', ':')).encode())


def need(ok, message):
    if not ok:
        raise ValueError(message)


def pinned(path, expected):
    raw = path.read_bytes()
    need(digest(raw) == expected, 'input digest ' + path.name)
    return raw


def invoke(tool, raw):
    result = subprocess.run([tool], input=raw, env={'PATH': ''}, capture_output=True, timeout=180)
    need(result.returncode in (0, 2, 3) and not result.stderr and
         bool(result.stdout) == (result.returncode == 0), 'command protocol ' + digest(raw))
    return result.returncode, digest(result.stdout)


def inventory():
    def git(*args):
        return subprocess.check_output(['git', *args], env=dict(os.environ, GIT_OPTIONAL_LOCKS='0')).decode()
    need(git('rev-parse', 'HEAD').strip() == HEAD and not git('status', '--porcelain'), 'snapshot')
    names = git('ls-files', '-z', '--', '*.hepta').split('\0')[:-1]
    need(len(names) == len(set(names)) == 510, 'snapshot inventory')
    return names


def controls(legacy, prior, corpus, engine):
    raw = {**legacy['loan_refusals'](),
           **{k: r[0] for k, r in legacy['tail_refusals']().items()},
           **{r['id']: r['source'].encode() for r in legacy['refusals']()}}
    need({k: digest(v) for k, v in raw.items()} == corpus['preserved_refusals'], 'historical controls')
    raw_sample = (ROOT/'formal/call_borrow_trace_cases/aliased_shared_mixed.hepta').read_bytes()
    sample = legacy['asm'].render_assembly(legacy['verify_program'](raw_sample))
    shared = {k: v.encode() for k, v in legacy['cases'](sample)}
    records = json.loads((prior/'shared/controls.json').read_bytes())['controls']
    need({k: digest(v) for k, v in shared.items()} == {r['case']: r['sha256'] for r in records},
         'shared controls')
    tests = [*raw.values(), *shared.values()]
    results = Counter(invoke(engine, data)[0] for data in tests)
    need(results == {2: 74}, 'changed controls ' + str(results))
    return len(tests)


def run(build, prior, delta):
    def load(name):
        return json.loads(pinned(prior/name, PINS[name]))

    names = inventory()
    for path, value in PINS.items():
        pinned(prior/path, value)
    source = ROOT/'experiments/hia_wide_direct/native.list'
    manifest = pinned(source, 'f8cf254f984ac241abe9e12f7c1121a51418eccd9416b1f2c7aeb923b28497d0')
    tags = {'examples/hia_bootstrap/'+line.split()[0]+'.hepta': line.split()[2:]
            for line in manifest.decode().splitlines() if line.split()[1] == 'HBR1'}
    added = {row['name']: row['source_sha256'] for row in load('delta.json')['added']}
    plans = load('residual/audit.json')
    by_name = {item['name']: item['products'] for item in plans['rows']}
    exported = {item['name']: item for item in load('exports/execution.json')['rows']}
    exported.update({item['name']: item for item in load('legacy/execution.json')['rows']
                     if item['explicit_selection']})
    requests = {row['stem']: row for row in load('borrowed/plans.json')}
    previous = load('borrowed/coverage.json')
    old, new = build/'prior-compiler', build/'second/compiler'
    for path, value in ((old, OLD), (new, NEW)):
        pinned(path, value)
    legacy = runpy.run_path(str(prior/'legacy/corpus.py'))
    asm, verify = legacy['asm'], legacy['verify_program']
    transcript, summary, per_file, failures = [], Counter(), [], []
    for name in names + list(added):
        raw = pinned(delta/name, added[name]) if name in added else (ROOT/name).read_bytes()
        source = raw
        kind = 'assembly'
        if raw.lstrip().startswith(b'{'):
            kind = 'json'
            checked = verify(raw)
            try:
                source = asm.render_assembly(checked).encode()
            except asm.HIAAssemblyRejected as problem:
                need(problem.code == 'E_HIA_ASSEMBLY_PROFILE', 'historical profile')
                status, _ = invoke(new, raw)
                if status != 2:
                    failures.append(dict(name=name, route='outside_render_profile', actual=status))
                transcript.append((name, digest(raw), problem.code))
                per_file.append((name, digest(raw), 'json_unsupported', []))
                summary['json_unsupported'] += 1
                continue
        old_status, old_image = invoke(old, source)
        transcript.append((name, digest(raw), old_status, old_status, old_image))
        status, image = invoke(new, raw)
        if (status, image) != (old_status, old_image):
            failures.append(dict(name=name, expected=old_status, actual=status, sha256=image))
        summary[kind + ('_plain_refused' if status else '_plain')] += 1
        products = []
        if not old_status:
            route = 'plain'
            products.append(image)
        elif name in tags:
            route = 'HBR1'
            need(digest(raw) == tags[name][0] and status == 2, 'tagged input not selected')
            for tag, pin in zip((b'F', b'O'), tags[name][1:], strict=True):
                code, product = invoke(new, tag + raw)
                need(code == 0 and product == pin, 'checked HBR1 role')
                products.append(product)
        elif name in exported:
            route = 'exports'
            plan, = by_name[name]
            prefix = ('exports(' + ','.join(plan['exports']) + ')\n').encode()
            selected = exported[name]
            need(digest(prefix + source) == selected['wire'], 'export binding')
            result = invoke(new, prefix + raw)
            if result != (0, selected['sha256']):
                failures.append(dict(name=name, route=route, output=result))
            else:
                products.append(result[1])
        else:
            route = 'borrowed'
            for plan in by_name[name]:
                selected = requests.pop(plan['stem'])
                prefix = (selected['mode'] + '(' + selected['entry'] + ')\n').encode()
                result = invoke(new, prefix + raw)
                if result != (0, selected['sha256']):
                    failures.append(dict(name=name, route=route, output=result))
                else:
                    products.append(result[1])
        if route != 'plain':
            summary[kind + '_' + route] += 1
        per_file.append((name, digest(raw), kind + '_' + route, products))
    need(inventory() == names, 'source inventory changed')
    need(len(per_file) == 512 and not requests, 'inventory and all selected requests')
    need(record(transcript) == previous['records_sha256'], 'historical transcript')
    need(not failures, 'unexpected results ' + json.dumps(failures))
    return dict(schema='hepta.hia.selfhost-capacity.native-inputs-corpus.v1',
                compiler_sha256=NEW, previous_compiler_sha256=OLD,
                snapshot=HEAD, counts=summary, previous_records_sha256=record(transcript),
                records_sha256=record(per_file), outputs_executed=False,
                preserved_refusals=controls(legacy, prior, plans, new),
                driver_sha256=digest(Path(__file__).read_bytes()),
                json_direct_to_candidate=True, host_rendered_reference_only=True, public_release_admitted=False)


if __name__ == '__main__':
    if len(sys.argv) != 4:
        raise SystemExit('Usage: python3 -IB corpus.py BUILD PRIOR_CAPACITY DELTA')
    with patch.dict(os.environ, {'PATH': '/usr/bin:/bin'}, clear=True):
        report = run(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
    print(json.dumps(report, indent=2, sort_keys=True))
