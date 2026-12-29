"""Replay the combined HIA program and certify its selected source transformation."""
from hashlib import sha256
from pathlib import Path
import json
import os
import runpy
import sys
from unittest.mock import patch

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from hepta import hia_agent_assembly as asm
from hepta import hia_program as core
from tools.hia_selfhost_capacity import count_nodes

FOLD = 'a73a8995fca0cd7e5802b2d4de8dbadef73f9e1a5af21034141ceba190a17a8e'
PINS = '96e8938650a898fba6debd5719e7255ab990564c14255152b83dc0d2d41f8d85'
IMAGE = '0580cbe2f872fe3bde0ad660356b4e96ae4bbfe4b523cfc9871dbfc7035307e7'


def digest(raw):
    return sha256(raw).hexdigest()


def need(ok, label):
    if not ok:
        raise ValueError(label)


def inputs(out):
    raw = (HERE/'input.sha256').read_bytes()
    need(digest(raw) == PINS and (out/'input.sha256').read_bytes() == raw, 'manifest')
    for line in raw.decode('ascii').splitlines():
        expected, name = line.split()
        need(digest((out/name).read_bytes()) == expected, name)
    for name in ('aliases.list', 'entry.hia.inc', 'prepare.hepta'):
        need((out/name).read_bytes() == (HERE/name).read_bytes(), 'same '+name)


def closure(functions, roots, stop=()):
    table = {fn['name']:fn for fn in functions}
    need(len(table) == len(functions), 'unique definitions')
    visited = set()
    pending = list(roots)
    while pending:
        name = pending.pop()
        if name in visited or name in stop:
            continue
        visited.add(name)
        pending.extend(op['attrs']['function'] for b in table[name]['blocks'] for op in b['ops']
                       if op['op'] == 'call')
    return [fn for fn in functions if fn['name'] in visited]


def qualified(functions, prefix, rewrite):
    table = {fn['name']:prefix + fn['name'] for fn in functions}
    return [dict(rewrite(fn, table)[0], name=table[fn['name']]) for fn in functions]


def certify(donor, available, rows, rewrite):
    removed = {src for src, _ in rows}
    need(len(rows) == len(removed) == 37, 'private helper count')
    helpers = {fn['name']:fn for fn in donor if fn['name'].startswith('module')}
    retained = {fn['name']:fn for fn in available if fn['name'].startswith('qmodule')}
    retained.update({k:v for k,v in helpers.items() if k not in removed})
    mapping = {}
    for src,dst in rows:
        need(src in helpers and dst in retained, 'private residual target')
        left = rewrite(helpers[src], mapping)[0]
        right = rewrite(retained[dst], mapping)[0]
        need(dict(left, name=dst) == right, 'body and dependencies of '+src)
        mapping[src] = dst
    return mapping


def transform(out, full, fold, doc):
    parse = full['document']
    rewrite = fold['rewrite']
    entry = parse((out/'entry.hia.inc').read_bytes())
    original = parse((out/'compiler.hepta').read_bytes())
    providers = parse((out/'selected.hepta').read_bytes())
    decoder = parse((out/'unpack.hepta').read_bytes())
    for module in (entry, original, providers, decoder):
        need(module['schema'] == doc['schema'] and module['module'] == doc['module']
             and 'exports' not in module, 'private selfhost scope')
    q = qualified(providers['functions'], 'q', rewrite)
    u = qualified(decoder['functions'], 'u', rewrite)
    # Reuse the Core checker and renderer, replacing the old request dispatcher
    # with the fixed three-MiB workspace adapter and the same small backend.
    include = closure(original['functions'], ('compile_core','f0'), stop=('g0',))
    header = (out/'entry.hia.inc').read_bytes().split(b'\n')[0] + b'\n'
    fragment = lambda key: parse(header+(out/key).read_bytes())['functions']
    need(len(include) == 268 and fragment('raw.inc') == include, 'minimal retained import set')
    need(fragment('providers.inc') == q and fragment('decoder.inc') == u, 'all prefixed symbols')
    need([fn['name'] for fn in entry['functions']] == ['composite', 'g0'], 'wrapper scope')
    src = next(fn for fn in original['functions'] if fn['name'] == 'g0')
    for key in ('params', 'returns', 'effects'):
        need(entry['functions'][1][key] == src[key], 'adapter signature')
    rows = [(line[:16].rstrip('.'), line[16:].rstrip('.'))
            for line in (out/'aliases.list').read_text('ascii').splitlines()]
    mapping = certify(include, q, rows, rewrite)
    for bad in (rows[::-1], [(rows[0][0],rows[1][1])] + rows[1:]):
        try:
            certify(include, q, bad, rewrite)
        except ValueError:
            pass
        else:
            raise ValueError('false replacement proof accepted')
    pairs = [rewrite(fn,mapping) for fn in include if fn['name'] not in mapping]
    changed = sum(n for _,n in pairs)
    kept = [fn for fn,_ in pairs]
    need(changed == 486 and fragment('chosen.inc') == kept, 'exact rewrites')
    expected = entry['functions'] + q + u + kept
    need(doc == dict(entry, functions=expected), 'complete source transformation')
    need(len(expected) == 743 and closure(expected, ('composite',)) == expected, 'reachable program')
    return dict(providers=len(q), decoder=len(u), imported=len(include), shared=len(mapping),
                retained=len(kept), calls_rewritten=changed, wrong_target_refused=True,
                reversed_evidence_refused=True, plan_sha256=digest((out/'aliases.list').read_bytes()))


def produce(out, call):
    def raw(name):
        return (out/name).read_bytes()

    for source, tool in (('prepare.hepta','prepare'), ('specialize.hepta','specialize'),
                         ('reader.hepta','reader')):
        need(call(out/'base-wide',raw(source)) == raw(tool), 'native author '+source)
    for source, target in (('compiler.hepta','raw.inc'), ('fold.hepta','specialize.hepta'),
                           ('selected.hepta','providers.inc'), ('unpack.hepta','decoder.inc')):
        need(call(out/'prepare', raw(source)) == raw(target), 'prepared '+source)
    call(out/'prepare', raw('aliases.list'), 2)
    call(out/'specialize', raw('raw.inc'), 2)
    need(call(out/'specialize', raw('aliases.list')+raw('raw.inc')) == raw('chosen.inc'), 'apply plan')
    parts = ('entry.hia.inc', 'providers.inc', 'decoder.inc', 'chosen.inc')
    source = raw('composite.hepta')
    need(source == b''.join(raw(p) for p in parts), 'exact source composition')
    wire = raw('composite.json')
    need(call(out/'reader', source) == wire, 'native parser')
    call(out/'candidate', wire, 0, False)
    call(out/'hia-verify-core', wire, 3, False)
    image = raw('composite')
    need(digest(image) == IMAGE, 'image')
    need(image == call(out/'base-compiler', source) == call(out/'compiler', source)
         == call(out/'compiler', wire), 'two producers and both representations')
    return source, wire, image


def sample(out, fold, raw, product, original=None):
    # The composite public type policy must pass on the submitted input itself.
    program = core.verify_program(raw)
    call = fold['call']
    tape = call(out/'flow', raw)
    need(call(out/'selected', raw) == tape, 'selected payload')
    primitive = call(out/'unpack', b'P'+tape)
    checked = core.verify_program(primitive)
    need(program.as_dict() == json.loads(primitive) and program.canonical_bytes == checked.canonical_bytes,
         'exact elaboration')
    if original:
        need((digest(tape), digest(primitive)) == original, 'fixed tape and primitive JSON')
    separate = call(out/'compiler', primitive)
    combined = call(out/'composite', raw)
    need(combined == separate and digest(combined) == product, 'exact reference product')
    need(combined[:6] == b'\x7fELF\x02\x01' and combined[16:20] == b'\x01\x00\x3e\x00',
         'x86-64 relocatable ELF')
    return dict(source_sha256=digest(raw), core_sha256=checked.sha256,
                product_sha256=product, product_bytes=len(combined))


def samples(out, fold, checked):
    rows = {}
    products = b''
    for i, line in enumerate((out/'plans.list').read_text('ascii').splitlines(), 1):
        name, source, tape, _, primitive, _, product = line.split()
        raw = fold['data'](ROOT/name, source)
        ordered = json.dumps(json.loads(raw), sort_keys=True, separators=(',', ':')).encode()
        first = sample(out, fold, raw, product, (tape, primitive))
        second = sample(out, fold, ordered, product)
        need(first['core_sha256'] == second['core_sha256'], 'sorted input')
        field,bad = fold['invalid'](Path(name).stem, raw)
        code = checked['refusal'](core.verify_program, bad)
        for mode in ('flow','selected','composite'):
            fold['call'](out/mode, bad, 2)
        rows[name] = dict(original=first, sorted=second, field=field, error=code,
                          rejected_sha256=digest(bad))
        fold['data'](out/f'results/{i}.o', product)
        products += f'{product}  results/{i}.o\n'.encode('ascii')
    need(len(rows) == 5 and (out/'products.sha256').read_bytes() == products, 'product list')
    task = ROOT/'examples/hia_program/cooperative_task.hepta'
    doc = json.loads(task.read_bytes().replace(b'poll_owned', b'poll_component')
                     .replace(b'cancel_owned', b'cancel_job'))
    fns = doc['functions']
    fns[0],fns[1] = fns[1],fns[0]
    renamed = sample(out, fold, json.dumps(doc, separators=(',',':')).encode(),
                     '0e38016c008918bb95ef7e4791f6c92f760ec64a38f01b7bc47402c826b76343')
    return dict(rows=rows, renamed=renamed, products_sha256=digest(products))


def run(out, prior, fold_path):
    inputs(out)
    need(digest(fold_path.read_bytes()) == FOLD, 'fold checker')
    fold = runpy.run_path(str(fold_path))
    full, checked = fold['fixtures'](prior)
    source, wire, image = produce(out, fold['call'])
    doc = json.loads(wire)
    need(full['document'](source) == doc, 'per-function parser')
    need(checked['refusal'](asm._parse_assembly_document, source) == 'E_HIA_ASSEMBLY_LIMIT',
         'public assembly limit')
    need(checked['refusal'](core.verify_program, wire) == 'E_HIA_LIMIT', 'public Core limit')
    need(checked['bodies'](doc) == 743, 'all function signatures and bodies')
    proof = transform(out, full, fold, doc)
    blocks = [b for fn in doc['functions'] for b in fn['blocks']]
    counts = dict(functions=len(doc['functions']), blocks=len(blocks), nodes=count_nodes(doc),
                  operations=sum(len(b['ops']) for b in blocks))
    sizes = dict(source_sha256=digest(source), source_bytes=len(source), wire_sha256=digest(wire),
                 wire_bytes=len(wire), image_sha256=IMAGE, image_bytes=len(image))
    observations = samples(out, fold, checked)
    inputs(out)
    return dict(schema='hepta.hia.selfhost-capacity.composite-cli.v1', counts=counts,
                sizes=sizes, binding=proof, samples=observations, input_sha256=PINS,
                driver_sha256=digest(Path(__file__).read_bytes()), default_changed=False,
                release_admitted=False, full_native_composite_type_policy=False,
                whole_machine_code_refinement_proven=False)


if __name__ == '__main__':
    if len(sys.argv) not in (2, 4):
        raise SystemExit('Usage: python3 -IB check.py BUILD [PRIOR_CAPACITY FOLD_CHECK_PY]')
    prior = Path(sys.argv[2]).resolve(strict=True) if len(sys.argv) == 4 else HERE.parent
    fold_path = (Path(sys.argv[3]).resolve(strict=True) if len(sys.argv) == 4
                 else HERE.parent/'fold/check.py')
    with patch.dict(os.environ, {'PATH': '/usr/bin:/bin'}, clear=True):
        report = run(Path(sys.argv[1]).resolve(strict=True), prior, fold_path)
    print(json.dumps(report, indent=2, sort_keys=True))
