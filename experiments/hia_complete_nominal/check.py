"""Cross-check one kernel build with the host oracle and a separate prior emitter."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
APP = '801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e'
BASE = '57f161dee32fe0cf11e2ae53434e8ed444b82eeec9ba3b276edded28afc4038a'
PRODUCTS = '4d4ba50279a28f5463e9d3682050f05ebd7c390d423841763782cf5b9ccfefc5'
SOURCES = 'f550ebfd52525511a70dee34063d4073ab4e316eb5ee9aa807dc98e9d65c1f2a'


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def pinned(path, expected):
    data = path.read_bytes()
    require(digest(data) == expected, 'unexpected identity for '+str(path))
    return data


def manifest(name, pin):
    return dict(line.split()[::-1] for line in pinned(HERE / name, pin).decode().splitlines())


def validate(args):
    pinned(args.allocator / 'check_link.py', 'c496a036697d98c9a258ac78171a2997eb2edb58a146ed08fd6dfa7d2884f74e')
    pinned(args.allocator / 'limits.py', 'f44e1ad2bca8dc41041061dc075e94f9d4421b20d329438b5b9df031eb6d0c26')
    pinned(args.chains / 'chain_cases.py', '37017da4a145635e58b618b57906615000003a79f68622582d88297659cc9990')
    pinned(args.records / 'cases.py', '56e7dceffa11ea6171d8e4a9e86de7a48c00e1eeab049fb18b5af90a23723fac')
    pinned(args.enum / 'enum_cases.py', 'c38a5f4a5d5e846b8904d87cd0722c55e17e4f39a67c766bc355a8c146327b8d')
    pinned(args.enum / 'batch.py', '20c2f2917011a411f202284e7566855ab5e5c332df24d5128e09495d2e95c442')
    pinned(args.baseline, BASE)
    for name, pin in manifest('sources.sha256', SOURCES).items():
        pinned(args.build / name, pin)
    products = manifest('products.sha256', PRODUCTS)
    for name, pin in products.items():
        for gen in ('g1','g2','g3'):
            pinned(args.build / gen / name, pin)
    from readback import readback

    report = readback(args.build / 'g3')
    return dict(report, generations=3, baseline_sha256=BASE,
                products_per_generation=len(products), pipeline_sha256=APP)


def replay(args):
    from hepta.hia_program import verify_program, HIAProgramRejected
    from hepta.hia_agent_assembly import assemble_program
    report = validate(args)
    from limits import limited
    import chain_cases as tests, buffer_cases, enum_cases, cases
    app = args.build / 'g3/hia-complete'
    pinned(app, APP)
    utils = runpy.run_path(str(args.enum / 'batch.py'))
    inv = json.loads(pinned(args.inventory, utils['INVENTORY']))['products']
    items = {Path(r['path']).stem:r for r in inv if r['profile'].startswith('hepta.hia.composite.')}
    sources = {key:pinned(args.root / r['path'], r['source_sha256']) for key,r in items.items()}
    original = sources.pop('composite_v2')
    second = sources.pop('cooperative_task')
    enum = sources.pop('generic_owned_enum')
    partial = sources.pop('partial_record')
    stored = sources.pop('stored_loan_record')
    require(not sources, 'unexpected composite source')
    original_refs = {r['source_sha256']:r for r in items.values()}
    accepted, rejected, excluded = [], {}, []
    seen = set()

    def invoke(packet, status=0, tool=app):
        child = limited(tool, packet, build=True, mib=128)
        require(child.returncode == status and bool(child.stdout) == (status == 0) and not child.stderr,
                (tool.name, digest(packet), child.returncode, status, len(child.stdout)))
        return child.stdout

    source = (args.build / 'lower.hepta').read_bytes()
    short, _ = utils['load_shorten'](args.shorten)(source)
    require(assemble_program(source).canonical_bytes == assemble_program(short).canonical_bytes,
            'kernel spelling disagreement')
    expected = (args.build / 'g3/tasks.raw').read_bytes()
    require(invoke(source) == invoke(short) == expected, 'self-rebuild mismatch')
    report['source'] = dict(v1=digest(source), v2=digest(short), result=digest(expected))
    for tag in [b'HBC0', b'HBC1']:
        invoke(tag+original, 2, args.baseline)

        invoke(tag+second, 2, args.baseline)

    def grouped(success):
        groups = [('chain',tests.positives(original) if success else tests.negatives(original)),
                  ('buffer',buffer_cases.positives(second, tests) if success else buffer_cases.negatives(second)),
                  ('enum',enum_cases.positives(enum) if success else enum_cases.negatives(enum)),
                  ('record',cases.positives(partial,stored) if success else cases.negatives(partial,stored))]
        for group, values in groups:
            for label, data in values:
                yield group + '/' + label, data
    for label, raw in grouped(True):
        require(digest(raw) not in seen, 'repeated test '+label)
        seen.add(digest(raw))
        core = invoke(b'HBC0'+raw)
        obj = invoke(b'HBC1'+raw)
        expected = verify_program(json.loads(raw)).canonical_bytes
        require(verify_program(raw).canonical_bytes == expected == core, 'different Core '+label)
        require(verify_program(core).canonical_bytes == core, 'not canonical '+label)
        baseline = invoke(b'HBJ1'+expected, tool=args.baseline)
        require(baseline == obj and obj[16:20] == b'\1\0>\0', 'different object '+label)
        if digest(raw) in original_refs:
            reference = original_refs[digest(raw)]
            require(digest(core) == reference['payload_sha256'] and digest(obj) == reference['sha256'],
                    'historical result mismatch')
        count = len(json.loads(core)['functions']) - len(json.loads(raw)['functions'])
        accepted.append(dict(name=label, source=digest(raw), core=digest(core), core_bytes=len(core),
                             helpers=count, object=digest(obj), object_bytes=len(obj)))

    for label, raw in grouped(False):
        require(digest(raw) not in seen, 'repeated rejection '+label)
        seen.add(digest(raw))
        try:
            verify_program(raw)
        except HIAProgramRejected as err:
            rejected[label] = err.code
        else:
            raise ValueError('unexpected host acceptance: '+label)
        for tag in (b'HBC0',b'HBC1'):
            invoke(tag+raw, 2)

    base = tests.make('u64','u8','start poll join')
    base['types'].append(dict(name='More', kind='record', params=[],
                               fields=[tests.val(f'c{i}','chain') for i in range(7)]))
    sources['seven-field-record'] = tests.wire(base)
    base['types'].pop()
    base['functions'].extend(tests.fn(f'extra{i}', [], [], [], [], []) for i in range(22))
    sources['twenty-five-functions'] = tests.wire(base)
    sources['over-128-KiB'] = original + b' '*(131073-len(original))
    for name, raw in sources.items():
        verify_program(raw)
        code = 3 if name == 'over-128-KiB' else 2
        for tag in (b'HBC0',b'HBC1'):
            invoke(tag+raw, code)
        excluded.append(dict(name=name,status=code))
    for prefix in (b'',b'HBJ1',b'HBC2',b'HBC0HBJ1',b'HBC1HBR1'):
        invoke(prefix+original, 2)
    require(len(accepted) == 138 and len(excluded) == 3 and len(rejected) == 127, 'wrong corpus size')
    return dict(report, matched=accepted, matched_cores=len({r['core'] for r in accepted}),
                rejected=rejected, unsupported=excluded, wrong_route_tests=5,
                sample_objects_executed=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('root','allocator','records','inventory','build','baseline','shorten','enum','chains'):
        parser.add_argument('--'+key, required=True, type=lambda s:Path(s).resolve(strict=True))
    args = parser.parse_args()
    sys.path[:0] = [str(HERE),str(args.root),str(args.allocator),str(args.records),str(args.enum),str(args.chains)]
    print(json.dumps(replay(args), indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
