"""Independent correctness checks for the opt-in direct request command.

Run in the frozen source tree. The optional prior directory is a clean copy of
the published whole-compiler and checked-Core fixtures, not build output.
"""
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
SYS = ROOT / 'examples/hia_bootstrap'
sys.path.insert(0, str(ROOT))
from hepta import hia_agent_assembly as asm
from hepta import hia_program as core
from tools.hia_selfhost_capacity import count_nodes

MIB = 1 << 20
STUB_OFFSETS = (242, 301, 341, 366, 371, 379, 385, 413, 430)
FLOW = 'f4fbaf5ecc15e94b1623f00f3a8d6cb829eb37a77e01842bd540d3b9fccbd8e8'
PARENTS = {
    'compiler': ('e8aca9ed150a2e53437e0468191de86fe04d2f7573336f221e8b788b09c63d66',
                 '01d24f08efc0a1f1412f8bb12b343887fe66572e8dc426837cc1aae3e5dfa102'),
    'wide': ('cd50194384d9d7457978ad83699ba6b3cfdf7345f3ceea49a7f4f020823bb149',
             'ece206cf786e22138b6fc3684724f8630e1d6cc3fc383a91c0cb1e308fbef6f2'),
}
NEW = {
    'compiler': 'a49088eea26bf418875932a3e25ed1085d860d9d1f26beca1cf4ac95e5680223',
    'wide': 'cab5496d14a2746c951537bfbc2dc83d824201f9406dcdfbc2a3b50d1c68b3fe',
}


def digest(raw):
    return sha256(raw).hexdigest()


def need(ok, message):
    if not ok:
        raise ValueError(message)


def data(path, pin):
    raw = path.read_bytes()
    need(digest(raw) == pin, path.name + ' digest')
    return raw


def call(tool, raw, status=0, output=True):
    result = subprocess.run([tool], input=raw, capture_output=True, env={'PATH': ''}, timeout=180)
    need(result.returncode == status and not result.stderr and bool(result.stdout) == (status == 0 and output),
         f'{tool.name} on {len(raw)} bytes {digest(raw)} expected {status} got {result.returncode}')
    return result.stdout


def fixtures(prior):
    data(prior/'cases.py', 'f20ae31263947dd363494037b1b07af2075865059aecfb1921b819519aa0c588')
    data(prior/'whole/check.py', '65b174a87d0f3c25b62ecd0aa1a998d397efb019a3d20c5b0221a4c67f93441f')
    data(prior/'checked/check.py', '693c3f21da4a05db0c241871ada40494342c0501b7220b19d838a16d3ec9a492')
    return runpy.run_path(str(prior/'whole/check.py')), runpy.run_path(str(prior/'checked/check.py'))


def closure(functions, roots):
    edges = {fn['name']: {op['attrs']['function'] for block in fn['blocks']
                          for op in block['ops'] if op['op'] == 'call'}
             for fn in functions}
    need(len(edges) == len(functions), 'duplicate function')
    selected = set()
    todo = list(roots)
    while todo:
        name = todo.pop()
        if name not in selected:
            selected.add(name)
            todo.extend(edges[name] - selected)
    return [fn for fn in functions if fn['name'] in selected]


def integrated(parent, entry, providers):
    expected = asm._parse_assembly_document(entry)
    need([fn['name'] for fn in expected['functions']] == ['request', 'g0', 'choose_size'], 'entry roles')
    calls = 0
    inserted = 0
    for fn in parent['functions']:
        for block in fn['blocks']:
            if fn['name'] == 'assemble' and block['id'] == 'profile':
                need(block['ops'][-1]['op'] == 'loan.end', 'profile loan')
                block['ops'].insert(-1, dict(op='call', out=[dict(name='chosen', type='u64')],
                                             args=['w3', 'info'], attrs=dict(function='choose_size')))
                inserted += 1
            for op in block['ops']:
                if op['op'] == 'call' and op['attrs']['function'] == 'm0':
                    need(fn['name'] == 'pipeline', 'one machine call')
                    op['attrs']['function'] = 'g0'
                    calls += 1
    need((calls, inserted) == (1, 1), 'integration edits')
    expected['functions'].extend(parent['functions'])
    expected['functions'].extend(providers)
    return expected


def check_image(out, full, checked, name, entry, providers):
    old = data(out/('base-'+name+'.hepta'), PARENTS[name][0])
    actual = data(out/'second'/name, NEW[name])
    source = (out/(name+'.hepta')).read_bytes()
    wire = (out/(name+'.json')).read_bytes()
    doc = json.loads(wire)
    need(doc == full['document'](source) == integrated(full['document'](old), entry, providers),
         'exact declarations and bodies')
    need(closure(doc['functions'], ['request']) == doc['functions'], 'unreachable provider')
    need(checked['bodies'](doc) == 438, 'all function types, resources, loans, branches')
    need(checked['refusal'](asm._parse_assembly_document, source) == 'E_HIA_ASSEMBLY_LIMIT',
         'public assembly gate')
    need(checked['refusal'](core.verify_program, wire) == 'E_HIA_LIMIT', 'public Core gate')
    call(out/'hia-verify-core', wire, 3, False)
    call(out/'candidate', wire, 0, False)
    need(call(out/'reader', source) == wire, 'exact syntax parser result')
    ordinary = call(out/'base-compiler', source)
    need(checked['expand'](ordinary, STUB_OFFSETS) == actual, 'CLI envelope')
    need(all((out/stage/name).read_bytes() == actual for stage in ('seed', 'first')), 'replay files')
    need(call(out/'base-wide', source) == call(out/'second/wide', source) == actual, 'self build')
    need(call(out/'second/compiler', source) == ordinary, 'ordinary self build')
    need(call(out/'second/wide', old) == (out/('base-'+name)).read_bytes(), 'parent rebuild')
    blocks = [b for fn in doc['functions'] for b in fn['blocks']]
    return dict(functions=len(doc['functions']), blocks=len(blocks), nodes=count_nodes(doc),
                operations=sum(len(block['ops']) for block in blocks), source_bytes=len(source),
                source_sha256=digest(source), wire_bytes=len(wire), wire_sha256=digest(wire),
                image_bytes=len(actual), image_sha256=digest(actual), ordinary_sha256=digest(ordinary),
                public_assembly_refusal=True, public_core_refusal=True)


def borrowing(out, prior):
    folder = prior/'borrowed'
    data(folder/'boundaries.py', '83d79cdcad2e8dddf91e80cf5e9d16961e8250556dd9c4140610dfd7c42c67c1')
    data(folder/'check.py', '60d2791cd8f691ee1d60db08679ec4c47d4582fa2ed34dbb270664e7c7b479f7')
    old = json.loads(data(folder/'boundaries.json', 'f11c0192baf195bcb4fb3c13aef162083f5dc285b6b9226f839a70d449a6f7d6'))
    cases = runpy.run_path(str(folder/'boundaries.py'))
    direct = out/'second/compiler'
    refused = cases['negatives']()
    need({k: digest(v) for k, v in refused.items()} == old['rejected'], 'old rejection controls')
    for raw in refused.values():
        call(direct, raw, 2)
    for mode, version, target, expected in old['accepted']:
        raw = cases['module'](mode, version)
        prefix = cases['request'](mode, target)
        _, v2, _ = cases['authoring'](asm.assemble_program(raw), asm)
        one = call(direct, prefix+raw)
        need(digest(one) == expected and call(direct, prefix+v2.encode()) == one, 'selected ABI spelling')
    return dict(accepted=len(old['accepted']), spellings=2, rejected=len(refused))

def limits(out, full):
    result = []
    direct = out/'second/compiler'
    for group, edge in (('functions', 192), ('functions', 768), ('blocks', 3072),
                        ('blocks', 9216), ('operations', 40960)):
        for count in (edge, edge+1):
            base, _ = full[group](count)
            text = base.replace(b'program.v8 ', b'program.v9 ', 1)
            accepted = count <= dict(functions=768, blocks=9216, operations=40960)[group]
            image = call(direct, text, 0 if accepted else 3)
            need(call(out/'base-compiler', text, 0 if accepted else 3) == image, 'size selection')
            if count <= dict(functions=192, blocks=3072, operations=16384)[group]:
                need(call(out/'borrowed', text) == image, 'old profile at capacity')
            result.append(dict(family=group, count=count, accepted=accepted, source_sha256=digest(text),
                               image_sha256=digest(image) if accepted else None))
    return result


def controls(out, checked):
    direct = out/'second/compiler'
    source = (out/'compiler.hepta').read_bytes()
    missing = source.replace(b'  _ = loan.end(header)\n', b'', 1)
    need(missing != source, 'removed loan end')
    raw = call(out/'reader', missing)
    need(checked['refusal'](checked['bodies'], json.loads(raw)) == 'E_HIA_LOAN', 'suspended parent')
    call(out/'candidate', raw, 2, False)
    call(direct, missing, 2)
    call(direct, b' '*(8*MIB+1), 3)
    for name in ('borrowed.wire', 'exports.wire'):
        request = (out/name).read_bytes()
        call(out/'base-compiler', request, 2)
        need(call(direct, request) == call(out/'borrowed', request), 'explicit selection')
    b3 = call(direct, (SYS/'selfhost.hepta').read_bytes())
    need(digest(b3) == 'b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96', 'B3')
    source = data(out/'whole.hepta', '84c38469df2dcffc328707aa6f1b05633f35c04bf1727e47ed8cd853a339aff3')
    flow = call(direct, source)
    need(digest(flow) == FLOW, 'large application')
    return dict(b3_sha256=digest(b3), large_image_sha256=digest(flow),
                refused_loan='E_HIA_LOAN', refused_source_sha256=digest(missing), transport_refused=True)


def run(out, prior, *cold):
    full, checked = fixtures(prior)
    data(out/'candidate', checked['CHECK'])
    data(out/'hia-verify-core', checked['OLD'])
    for name in PARENTS:
        data(out/('base-'+name), PARENTS[name][1])
        data(out/'second'/name, NEW[name])
    data(out/'borrowed', 'a4d8a66057e9660690d5251ab71c8753740bb35700898c1cac3d127a7376d3cb')
    reader = data(out/'reader.hepta', 'fbdf705b345188d100d94b406633d9e4cae42af1d0c3dc76ebc67d20e1b7558d')
    need(call(out/'base-wide', reader) == (out/'reader').read_bytes(), 'independent reader')
    entry = data(HERE/'entry.hia.inc', '26a481b8bf14cac7466c199cd2de81d1e81f73d3e92b257f8475919d759b0316')
    donor = data(out/'borrowed.hepta', '1a00c47abc4b952c9eaae959ef9e5b9833458d30db26f1ea82a34ec54df24715')
    providers = closure(asm.assemble_program(donor).as_dict()['functions'], ['f0', 'module_start'])
    need(len(providers) == 151, 'provider count')
    return dict(schema='hepta.hia.selfhost-capacity.checked-requests.v1',
                compiler=check_image(out, full, checked, 'compiler', entry, providers),
                wide=check_image(out, full, checked, 'wide', entry, providers),
                inherited_functions=len(providers), capacity=limits(out, full), controls=controls(out, checked),
                requests=borrowing(out, prior), driver_sha256=digest(Path(__file__).read_bytes()),
                bootstrap=checked['custody'](Path(cold[0]).resolve(strict=True), cold[1]) if cold else None,
                default_changed=False, public_release_admitted=False,
                whole_machine_code_refinement_proven=False)


if __name__ == '__main__':
    if len(sys.argv) not in (2, 3, 5):
        raise SystemExit('Usage: python3 -IB check.py BUILD [PRIOR_CAPACITY [COLD SHA]]')
    prior = Path(sys.argv[2]).resolve(strict=True) if len(sys.argv) >= 3 else HERE.parent
    with patch.dict(os.environ, {'PATH': '/usr/bin:/bin'}, clear=True):
        report = run(Path(sys.argv[1]).resolve(strict=True), prior, *sys.argv[3:])
    print(json.dumps(report, indent=2, sort_keys=True))
