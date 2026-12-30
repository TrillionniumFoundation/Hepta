"""Request actual objects over stdio and cross-check against the reviewed CLI."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from propose import candidate
BUNDLE = '2698a8d65ea697d3fc91d971186167b6420c71d697f899504c23808ea1eb6b64'
BASE = {'scan': 'b54fdd8edbfdbab5d145f6bc76bddee93b69345fab338c98a89b23aa6486b824',
        'scan_word': '2549b3af62ff083179c3b3b9e73819df80ed81f2a25c2386d3925f764ca13fd8',
        'scan_batch': 'e74254dd29fd717e238c5bad8bf320cf10f0b6ce39ecb04c69332f09800e4db0'}


def check(ok):
    if not ok:
        raise ValueError("artifact mismatch")


def digest(data):
    return sha256(data).hexdigest()


def main():
    p = ArgumentParser()
    for name in ('hepta', 'rpc', 'server', 'cli', 'out'):
        p.add_argument('--'+name, required=True, type=Path)
    p.add_argument('--server-sha256', required=True)
    a = p.parse_args()
    out = a.out.resolve()
    out.mkdir(mode=0o700)
    server = a.server.resolve(strict=True)
    check(digest(server.read_bytes()) == a.server_sha256)
    sys.path.insert(1, str(a.hepta.resolve()))
    sys.path.insert(1, str(a.rpc.resolve()))
    from tools.hia_agent_native_transport import MCPStdio
    from receive import assemble_bytes
    sources = {k: (a.hepta/'benchmarks/hia_source_scan'/(k+'.hepta')).read_text() for k in BASE}
    sources.update({f'p{n}': candidate(n) for n in [1, 2, 4, 8]})
    rows = {}
    with MCPStdio([str(server)], cwd=out, env={'PATH': ''}, timeout=120) as c:
        check({t['name'] for t in c.list_tools()} == {'hia_inventory_'+s for s in ('describe', 'assemble', 'read')})
        info = c.rpc("tools/call", {"name": "hia_inventory_describe", "arguments": {}})
        check(info['structuredContent']['toolchain_sha256'] == BUNDLE)
        for name, source in sources.items():
            cap = 1048576 if name in BASE else 65535
            exports = ['count_lf', 'count_starts'] if name in BASE else ['both']
            request = dict(mode='exports', source=source, max_bytes_per_buffer=cap, exports=exports)
            data, _ = assemble_bytes(c.rpc, request, BUNDLE)
            res = subprocess.run([a.cli.resolve(), 'exports', str(cap), ','.join(exports)],
                                 input=source.encode(), stdout=subprocess.PIPE, timeout=90, check=True)
            check(res.stdout == data and (name not in BASE or BASE[name] == digest(data)))
            rows[name] = dict(source_sha256=digest(source.encode()), object_sha256=digest(data),
                              size=len(data), limit=cap, exports=exports)
            (out/(name+'.hepta')).write_text(source)
            (out/(name+'.o')).write_bytes(data)
        check(not c.stderr())
    check(c.process.returncode == 0 and digest(server.read_bytes()) == a.server_sha256)
    report = dict(toolchain_sha256=BUNDLE, requests=c.counter, artifacts=rows)
    pin = HERE/'objects.json'
    if pin.exists():
        check(json.loads(pin.read_bytes()) == report)
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
