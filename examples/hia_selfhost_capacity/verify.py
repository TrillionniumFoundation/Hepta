"""Recheck layout, compiler sources, actual executables and independent boundary results."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(HERE)]
from cases import cases
from hepta.hia_agent_assembly import assemble_program
from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.hia_selfhost_capacity import count_nodes, structural_capacity_fixture
from tools.hia_selfhost_cases import call_graph_invalid_sources, recursion_refusals
from tools.qualify_hia_selfhost import INVALID, SAMPLE, SOURCE, compile_stage, invoke

MIB = 1 << 20
STOCK = '763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60'
INPUT = 'd3e27dc0e5d478b4154073ce72730d1646438eb51806c7f7e28fec74532dd6ed'
OUTPUT = '7b13396b6d3bd3a8d713db5cc3887403e03bc2685eb1833ca22ba7890a202559'
CAPACITY = 1703936


def digest(data):
    return sha256(data).hexdigest()


def require(value, reason):
    if not value:
        raise ValueError(reason)


def workspace():
    # Half-open intervals, in byte order. Unchanged regions are also included.
    regions = [
        ('header', 0, 4096), ('functions', 4096, 192*320), ('known', 65536, 2048),
        ('block_origins', 67584, 2048*16), ('relocations', 100352, 14400*24),
        ('call_graph', 445952, 192*192), ('call_state', 482816, 192*8),
        ('locals', 536576, 2048*16), ('arguments', 569344, 1024),
        ('capabilities', 875776, 2048*24), ('temporary', 926464, 16),
        ('queue', 926480, 256*8), ('origins', 928528, 2048), ('names', 955152, 2048*24),
        ('block_names', 1004304, 256*24), ('exports', 1010448, 128*48),
        ('keyword_reserve', 1016592, 5536), ('literals', 1022128, 2048*8),
        ('literal_flags', 1038512, 2048), ('last_rax', 1040560, 16), ('schema', 1048568, 8),
        ('blocks', MIB, 2048*320),
    ]
    end = 0
    for _, start, n in regions:
        require(start >= end and n > 0 and start % 8 == 0, 'overlap or table alignment')
        end = start + n
    # Use the same conservative formulas as tools/hia_selfhost_limits.py.
    rel = 2*192 + 9728 + 2*2048 + 2
    core = MIB + 1024 + 192*1024 + 2048*1024 + 9728*512
    require(end == CAPACITY and rel <= 14400 and core < 8*MIB, 'table or wire budget exceeded')
    return dict(regions={name: [start, start+n] for name, start, n in regions},
                relocation_bound=rel, core_wire_bound=core, workspace_bytes=end)


def inspect(core):
    document = core.as_dict()
    fns = document['functions']
    blocks = [b for fn in fns for b in fn['blocks']]
    return dict(core_sha256=core.sha256, functions=len(fns), blocks=len(blocks),
                operations=sum(len(b['ops']) for b in blocks), nodes=count_nodes(document))


def layout_check(source, front, large, fused):
    # Generate an independent expected Core, including every unchanged operation.
    controls = assemble_program(source).as_dict()['functions']
    changes = Counter()
    for i, fn in enumerate(controls):
        for b in fn['blocks']:
            for op in b['ops']:
                if op['op'] != 'const':
                    continue
                value = op['attrs']['value']
                change = {45056: MIB, 858368: 445952, 874752: 482816, 17408: 38400,
                          924928: 65536, 930576: 67584, 1536: 2048, 8192: 9728,
                          12000: 14400, 570368: 100352}
                if i in (1, 6, 12, 114):
                    change[128] = 192
                if i == 0 and op['out'][0]['name'] == 'v6':
                    change[MIB] = CAPACITY
                if value in change:
                    op['attrs']['value'] = change[value]
                    changes[str(value)] += 1
    frontend = assemble_program(front).as_dict()['functions']
    for fn in frontend:
        fn['name'] = 'expand' + fn['name'][1:]
        for b in fn['blocks']:
            for op in b['ops']:
                if op['op'] == 'call':
                    op['attrs']['function'] = 'expand' + op['attrs']['function'][1:]
    direct, one = map(assemble_program, (large, fused))
    direct_fns, one_fns = [c.as_dict()['functions'] for c in (direct, one)]
    require(len(controls) == 126 and len(frontend) == 21 and direct_fns[2:] == controls
            and one_fns[2:] == controls + frontend and direct_fns[0] == one_fns[0],
            'unexpected merge or missing functions')
    smaller, combined = inspect(direct), inspect(one)
    require(all(smaller[k] <= v < combined[k]
                for k, v in (('functions', 128), ('blocks', 1536), ('operations', 8192))),
            'the fixture must cross all three original limits')
    return dict(large=smaller, fused=combined, replaced_literals=changes)


def command(path, data, code=0):
    r = subprocess.run([str(path)], input=data, capture_output=True, env={'PATH': ''},
                       cwd=path.parent, timeout=30)
    require(not r.stderr and r.returncode == code and bool(r.stdout) == (code == 0),
            'unexpected command result ' + path.name + ' ' + digest(data))
    return r.stdout


def boundary(directory, programs):
    rows = []
    for group, n, data, expected, old, new in cases():
        facts = inspect(assemble_program(data))
        require(facts[group] == n, 'fixture size differs')
        baseline, direct, fused = [command(app, data, 0 if ok else 2)
                                   for app, ok in zip(programs, (old, new, new), strict=True)]
        require(direct == fused and (not old or baseline == fused), 'different object bytes')
        result = None
        if new:
            tag = group + '-' + str(n)
            image = directory / (tag + '.bin')
            image.write_bytes(fused)
            status, _ = invoke(directory, tag, image, b'', capacity=8, workspace_size=8)
            result = status['core_u32']
            require(status['status'] == 'returned' and status['abi_status'] == 0 and result == expected
                    and status['artifact_sha256'] == digest(fused) and status['source_unchanged'] is True,
                    'real boundary execution differs')
        rows.append(dict(facts, case=group, source_sha256=digest(data), stock_accepted=old,
                         candidate_accepted=new, bytes=len(fused),
                         flat_sha256=digest(fused) if new else None, native_return=result))
    return rows


def run(cold, pin, first, second, out):
    require(not any(out.is_relative_to(p) for p in (ROOT, HERE, first, second)),
            'new external evidence directory required')
    require(first != second, 'two independent output directories required')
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
    source = SOURCE.read_bytes()
    front = SOURCE.with_name('assembly_v2_frontend.hepta').read_bytes()
    pins = (HERE / 'output.sha256').read_bytes()
    require(digest(pins) == OUTPUT, 'pin file differs')
    expected = {name: value for value, name in (line.split() for line in pins.decode().splitlines())}

    inputs = (HERE / 'input.sha256').read_bytes()
    require(digest(inputs) == INPUT, 'source pin file differs')
    authors = {name: value for value, name in (line.split() for line in inputs.decode().splitlines())}

    def check():
        for name, value in authors.items():
            src = SOURCE.parent / name if name in ('selfhost.hepta', 'assembly_v2_frontend.hepta') else HERE / name
            require(digest(src.read_bytes()) == value, 'source differs ' + name)
        for folder in (first, second):
            require(digest((folder / 'input.sha256').read_bytes()) == INPUT, 'input list differs')
            for name, value in authors.items():
                require(digest((folder / name).read_bytes()) == value, 'copied input differs ' + name)
            for name, value in expected.items():
                require(digest((folder / name).read_bytes()) == value, 'product differs ' + name)
            for copy, name in (('successor', 'hia-as'), ('third', 'hia-as'), ('recovered', 'large'),
                               ('large.rebuilt', 'large'), ('reauthor', 'author')):
                require((folder / copy).read_bytes() == (folder / name).read_bytes(), 'generation differs')
            require((folder / 'selfhost.hepta').read_bytes() == source
                    and (folder / 'assembly_v2_frontend.hepta').read_bytes() == front
                    and (folder / 'B3.flat').read_bytes() == compiler, 'unexpected source or B3')
        require(digest((first / 'seed').read_bytes()) == STOCK
                and digest((second / 'seed').read_bytes()) == expected['hia-as'], 'wrong seed pair')

    check()
    out.mkdir(mode=0o700)
    large = (first / 'large.hepta').read_bytes()
    fused = (first / 'fused.hepta').read_bytes()
    layout = layout_check(source, front, large, fused)
    for name, data in [('author', (HERE / 'author.hepta').read_bytes()), ('large', large)]:
        path, _ = compile_stage(out, name, b3, data)
        require(path.read_bytes() == (first / name).read_bytes(), 'original cold compilation differs')
    refusal, _ = invoke(out, 'stock-fused', b3, fused)
    require(refusal['status'] == 'returned' and refusal['abi_status'] == 0
            and refusal['core_u32'] == INVALID and refusal['source_unchanged'] is True
            and refusal['output_unchanged'] is True, 'original B3 refusal missing')
    programs = (first / 'seed', first / 'large', second / 'hia-as')
    command(programs[0], fused, 2)
    require(command(programs[1], fused) == command(programs[2], fused) == programs[2].read_bytes(),
            'new executable differs')
    rows = boundary(out, programs)
    negative = {**call_graph_invalid_sources(SAMPLE.read_bytes()), **recursion_refusals()}
    negative['node-limit'] = structural_capacity_fixture(True)[0]
    for bad in negative.values():
        for program in programs:
            command(program, bad, 2)
    for program in programs:
        command(program, bytes(MIB + 1), 3)
    check()
    require(current_sources() == admitted and cold.read_bytes() == raw
            and nested_path.read_bytes() == nested and b3.read_bytes() == compiler, 'cold sources changed')
    return dict(schema='hepta.hia.selfhost-capacity.v1', cold_sha256=pin, nested_sha256=digest(nested),
                B3_sha256=digest(compiler), compiler_inputs=len(admitted), workspace=workspace(),
                source=layout, inputs=authors, products=expected, boundary=rows, stock_fused_error=refusal['workspace_header']['40'],
                shared_refusals=sorted(negative) + ['input-over-1MiB'], generations_equal=True,
                driver_sha256=digest(Path(__file__).read_bytes()), cases_sha256=digest((HERE/'cases.py').read_bytes()),
                candidate_cold_qualified=False, release_default_changed=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('cold', 'first', 'second', 'output'):
        parser.add_argument('--' + key, type=lambda x: Path(x).resolve(), required=True)
    parser.add_argument('--cold-pin', required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.cold, args.cold_pin, args.first, args.second, args.output),
                     sort_keys=True, indent=2))
