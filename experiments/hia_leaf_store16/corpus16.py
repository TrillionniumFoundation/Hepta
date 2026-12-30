"""Same fixed artifacts and timed boundary on both original JSON workloads."""
import argparse
import ctypes as ct
import json
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure16 import (ARMS, HERE, ROOT, Batch, first, warm, store16, inputs,
                       require, digest, pins, schedule)
from cases16 import a

PIN = '37b55f1d8ddb3e7654ae3e4ccefb03fb21022b7cfebc18dacd9e2fe3c7133b48'
DATASETS = first.mp.inputs()
CASES = tuple(a.Case(k, a.J, 'corpus', DATASETS[k]['chunk'], DATASETS[k]['bytes'])
              for k in ('json_marks', 'ci_record'))


def order():
    # Preserve the same balanced order of arms per round.
    for r, c, arm in schedule():
        if c.name in ('plain', 'escaped'):
            yield r, CASES[int(c.name == 'escaped')], arm


def frozen():
    raw = (HERE/'results.json').read_bytes()
    require(digest(raw) == PIN and json.loads(raw)['pins'] == pins(), 'profile identity')
    return json.loads(raw)


class Original(Batch):
    def __init__(self, c, cache):
        folder, label = first.mp.files(cache, c.name)
        self.data = (folder/(label+'.in')).read_bytes()
        self.ref = (folder/(label+'.ref')).read_bytes()
        meta = DATASETS[c.name]
        require(digest(self.data) == meta['sha256'] and digest(self.ref) == meta['reference_sha256'],
                'input or complete oracle changed')
        self.info = first.describe(c, self.data, self.ref)
        self.storage = ct.create_string_buffer(len(self.ref)+128)
        self.ptr = ct.addressof(self.storage)+64
        self.args = (0, ct.c_char_p(self.data), len(self.data), self.ptr, len(self.ref), c.chunk)
        self.expected = bytes([165])*64+self.ref+bytes([165])*64


def run(out, cache, corpus):
    prior, previous = inputs()
    reference = frozen()
    require(not out.is_relative_to(ROOT) and sorted(os.sched_getaffinity(0)) == reference['affinity']
            and first.machine() == reference['host'], 'same host and affinity')
    out.mkdir(mode=0o700)
    record = dict(prior=PIN, script=digest(Path(__file__).read_bytes()), samples=[], verified=False)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        if cache is None:
            cache = work/'original'
            cache.mkdir()
            (cache/'archive').mkdir()
            baseline, manifest = first.mp.original.source_snapshot(corpus, first.mp.base.COMMIT)
            require(baseline['tree'] == first.mp.base.TREE, 'corpus')
            first.mp.original.stream.datasets(corpus, manifest, cache)
            first.mp.original.stream.ci_record(corpus, manifest, cache/'archive')
        require(first.build(work) == prior['registry'], 'registry')
        root = work/'paired'
        image = store16.build(first.ml.program(), root, first.mp.original.old.EXPORTS)
        require(image['object_sha256'] == reference['image']['object_sha256'], 'object')
        batch, registry = warm.preload(work)
        require(digest((work/'batch.so').read_bytes()) == previous['batch_image'], 'harness')
        record['artifacts'] = {k: digest((root/(k+'.so')).read_bytes()) for k in ARMS}
        require(record['artifacts'] == reference['artifacts'], 'fixed libraries')
        lib = ct.CDLL(str(root/'store16.so'))
        registry[a.J]['store16'] = ct.cast(lib.json_marks, ct.c_void_p)
        batches = {c.name: Original(c, cache) for c in CASES}
        record['contexts'] = {k: v.info for k, v in batches.items()}
        for r, case, arm in order():
            values = warm.observe(batch, batches[case.name], registry, case, arm, prior, {})
            record['samples'].append([r, case.name, arm, *values])
        require(all(digest(b.data) == b.info['sha256'] for b in batches.values()), 'input changed')
        record['verified'] = True
        (out/'corpus.json').write_text(json.dumps(record, sort_keys=True, separators=(',', ':'))+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument('--cache', type=Path)
    src.add_argument('--corpus', type=Path)
    args = parser.parse_args()
    run(args.out.resolve(), args.cache, args.corpus)
