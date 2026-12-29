"""Check the fused budgeted source, all native products and v2 controls."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / 'experiments/hia_agent_audit')]
from authoring import authoring
from hepta import hia_agent_assembly as asm


def digest(value):
    return sha256(value).hexdigest()


def require(test, reason):
    if not test:
        raise ValueError(reason)


def compare(folder):
    pins = (HERE / 'input.sha256').read_bytes()
    require(digest(pins) == 'f5cb320de85714e9bc8fe0dbe8cedfe6c0eab2e9ec71bdf6f303fd6c236de33f', 'manifest')
    base = ROOT / 'examples/hia_bootstrap'
    wide = ROOT / 'experiments/hia_wide_direct'
    inputs = {s: h for h, s in (line.split() for line in pins.decode().splitlines())}
    outputs = dict(restore='0254343616c1cdf2ceb6e33bfdd2c8e92df8406d87fd07ec2d5e2987a192eedd',
                   selector='bd02cb0de4024846b51bfa5511a068c7742fe7317c3511ccf3279a49711dd815',
                   second='34c20c3745ac26b636b7bebbee3e528009af1b8a3736f6595298d5a7c2837c7c')
    outputs.update({'first': outputs['second'], 'third': outputs['second'], 'reauthor': outputs['restore'],
                    'recovered': inputs['hia-as'], 'B3.flat': 'b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96',
                    'wide.hepta': '8f5109b9d053b201ac62a9d44ee0096564b242d9d1cf4801a2ae054741fb760c'})

    def check():
        for name, expected in {**inputs, **outputs}.items():
            require(digest((folder / name).read_bytes()) == expected, name)
        for src in (base / 'selfhost.hepta', wide / 'native.list', wide / 'bounded.hepta',
                    wide / 'selector.hepta', HERE / 'entry.hia.inc', HERE / 'restore.hepta'):
            require(digest(src.read_bytes()) == inputs[src.name], src.name)

    check()
    src = (folder / 'wide.hepta').read_bytes()
    source = asm.assemble_program(src)
    functions = source.as_dict()['functions']
    backend = (wide / 'bounded.hepta').read_bytes().split(b'\n', 1)[1]
    expected = backend.replace(b'13402800451997335345', b'13402765267625246513').replace(
        b'3458765309480017920', b'1152922300266323968')
    require((folder / 'backend.inc').read_bytes() == expected and len(backend) == len(expected)
            and src == b''.join((folder / name).read_bytes() for name in
                                ['entry.hia.inc', 'expand.hia.inc', 'backend.inc', 'frontend.inc']),
            'unexpected compiler body')
    products = []
    counts = Counter()
    with tempfile.TemporaryDirectory() as work:
        def run(tool, data, code=0):
            p = subprocess.run([folder / tool], cwd=work, input=data, env={'PATH': ''}, capture_output=True, timeout=30)
            require(not p.stderr and p.returncode == code and bool(p.stdout) == (code == 0),
                    'unexpected result ' + tool + ' ' + digest(data))
            return p.stdout

        v2_self = authoring(source, asm)[1].encode()
        require(run('second', v2_self) == (folder / 'second').read_bytes(), 'compact v2 self-compilation')
        run('second', b'HBR1' + src, 2)
        run('second', b'HBR1' + v2_self, 2)
        for line in (wide / 'native.list').read_text().splitlines():
            name, profile, sha, flat, obj = line.split()
            raw = (base / (name + '.hepta')).read_bytes()
            require(digest(raw) == sha and profile in ('HBR1', 'ordinary'), name)
            special = profile == 'HBR1'
            for mode, ext, product in [('f', '.raw', flat), ('o', '.o', obj)]:
                request = run('selector', mode.encode() + raw)
                compact = authoring(asm.assemble_program(request), asm)[1].encode()
                expected = (folder / (name + ext)).read_bytes()
                require(digest(expected) == product, name + ext)
                if special:
                    run('second', request, 2)
                    run('second', compact, 2)
                    run('second', b'HBR1' + compact, 2)
                    tagged = run('selector', mode.upper().encode() + raw)
                    require(tagged == b'HBR1' + request, 'selector tag differs')
                    require(run('second', tagged) == expected, 'HBR1 bytes differ')
                else:
                    require(run('second', request) == run('second', compact) == expected, 'ordinary bytes differ')
                counts[profile + ext] += 1
                products.append((name, mode, profile, sha, digest(compact), product, len(expected)))
            if len(products) % 20 == 0:
                print(len(products), file=sys.stderr, flush=True)
    check()
    require(counts == {'ordinary.raw': 59, 'ordinary.o': 59, 'HBR1.raw': 3, 'HBR1.o': 3}, 'coverage')
    return dict(schema='hepta.hia.selfhost-capacity.wide.v1', source_core_sha256=source.sha256,
                functions=len(functions), blocks=sum(len(fn['blocks']) for fn in functions),
                operations=sum(len(b['ops']) for fn in functions for b in fn['blocks']),
                inputs=inputs, outputs=outputs, compact_v2_self_sha256=digest(v2_self),
                matched=counts, untagged_v2_recursive_refusals=6, tagged_v2_recursive_refusals=6,
                records_sha256=digest(json.dumps(products, separators=(',', ':')).encode()),
                mcp_outputs_executed=False, candidate_cold_qualified=False, release_default_changed=False,
                driver_sha256=digest(Path(__file__).read_bytes()), replay_sha256=digest((HERE/'replay.sh').read_bytes()))


if __name__ == '__main__':
    print(json.dumps(compare(Path(sys.argv[1]).resolve(strict=True)), indent=2, sort_keys=True))
