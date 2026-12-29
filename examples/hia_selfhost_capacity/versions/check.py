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
    'compiler': ('8995615e2653ec712c9b2cd9ee72d112a3536c4015a8da6c5db2dbdc81759077',
                 'd04c5c85ca8b1b59562b926c718cdc263867fd23e9cda82b30b97e43b7a29995'),
    'wide': ('094e674c0cadce8c13730fe91fa5da344e66665df30fd65413f1ec2e4480f404',
             '53cc82a61bb42b625d9b1ee961533db945488b3719faf03b87a52abaa061e8b0'),
}
NEW = {
    'compiler': 'ffbeca85815b1f1305ca5931e929b90826762a7ad789f96ad112408264104955',
    'wide': 'b88131c43a1c560f6d0d0316a1d0dcd3e27e44f0bf664cba9f894dada208d126',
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
    need([fn['name'] for fn in expected['functions']] == ['versions', 'prior_module', 'prior_admission'],
         'historical entry')
    expected['functions'].extend(parent['functions'])
    expected['functions'].extend(providers)
    return expected


def historical(out, full):
    ref = data(out/'upgrade.hepta', '7bdd1e05c3a7e1415e5363dc39fb120ce7a0bd8b2cb3020bdf79c3f5e7717ab7')
    image = data(out/'upgrade', '2bb13caa451bd91b4568a42aadbf0155ec115278e32f5ff419725da6e055ba5c')
    need(call(out/'prior-compiler', ref) == image, 'original renderer')
    doc = asm.assemble_program(ref).as_dict()
    parent = full['document']((out/'prior-compiler.hepta').read_bytes())
    table = {fn['name']: fn for fn in parent['functions']}
    retained = []
    def alias(name):
        if name == 'f0':
            return 'h0'
        if name.startswith('f') and name[1:].isdigit():
            return 'moduler0_'+name
        return name
    for fn in doc['functions']:
        fn['name'] = alias(fn['name'])
        for block in fn['blocks']:
            for op in block['ops']:
                if op['op'] == 'call':
                    args = op['attrs']
                    args['function'] = alias(args['function'])
        if not fn['name'].startswith('moduler0_'):
            retained.append(fn)
            continue
        if fn['name'] == 'moduler0_f19':
            refs = [op for b in fn['blocks'] for op in b['ops']
                    if op['op'] == 'const' and op['out'][0]['name'] == 'v5']
            need(len(refs) == 1 and refs[0]['attrs'] == {'value': MIB}, 'original output limit')
            refs[0]['attrs']['value'] = 8*MIB
        need(fn == table[fn['name']], 'reused renderer helper '+fn['name'])
    need([fn['name'] for fn in retained] ==
         ['render', 'h0', 'historical_version', 'prior_features', 'opcode_floor'], 'old helpers')
    return retained


def check_image(out, full, checked, name, entry, providers):
    old = data(out/('prior-'+name+'.hepta'), PARENTS[name][0])
    actual = data(out/'second'/name, NEW[name])
    source = (out/(name+'.hepta')).read_bytes()
    wire = (out/(name+'.json')).read_bytes()
    doc = json.loads(wire)
    need(doc == full['document'](source) == integrated(full['document'](old), entry, providers),
         'exact declarations and bodies')
    need(closure(doc['functions'], ['versions']) == doc['functions'], 'unreachable provider')
    need(checked['bodies'](doc) == 452, 'all function types, resources, loans, branches')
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


def cases(out, checked):
    mode = b'upgrade-v6\n'
    compiler = out/'second/compiler'
    plans = data(out/'plans.list', 'eb998497aed189e5bc456d1b73dbd1e23390808785d676972fe0534019fbc570')
    records = {}
    for i, line in enumerate(plans.decode().splitlines(), 1):
        name, pin, choice, assembly, image = line.split()
        raw = data(ROOT/name, pin)
        original = core.verify_program(raw)
        schema = original.as_dict()['schema']
        stem = out/'historical'/str(i)
        need(data(stem.with_suffix('.raw'), pin) == raw, 'original')
        text = data(stem.with_suffix('.hepta'), assembly)
        need(call(out/'upgrade', raw) == text, 'standalone conversion')
        target = asm.assemble_program(text)
        need(target.as_dict() == dict(original.as_dict(), schema='hepta.hia.program.v6'),
             'schema-only upgrade')
        prefix = (choice+'\n').encode() if choice != '-' else b''
        request = mode + prefix + raw
        need(stem.with_suffix('.wire').read_bytes() == request, 'actual request')
        wanted = data(stem.with_suffix('.o'), image)
        need(call(out/'prior-compiler', prefix+text) == wanted == call(compiler, request),
             'reference and integrated images')
        ordered = json.dumps(json.loads(raw), separators=(',', ':'), sort_keys=True).encode()
        need(call(compiler, mode+prefix+ordered) == wanted, 'ordered keys')
        call(compiler, prefix+raw, 2)
        width = max(map(len, request.split(b'\n')))
        previous = 3 if width > 16384 else 2
        need((previous == 3) == (name == 'tests/fixtures/hia_payload_bound/legacy_core.core.hepta'),
             'unique legacy line-width case')
        call(out/'prior-compiler', request, previous)
        call(compiler, mode+mode+prefix+raw, 2)
        records[name] = dict(schema=schema, source_sha256=pin, original_core_sha256=original.sha256,
                             admitted_v6_sha256=target.sha256, image_sha256=image,
                             request_sha256=digest(request), selected=choice,
                             prior_exit=previous, longest_line_bytes=width)
    need(len(records) == 9, 'all historical inputs')
    seen = 0
    paths = subprocess.check_output(['git', '--no-optional-locks', 'ls-files', '-z', '--', '*.hepta'])
    for path in paths.decode().split('\0')[:-1]:
        raw = (ROOT/path).read_bytes()
        if not raw.lstrip().startswith(b'{') or path in records:
            continue
        core.verify_program(raw)
        call(compiler, mode+raw, 2)
        seen += 1
    need(seen == 47, 'remaining JSON files')
    return dict(converted=records, other_schema_refusals=seen)


def controls(out, checked):
    compiler = out/'second/compiler'
    prefix = b'upgrade-v6\nexports(calculate)\n'
    raw = (ROOT/'examples/hia_safe_core/scalar_add.core.hepta').read_bytes()
    for width, status in ((16384, 2), (16385, 3)):
        raw_request = b'upgrade-v6\n'+b'{}'.ljust(width)
        call(out/'prior-compiler', raw_request, status)
        call(out/'reader', raw_request, status)
    accepted = []
    for version in range(1, 10):
        sample = raw.replace(b'program.v1', ('program.v'+str(version)).encode())
        if version in (1, 3, 4, 5):
            core.verify_program(sample)
            result = call(compiler, prefix+sample)
            need(digest(result) == '54d0d125414c7c7cf18f9db8a877be6bda3897c7ba70af963ad921bb170d48fb',
                 'same scalar module')
            accepted.append(version)
        else:
            call(compiler, prefix+sample, 2)
    for stem, current, earlier, entry in [('overlap_move_v3',3,1,'move_bytes'), ('offset_copy_v5',5,4,'copy_offset')]:
        source = (ROOT/'examples/hia_program'/(stem+'.hepta')).read_bytes()
        invalid = source.replace(f'program.v{current}'.encode(), f'program.v{earlier}'.encode())
        need(invalid != source, 'feature relabel')
        checked['refusal'](core.verify_program, invalid)
        call(compiler, ('upgrade-v6\nexports('+entry+')\n').encode()+invalid, 2)
    malformed = raw.replace(b'int.add.wrap', b'not_an_opcode')
    need(malformed != raw, 'unknown instruction')
    checked['refusal'](core.verify_program, malformed)
    # The standalone renderer checks version deltas but not opcode existence.
    call(out/'upgrade', malformed)
    call(compiler, prefix+malformed, 2)
    call(compiler, prefix+raw.ljust(147457), 2)
    call(compiler, b'upgrade-v6\nbufread(calculate)\n'+raw, 2)
    call(compiler, prefix+raw+b'{}', 2)
    whole = data(out/'whole.json', '8cfbc99bd11104d563abaf834baca8069bbac137dcc34da472cdf4f0ff67258f')
    need(digest(call(compiler, whole)) == FLOW, 'full application')
    return dict(scalar_versions=accepted, disallowed_feature_relabels=2, original_instruction_rejected=True,
                malformed_json_rejected=True, prior_width_statuses={'16384': 2, '16385': 3},
                large_application_sha256=FLOW)


def run(out, prior, *cold):
    full, checked = fixtures(prior)
    data(out/'candidate', checked['CHECK'])
    data(out/'hia-verify-core', checked['OLD'])
    for name in PARENTS:
        data(out/('base-'+name), BASES[name])
        data(out/('prior-'+name), PARENTS[name][1])
        data(out/'second'/name, NEW[name])
        data(out/('prior-'+name+'.hepta'), PARENTS[name][0])
    reader = data(out/'reader.hepta', 'fbdf705b345188d100d94b406633d9e4cae42af1d0c3dc76ebc67d20e1b7558d')
    need(call(out/'base-wide', reader) == (out/'reader').read_bytes(), 'independent reader')
    entry = data(HERE/'entry.hia.inc', '2675402bc57e43f092957fbea3cc4ea2b59d6be6e9c63202fd61dc5161c71e70')
    providers = historical(out, full)
    return dict(schema='hepta.hia.selfhost-capacity.native-versions.v1',
                compiler=check_image(out, full, checked, 'compiler', entry, providers),
                wide=check_image(out, full, checked, 'wide', entry, providers),
                programs=cases(out, checked), controls=controls(out, checked),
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
