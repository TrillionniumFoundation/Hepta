"""Check that the larger output buffer preserves every successful frame."""
from concurrent.futures import ProcessPoolExecutor
import json
import subprocess
from multiprocessing import get_context
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay
from boundary import OLD, ENLARGED, TAG, normalized
from replay import ROOT, COMMIT, read, shorten, digest, require, invoke


def check(row):
    full = (ROOT/row['path']).read_bytes()
    short, edits = shorten(full)
    require((len(full), len(short), dict(edits)) == (row['v1'], row['v2'], row['edits']), 'corpus')
    v1, v2 = [invoke(NEW, TAG + source) for source in (full, short)]
    require(v1 == v2 and v1[0] == 0 and digest(normalized(v1[1])) == row['core'], row['path'])
    require(digest(v1[1]) == row['frame'], 'frame mismatch')
    if row['frontend_mib'] == 1:
        require(invoke(OLD, TAG + full) == v1, 'changed successful frame')
    return [row['path'], row['core'], digest(v1[1]), len(v1[1])]


if __name__ == '__main__':
    with TemporaryDirectory(dir=replay.args.scratch) as directory:
        replay.HERE = Path(directory).resolve()
        replay.build()
        NEW = replay.HERE/'assembly2'
        read(NEW, ENLARGED)
        source = sys.stdin.buffer.read()
        rows = list(map(json.loads, source.splitlines()))
        require(len(rows) == len({r['path'] for r in rows}) == 441, 'input count')
        paths = set(subprocess.check_output(
            ['git', '-C', ROOT, 'ls-files', '-z', '*.hepta']).decode().strip('\0').split('\0'))
        require({r['path'] for r in rows} == {
            p for p in paths if (ROOT/p).read_bytes().startswith(b'hia-asm.v1 ')}, 'input identity')
        rows.sort(key=lambda r: (r['v1'], r['path']))
        with ProcessPoolExecutor(max_workers=replay.args.jobs, mp_context=get_context('fork')) as pool:
            checks = list(pool.map(check, rows))
        identity = digest(json.dumps(checks, separators=(',', ':')).encode())
        require(identity == 'c9126e251e800f04606fcf19bb00b7ddbec37ff512c1332e327a45d569e26a06', 'ledger')
        result = dict(commit=COMMIT, frontend=ENLARGED, same_frames_for_both_forms=len(checks),
                      unchanged_prior_successes=sum(r['frontend_mib'] == 1 for r in rows),
                      ordered_identity=identity, max_frame_bytes=max(r[3] for r in checks), sample_executions=0)
        require(result['unchanged_prior_successes'] == 430, 'original count')
        print(json.dumps(result, sort_keys=True, indent=2))
