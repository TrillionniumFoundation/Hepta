"""Check the combined development command against its two parents and original policy."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import os
import runpy
import sys
from unittest.mock import patch

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
SYS = ROOT/'examples/hia_bootstrap'
sys.path.insert(0,str(ROOT))
from hepta import hia_agent_assembly as asm
from hepta import hia_program as core
from tools.hia_selfhost_capacity import count_nodes

PINS = '7b0b32b428e2cb2894d0f44a7c5db91a772486e55096be8c2cc5675195c3fa4c'
FOLD = 'a73a8995fca0cd7e5802b2d4de8dbadef73f9e1a5af21034141ceba190a17a8e'
COMPOSITE = '61a2da5e183bf82defd5dd5dacd4f8bfaa890c7b395b3e186903fe70d3227ddd'
IMAGES = {'compiler':'2ce8afa4b6c2d7373f527e3efb11d146a4e143c19df57008854a095571849625',
          'wide':'d2e9ed34fd1474c82c1043619f39aaf3cf9e9f0b1462a579ea6b3e39697e69a8'}
MIB = 1 << 20


def digest(raw):
    return sha256(raw).hexdigest()


def need(ok, message):
    if not ok:
        raise ValueError(message)


def inputs(out):
    raw = (HERE/'input.sha256').read_bytes()
    need(digest(raw) == PINS and (out/'input.sha256').read_bytes() == raw, 'manifest')
    for line in raw.decode('ascii').splitlines():
        pin, name = line.split()
        need(digest((out/name).read_bytes()) == pin, 'pinned '+name)
    for name in ('entry.hia.inc','compiler.len','compiler.hia.inc','wide.len','wide.hia.inc'):
        need((HERE/name).read_bytes() == (out/name).read_bytes(), name+' provenance')


def layout(full):
    regions = full['layout']()['intervals']
    regions.update(functions=[4096,4096+1024*320], blocks=[MIB,MIB+12288*320],
                   call_graph=[5000000,6048576], call_state=[6048576,6056768],
                   known=[6056768,6069056], block_origins=[6069056,6265664],
                   relocations=[6300000,8460000], request_prefix=[14680064,15728640],
                   request_mode=[15728640,15728648])
    regions = dict(sorted(regions.items(), key=lambda pair:pair[1]))
    end = 0
    for name,(start,stop) in regions.items():
        need(start >= end and start % 8 == 0 and start < stop <= 16*MIB, 'region '+name)
        end = stop
    for name,size in [('call_graph',1024**2), ('call_state',1024*8), ('known',12288),
                      ('block_origins',12288*16), ('relocations',90000*24)]:
        a,b = regions[name]
        need(size == b-a, 'size '+name)
    bound = 2*1024+61440+2*12288+2
    need(bound <= 90000, 'relocation slots')
    return dict(intervals=regions, bytes=16*MIB, relocation_bound=bound,
                input_and_result_each=8*MIB, combined_dimensions_guaranteed=False)


def raise_profile(doc):
    # Keep unrelated instruction encodings, per-function budgets, integer widths,
    # scalar imports, Core limits and all small-program tables unchanged.
    values = {768:1024, 9216:12288, 40960:61440, 4000000:5000000, 595968:1056768,
              4589824:6048576, 4595968:6056768, 4605184:6069056, 4800000:6300000, 64000:90000}
    result = deepcopy(doc)
    counts = Counter()
    for fn in result['functions']:
        if not (fn['name'] in ('m0','p0') or fn['name'].startswith(('modulem0_', 'modulep0_'))):
            continue
        for block in fn['blocks']:
            for op in block['ops']:
                value = op['attrs'].get('value')
                if fn['name'] == 'modulep0_f22' and op['op'] == 'const' and op['out'][0]['name'] == 'v36':
                    need(value == 65536, 'previous line ceiling')
                    op['attrs']['value'] = 90000
                    counts[value] += 1
                elif op['op'] == 'const' and value in values:
                    counts[value] += 1
                    op['attrs']['value'] = values[value]
    need(counts == {768:7,9216:4,40960:2,4000000:3,595968:1,4589824:5,4595968:6,
                    4605184:4,4800000:4,64000:1,65536:1}, 'exact capacity literals')
    return result


def profile(out, name, fold, cli, full, checked, modules):
    parse = full['document']
    call, rewrite = fold['call'], fold['rewrite']
    scope = out/(name+'.out')
    parent = parse((out/('prior-'+name+'.hepta')).read_bytes())
    raised = parse((scope/'raised.hepta').read_bytes())
    need(raise_profile(parent) == raised, 'only prescribed capacity constants')
    rows = [(row[:16].rstrip('.'),row[16:].rstrip('.'))
            for row in (out/'aliases.list').read_text('ascii').splitlines()]
    imported = modules['functions'][2:512]
    need(len(imported) == 510 and imported[0]['name'] == 'qhandoff'
         and imported[497]['name'] == 'uunpack', 'original qualified providers and decoder')
    mapping = cli['certify'](raised['functions'], imported, rows, rewrite)
    pairs = [rewrite(fn, mapping) for fn in raised['functions'] if fn['name'] not in mapping]
    need(len(pairs) == 415 and sum(n for _,n in pairs) == 530, 'residual definitions and calls')
    selected = [fn for fn,_ in pairs]
    need(parse((scope/'selected.hepta').read_bytes()) == dict(raised,functions=selected),
         'shared module')
    entry = parse((out/'entry.hia.inc').read_bytes())
    route,count = rewrite(modules['functions'][0], {'compile_core':'primitive'})
    need(count == 1 and route['name'] == 'composite', 'only the explicit workspace adapter changed')
    expected = entry['functions']+[route]+selected+imported
    need(len(expected) == 928 and cli['closure'](expected, ('translate',)) == expected,
         'all definitions present and reachable')
    source = (out/(name+'.hepta')).read_bytes()
    wire = (out/(name+'.json')).read_bytes()
    document = json.loads(wire)
    need(document == dict(entry,functions=expected) == parse(source), 'entire combined Core')
    need(checked['refusal'](asm._parse_assembly_document, source) == 'E_HIA_ASSEMBLY_LIMIT',
         'public assembly policy')
    need(checked['refusal'](core.verify_program, wire) == 'E_HIA_LIMIT', 'public Core policy')
    need(checked['bodies'](document) == len(expected), 'full declarations and ownership')
    call(out/'candidate', wire, 0, False)
    call(out/'hia-verify-core', wire, 3, False)
    need(call(out/'reader',source) == wire, 'reader')
    image = (out/'second'/name).read_bytes()
    need(digest(image) == IMAGES[name] and call(out/'boot',source) == image, 'seed image')
    for stage in ('seed','first','second'):
        need((out/stage/name).read_bytes() == image, 'generation '+stage)
        if stage != 'seed':
            for ext in ('hepta','json'):
                need((out/stage/(name+'.from-'+ext)).read_bytes() == image, 'representation '+ext)
    for body in (source,wire):
        need(call(out/'second/wide',body) == image, 'fresh identical generation')
    blocks = [b for fn in expected for b in fn['blocks']]
    return dict(source_sha256=digest(source),source_bytes=len(source),wire_sha256=digest(wire),
                wire_bytes=len(wire),image_sha256=digest(image),image_bytes=len(image),
                lines=source.count(b'\n')+1,functions=len(expected),blocks=len(blocks),
                operations=sum(len(b['ops']) for b in blocks),nodes=count_nodes(document),
                eliminated=len(mapping),redirected=530,original_functions=len(parent['functions']),
                capacity_constants=38)


def original_rows(raw):
    before, body = raw.split(b'fn modulep0_f22(')
    marker = b'v36:u64 = const() {"value":90000}'
    need(body.count(marker) == 1, 'single line ceiling')
    return before+b'fn modulep0_f22('+body.replace(marker,marker.replace(b'90000',b'65536'))


def producers(out, fold):
    call = fold['call']
    raw = (out/'wide.out/raised.hepta').read_bytes()
    boot = (out/'boot').read_bytes()
    need(digest(boot) == 'df69087ffedca919f2c3bfd85724d35a5ed2119972aabd929be39d7d7553d4f0', 'boot pin')
    need(call(out/'prior-wide',raw) == boot == call(out/'boot',raw), 'bootstrap')
    source = (out/'reader.hepta').read_bytes()
    need(digest(source) == '84549adc7bd1c014fa6804c3847b6028707ce31df3ba89f8465588e4111a14e9'
         and call(out/'base-wide',source) == (out/'reader').read_bytes(), 'parser source and image')
    compiler = out/'second/compiler'
    for name in ('compiler','wide'):
        old = (out/('prior-'+name+'.hepta')).read_bytes()
        need(call(out/'second/wide',old) == (out/('prior-'+name)).read_bytes(), 'parent '+name)
    for stem, product in (('whole','flow'), ('composite','composite')):
        for suffix in ('.hepta','.json'):
            need(call(compiler, (out/(stem+suffix)).read_bytes()) == (out/product).read_bytes(),
                 'application '+stem+suffix)
    b3 = call(compiler, (out/'selfhost.hepta').read_bytes())
    need(digest(b3) == 'b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96',
         'B3 flat image')
    return dict(boot_sha256=digest(boot),b3_flat_sha256=digest(b3),parent_reproductions=2,
                whole_and_composite_reproductions=4)


def controls(out, fold, checked):
    import tempfile

    call = fold['call']
    previous = {'compiler':'be9cde9b7058c8c4ca18054548fe44d8a8af46e3e540851c92a4130709dcb2c6',
                'wide':'b3a94182327ad47f31fab74a1ae8c8b023bad3b017e45743bb2da865da0692c3'}
    with tempfile.TemporaryDirectory() as directory:
        old = Path(directory)/'reader'
        reader = original_rows((out/'reader.hepta').read_bytes())
        old.write_bytes(call(out/'base-wide', reader))
        old.chmod(0o500)
        for name, pin in previous.items():
            source = original_rows((out/(name+'.hepta')).read_bytes())
            need(digest(source) == pin, 'original over-ceiling program')
            call(old, source, 3)
            wire = call(out/'reader', source)
            call(out/'candidate',wire,0,False)
            need(call(out/'boot',source) == call(out/'boot',wire), 'original program replay')
    compiler = out/'second/compiler'
    source = (out/'compiler.hepta').read_bytes()
    # Trailing blank lines count toward the preflight budget, including its final empty row.
    lines = source.count(b'\n')+1
    at_limit = source + b'\n'*(90000-lines)
    need(call(out/'reader', at_limit) == (out/'compiler.json').read_bytes(), 'row boundary')
    call(out/'reader', at_limit+b'\n', 3)
    call(compiler, at_limit+b'\n', 3)
    call(compiler, b' '*((8*MIB)+1), 3)
    call(compiler, b'composite\n'+b' '*(MIB+1), 2)
    call(compiler, b'composite\n', 2)
    missing = source.replace(b'  _ = loan.end(header)\n', b'', 1)
    need(missing != source, 'loan control')
    raw = call(out/'reader', missing)
    need(checked['refusal'](checked['bodies'], json.loads(raw)) == 'E_HIA_LOAN', 'suspended parent')
    call(out/'candidate', raw, 2, False)
    call(compiler, missing, 2)
    call(compiler, raw, 2)
    return dict(rejected_before=previous, old_reader_exit=3, max_lines=90000,
                max_plus_one_exit=3, missing_loan_end_sha256=digest(raw), missing_loan_end_exit=2)


def samples(out, fold, checked):
    command = out/'second/compiler'
    data, call = fold['data'], fold['call']
    results = {}
    for mode,plan,folder in ((b'upgrade-v6\n','plans.list','historical'),
                             (b'composite\n','multi.list','results')):
        rows = {}
        for i,line in enumerate((out/plan).read_text('ascii').splitlines(), 1):
            name, pin, tag, *_, image = line.split()
            submitted = data(ROOT/name, pin)
            original = core.verify_program(submitted)
            extra = (tag+'\n').encode() if folder=='historical' and tag!='-' else b''
            prefix = mode+extra
            request = prefix+submitted
            need(request == (out/folder/f'{i}.wire').read_bytes(), 'selected source and mode')
            expected = data(out/folder/f'{i}.o',image)
            ordered = json.dumps(json.loads(submitted),separators=(',',':'),sort_keys=True).encode()
            need(original.sha256 == core.verify_program(ordered).sha256, 'source schema and meaning')
            need(call(command, request) == call(command, prefix+ordered) == expected, 'both spellings')
            record = dict(source_sha256=pin, module_sha256=original.sha256,
                          request_sha256=digest(request), image_sha256=image)
            if folder == 'historical':
                need(call(out/'prior-compiler',request) == expected, 'prior versioned tool')
                call(command, extra+submitted, 2)
            else:
                need(call(out/'composite',submitted) == expected, 'dedicated composite tool')
                field, bad = fold['invalid'](Path(name).stem, submitted)
                reason = checked['refusal'](core.verify_program, bad)
                call(out/'composite', bad, 2)
                call(command, prefix+bad, 2)
                record.update(field=field, refusal=reason, negative_sha256=digest(bad))
            rows[name] = record
        need(len(rows) == (9 if folder=='historical' else 5), 'coverage')
        results[folder] = rows
    return results


def roles(out, fold):
    call,data = fold['call'],fold['data']
    command = out/'second/compiler'
    raw = data(ROOT/'experiments/hia_wide_direct/native.list',
               'f8cf254f984ac241abe9e12f7c1121a51418eccd9416b1f2c7aeb923b28497d0')
    products = {}
    counts = Counter()
    for line in raw.decode().splitlines():
        name, abi, source, flat, elf = line.split()
        body = data(SYS/(name+'.hepta'), source)
        asm.assemble_program(body)
        for tag,ext,pin in ((b'f','.flat',flat),(b'o','.o',elf)):
            request = (tag.upper() if abi=='HBR1' else tag)+body
            need(digest(call(command,request)) == pin, 'role '+name+ext)
            products[name+ext] = pin
            counts[abi] += 1
            if abi == 'HBR1':
                call(command, tag+body, 2)
                call(command, b'HBR1'+body, 2)
    need(len(products) == 124 and counts == {'ordinary':118,'HBR1':6}, 'all role outputs')
    manifest = ''.join(products[key]+'  products/'+key+'\n' for key in sorted(products)).encode()
    need(digest(manifest) == 'cb746e7d8bd96abd3b4906097eb97c83f2bd21f4c086a0968db50732029a9248',
         'prior exact role manifest')
    return dict(products=counts, manifest_sha256=digest(manifest), executed=False)


def run(out, prior, fold_file, cli_file, *cold):
    inputs(out)
    need(digest(fold_file.read_bytes()) == FOLD and digest(cli_file.read_bytes()) == COMPOSITE,
         'source transformation helpers')
    fold = runpy.run_path(str(fold_file))
    cli = runpy.run_path(str(cli_file))
    full, checked = fold['fixtures'](prior)
    modules = json.loads((out/'composite.json').read_bytes())
    need(modules == full['document']((out/'composite.hepta').read_bytes()), 'composite parent')
    outputs = {name:profile(out, name, fold, cli, full, checked, modules) for name in IMAGES}
    report = dict(schema='hepta.hia.selfhost-capacity.unified.v1',
                  input_sha256=PINS, driver_sha256=digest(Path(__file__).read_bytes()),
                  outputs=outputs, layout=layout(full), producers=producers(out, fold),
                  controls=controls(out, fold, checked), samples=samples(out, fold, checked),
                  roles=roles(out, fold), default_changed=False,
                  bootstrap=checked['custody'](Path(cold[0]).resolve(strict=True),cold[1]) if cold else None,
                  public_release_admitted=False, full_native_composite_type_policy=False,
                  whole_machine_code_refinement_proven=False)
    inputs(out)
    return report


if __name__ == '__main__':
    if len(sys.argv) not in (2, 5, 7):
        raise SystemExit('Usage: python3 -IB check.py BUILD [PRIOR_CAPACITY FOLD_CHECK CLI_CHECK [COLD SHA]]')
    dependencies = [HERE.parent, HERE.parent/'fold/check.py', HERE.parent/'composite_cli/check.py']
    if len(sys.argv) >= 5:
        dependencies = [Path(p).resolve(strict=True) for p in sys.argv[2:5]]
    with patch.dict(os.environ, {'PATH':'/usr/bin:/bin'}, clear=True):
        result = run(Path(sys.argv[1]).resolve(strict=True), *dependencies, *sys.argv[5:])
    print(json.dumps(result, sort_keys=True, indent=2))
