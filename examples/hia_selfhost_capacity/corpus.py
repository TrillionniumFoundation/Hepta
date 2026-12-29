"""Compare all tracked assembly through the stock compiler and the fused single module."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path.cwd()
sys.path[:0] = [str(ROOT), str(ROOT / 'experiments/hia_agent_audit')]
from authoring import authoring
from hepta import hia_agent_assembly as asm


def digest(data):
    return sha256(data).hexdigest()


def require(value, message):
    if not value:
        raise ValueError(message)


def main(stock, fused):
    def git(*args):
        return subprocess.check_output(['git', *args], env={**os.environ, 'GIT_OPTIONAL_LOCKS': '0'})

    head = git('rev-parse', 'HEAD').decode().strip()
    def check():
        require(git('rev-parse', 'HEAD').decode().strip() == head and not git('status', '--porcelain')
                and digest(stock.read_bytes()) == '763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60'
                and digest(fused.read_bytes()) == '9a30762e5d68da1394f36a8168df5eccfe21c99413d971ea38b131bc6d918e59',
                'clean checkout and exact compilers required')
    check()
    names = git('ls-files', '-z', '--', '*.hepta').decode().split('\0')[:-1]
    counts, rows, differences = Counter(), [], []
    with tempfile.TemporaryDirectory() as work:
        def run(program, data):
            r = subprocess.run([program], input=data, capture_output=True, timeout=30, cwd=work, env={'PATH': ''})
            require(not r.stderr and r.returncode in (0, 2, 3) and bool(r.stdout) == (r.returncode == 0),
                    'inconsistent command exit')
            return [r.returncode, len(r.stdout), digest(r.stdout) if r.stdout else None]
        for name in names:
            data = (ROOT / name).read_bytes()
            if data.lstrip().startswith(b'{'):
                counts['json_separate'] += 1
                continue
            checked = asm.assemble_program(data)
            v1, v2, _ = authoring(checked, asm)
            old = run(stock, v1.encode())
            original, compact = run(fused, data), run(fused, v2.encode())
            require(original == compact and (old[0] != 0 or old == original), 'changed result ' + name)
            kind = 'identical' if not old[0] else 'newly_accepted' if not original[0] else 'both_refused'
            row = dict(path=name, sha256=digest(data), core=checked.sha256, compact_v2=digest(v2.encode()),
                       stock_v1=old, fused_original=original, fused_v2=compact, outcome=kind)
            counts[kind] += 1
            rows.append(row)
            if kind != 'identical':
                differences.append(row)
            if len(rows) % 50 == 0:
                print(len(rows), dict(counts), file=sys.stderr, flush=True)
    check()
    return dict(head=head, tracked=len(names), programs=len(rows), counts=counts, differences=differences,
                stock_sha256=digest(stock.read_bytes()), fused_sha256=digest(fused.read_bytes()),
                driver_sha256=digest(Path(__file__).read_bytes()), outputs_executed=False,
                records_sha256=digest(json.dumps(rows, sort_keys=True, separators=(',', ':')).encode()))


if __name__ == '__main__':
    print(json.dumps(main(*(Path(p).resolve(strict=True) for p in sys.argv[1:])), indent=2, sort_keys=True))
