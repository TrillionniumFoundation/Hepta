"""Run paired and single-step versions over previously fixed, complete inputs."""
import argparse
import json
import os
from pathlib import Path
import platform
import random
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from experiments.hia_leaf_portable import run as original
from experiments.hia_leaf_pairs import paired, controls

base, require, digest = original.base, original.require, original.digest
ARMS = ('tables', 'paired', 'cpp_matched', 'cpp_paired', 'rust_matched', 'rust_paired')
TASKS = original.TASKS
PORTABLE = '73b41c36ad83d719909b24962271063ebdcd5e2936af992c98a4d4717fafcf3d'


def inputs():
    raw = (original.HERE/'results.json').read_bytes()
    require(digest(raw) == PORTABLE, 'portable reference')
    return json.loads(raw)['datasets']


def files(folder, task):
    return (folder/'archive', 'json_marks') if task == 'ci_record' else (folder, task)


def check_data(folder):
    for task, meta in inputs().items():
        where, kernel = files(folder, task)
        for suffix, field in (('.in', 'sha256'), ('.ref', 'reference_sha256')):
            require(digest((where/(kernel+suffix)).read_bytes()) == meta[field], 'input or oracle changed')


def schedule():
    rng = random.Random(98102)
    yield ARMS
    for _ in range(4):
        shifts = list(range(6))
        rng.shuffle(shifts)
        for shift in shifts:
            yield [ARMS[(shift+i) % 6] for i in (0, 1, 5, 2, 4, 3)]


def events():
    for r, arms in enumerate(schedule(), -1):
        for i in range(3):
            for arm in arms:
                yield r, TASKS[(r+i) % 3], arm


def commands():
    cmds = original.commands()
    result = {'observe': cmds['observe']}
    for lang, ext in [('cpp', 'cpp'), ('rust', 'rs')]:
        result[lang+'_matched'] = cmds[lang+'_matched']
        result[lang+'_paired'] = cmds[lang][:-3] + ['pair.'+ext, '-o', lang+'_paired.so']
    return result


def sources():
    return {'portable': original.sources(), **{p.name: digest(p.read_bytes()) for p in (
        Path(__file__), Path(paired.__file__), Path(controls.__file__))}}


def artifacts(work):
    return {name: digest((work/name).read_bytes()) for name in ['observe', *(a+'.so' for a in ARMS)]}


def build(work):
    source = original.old.PREVIOUS
    program = original.stream.assemble_program((source/'tasks.hepta').read_text(), source_name='tasks.hepta')
    exports = original.old.EXPORTS
    tables = original.stream.build_stream(program, work/'tables.so', mode='tables', foreign_buffer_exports=exports)
    candidate = paired.build(program, work, exports)
    for key in ('core_sha256', 'ordinary_object_sha256'):
        require(candidate[key] == tables[key], 'different inputs')
    for f in (source/'observe.c', original.MATCHED/'matched.cpp', original.MATCHED/'matched.rs'):
        (work/f.name).write_bytes(f.read_bytes())
    controls.generate(work, candidate['tables']['json_marks'])
    for command in commands().values():
        subprocess.run(command, cwd=work, check=True, timeout=120)
    return dict(tables=tables, paired=candidate, sizes={a: (work/(a+'.so')).stat().st_size for a in ARMS},
                control_sources={name: digest((work/name).read_bytes()) for name in ('pair.cpp', 'pair.rs')})


def verify_controls(work):
    results = {a: base.controls(work, a) for a in ARMS}
    require(all(v == dict(exit=0, calls=1068, stderr_bytes=0, stderr_sha256=digest(b''))
                for v in results.values()), 'ABI controls')
    (work/'one').write_bytes(b'{')
    for task, length, diagnostic in [('histogram', 2056, b'MISMATCH 984 0 1'),
                                     ('json_marks', 9, b'MISMATCH 0 0 123')]:
        (work/'wrong').write_bytes(bytes(length))
        for a in ARMS:
            result = subprocess.run(['./observe', task, './'+a+'.so', 'one', 'wrong'], cwd=work,
                                    capture_output=True, timeout=30)
            require(result.returncode == 71 and result.stderr.strip() == diagnostic, 'wrong byte accepted')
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
    report = dict(schema='hepta.hia.leaf-pairs.v1', cpu=model, affinity=affinity, kernel=platform.release(),
                  corpus=baseline, prior=PORTABLE, tools=versions, commands=commands(), sources=sources(),
                  samples=[], fields=base.FIELDS, arms=ARMS, post_run_verified=False)

    def save():
        (out/'results.json').write_text(json.dumps(report, sort_keys=True, separators=(',', ':'))+'\n')

    with tempfile.TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        archive = work/'archive'
        archive.mkdir()
        report['images'] = build(work)
        report['artifacts'] = artifacts(work)
        report['controls'] = verify_controls(work)
        if cache:
            for task in TASKS:
                root, kernel = files(work, task)
                for ext in ('.in', '.ref'):
                    (root/(kernel+ext)).write_bytes((files(cache, task)[0]/(kernel+ext)).read_bytes())
        else:
            original.stream.datasets(corpus, manifest, work)
            original.stream.ci_record(corpus, manifest, archive)
        check_data(work)
        for name in report['artifacts']:
            os.link(work/name, archive/name)
        save()
        print('Built six arms and checked all input bytes', flush=True)
        for r, task, arm in events():
            row = base.sample(*files(work, task), arm)
            report['samples'].append([r, task, arm, row])
            if not isinstance(row, list) or len(report['samples']) % 18 == 0:
                save()
                print('finished', len(report['samples']), 'processes', flush=True)
            require(isinstance(row, list), 'observer refused')
        check_data(work)
        again = work/'repeat'
        again.mkdir()
        require(build(again) == report['images'] and all(artifacts(p) == report['artifacts']
                for p in (again, work, archive)), 'rebuild')
        require(sources() == report['sources'] and original.source_snapshot(corpus, base.COMMIT) ==
                (baseline, manifest), 'sources changed')
        report['post_run_verified'] = True
        save()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--corpus', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--cache', type=Path, help='reuse only the byte-identical fixed corpus and oracles')
    args = parser.parse_args()
    run(args.corpus.resolve(), args.out.resolve(), args.cache)
