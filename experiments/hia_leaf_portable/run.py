"""Rebuild the original workloads on another x86-64 Linux host, without qualifying it."""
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
MATCHED = HERE.parent / 'hia_leaf_matched'
sys.path.insert(0, str(ROOT))
from experiments.hia_leaf_matched import measure as matched
from tools.hia_platform_evidence import source_snapshot

# The historical study is a separate, pinned result. Reuse its programs,
# observer and oracles while recording new binaries and the local host.
stream, base, old = matched.stream, matched.base, matched.old
digest, require = matched.digest, matched.require
ARMS = ('hia', 'compact', 'flow', 'tables', 'cpp', 'rust', 'cpp_matched', 'rust_matched')
TASKS = stream.LABELS


def schedule():
    rng = random.Random(20713)
    for _ in range(3):
        shifts = list(range(8))
        rng.shuffle(shifts)
        for shift in shifts:
            yield [ARMS[(shift+i) % 8] for i in (0, 1, 7, 2, 6, 3, 5, 4)]


def events():
    for r, arms in enumerate([ARMS, *schedule()], -1):
        for i in range(3):
            for arm in arms:
                yield r, TASKS[(r+i) % 3], arm


def commands():
    result = {'observe': base.COMMANDS['observe']}
    for lang, ext in [('cpp', 'cpp'), ('rust', 'rs')]:
        command = list(base.COMMANDS[lang])
        if lang == 'cpp':
            command[0] = 'g++'
        result[lang] = command
        result[lang+'_matched'] = command[:-3] + ['matched.'+ext, '-o', lang+'_matched.so']
    return result


def sources():
    return dict(inputs=base.sources(), matched=matched.sources(), backend=stream.sources(),
                driver=digest(Path(__file__).read_bytes()),
                stream=digest(Path(stream.__file__).read_bytes()),
                leaf=digest(Path(old.__file__).read_bytes()))


def build(work):
    images = {'hia': base.direct_build(ROOT, work/'hia.so')}
    program = stream.assemble_program((old.PREVIOUS/'tasks.hepta').read_text(), source_name='tasks.hepta')
    for mode in ARMS[1:4]:
        builder = stream.build_leaf if mode == 'compact' else stream.build_stream
        images[mode] = builder(program, work/(mode+'.so'), mode=mode, foreign_buffer_exports=old.EXPORTS)
        require(images[mode]['ordinary_object_sha256'] == images['hia']['object_sha256'], 'ordinary identity')
    for cmd in commands().values():
        for token in cmd:
            if token.endswith(('.c', '.cpp', '.rs')):
                folder = MATCHED if token.startswith('matched.') else old.PREVIOUS
                (work/token).write_bytes((folder/token).read_bytes())
        subprocess.run(cmd, cwd=work, timeout=90, check=True)
    return images


def artifacts(work):
    return {name: digest((work/name).read_bytes()) for name in ['observe', *(a+'.so' for a in ARMS)]}


def controls(work):
    abi = {a: base.controls(work, a) for a in ARMS}
    require(all(c == dict(calls=1068, exit=0, stderr_bytes=0, stderr_sha256=digest(b''))
                for c in abi.values()), 'ABI controls')
    # Both historical observers check deliberate damage in payload and return.
    # Keep each invocation, including repeated controls common to the two sets.
    negatives = stream.challenge(work) + matched.challenge(work)
    for task, _, pos, code, diagnostic in negatives:
        value = 0 if pos in (2055, 8) else (1 if task == 'histogram' else 123)
        require(code == 71 and diagnostic == f'MISMATCH {pos} {value ^ 1} {value}', 'negative control')
    return abi, negatives


def measure(corpus, out):
    require((platform.system(), platform.machine()) == ('Linux', 'x86_64'), 'Linux x86-64')
    require(len(os.sched_getaffinity(0)) == 1, 'pin to one logical CPU with taskset')
    require(not any(k.startswith('HEPTA_HIA_') and v for k, v in os.environ.items()), 'default settings')
    require(not out.is_relative_to(ROOT) and not out.is_relative_to(corpus), 'external output directory')
    out.mkdir(mode=0o700, exist_ok=False)
    baseline, manifest = source_snapshot(corpus, base.COMMIT)
    require(baseline['tree'] == base.TREE, 'historical corpus tree')
    versions = {tool: subprocess.check_output([tool, '--version'], text=True).splitlines()[0]
                for tool in ('cc', 'g++', 'rustc', 'objdump')}
    model = next(line.split(':', 1)[1].strip() for line in Path('/proc/cpuinfo').read_text().splitlines()
                 if line.startswith('model name'))
    report = dict(schema='hepta.hia.leaf-portable.v1', sources=sources(), corpus=baseline,
                  cpu=model, affinity=sorted(os.sched_getaffinity(0)), kernel=platform.release(),
                  python=platform.python_version(), tools=versions, commands=commands(),
                  arms=ARMS, fields=base.FIELDS, samples=[], post_run_verified=False)

    def save():
        raw = (json.dumps(report, sort_keys=True, separators=(',', ':')) + '\n').encode()
        (out/'results.json').write_bytes(raw)

    with tempfile.TemporaryDirectory(dir=out) as stage:
        work = Path(stage)
        other = work/'archive'
        other.mkdir()
        report['images'] = build(work)
        report['artifacts'] = artifacts(work)
        report['static'] = {a: old.counts(work/(a+'.so')) for a in ARMS[:4]}
        report['controls'], report['negative_controls'] = controls(work)
        datasets = stream.datasets(corpus, manifest, work)
        datasets['ci_record'] = stream.ci_record(corpus, manifest, other)
        require(datasets == json.loads((MATCHED/'results.json').read_bytes())['datasets'], 'oracle identity')
        report['datasets'] = datasets
        for name in report['artifacts']:
            os.link(work/name, other/name)
        save()
        print('Built and checked all eight implementations and complete reference data.', flush=True)
        for r, task, arm in events():
            folder, kernel = (other, 'json_marks') if task == 'ci_record' else (work, task)
            row = base.sample(folder, kernel, arm)
            report['samples'].append([r, task, arm, row])
            if isinstance(row, dict) or len(report['samples']) % 24 == 0:
                save()
                print('finished', len(report['samples']), 'processes', flush=True)
            require(isinstance(row, list), 'observer failure')
        for task, meta in datasets.items():
            folder, kernel = (other, 'json_marks') if task == 'ci_record' else (work, task)
            for ext, key in (('.in', 'sha256'), ('.ref', 'reference_sha256')):
                require(digest((folder/(kernel+ext)).read_bytes()) == meta[key], 'dataset changed')
        repeat = work/'repeat'
        repeat.mkdir()
        require(build(repeat) == report['images'], 'repeated HIA receipts')
        require(all(artifacts(p) == report['artifacts'] for p in (work, other, repeat)), 'binary identity')
        require(source_snapshot(corpus, base.COMMIT) == (baseline, manifest) and
                sources() == report['sources'], 'inputs changed')
        report['post_run_verified'] = True
        save()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--corpus', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    measure(args.corpus.resolve(), args.out.resolve())
