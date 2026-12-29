"""Check two explicitly authored candidate compilers against a matching cold B3."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(HERE)]
from hepta.hia_agent_assembly import assemble_program
from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.hia_selfhost_cases import backward_chain_source, call_graph_invalid_sources, recursion_refusals
from tools.qualify_hia_selfhost import CAPACITY, INVALID, NO_SPACE, SAMPLE, SOURCE, compile_stage, invoke
from check_helpers import check
from time_builds import VARIANTS, digest, pins, require

CHANGED = {'control': [], 'emit': [26, 45], 'state': [26, 38, 39, 45]}


def inventory():
    return {p.name: digest(p.read_bytes()) for p in HERE.iterdir()
            if p.name.endswith(('.py', '.sh', '.inc', '.sha256'))}


def structure(source, original, label):
    core = assemble_program(source)
    document = core.as_dict()
    fns = document.pop('functions')
    require(document == original[0] and len(fns) == len(original[1]) == 126
            and [fn['name'] for fn in fns] == ['f' + str(i) for i in range(126)],
            'module shape or function inventory changed')
    changed = [i for i, (a, b) in enumerate(zip(fns, original[1])) if a != b]
    require(changed == CHANGED[label], 'function replacements differ')
    for i in changed:
        signature = lambda fn: {k: v for k, v in fn.items() if k != 'blocks'}
        require(signature(fns[i]) == signature(original[1][i]), 'private function signature changed')
    blocks = [block for f in fns for block in f['blocks']]
    return {'source_sha256': digest(source), 'core_sha256': core.sha256, 'changed_ordinals': changed,
            'functions': len(fns), 'blocks': len(blocks), 'instructions': sum(len(b['ops']) for b in blocks),
            'vm': check(core)}


def negative(directory, image, stock):
    sample = SAMPLE.read_bytes()
    cases = {label: (bad, INVALID, {}) for label, bad in
             {**call_graph_invalid_sources(sample), **recursion_refusals()}.items()}
    cases['short-output'] = (SOURCE.read_bytes(), NO_SPACE, {'capacity': len(stock) - 1})
    cases['short-workspace'] = (SOURCE.read_bytes(), NO_SPACE, {'workspace_size': 1024})
    summary = {}
    for name, (data, status, options) in cases.items():
        receipt, output = invoke(directory, name, image, data, **options)
        require(receipt['status'] == 'returned' and receipt['core_u32'] == status
                and receipt['abi_status'] == 0 and receipt['output_unchanged'] is True
                and receipt['source_unchanged'] is True and receipt['forbidden_compiler_modules_loaded'] == []
                and receipt['input_sha256'] == digest(data)
                and receipt['artifact_sha256'] == digest(image.read_bytes())
                and len(output) == options.get('capacity', CAPACITY), 'unexpected refusal')
        summary[name] = {'source_sha256': digest(data), 'return': status, 'output_sha256': digest(output)}
    return summary


def run(cold, pin, native, out):
    require(not any(out.is_relative_to(p) for p in (ROOT, HERE, native)), 'new external output required')
    raw = cold.read_bytes()
    require(digest(raw) == pin, 'cold pin differs')
    outer = json.loads(raw)
    nested_path = Path(outer['nested_report'])
    nested = nested_path.read_bytes()
    require(digest(nested) == outer['nested_report_sha256'], 'nested report differs')
    last = json.loads(nested)['generations'][-1]
    b3 = Path(last['produced_image'])
    compiler = b3.read_bytes()
    require(last['case'] == 'B3' and digest(compiler) == last['produced_sha256'], 'B3 differs')
    admitted = admit_cold_build(compiler, raw)
    files, scripts = pins(native), inventory()
    original = files['control.hepta']
    require(SOURCE.read_bytes() == original and digest(original) == admitted['examples/hia_bootstrap/selfhost.hepta']
            and compiler == files['control.flat'], 'unmatched control')
    doc = assemble_program(original).as_dict()
    fns = doc.pop('functions')
    out.mkdir(mode=0o700)
    rows = {}
    for label in VARIANTS:
        sub = out / label
        sub.mkdir()
        source = files[label + '.hepta']
        command = files[label + '.exec.hepta']
        flat = files[label + '.flat']
        elf = files[label + '.elf']
        require(command == source.replace(b' selfhost\n', b' selfhost_exec\n', 1),
                'ELF source differs beyond the module selector')
        row = structure(source, (doc, fns), label)
        # A B3 flat build and an actual self-compiled flat successor.
        first, _ = compile_stage(sub, 'first', b3, source)
        require(first.read_bytes() == flat, 'B3 differs from standalone flat result')
        second, _ = compile_stage(sub, 'second', first, source, workspace_fill=0xa5)
        require(second.read_bytes() == flat, 'candidate flat fixed point differs')
        for name, data, expected in (('elf', command, elf), ('original', original, compiler)):
            result, _ = compile_stage(sub, name, second, data)
            require(result.read_bytes() == expected, 'candidate output differs')
        chain, _ = compile_stage(sub, 'chain', second, backward_chain_source())
        status, _ = invoke(sub, 'chain-run', chain, b'', capacity=0, workspace_size=0)
        require(status['status'] == 'returned' and status['core_u32'] == 127, '128-function chain differs')
        row.update(flat_sha256=digest(flat), flat_bytes=len(flat), elf_sha256=digest(elf), elf_bytes=len(elf),
                   chain_sha256=digest(chain.read_bytes()), chain_result=status['core_u32'],
                   refusals=negative(sub, second, compiler), candidate_fixed_point=True, rebuilds_B3=True)
        require(not rows or all(row[k] == rows['control'][k] for k in ('chain_sha256', 'refusals', 'vm')),
                'reference oracles differ')
        rows[label] = row
    require(current_sources() == admitted and b3.read_bytes() == compiler and cold.read_bytes() == raw
            and nested_path.read_bytes() == nested and inventory() == scripts and pins(native) == files,
            'input changed')
    return {'schema': 'hepta.hia.selfhost-emit-verification.v1', 'cold_report_sha256': pin,
            'nested_report_sha256': digest(nested), 'compiler_sha256': digest(compiler), 'scripts': scripts,
            'variants': rows, 'candidate_cold_qualified': False, 'production_default_changed': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('cold', 'native', 'output'):
        parser.add_argument('--' + name, type=lambda p: Path(p).resolve(), required=True)
    parser.add_argument('--cold-pin', required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.cold, args.cold_pin, args.native, args.output), indent=2, sort_keys=True))
