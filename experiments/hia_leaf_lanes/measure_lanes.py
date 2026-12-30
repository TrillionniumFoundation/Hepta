"""Replay the original 4,644-file histogram with one and four update streams."""
import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from experiments.hia_leaf_pairs import measure_pairs as previous
from experiments.hia_leaf_lanes import lanes, controls

base, require, digest, original = previous.base, previous.require, previous.digest, previous.original
ARMS = tuple(a.replace('paired', 'lanes') for a in previous.ARMS)


def events():
    for r, name, arm in previous.events():
        if name == 'histogram':
            yield r, arm.replace('paired', 'lanes')


def commands():
    return {k.replace('paired', 'lanes'): [word.replace('paired', 'lanes').replace('pair.', 'lanes.')
                                           for word in v] for k, v in previous.commands().items()}


def sources():
    return {'portable': original.sources(), **{p.name: digest(p.read_bytes()) for p in (
        Path(__file__), Path(lanes.__file__), Path(controls.__file__), Path(previous.__file__))}}


def artifacts(work):
    return {name: digest((work/name).read_bytes()) for name in ['observe', *(a+'.so' for a in ARMS)]}


def check_data(work):
    meta = previous.inputs()['histogram']
    for suffix, field in (('.in', 'sha256'), ('.ref', 'reference_sha256')):
        require(digest((work/('histogram'+suffix)).read_bytes()) == meta[field], 'input or oracle changed')


def program():
    source = original.old.PREVIOUS
    return original.stream.assemble_program((source/'tasks.hepta').read_text(), source_name='tasks.hepta')


def build(work):
    core = program()
    exports = original.old.EXPORTS
    tables = original.stream.build_stream(core, work/'tables.so', mode='tables', foreign_buffer_exports=exports)
    candidate = lanes.build(core, work, exports)
    for key in ('core_sha256', 'ordinary_object_sha256'):
        require(candidate[key] == tables[key], 'different inputs')
    for f in (original.old.PREVIOUS/'observe.c', original.MATCHED/'matched.cpp', original.MATCHED/'matched.rs'):
        (work/f.name).write_bytes(f.read_bytes())
    controls.generate(work)
    for command in commands().values():
        subprocess.run(command, cwd=work, check=True, timeout=120)
    return dict(tables=tables, lanes=candidate, sizes={a: (work/(a+'.so')).stat().st_size for a in ARMS},
                control_sources={name: digest((work/name).read_bytes()) for name in ('lanes.cpp', 'lanes.rs')})


def verify_controls(work):
    results = {a: base.controls(work, a) for a in ARMS}
    require(all(v == dict(exit=0, calls=1068, stderr_bytes=0, stderr_sha256=digest(b''))
                for v in results.values()), 'ABI controls')
    (work/'one').write_bytes(b'{'*4096)
    (work/'wrong').write_bytes(bytes(2056))
    for a in ARMS:
        result = subprocess.run(['./observe', 'histogram', './'+a+'.so', 'one', 'wrong'], cwd=work,
                                capture_output=True, timeout=30)
        require(result.returncode == 71 and result.stderr.strip() == b'MISMATCH 985 0 16', 'wrong byte accepted')
    return results


def run(corpus, out, cache):
    require((platform.system(), platform.machine()) == ('Linux', 'x86_64'), 'Linux x86-64')
    affinity = sorted(os.sched_getaffinity(0))
    require(len(affinity) == 1 and not out.is_relative_to(ROOT) and not out.is_relative_to(corpus),
            'select a single CPU and an external output directory')
    out.mkdir(mode=0o700, exist_ok=False)
    baseline, manifest = original.source_snapshot(corpus, base.COMMIT)
    require(baseline['tree'] == base.TREE, 'corpus')
    model = next(s.split(':', 1)[1].strip() for s in Path('/proc/cpuinfo').read_text().splitlines()
                 if s.startswith('model name'))
    versions = {t: subprocess.check_output([t, '--version'], text=True).splitlines()[0]
                for t in ('rustc', 'g++', 'cc')}
    report = dict(schema='hepta.hia.leaf-lanes.v1', cpu=model, affinity=affinity, kernel=platform.release(),
                  corpus=baseline, prior=previous.PORTABLE, tools=versions, commands=commands(), sources=sources(),
                  samples=[], fields=base.FIELDS, arms=ARMS, post_run_verified=False)

    def save():
        (out/'results.json').write_text(json.dumps(report, sort_keys=True, separators=(',', ':'))+'\n')

    with tempfile.TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        report['images'] = build(work)
        report['artifacts'] = artifacts(work)
        report['controls'] = verify_controls(work)
        if cache:
            for f in ('histogram.in', 'histogram.ref'):
                (work/f).write_bytes((cache/f).read_bytes())
        else:
            original.stream.datasets(corpus, manifest, work)
        check_data(work)
        save()
        for r, arm in events():
            row = base.sample(work, 'histogram', arm)
            report['samples'].append([r, arm, row])
            if not isinstance(row, list) or len(report['samples']) % 6 == 0:
                save()
                print('finished', len(report['samples']), 'processes', flush=True)
            require(isinstance(row, list), 'observer refused')
        check_data(work)
        again = work/'repeat'
        again.mkdir()
        require(build(again) == report['images'] and artifacts(work) == artifacts(again) == report['artifacts'],
                'rebuild')
        require(sources() == report['sources'] and original.source_snapshot(corpus, base.COMMIT) ==
                (baseline, manifest), 'sources changed')
        report['post_run_verified'] = True
        save()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--corpus', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--cache', type=Path, help='reuse only the byte-identical fixed corpus and oracle')
    args = parser.parse_args()
    run(args.corpus.resolve(), args.out.resolve(), args.cache)
