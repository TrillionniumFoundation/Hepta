"""Independent correctness checks for the opt-in direct assembly command.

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
from tools.hia_selfhost_cases import HEADER

MIB = 1 << 20
STUB_OFFSETS = (242, 301, 341, 366, 371, 379, 385, 413, 430)
FLOW = 'f4fbaf5ecc15e94b1623f00f3a8d6cb829eb37a77e01842bd540d3b9fccbd8e8'
BASES = {
    'compiler': ('cacf6e2788696ae7d2197d32a02befa4d371297d95f0608024fd6a4f8dff5f7b',
                 'bf73bdb0068852592a58d074e60f54609a066b70af0067747d49f57fd62fc4c1',
                 '771a407c6c4a4cf232552c7f98d6d7f07bdee65bbcfb7d8a4560fe8bb2a98fc8'),
    'wide': ('b5fa0e0f062f5ab57e4a9c8161c1831874522d8a4ba7a2daf156a2e5637e1af1',
             '94fa91cdc554a7fe6a5474997090580fcbc0770e3817b3e862c8d2f1e960850e',
             '54febb609ebd03efa6bbb5bef8f842a455d0dc79726e5f1f65b9bcbe75a01d0d'),
}
FRONTEND = '645052056e0678a871a88e35fe2423c7ab06530bb4a30e95668e7445fd08fc2e'
CHANGES = {
    (0, 'v17'): (MIB, 8*MIB), (3, 'v40'): (256, 768), (4, 'v24'): (4096, 9216),
    (6, 'v64'): (16384, 40960), (22, 'v36'): (16384, 65536),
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


def provider(out):
    raw = data(SYS/'assembly_core_frontend.hepta', FRONTEND)
    doc = asm.assemble_program(raw).as_dict()
    changes = []
    for i, fn in enumerate(doc['functions']):
        for block in fn['blocks']:
            for op in block['ops']:
                if op['op'] != 'const':
                    continue
                key = (i, op['out'][0]['name'])
                if key in CHANGES:
                    old, new = CHANGES[key]
                    need(op['attrs'] == dict(value=old), 'profile constant')
                    op['attrs']['value'] = new
                    changes.append(key)
    need(len(changes) == len(CHANGES) and set(changes) == set(CHANGES), 'five exact constants')
    parsed = asm.assemble_program((out/'frontend.hepta').read_bytes())
    need(parsed.as_dict() == doc, 'no other frontend changes')
    reader = asm.assemble_program((out/'reader.hepta').read_bytes())
    need(reader.as_dict() == dict(doc, module='selfhost_exec') ==
         json.loads((out/'reader.json').read_bytes()), 'seed reader')
    mapping = {fn['name']: ('p0' if i == 0 else 'modulep0_' + fn['name'])
               for i, fn in enumerate(doc['functions'])}
    for fn in doc['functions']:
        fn['name'] = mapping[fn['name']]
        for block in fn['blocks']:
            for op in block['ops']:
                if op['op'] == 'call':
                    attrs = op['attrs']
                    attrs['function'] = mapping[attrs['function']]
    part = (out/'p0.inc').read_bytes()
    header = b'hia-asm.v1 hepta.hia.program.v9 selfhost\n'
    need(asm.assemble_program(header + part).as_dict() == dict(doc, module='selfhost'), 'frontend calls')
    return part, doc['functions']


def large(out, full, checked, name, entry, renamed):
    refusal = checked['refusal']
    source = (out/(name+'.hepta')).read_bytes()
    wire = (out/(name+'.json')).read_bytes()
    doc = json.loads(wire)
    need(full['document'](source) == doc, 'every function in '+name)
    need(refusal(asm._parse_assembly_document, source) == 'E_HIA_ASSEMBLY_LIMIT', 'public assembly limit')
    need(refusal(core.verify_program, wire) == 'E_HIA_LIMIT', 'public Core limit')
    call(out/'parse', source, 3)
    call(out/'hia-verify-core', wire, 3, False)
    call(out/'candidate', wire, 0, False)
    need(call(out/'reader', source) == wire, 'standalone parsing')
    ordinary = call(out/'emitter', source)
    need(call(out/'core-compiler', wire) == ordinary, 'direct and checked Core agreement')
    if name == 'whole':
        need(digest(source) == '84c38469df2dcffc328707aa6f1b05633f35c04bf1727e47ed8cd853a339aff3',
             'aggregate source')
        need(digest(wire) == full['WIRE'] and digest(ordinary) == FLOW, 'aggregate result')
        need(all((out/stage/'flow').read_bytes() == ordinary for stage in ('first','second')), 'flow')
        actual = call(out/'second/compiler', source)
        need(actual == ordinary, 'whole application')
        expected = 745
    else:
        base = 'core-' + name
        parent = data(out/(base+'.hepta'), BASES[name][0])
        raw = data(out/(base+'.json'), BASES[name][1])
        image = data(out/base, BASES[name][2])
        need(call(out/'second/wide', parent) == image, 'rebuild checked Core compiler')
        part, fns = renamed
        need(source == entry + parent.split(b'\n', 1)[1] + part, 'entry plus checked compiler and parser')
        assembled = asm._parse_assembly_document(entry)
        assembled['functions'].extend(json.loads(raw)['functions'])
        assembled['functions'].extend(fns)
        need(doc == assembled, 'wired module declarations and bodies')
        actual = checked['expand'](ordinary, STUB_OFFSETS)
        need(all((out/stage/name).read_bytes() == actual for stage in ('seed', 'first', 'second')),
             'all generations match independently compiled CLI')
        need(call(out/'core-wide', wire) == actual, 'seed reconstruction')
        need(call(out/'second/wide', source) == actual, 'direct source reconstruction')
        need(call(out/'second/compiler', source) == ordinary, 'ordinary output')
        flat = b'hia-asm.v1 hepta.hia.program.v9 selfhost\n' + source.split(b'\n', 1)[1]
        call(out/'second/wide', flat, 2)
        expected = 284
    need(checked['bodies'](doc) == expected, 'function ownership, types and control flow')
    blocks = [b for fn in doc['functions'] for b in fn['blocks']]
    return dict(functions=expected, blocks=len(blocks), operations=sum(len(b['ops']) for b in blocks),
                nodes=count_nodes(doc), source_bytes=len(source), source_sha256=digest(source),
                wire_bytes=len(wire), wire_sha256=digest(wire),
                image_bytes=len(actual), image_sha256=digest(actual),
                ordinary_sha256=digest(ordinary), public_assembly_refused=True,
                public_core_refused=True)

def capacity(out, full):
    direct = out/'second/compiler'
    results = []
    for family, limit in (('functions', 768), ('blocks', 9216), ('operations', 40960)):
        for count in (limit, limit + 1):
            original, expected = full[family](count)
            need(original.startswith(b'hia-asm.v1 hepta.hia.program.v8 '), 'unchanged v8 case')
            # v8 and v2 retain their old budgets even where the core emitter alone
            # can consume these large development cases.
            call(direct, original, 3)
            source = original.replace(b'program.v8 ', b'program.v9 ', 1)
            doc = full['document'](source)
            fns = doc['functions']
            blocks = [b for fn in fns for b in fn['blocks']]
            totals = dict(functions=len(fns), blocks=len(blocks),
                          operations=sum(len(b['ops']) for b in blocks))
            need(totals[family] == count, 'capacity fixture')
            ok = count == limit
            machine = call(direct, source, 0 if ok else 3)
            if ok:
                raw = call(out/'reader', source)
                need(json.loads(raw) == doc, 'capacity parse')
                call(out/'candidate', raw, 0, False)
                need(machine == call(out/'emitter', source) == call(out/'core-compiler', raw),
                     family+' exact limit')
            else:
                call(out/'reader', source, 3)
                call(out/'emitter', source, 2)
            results.append(dict(family=family, count=count, accepted=ok, original_v8_budget_refused=True,
                                source_sha256=digest(source), source_bytes=len(source),
                                image_sha256=digest(machine) if ok else None))
    return results


def transport(out):
    direct = out/'second/compiler'
    old = (HEADER + '  v3:u32 = const() {"value":7}\n  ret(v3)\nend\n').encode()
    current = old.replace(b'program.v8 ', b'program.v9 ', 1)
    compact = current.replace(b'hia-asm.v1', b'hia-asm.v2').replace(b'const() {"value":7}', b'const 7')
    seen = []
    for source, byte_limit, line_limit in ((old, MIB, 16384), (compact, MIB, 16384),
                                           (current, 8*MIB, 65536)):
        reference = asm.assemble_program(source)
        raw = call(out/'parse', source)
        need(core.verify_program(raw).sha256 == reference.sha256, 'old assembly reference')
        image = call(out/'core-compiler', raw)
        need(image == call(direct, source) == call(out/'second/wide', source), 'standard program')
        # At a byte boundary use short, blank lines. At a row boundary test both
        # final-newline conventions. The line width itself never increases.
        size = byte_limit - len(source)
        pad, tail = divmod(size, 8192)
        ceiling = source + (b' '*8191+b'\n')*pad + b' '*tail
        need(len(ceiling) == byte_limit and call(direct, ceiling) == image, 'byte ceiling')
        call(direct, ceiling + b' ', 3)
        lines = source + b'\n'*(line_limit - 1 - source.count(b'\n'))
        need(call(direct, lines) == image and call(direct, lines + b' ') == image, 'row ceiling')
        call(direct, lines + b'\n', 3)
        need(call(direct, source + b' '*16384) == image, 'line width')
        call(direct, source + b' '*16385, 3)
        seen.append(dict(source_sha256=digest(source), image_sha256=digest(image),
                         max_bytes=byte_limit, max_rows=line_limit, max_line_bytes=16384))
    return seen


def controls(out, checked):
    source = (out/'compiler.hepta').read_bytes()
    bad = source.replace(b'  _ = loan.end(original)\n', b'', 1)
    need(bad != source, 'remove parent-view loan end exactly once')
    raw = call(out/'reader', bad)
    need(checked['refusal'](checked['bodies'], json.loads(raw)) == 'E_HIA_LOAN', 'suspended parent')
    call(out/'candidate', raw, 2, False)
    for tool in (out/'second/compiler', out/'second/wide'):
        call(tool, bad, 2)
        call(tool, source[:-4], 2)
        call(tool, (out/'duplicate.hepta').read_bytes(), 2)
        call(tool, (HERE/'entry.hia.inc').read_bytes(), 2)
        call(tool, b'', 2)
        call(tool, b' '*(8*MIB+1), 3)
    b3 = call(out/'second/compiler', (SYS/'selfhost.hepta').read_bytes())
    need(digest(b3) == 'b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96',
         'rebuild B3')
    return dict(unclosed_loan_source_sha256=digest(bad), unclosed_loan='E_HIA_LOAN',
                missing_provider_refused=True, duplicate_refused=True,
                empty_refused=True, truncated_refused=True, b3_sha256=digest(b3))


def run(out, prior, *cold):
    full, checked = fixtures(prior)
    for name, pin in {
        'emitter': checked['LEGACY'], 'candidate': checked['CHECK'], 'hia-verify-core': checked['OLD'],
        'parse': 'ccffbb8013a829b0bfe30b1e4f93c63460248fcc89f6ab228a05b5504b49ae9c',
        'core-compiler': BASES['compiler'][2], 'core-wide': BASES['wide'][2],
        'second/compiler': '01d24f08efc0a1f1412f8bb12b343887fe66572e8dc426837cc1aae3e5dfa102', 'second/wide': 'ece206cf786e22138b6fc3684724f8630e1d6cc3fc383a91c0cb1e308fbef6f2',
    }.items():
        data(out/name, pin)
    entry = data(HERE/'entry.hia.inc', 'c4ba74e20cc2b8c62777aa1377eb7f5e0118bfefaddfd2ca3ac4e1e36b4ccf1d')
    renamed = provider(out)
    reader = call(out/'core-wide', (out/'reader.json').read_bytes())
    need(reader == (out/'reader').read_bytes(), 'reader image')
    builds = {name: large(out, full, checked, name, entry, renamed)
              for name in ('compiler', 'wide', 'whole')}
    return dict(schema='hepta.hia.selfhost-capacity.source-assembler.v1', builds=builds,
                bootstrap=checked['custody'](Path(cold[0]).resolve(strict=True), cold[1]) if cold else None,
                reader_sha256=digest(reader), frontend_source_sha256=FRONTEND,
                capacity=capacity(out, full), transport=transport(out),
                controls=controls(out, checked), driver_sha256=digest(Path(__file__).read_bytes()),
                default_changed=False, public_release_admitted=False,
                whole_machine_code_refinement_proven=False)


if __name__ == '__main__':
    if len(sys.argv) not in (2, 3, 5):
        raise SystemExit('Usage: python3 -IB check.py BUILD [PRIOR_FIXTURES [COLD SHA]]')
    prior = Path(sys.argv[2]).resolve(strict=True) if len(sys.argv) >= 3 else HERE.parent
    with patch.dict(os.environ, {'PATH': '/usr/bin:/bin'}, clear=True):
        report = run(Path(sys.argv[1]).resolve(strict=True), prior, *sys.argv[3:])
    print(json.dumps(report, sort_keys=True, indent=2))
