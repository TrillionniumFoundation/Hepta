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
    'compiler': ('5eda2205f3c30e6a94d22d7a1f2036da71e29959f01f2c57f7d0b910baff02cd',
                 'a49088eea26bf418875932a3e25ed1085d860d9d1f26beca1cf4ac95e5680223'),
    'wide': ('848bd3916210f5befb7e6b78ad5c1edbefffba03ca8b89635352a00b0aa83e36',
             'cab5496d14a2746c951537bfbc2dc83d824201f9406dcdfbc2a3b50d1c68b3fe'),
}
NEW = {
    'compiler': 'd04c5c85ca8b1b59562b926c718cdc263867fd23e9cda82b30b97e43b7a29995',
    'wide': '53cc82a61bb42b625d9b1ee961533db945488b3719faf03b87a52abaa061e8b0',
}
BASES = {
    'compiler': '01d24f08efc0a1f1412f8bb12b343887fe66572e8dc426837cc1aae3e5dfa102',
    'wide': 'ece206cf786e22138b6fc3684724f8630e1d6cc3fc383a91c0cb1e308fbef6f2',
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
    need([fn['name'] for fn in expected['functions']] == ['cli', 'header_start', 'dispatch'], 'entry')
    edits = []
    for block in parent['functions'][0]['blocks']:
        for op in block['ops']:
            if op['op'] == 'call':
                before = op['attrs']['function']
                edits.append((block['id'], before))
                op['attrs']['function'] = dict(assemble='dispatch', module_start='header_start')[before]
    need(edits == [('full', 'assemble'), ('split', 'module_start'), ('parse', 'assemble')], 'three calls')
    expected['functions'].extend(parent['functions'])
    expected['functions'].extend(providers)
    return expected


def selector(out):
    raw = data(out/'selector.hepta', '31c073f9dbf2cfeca72b3468debeb08fceedfc7a5851e5184e305255675929b8')
    need(digest(call(out/'second/compiler', raw)) ==
         'bd02cb0de4024846b51bfa5511a068c7742fe7317c3511ccf3279a49711dd815', 'selector image')
    doc = asm.assemble_program(raw).as_dict()
    table = dict(f0='s0', f1='modules0_f1', f2='modules0_f2')
    for fn in doc['functions']:
        fn['name'] = table[fn['name']]
        for b in fn['blocks']:
            for op in b['ops']:
                if op['op'] == 'call':
                    attrs = op['attrs']
                    attrs['function'] = table[attrs['function']]
    header = raw.splitlines(keepends=True)[0]
    need(asm.assemble_program(header+(out/'s0.inc').read_bytes()).as_dict() == doc, 'all selector calls')
    return doc['functions']


def check_image(out, full, checked, name, entry, providers):
    old = data(out/('prior-'+name+'.hepta'), PARENTS[name][0])
    actual = data(out/'second'/name, NEW[name])
    source = (out/(name+'.hepta')).read_bytes()
    wire = (out/(name+'.json')).read_bytes()
    doc = json.loads(wire)
    need(doc == full['document'](source) == integrated(full['document'](old), entry, providers),
         'exact declarations and bodies')
    need(closure(doc['functions'], ['cli']) == doc['functions'], 'unreachable provider')
    need(checked['bodies'](doc) == 444, 'all function types, resources, loans, branches')
    need(checked['refusal'](asm._parse_assembly_document, source) == 'E_HIA_ASSEMBLY_LIMIT',
         'public assembly gate')
    need(checked['refusal'](core.verify_program, wire) == 'E_HIA_LIMIT', 'public Core gate')
    call(out/'hia-verify-core', wire, 3, False)
    call(out/'candidate', wire, 0, False)
    need(call(out/'reader', source) == wire, 'exact syntax parser result')
    ordinary = call(out/'base-compiler', source)
    need(checked['expand'](ordinary, STUB_OFFSETS) == actual, 'CLI envelope')
    need(all((out/stage/name).read_bytes() == actual for stage in ('seed', 'first')), 'replay files')
    need(call(out/'base-wide', source) == actual, 'independent build')
    need(call(out/'second/wide', old) == (out/('prior-'+name)).read_bytes(), 'parent rebuild')
    for form in (source, wire):
        need(call(out/'second/wide', form) == actual, 'exact source and Core reproduction')
        need(call(out/'second/compiler', form) == ordinary, 'ordinary CLI')
    for stage in ('first', 'second'):
        for ext in ('hepta', 'json'):
            need((out/stage/(name+'.from-'+ext)).read_bytes() == actual, 'source and Core stage outputs')
    blocks = [b for fn in doc['functions'] for b in fn['blocks']]
    return dict(functions=len(doc['functions']), blocks=len(blocks), nodes=count_nodes(doc),
                operations=sum(len(block['ops']) for block in blocks), source_bytes=len(source),
                source_sha256=digest(source), wire_bytes=len(wire), wire_sha256=digest(wire),
                image_bytes=len(actual), image_sha256=digest(actual), ordinary_sha256=digest(ordinary),
                public_assembly_refusal=True, public_core_refusal=True)


def products(out):
    raw = data(out/'native.list', 'f8cf254f984ac241abe9e12f7c1121a51418eccd9416b1f2c7aeb923b28497d0')
    command = out/'second/compiler'
    seen = set()
    lines = []
    counts = dict(ordinary=0, HBR1=0)
    for line in raw.decode().splitlines():
        name, abi, source, flat, elf = line.split()
        need(name not in seen, 'duplicate role')
        seen.add(name)
        body = data(SYS/(name+'.hepta'), source)
        need(asm.assemble_program(body).as_dict()['schema'] in ('hepta.hia.program.v8','hepta.hia.program.v9'),
             'original role')
        for tag, ext, pin in ((b'f', '.flat', flat), (b'o', '.o', elf)):
            selected = tag.upper() if abi == 'HBR1' else tag
            target = data(out/'products'/(name+ext), pin)
            lines.append((name+ext, pin))
            need(call(command, selected+body) == target, 'selected image '+name)
            if abi == 'HBR1':
                call(command, tag+body, 2)
                call(command, b'HBR1'+body, 2)
            counts[abi] += 1
    need(counts == dict(ordinary=118, HBR1=6), 'role coverage')
    outputs = data(out/'products.sha256', 'cb746e7d8bd96abd3b4906097eb97c83f2bd21f4c086a0968db50732029a9248')
    need(outputs == ''.join(pin+'  products/'+name+'\n' for name, pin in sorted(lines)).encode(),
         'full role manifest')
    return dict(roles=len(seen), products=counts, role_images_executed=False, outputs_sha256=digest(outputs),
                manifest_sha256=digest(raw))


def controls(out, checked):
    direct = out/'second/compiler'
    source = (out/'compiler.hepta').read_bytes()
    missing = source.replace(b'  _ = loan.end(header)\n', b'', 1)
    need(missing != source, 'removed loan end')
    raw = call(out/'reader', missing)
    need(checked['refusal'](checked['bodies'], json.loads(raw)) == 'E_HIA_LOAN', 'suspended parent')
    call(out/'candidate', raw, 2, False)
    call(direct, missing, 2)
    call(direct, raw, 2)
    refused_wire = digest(raw)
    call(direct, b' '*(8*MIB+1), 3)
    raw = data(out/'selected_u32_bias.core.hepta',
               'e06a4ecd471ce2381140b51e89a08d39eed9809cea9e84788b4a7dff57d0d377')
    prefix = b'exports(add_with_cancelled_bias)\n'
    wanted = data(out/'selected.o', 'e55e548a5c5512e0e7f6027728ce90e63dff9f48a7f20b513311ad40b69f7db9')
    parsed = json.loads(raw)
    canonical = json.dumps(parsed, separators=(',', ':'), sort_keys=True).encode()
    rendered = asm.render_assembly(core.verify_program(raw)).encode()
    for body in (raw, canonical, b' \r\n\t'+canonical, rendered):
        need(call(direct, prefix+body) == wanted, 'selected JSON equivalence')
    for invalid in (raw, prefix+prefix+raw, prefix+raw+b'{}', prefix+raw[:30],
                    prefix+b'{"schema":null,"schema":null}', b'HBR1'+raw, b'F'+raw, b'O'+raw):
        call(direct, invalid, 2)
    b3 = call(direct, (SYS/'selfhost.hepta').read_bytes())
    need(digest(b3) == 'b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96', 'B3')
    source = data(out/'whole.hepta', '84c38469df2dcffc328707aa6f1b05633f35c04bf1727e47ed8cd853a339aff3')
    wire = data(out/'whole.json', '8cfbc99bd11104d563abaf834baca8069bbac137dcc34da472cdf4f0ff67258f')
    flow = call(direct, source)
    need(digest(flow) == FLOW and call(direct, wire) == flow, 'large application')
    return dict(b3_sha256=digest(b3), large_image_sha256=digest(flow),
                selected_json_sha256=digest(raw), selected_image_sha256=digest(wanted),
                refused_loan='E_HIA_LOAN', refused_wire_sha256=refused_wire,
                transport_refused=True)


def run(out, prior, *cold):
    full, checked = fixtures(prior)
    data(out/'candidate', checked['CHECK'])
    data(out/'hia-verify-core', checked['OLD'])
    for name in PARENTS:
        data(out/('base-'+name), BASES[name])
        data(out/('prior-'+name), PARENTS[name][1])
        data(out/'second'/name, NEW[name])
    reader = data(out/'reader.hepta', 'fbdf705b345188d100d94b406633d9e4cae42af1d0c3dc76ebc67d20e1b7558d')
    need(call(out/'base-wide', reader) == (out/'reader').read_bytes(), 'independent reader')
    entry = data(HERE/'entry.hia.inc', '33d13397de84b512c9c8810c1244a340f0a35f8d4c736f057309b59fc0926499')
    providers = selector(out)
    return dict(schema='hepta.hia.selfhost-capacity.native-inputs.v1',
                compiler=check_image(out, full, checked, 'compiler', entry, providers),
                wide=check_image(out, full, checked, 'wide', entry, providers),
                roles=products(out), controls=controls(out, checked),
                driver_sha256=digest(Path(__file__).read_bytes()),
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
