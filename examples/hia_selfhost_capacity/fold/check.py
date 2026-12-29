"""Validate one explicit private-function folding plan and its two concrete outputs."""
from collections import Counter
from copy import deepcopy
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
COMPILER = 'd04c5c85ca8b1b59562b926c718cdc263867fd23e9cda82b30b97e43b7a29995'
IMAGE = '78ef6aac7857cb72053db38b1047a1ced1c74efe0bd4e78fdc1c56c86434ecc8'
ORIGINAL = '84c38469df2dcffc328707aa6f1b05633f35c04bf1727e47ed8cd853a339aff3'
PLAN = '65939267116bb57162b184f3d578542344d4dfcf519c9d64bc673b87f9efb6b8'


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


def parse_plan(raw):
    rows = []
    for row in raw.decode('ascii').splitlines():
        left, right = row[:16].rstrip('.'), row[16:].rstrip('.')
        need(row == left.ljust(16, '.') + right.ljust(15, '.') and len(row) == 31, 'fixed plan width')
        rows.append((left, right))
    need(len(rows) == len(dict(rows)) == 248, 'one binding per removed function')
    return rows


def rewrite(fn, mapping):
    other = deepcopy(fn)
    changed = 0
    for block in other['blocks']:
        for op in block['ops']:
            if op['op'] == 'call':
                attrs = op['attrs']
                if attrs['function'] in mapping:
                    attrs['function'] = mapping[attrs['function']]
                    changed += 1
    return other, changed


def certify(functions, rows):
    # Establish replacements strictly in dependency order. The current pair
    # may only use identities proved for earlier pairs.
    known = {}
    heights = {}
    table = {fn['name']: fn for fn in functions}
    removed = {key for key, _ in rows}
    need(len(table) == len(functions) and len(removed) == len(rows), 'unique symbols')
    available = {fn['name'] for fn in functions[97:] if fn['name'].startswith('module')}
    for source, target in rows:
        need(source in available and target in available and target not in removed, 'private provider pair')
        left, _ = rewrite(table[source], known)
        right, _ = rewrite(table[target], known)
        left['name'] = target
        need(left == right, 'differing declarations, bodies or call evidence for '+source)
        used = [op['attrs']['function'] for fn in (table[source],table[target]) for b in fn['blocks']
                for op in b['ops'] if op['op'] == 'call' and op['attrs']['function'] in known]
        heights[source] = 1 + max((heights[name] for name in used), default=0)
        known[source] = target
    return known, Counter(heights.values())


def source_delta(before, after, raw):
    rows = parse_plan(raw)
    need(before['module'] == 'selfhost_exec' and 'exports' not in before, 'private scope')
    mapping, layers = certify(before['functions'], rows)
    expected, changed = [], 0
    for fn in before['functions']:
        if fn['name'] in mapping:
            continue
        result, count = rewrite(fn, mapping)
        expected.append(result)
        changed += count
    need(after == dict(before, functions=expected) and len(expected) == 497 and changed == 3044,
         'exact deletion and call edits')
    need(before['functions'][:97] == after['functions'][:97], 'unchanged controller')
    # A well-formed but false witness and an unresolved proof must be rejected.
    wrong = [(rows[0][0], rows[1][1])] + rows[1:]
    for example in (wrong, rows[::-1]):
        try:
            certify(before['functions'], example)
        except ValueError:
            pass
        else:
            raise ValueError('incorrect plan accepted')
    return dict(removals=len(mapping), rewrites=changed, derivation_levels=layers,
                incorrect_target_refused=True, reversed_evidence_refused=True)


def program(out, full, checked, stem):
    source = (out/(stem+'.hepta')).read_bytes()
    wire = (out/(stem+'.json')).read_bytes()
    doc = json.loads(wire)
    need(full['document'](source) == doc, 'per-function parse')
    need(checked['refusal'](asm._parse_assembly_document, source) == 'E_HIA_ASSEMBLY_LIMIT',
         'public assembly ceiling')
    need(checked['refusal'](core.verify_program, wire) == 'E_HIA_LIMIT', 'public Core ceiling')
    need(checked['bodies'](doc) == len(doc['functions']), 'declarations, ownership and signatures')
    call(out/'candidate', wire, 0, False)
    call(out/'hia-verify-core', wire, 3, False)
    binary = call(out/'base-compiler', source)
    need(call(out/'compiler', wire) == binary == call(out/'compiler', source), 'direct producer agreement')
    if stem == 'whole':
        need(digest(source) == ORIGINAL and digest(wire) == full['WIRE'], 'baseline text and wire')
        data(out/'flow', FLOW)
        need(digest(binary) == FLOW, 'baseline emitter')
    else:
        data(out/'selected', IMAGE)
        need(digest(binary) == IMAGE, 'selected emitter')
    blocks = [b for fn in doc['functions'] for b in fn['blocks']]
    return doc, dict(functions=len(doc['functions']), blocks=len(blocks), nodes=count_nodes(doc),
                     operations=sum(len(b['ops']) for b in blocks), source_bytes=len(source),
                     source_sha256=digest(source), wire_bytes=len(wire), wire_sha256=digest(wire),
                     image_bytes=len(binary), image_sha256=digest(binary))


def invalid(name,raw):
    doc = json.loads(raw)
    if name in ('cooperative_task','composite_v2'):
        label = 'poll' if name=='cooperative_task' else 'cancel'
        next(t for t in doc['types'] if t['kind']=='task')[label] = 'missing'
    elif name in ('generic_owned_enum','partial_record'):
        op,label = ('enum.make','variant') if name=='generic_owned_enum' else ('record.insert','field')
        operations = (o for f in doc['functions'] for b in f['blocks'] for o in b['ops'])
        next(o for o in operations if o['op']==op)['attrs'][label] = 'missing'
    elif name=='stored_loan_record':
        label = 'type'
        doc['types'][0]['fields'][0][label] = 'Missing'
    else:
        raise ValueError('uncovered negative case')
    return label,json.dumps(doc,separators=(',',':')).encode()


def samples(out, checked):
    plan = data(out/'plans.list', 'b1b67bdeec4b2ea5685c5c1c61932d16cdbcd120af71b22c5097c5f69d438173')
    records = {}
    for line in plan.decode().splitlines():
        name, source, tape, *_ = line.split()
        raw = data(ROOT/name, source)
        ordered = json.dumps(json.loads(raw), sort_keys=True, separators=(',', ':')).encode()
        need(core.verify_program(raw).sha256 == core.verify_program(ordered).sha256, 'input meaning')
        field, bad = invalid(Path(name).stem, raw)
        refusal = checked['refusal'](core.verify_program, bad)
        records[name] = dict(source_sha256=source, tape_sha256=tape, failed_field=field, refusal=refusal,
                             negative_sha256=digest(bad))
        for spelling, label in ((raw, 'original'), (ordered, 'sorted')):
            expected = call(out/'flow', spelling)
            actual = call(out/'selected', spelling)
            need(expected == actual, 'exact application stream')
            if label == 'original':
                need(digest(actual) == tape, 'original application stream')
            records[name][label] = digest(actual)
        for tool in (out/'flow', out/'selected'):
            call(tool, bad, 2)
    need(len(records) == 5, 'composite inputs')
    return records


def run(out, prior):
    full, checked = fixtures(prior)
    data(out/'candidate', checked['CHECK'])
    data(out/'hia-verify-core', checked['OLD'])
    data(out/'base-compiler', '01d24f08efc0a1f1412f8bb12b343887fe66572e8dc426837cc1aae3e5dfa102')
    data(out/'base-wide', 'ece206cf786e22138b6fc3684724f8630e1d6cc3fc383a91c0cb1e308fbef6f2')
    data(out/'compiler', COMPILER)
    raw = data(HERE/'aliases.list', PLAN)
    need((out/'aliases.list').read_bytes() == raw, 'exact plan')
    fold = data(HERE/'fold.hepta', '23cd2e0ead02640df2882e953ebfa0125c2caa1499a07c56fdc5ece36e9f819c')
    need(call(out/'base-wide', fold) == (out/'fold').read_bytes(), 'HIA apply tool')
    original = data(out/'whole.hepta', ORIGINAL)
    body = data(out/'providers.inc', '09aae106d2f13cb5dc48e0986bda763151c099fb8a55b59a3d1c736ffddab29d')
    selected = data(out/'selected.inc', '269b84f850b322909cba1a7fba74bcd2936bfafec5634fde8a2ea5c9003bd0a8')
    need(original[197747:] == body and original[:197747]+selected == (out/'selected.hepta').read_bytes(),
         'unchanged controller and selected body')
    need(call(out/'fold', raw+body) == selected, 'native apply')
    call(out/'fold', body, 2)
    before, source = program(out, full, checked, 'whole')
    after, result = program(out, full, checked, 'selected')
    proof = source_delta(before, after, raw)
    gains = {k: source[k]-result[k] for k in ('functions', 'blocks', 'operations', 'nodes',
                                              'source_bytes', 'wire_bytes', 'image_bytes')}
    need(all(v > 0 for v in gains.values()), 'measured reduction')
    return dict(schema='hepta.hia.selfhost-capacity.provider-fold.v1', proof=proof,
                original=source, selected=result, reductions=gains, samples=samples(out, checked),
                plan_sha256=PLAN, driver_sha256=digest(Path(__file__).read_bytes()),
                public_release_admitted=False, default_changed=False, global_minimum_proven=False,
                whole_machine_code_refinement_proven=False)


if __name__ == '__main__':
    if len(sys.argv) not in (2, 3):
        raise SystemExit('Usage: python3 -IB check.py BUILD [PRIOR_CAPACITY]')
    prior = Path(sys.argv[2]).resolve(strict=True) if len(sys.argv) == 3 else HERE.parent
    with patch.dict(os.environ, {'PATH': '/usr/bin:/bin'}, clear=True):
        report = run(Path(sys.argv[1]).resolve(strict=True), prior)
    print(json.dumps(report, indent=2, sort_keys=True))
