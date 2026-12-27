"""A fixed Linux SysV x86-64 comparison for the minimum of two u32 arguments."""
from contextlib import ExitStack
import ctypes as c
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import statistics
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]

from checker8 import verify
from encoder8 import build_encoder, encode
from replay8 import BASE, PROOF, kernel, observe, proof_bodies, require
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_native_differential import _pin_native_artifact
from tools.measure_hia_checked_plan import build_references, N, REPEAT, U32, Array
from tools.qualify_hia_pair_select import _link, build_pair, request_for

ROUNDS = 24
SEEDS = (19311, 19313, 19319)


def trial(lean, root, stack, seed):
    program = assemble_program(BASE.read_bytes())
    checked, name, request = request_for(program)
    require(name == 'calculate' and request == bytes((2, 0)), 'wrong u32 subject')
    model = PROOF.read_bytes()
    kernel(lean, model, root)
    body = proof_bodies(model)[2, 0]
    build_references(root)
    driver = c.CDLL(str(root / 'driver.so')).measure
    driver.argtypes = [c.c_void_p, c.POINTER(U32), c.POINTER(U32), c.c_size_t, c.c_size_t]
    driver.restype = c.c_uint64
    functions, bindings, files, seconds = {}, {}, {}, {}
    for key in ('hia8', 'hia32'):
        start = time.monotonic()
        if key == 'hia8':
            text = encode(build_encoder(root), request)
            require(text == body, 'encoder and fixed proof differ')
            obj, dest, image, _ = _link(root, name, text)
            proof = verify(checked, obj, image, body)
        else:
            dest = root / 'long.so'
            obj, result = build_pair(program, dest)
            proof = result['validation']
            image = dest.read_bytes()
            at = proof['image_binding']['linked_text_file_offset']
            text = image[at:at + 32]
        raw, _, fd = _pin_native_artifact(dest)
        stack.callback(os.close, fd)
        require(raw == image and sha256(raw).hexdigest() == proof['subject']['final_image_sha256']
                and sha256(obj).hexdigest() == proof['subject']['object_sha256'], 'changed ELF')
        fn = c.CDLL('/proc/self/fd/' + str(fd), mode=os.RTLD_LOCAL | os.RTLD_NOW).calculate
        functions[key] = fn
        bindings[key] = (proof, obj, raw, fd, fn, text)
        files[key] = {'elf_sha256': sha256(raw).hexdigest(), 'text_hex': text.hex()}
        seconds[key] = time.monotonic() - start
    for key in ('cpp', 'rust'):
        lib = root / (key + '.so')
        files[key] = {'elf_sha256': sha256(lib.read_bytes()).hexdigest()}
        functions[key] = c.CDLL(str(lib)).calculate
    rng = random.Random(seed)
    x = Array(*(rng.getrandbits(32) for _ in range(N)))
    y = Array(*(rng.getrandbits(32) for _ in range(N)))
    a, b = Array(*(min(i, j) for i, j in zip(x, y))), Array(*(max(i, j) for i, j in zip(x, y)))
    results = {}
    for binding in bindings.values():
        observe(*binding)
    for case, left, right in (('ordered', a, b), ('mixed', x, y)):
        samples = {k: [] for k in functions}
        orders = []
        # Six complete rotations. Every function occupies every position six times.
        for i in range(ROUNDS):
            if i % len(functions) == 0:
                order = list(functions)
                rng.shuffle(order)
            orders.append(order.copy())
            for k in order:
                elapsed = driver(functions[k], left, right, N, REPEAT)
                require(elapsed > 0, 'incorrect result, overflow or nonmonotone clock')
                samples[k].append(elapsed)
            order = order[1:] + order[:1]
        results[case] = {'raw_batch_ns': samples, 'order': orders,
                         'median_ns_per_call': {k: statistics.median(vals) / (N * REPEAT)
                                                for k, vals in samples.items()}}
    for binding in bindings.values():
        observe(*binding)
    return {'seed': seed, 'files': files, 'results': results, 'live_text_checked_before_after': True,
            'hia_build_link_and_load_wall_s_excluding_lean': seconds}


def main(lean):
    versions = {name: subprocess.check_output([name, '--version'], text=True).splitlines()[0]
                for name in ('gcc', 'g++', 'rustc', 'ld')}
    rows = []
    # Fresh loaders prevent /proc/self/fd numbers from resolving old dlopen entries.
    for seed in SEEDS:
        child = subprocess.run([sys.executable, '-I', '-B', __file__, str(lean), str(seed)],
                               check=True, stdout=subprocess.PIPE, timeout=180)
        row = json.loads(child.stdout)
        require(row['seed'] == seed, 'wrong trial')
        rows.append(row)
    require(all(row['files'] == rows[0]['files'] for row in rows), 'rebuild identity changed')
    print(json.dumps({'schema': 'hia.pair8.measurement.v1', 'pairs': N, 'repeat': REPEAT,
                      'rounds_per_distribution_per_seed': ROUNDS, 'versions': versions,
                      'cpu_affinity': sorted(os.sched_getaffinity(0)), 'rows': rows,
                      'time_scope': 'out-of-line C ABI, loop and dispatch included',
                      'external_compilers_formally_verified': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    if len(sys.argv) == 3 and int(sys.argv[2]) in SEEDS:
        with TemporaryDirectory(prefix='hia-short-') as work, ExitStack() as stack:
            row = trial(Path(sys.argv[1]).resolve(strict=True), Path(work), stack, int(sys.argv[2]))
        print(json.dumps(row, sort_keys=True))
        raise SystemExit(0)
    if len(sys.argv) != 2:
        raise SystemExit('usage: measure8.py /absolute/path/to/lean')
    main(Path(sys.argv[1]).resolve(strict=True))
