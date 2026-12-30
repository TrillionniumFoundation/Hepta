"""Verify a standalone Linux x86-64 assembler without executing sample outputs."""
import argparse
import ast
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
MIB = 1 << 20
APP = '8930a1e604d9833e3b89a96c3ef670921cfa15920b49d406ae609351e6a5eaf1'
COMPILER = 'e154b06b5d39d833f5160de7f08c1b6c94e40cbcfffb6bf0d9115260ae8aae77'
NORMALIZER = '0d7f79182d48a6a4946c130f40c2fe47643c652445356103763bcc154b8fbf87'
PRODUCTS = '217ffe03baba064230eb77ba929d0d08ca6fd359229354aed96868f2bc82a5a5'
SOURCES = 'c9a7c0a79850cb7f7bcc1b9bc7b070844f73494db8fac0bf2d7b4e3024139d84'
HBR = {
    'mcp_input_diagnostic': 'c8d0c11826619d9d34ecd047aea86e68eadfcb437a8a3d266bf34d0aa3e12bd2',
    'mcp_service_setup': 'c2c7dc196fda0af44159c0331087d3f5acbf6a8913773a1d58b66d023a77b1b8',
    'mcp_sdk_request': '82d0f66ecb2bf7b485b9fb55e16b47b4a1e8318d9c77765a5624f264fc771c54',
}


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def digest(data):
    return sha256(data).hexdigest()


def pinned(path, expected):
    data = path.read_bytes()
    require(digest(data) == expected, 'identity mismatch for ' + str(path))
    return data


def hbe(names, maximum=MIB):
    return b'HBE1' + struct.pack('<I', maximum) + b'exports(' + names + b')\n'


def load_shorten(path):
    from hepta.hia_agent_assembly import _BLOCK, _FUNCTION
    raw = pinned(path, '1261e161d6e3305abfa89d9eeb09c32110b08fedce10c0dcbac6f3c1e5002910')
    fn, = [n for n in ast.parse(raw).body if isinstance(n, ast.FunctionDef) and n.name == 'shorten']
    env = dict(Counter=Counter, re=re, _BLOCK=_BLOCK, _FUNCTION=_FUNCTION)
    exec(compile(ast.Module(body=[fn], type_ignores=[]), str(path), 'exec'), env)
    return env['shorten']


def vm(program, packet, capacity):
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    machine = _Machine(program, 2_000_000, 1 << 20, None, 64)
    roots = [_Owner(-1, bytearray(packet)), _Owner(-2, bytearray(capacity)), _Owner(-3, bytearray(2048))]
    args = [_View(r, i > 0) for i, r in enumerate(roots)]
    result, = machine.invoke(machine.functions['f0'], args)
    require(roots[0].data == packet, 'input changed')
    return result, bytes(roots[1].data[:result]) if result <= capacity else b''


def readback(build, allocator):
    from hepta.hia_agent_assembly import assemble_program
    pinned(allocator / 'check_link.py', 'c496a036697d98c9a258ac78171a2997eb2edb58a146ed08fd6dfa7d2884f74e')
    from check_link import parts, verify
    for line in pinned(HERE / 'sources.sha256', SOURCES).decode().splitlines():
        expected, name = line.split()
        pinned(build / name, expected)
    for line in pinned(HERE / 'products.sha256', PRODUCTS).decode().splitlines():
        expected, name = line.split()
        for gen in ['g1', 'g2', 'g3']:
            pinned(build / gen / name, expected)
    directory = build / 'g3'
    app = pinned(directory / 'hia-assemble', APP)
    files = ['start', 'prefix', 'normalize', 'shared']
    objects = [(directory / (name + '.o')).read_bytes() for name in files]
    require(verify(objects, app) == 3, 'expected three resolved calls')
    code, definitions, calls = parts(objects[0])
    require(definitions == {'hia_probe': 0} and calls == [
        (224, 'hia_prefix'), (284, 'hia_normalize'), (373, 'hia_emit')], 'wrong entry calls')
    for i, name in enumerate(files[1:], 1):
        body, definitions, fixes = parts(objects[i])
        require(body == (directory / (name + '.raw')).read_bytes() and
                definitions == {calls[i-1][1]: 0} and not fixes, 'incorrect flat image binding')
    for name, expected in [('emit', COMPILER), ('normalize', NORMALIZER)]:
        raw = pinned(build / 'reference' / name, expected)
        plain = directory / ('shared.raw' if name == 'emit' else 'normalize.raw')
        require(raw[542:] == plain.read_bytes(), 'CLI/kernel text mismatch')
    packer = assemble_program((build / 'pack.hepta').read_bytes())
    for i in (0, 1):
        packet = b'HIAXKL01' + struct.pack('<Q', i)
        if i:
            packet += (directory / 'prefix.raw').read_bytes()
        n, got = vm(packer, packet, len(packet) + 2048)
        require(n == len(objects[i]) and got == objects[i], 'independent Core object mismatch')
    # No changed image is executed. Check that the independent readback notices
    # one altered rel32 displacement for each of the three static calls.
    for offset, name in calls:
        changed = bytearray(app)
        changed[256+offset] ^= 1
        try:
            verify(objects, changed)
        except ValueError:
            continue
        raise RuntimeError('missed changed call to ' + name)
    return {'startup_bytes': len(code), 'entry_calls': calls, 'standalone_bytes': len(app),
            'changed_calls_detected': len(calls),
            'generations': 3, 'independently_interpreted_objects': files[:2]}


def replay(root, build, allocator, shorten_file):
    from hepta.hia_agent_assembly import assemble_program
    report = readback(build, allocator)
    pinned(allocator / 'limits.py', 'f44e1ad2bca8dc41041061dc075e94f9d4421b20d329438b5b9df031eb6d0c26')
    from limits import limited
    shorten = load_shorten(shorten_file)
    app = build / 'g3/hia-assemble'
    norm, emit = build / 'reference/normalize', build / 'reference/emit'
    prefix = assemble_program((build / 'prefix.hepta').read_bytes())
    comparisons, failures = [], []

    def invoke(path, packet):
        r = limited(path, packet, build=True, mib=128)
        require(r.returncode in (0, 2, 3) and not r.stderr and bool(r.stdout) == (r.returncode == 0),
                f'invalid tool result {path.name} {r.returncode}')
        return r.returncode, r.stdout

    def compare(name, body, header=b'', expected=0):
        # Reference order is the old CLI: normalize the text, then prepend the
        # caller-selected envelope to the normalized bytes, then emit.
        code, data = invoke(norm, body)
        if code == 0:
            code, data = invoke(emit, header + data)
        result = invoke(app, header + body)
        require(result == (code, data) and code == expected, f'differential failure {name}: {code}/{result[0]}')
        comparisons.append(dict(name=name, input_sha256=digest(header + body), status=code,
                                output_bytes=len(data), output_sha256=digest(data)))
        return data

    def pair(label, raw, header=b'', expected=None):
        short, _ = shorten(raw)
        a = compare(label + '-v1', raw, header)
        b = compare(label + '-v2', short, header)
        require(a == b and (expected is None or digest(a) == expected), 'pair mismatch: ' + label)

    sample = (root / 'experiments/hia_portable_assembly/example.hepta').read_bytes()
    portable = (root / 'experiments/hia_arm64_scalar_assembly/portable-v2.hepta').read_bytes()
    entry = b'hia_portable_u8_added'
    exports = hbe(entry)
    require(vm(prefix, exports + portable, 256) == (len(exports), exports), 'bad HBE1 prefix')
    require(vm(prefix, b'HBR1' + sample, 4) == (4, b'HBR1'), 'bad HBR1 prefix')
    require(vm(prefix, sample, 4) == (0, b''), 'unexpected prefix')
    require(vm(prefix, exports + portable, len(exports)-1) == (0xfffffffe, b''), 'prefix limit')
    for name in ('pack', 'prefix'):
        pair(name, (build / (name + '.hepta')).read_bytes(),
             expected=digest((build / 'g3' / ('pack' if name == 'pack' else 'prefix.raw')).read_bytes()))
    pair('rebuild-compiler', (build / 'shared.hepta').read_bytes(), expected=COMPILER)
    pair('bytesum', (root / 'examples/hia_bootstrap/bytesum.hepta').read_bytes())
    pair('scan', (root / 'benchmarks/hia_source_scan/scan.hepta').read_bytes(),
         hbe(b'count_lf,count_starts'), 'b54fdd8edbfdbab5d145f6bc76bddee93b69345fab338c98a89b23aa6486b824')
    for name, pin in HBR.items():
        pair(name, (root / 'examples/hia_bootstrap' / (name + '.hepta')).read_bytes(), b'HBR1', pin)
    standalone = compare('source-exports', sample)
    require(compare('crlf', sample.replace(b'\n', b'\r\n')) == standalone, 'line endings')
    exported = compare('hbe-scalar', portable, exports)
    compare('hbe-minimum-extent', portable, hbe(entry, 1))
    # The new command limits the entire wire packet before normalization.
    # The old shell command passes the header separately after normalization.
    lines, last = divmod(MIB-len(portable)-len(exports), 16384)
    padded = portable + (b' '*16383 + b'\n')*lines + b' '*(last-1) + b'\n'
    require(len(exports+padded) == MIB and
            compare('hbe-exact-1MiB', padded, exports) == exported, 'framed limit')
    longer = padded + b' '
    code, normal = invoke(norm, longer)
    require(code == 0 and invoke(emit, exports+normal) == (0, exported) and
            invoke(app, exports+longer) == (3, b''), 'expected pre-normalization size limit')
    framing = dict(input_bytes=len(exports+longer), input_sha256=digest(exports+longer),
                   split_status=0, split_bytes=len(exported), standalone_status=3, standalone_bytes=0)
    v1 = invoke(norm, sample)[1]
    v1_max = v1 + b' ' * (MIB-len(v1))
    require(compare('exact-1MiB', v1_max) == standalone, 'exact fit')
    compare('over-1MiB', v1_max+b' ', expected=3)
    compare('long-v2-line', sample + b'#' + b'x'*17000 + b'\n', expected=3)
    names = [f'p{i:03d}'+'x'*13 for i in range(128)]
    args = ','.join(n+':u8' for n in names)
    large = ('hia-asm.v2 hepta.hia.program.v8 pad\n' + ''.join(
        f'fn g{j:03d}({args}) -> (u8) effects() entry(e)\nblock e(*)\nret({names[-1]})\nend\n'
        for j in range(200))).encode()
    require(len(large) < MIB < len(large.replace(b'(*)', b'('+args.encode()+b')')),
            'expanding each entry block should exceed the normalization budget')
    compare('normalization-overflow', large, expected=3)
    compare('invalid-utf8', sample + b'\xff', expected=2)
    compare('unknown-version', sample.replace(b'program.v8', b'program.v0'), expected=2)
    compare('unknown-op', sample.replace(b'int.add.wrap', b'missing'), expected=2)
    compare('duplicate-exports', sample, exports, 2)
    compare('nested-envelope', exports+portable, exports, 2)
    compare('bounded-declared-elf', sample, b'HBR1', 2)
    for name, wire in [
        ('empty', b''), ('prefix-only', b'HBR1'), ('truncated', b'HBE1\x80'),
        ('unknown-tag', b'HBX1'+sample), ('zero-extent', hbe(entry, 0)+portable),
        ('large-extent', hbe(entry, MIB+1)+portable), ('empty-exports', hbe(b'')+portable),
        ('digit-first', hbe(b'0name')+portable), ('long-name', hbe(b'x'*129)+portable),
        ('too-many', hbe(b','.join([b'x']*129))+portable), ('comma', hbe(b'x,')+portable),
        ('missing-lf', exports[:-1]+portable), ('no-body', exports)]:
        require(invoke(app, wire) == (2, b''), 'accepted ' + name)
        require(vm(prefix, wire, MIB) == (0xffffffff, b''), 'splitter did not refuse ' + name)
        failures.append(name)
    for name, packet in [('wrong-mode', b'HIAXKL01'+struct.pack('<Q', 4)),
                         ('short-kernel', b'HIAXKL01'+struct.pack('<Q', 1)+b'\x00'*8),
                         ('trailing', b'HIAXKL01'+bytes(9))]:
        require(invoke(build / 'g3/pack', packet) == (2, b''), 'accepted ' + name)
        failures.append(name)
    # Keep the seccomp filters, timeouts and limits of the common runner.
    runner = subprocess.run

    def extra_argument(args, **kw):
        return runner(args + ['extra'], **kw)

    with patch.object(subprocess, 'run', extra_argument):
        r = limited(app, sample, build=True, mib=128)
    require((r.returncode, r.stdout, r.stderr) == (64, b'', b''), 'expected argc check')
    return dict(report, compiler_sha256=COMPILER, pipeline_sha256=APP, compared=comparisons,
                paired_inputs=8, rejection_controls=failures, extra_argument_status=64,
                pre_normalization_limit=framing, sample_products_executed=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('root', 'build', 'allocator', 'shorten'):
        parser.add_argument('--' + key, type=Path, required=True)
    opts = parser.parse_args()
    root, allocator = opts.root.resolve(), opts.allocator.resolve()
    sys.path[:0] = [str(root), str(allocator)]
    with patch.dict(os.environ, {}, clear=True):
        report = replay(root, opts.build.resolve(), allocator, opts.shorten.resolve())
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
