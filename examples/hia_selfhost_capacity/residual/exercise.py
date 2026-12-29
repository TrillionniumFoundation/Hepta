"""Execute only the pinned ELF objects against Core, ABI and historical oracles."""
from collections import Counter
import ctypes as ct
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import resource
import signal
import struct
import subprocess
import sys
import tempfile

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
BLOCK = ROOT/'examples/hia_block_arguments'
sys.path[:0] = [str(ROOT), str(BLOCK)]
from workloads import controls
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import verify_program, execute_program
from hepta.hia_program_runtime import HIAProgramTrap

TYPES = dict(u8=ct.c_uint8, u32=ct.c_uint32, usize=ct.c_size_t, u64=ct.c_uint64, bool=ct.c_bool)
CASES = (0, 1, 127, 128, 255)
U32 = (0, 1, 2**31 - 1, 2**31, 2**32 - 1)


def need(test, message):
    if not test:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def trap(fn, args):
    child = os.fork()
    if not child:
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        signal.signal(signal.SIGILL, signal.SIG_DFL)
        signal.alarm(3)
        fn(*args)
        os._exit(81)
    _, status = os.waitpid(child, 0)
    need(os.waitstatus_to_exitcode(status) == -signal.SIGILL, 'native trap not observed')


def arguments(fn):
    kinds = tuple(p['type'] for p in fn['params'])
    if kinds == ('u8',):
        return ((i,) for i in (range(256) if fn['name'] in ('adjust','aliased_shared_mixed','composed_shared') else CASES))
    if kinds == ('usize', 'u8'):
        return product((0, 1, 3, 7), CASES)
    if kinds == ('usize','usize','u8'):
        return product((1, 4), (0, 1, 4), CASES)
    if kinds == ('u32',) and fn['name'] == 'loop_reborrow':
        return [(0,), (1,), (3,), (17,)]
    values = {'usize': (0,1,2,7), 'bool': (False, True), 'u32': U32}
    return product(*(values[t] for t in kinds))


def interpreted(core, key, args):
    try:
        result = execute_program(core, key, args)
    except HIAProgramTrap as exc:
        need(exc.code == 'bounds', 'unplanned interpreter trap')
        return 'bounds', None
    need(result['status'] == 'returned' and len(result['values']) == 1, 'unexpected scalar result')
    return 'returned', result['result']


def scalar(lib, source, candidate, exports):
    observed = []
    by_name = {fn['name']: fn for fn in source.as_dict()['functions']}
    for key in exports:
        fn = by_name[key]
        native = getattr(lib, key)
        native.argtypes = [TYPES[p['type']] for p in fn['params']]
        native.restype = TYPES[fn['returns'][0]]
        for args in arguments(fn):
            answer = interpreted(source, key, args)
            need(interpreted(candidate, key, args) == answer, 'changed Core behavior')
            if answer[0] == 'bounds':
                trap(native, args)
            else:
                need(native(*args) == answer[1], 'native result differs')
            observed.append((key, args, answer))
    return dict(cases=len(observed), traps=sum(r[2][0]=='bounds' for r in observed),
                entries=len(exports), results_sha256=digest(json.dumps(observed, separators=(',', ':')).encode()))


def buffers(lib, mode):
    fn = lib.f0
    fn.argtypes = (ct.c_void_p, ct.c_uint64) * 3
    fn.restype = ct.c_uint32
    pad = b'~'*32
    observed = []
    def call(src, before, work, code, after, third):
        buffers = [ct.create_string_buffer(pad+b+pad) for b in (src, before, work)]
        args = [x for obj, data in zip(buffers, (src, before, work), strict=True)
                for x in (ct.byref(obj, len(pad)), len(data))]
        if code is None:
            trap(fn, args)
        else:
            need(fn(*args) == code, 'typed bridge result')
            for obj, data in zip(buffers, (src, after, third), strict=True):
                need(obj.raw == pad+data+pad+b'\0', 'buffer bytes or extent')
        observed.append((src.hex(), before.hex(), work.hex(), code, after.hex(), third.hex()))

    samples = (b'', b'\xff', bytes(range(8)))
    if mode == 'read':
        for raw in samples:
            for i in (*range(len(raw)), len(raw), (1<<64)-1):
                params = struct.pack('<Q', i)
                call(raw, b'keep', params, raw[i] if i<len(raw) else None, b'keep', params)
    elif mode == 'slot':
        for raw in samples[1:]:
            call(b'', raw, bytes(8), 8, b'*'+raw[1:], struct.pack('<Q', 42))
    elif mode == 'update':
        for raw in samples:
            for i, delta, active in product((*range(len(raw)), len(raw), (1<<64)-1), CASES, (0,1)):
                params = struct.pack('<QBB', i, delta, active)
                result, after = 0, bytearray(raw)
                if active and i < len(raw):
                    result = after[i] = (raw[i] + delta) % 256
                call(params, raw, b'keep', result, bytes(after), b'keep')
        call(struct.pack('<QBB', 0, 1, 2), b'Z', b'keep', 0xffffffff, b'Z', b'keep')
    else:
        raise ValueError(mode)
    return dict(cases=len(observed), traps=sum(v[3] is None for v in observed), entries=1,
                results_sha256=digest(json.dumps(observed, separators=(',', ':')).encode()))


def run(folder, fixtures):
    manifest = (HERE/'audit.json').read_bytes()
    need(digest(manifest) == 'de912b7332fc55ccebf8a024ac3b2e1eaf5a90de3f7db8811aa4f479a7490665', 'observation differs')
    records = json.loads(manifest)['rows']
    old = {r['path']: r for r in json.loads((BLOCK/'evidence.json').read_bytes())['rows']}
    counts, trials = Counter(), []
    with tempfile.TemporaryDirectory() as temporary:
        for row in records:
            name = row['name']
            raw = (ROOT/name).read_bytes()
            need(digest(raw) == row['sha256'], 'original source mismatch')
            source = verify_program(raw) if row['kind'] == 'json' else assemble_program(raw)
            need(source.sha256 == row['core'], 'original Core mismatch')
            for p in row['products']:
                stem, key = p['stem'], p['key']
                print(stem, key, file=sys.stderr, flush=True)
                obj = (folder/(stem+'.o')).read_bytes()
                assembly = (folder/(stem+'.hepta')).read_bytes()
                need(digest(obj) == p['sha256'] and digest(assembly) == p['source'], 'producer mismatch')
                candidate = assemble_program(assembly)
                need(candidate.sha256 == p['core'], 'candidate Core mismatch')
                local = Path(temporary)/(stem+'.o')
                image = local.with_suffix('.so')
                local.write_bytes(obj)
                subprocess.run(['/usr/bin/ld','-shared','-z','noexecstack','-z','now','-o',image,local],
                               cwd=temporary, check=True, timeout=20, env={'PATH': '/usr/bin:/bin'})
                if row['profile'] == 'existing':
                    n = controls(ROOT, name, key, image, fixtures)
                    expected, = [r['cases'] for r in old[name]['outputs'] if r['key'] == key]
                    need(n == expected, 'historical case count')
                    result = dict(cases=n, traps=0)
                    counts['historical_calls'] += n
                else:
                    lib = ct.CDLL(str(image))
                    if key == 'scalar':
                        result = scalar(lib, source, candidate, p['exports'])
                        counts['new_scalar_entries'] += result['entries']
                    else:
                        result = buffers(lib, p['kind'])
                    counts['new_calls'] += result['cases']
                    counts['new_traps'] += result['traps']
                    counts[row['profile']+'_calls'] += result['cases']
                trials.append(dict(name=name, stem=stem, sha256=p['sha256'], **result))
    need(len(trials) == 53 and counts['historical_calls'] == 34157, 'product coverage')
    return dict(schema='hepta.hia.selfhost-capacity.execution.v1', audit_sha256=digest(manifest),
                driver_sha256=digest(Path(__file__).read_bytes()), trials=trials, counts=counts,
                mcp_products_executed=False, release_default_changed=False)


if __name__ == '__main__':
    print(json.dumps(run(*(Path(p).resolve(strict=True) for p in sys.argv[1:])), sort_keys=True, indent=2))
