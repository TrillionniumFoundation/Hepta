"""Strict framed parser checks only. No sample executable is built or run."""
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay
from replay import ARM, BASE, MIB, assemble_program, digest, invoke, read, require, shorten
from multiprocessing import get_context
from tempfile import TemporaryDirectory

OLD = ARM/'assembly'
ENLARGED = 'b35c5cc5fc4abb2bc3c1f00fd50503ed8798805d46e7a0b5991bec025d9e099f'
TAG = b'linux64\n'
V1, V2 = [(ARM/f'portable-v{i}.hepta').read_bytes() for i in (1, 2)]


def synthetic(target):
    # Each typed list occurs twice in Core, even with an abbreviated entry.
    # 70 bytes of frame overhead plus 8,345 per function at 8-char names.
    groups = 123 if target <= MIB+1 else 245
    extra = target-(70+8345*groups)
    require(0 <= extra < 2*127*groups, 'name adjustment')
    text = ['hia-asm.v1 hepta.hia.program.v8 pad'+'x'*(extra%2)+'\n']
    for j in range(groups):
        names = [f'p{i:03d}xxxx'+'x'*(i < 127 and j*127+i < extra//2) for i in range(128)]
        args = ','.join(n+':u8' for n in names)
        text.extend([f'fn g{j:03d}({args}) -> (u8) effects() entry(e)\n',
                     f'block e({args})\nret({names[-1]})\nend\n'])
    full = ''.join(text).encode()
    short, edits = shorten(full)
    require(edits['entry'] == groups and len(full)+8 < MIB, 'valid expanded form')
    return full, short


def normalized(frame):
    require(frame[:8] == TAG, 'frame tag')
    return json.dumps(json.loads(frame[8:]), sort_keys=True, separators=(',', ':'),
                      ensure_ascii=False, allow_nan=False).encode()


def output_test(target):
    raw, short = synthetic(target)
    core = assemble_program(raw)
    require(core.canonical_bytes == assemble_program(short).canonical_bytes
            and len(core.canonical_bytes)+8 == target, 'hosted verification or length')
    checks = []
    for tool, limit in ((OLD, MIB), (NEW, 2*MIB)):
        a, b = [invoke(tool, TAG+s) for s in (raw, short)]
        require(a == b and a[0] == (0 if target <= limit else 3), 'capacity boundary')
        if a[0] == 0:
            require(len(a[1]) == target and normalized(a[1]) == core.canonical_bytes, 'Core mismatch')
        checks.append(a)
    if target <= MIB:
        require(checks[0] == checks[1], 'accepted output drift')
    return dict(expected_frame_bytes=target, input_bytes=[len(raw)+8, len(short)+8],
                core_sha256=core.sha256, status=[a for a,b in checks], output_bytes=[len(b) for a,b in checks])


def padded(count):
    n, r = divmod(count-len(TAG+V2), 16385)
    return TAG+(b' '*16384+b'\n')*n+b' '*(r-1)+b'\n'+V2


def small():
    cases = []
    for tag in (b'linux64\n', b'android\n', b'macos13\n', b'ios16.0\n'):
        for i, source in enumerate((V1, V2), 1):
            cases.append((tag.strip().decode()+'-v'+str(i), tag+source, 0))
    for n in (MIB-1, MIB, MIB+1):
        cases.append(('input-'+str(n), padded(n), 3 if n > MIB else 0))
    for n in (16383,16384,16385):
        cases.append(('line-'+str(n), TAG+b' '*n+b'\n'+V2, 3 if n > 16384 else 0))
    for n in (16384,16385):
        source = b'\n'*(n-1-(TAG+V2).count(b'\n'))+V2
        cases.append(('framed-lines-'+str(n), TAG+source, 3 if n > 16384 else 0))
    cases.extend([
        ('invalid-utf8', TAG+b'# \xff\n'+V2, 2), ('invalid-target', b'unknown\n'+V2, 3),
        ('empty', b'', 3), ('tag-only', TAG, 3), ('bom', TAG+b'\xef\xbb\xbf'+V2, 2),
        ('leading-zero', TAG+V2.replace(b'const 3', b'const 03'), 2),
        ('unknown-syntax', TAG+V2.replace(b'ret(added)', b'???'), 2),
        ('v2-under-v1', TAG+V2.replace(b'hia-asm.v2', b'hia-asm.v1'), 2),
        ('truncated', TAG+V2[:-4], 2),
    ])
    canonical = assemble_program(V1).canonical_bytes
    require(assemble_program(V2).canonical_bytes == canonical, 'normal forms')
    records = []
    for name, frame, expected in cases:
        a, b = [invoke(tool, frame) for tool in (OLD, NEW)]
        require(a == b and a[0] == expected, f'{name} expected {expected}, got {a[0]}/{b[0]}')
        if expected == 0:
            require(a[1][:8] == frame[:8] and normalized(TAG+a[1][8:]) == canonical, name)
        records.append(dict(case=name, framed_input=len(frame), both_status=expected, output_bytes=len(a[1])))
    return records


if __name__ == '__main__':
    with TemporaryDirectory(dir=replay.args.scratch) as directory:
        replay.HERE = Path(directory).resolve()
        replay.build()
        NEW = replay.HERE/'assembly2'
        read(OLD, BASE)
        read(NEW, ENLARGED)
        fixed = small()
        targets = [n+k for n in (MIB, 2*MIB) for k in (-1,0,1)]
        with ProcessPoolExecutor(max_workers=2, mp_context=get_context('fork')) as pool:
            tests = list(pool.map(output_test, targets))
        report = dict(frontends=[BASE, ENLARGED], script=digest(Path(__file__).read_bytes()),
                      order=['1MiB', '2MiB'], controls=fixed, outputs=tests, sample_executions=0,
                      total_frontend_calls=len(fixed)*2+4*len(tests), empty_on_every_refusal=True,
                      equal_forms=True, normalized_core_verified=True)
        print(json.dumps(report, indent=2, sort_keys=True))
