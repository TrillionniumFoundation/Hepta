"""Audit the separate Core fixtures through the original parser and the fused assembler."""
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from corpus import asm, authoring, digest, require
from hepta.hia_program import verify_program


def compare(tools, stock, fused):
    def git(*args):
        return subprocess.check_output(['git', *args], env={**os.environ, 'GIT_OPTIONAL_LOCKS': '0'})

    head = git('rev-parse', 'HEAD').decode().strip()
    pins = dict(parse='ccffbb8013a829b0bfe30b1e4f93c63460248fcc89f6ab228a05b5504b49ae9c',
                flat='67043bc1e8da9f67e42ac0ce869f49bcdaccef3e59c1342773b93c6c17cfc674',
                elf='66425974d6e689a5d47ea09760df03566120691117dc2e3f73b9c691bd352245',
                exec='27dc09dc8d3a1e4fe10141efc8dba1d7d52974647efcf967c3f832732dcdc8b3')
    programs = {key: tools / key for key in pins}
    programs.update(stock=stock, fused=fused)
    pins.update(stock='763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60',
                fused='9a30762e5d68da1394f36a8168df5eccfe21c99413d971ea38b131bc6d918e59')

    def check():
        require(git('rev-parse', 'HEAD').decode().strip() == head and not git('status', '--porcelain'),
                'clean tree required')
        for key, path in programs.items():
            require(digest(path.read_bytes()) == pins[key], 'tool differs ' + key)

    check()
    counts, rows = Counter(), []
    with tempfile.TemporaryDirectory() as folder:
        def run(key, data):
            p = subprocess.run([programs[key]], cwd=folder, input=data, timeout=30, env={'PATH': ''}, capture_output=True)
            require(not p.stderr and p.returncode in (0, 2, 3) and bool(p.stdout) == (p.returncode == 0),
                    'invalid result ' + key)
            return p.returncode, p.stdout

        for name in git('ls-files', '-z', '--', '*.hepta').decode().split('\0')[:-1]:
            raw = Path(name).read_bytes()
            if not raw.lstrip().startswith(b'{'):
                continue
            core = verify_program(raw)
            counts['core_verified'] += 1
            row = dict(path=name, source_sha256=digest(raw), core_sha256=core.sha256)
            rows.append(row)
            try:
                normal = asm.render_assembly(core)
            except asm.HIAAssemblyRejected as e:
                require(e.code == 'E_HIA_ASSEMBLY_PROFILE', 'unexpected renderer refusal ' + name)
                row['result'] = e.code
                counts['outside_assembly_profile'] += 1
                continue
            v1, v2, _ = authoring(core, asm)
            require(normal == v1, 'assembly renderer differs')
            header, second = v1.splitlines()[:2]
            module = header.split()[-1]
            profile = 'exec' if module == 'selfhost_exec' else (
                'elf' if module == 'selfhost_elf' or second.startswith('exports(') else 'flat')
            status, wire = run('parse', v1.encode())
            require(status == 0 and verify_program(wire).canonical_bytes == core.canonical_bytes, 'reparse ' + name)
            result = run(profile, wire)
            require(result == run('stock', v1.encode()) == run('fused', v1.encode()) == run('fused', v2.encode()),
                    'native products differ ' + name)
            outcome = 'refused' if result[0] else 'identical'
            counts[outcome] += 1
            row.update(result=outcome, profile=profile, wire_sha256=digest(wire), exit=result[0],
                       bytes=len(result[1]), product_sha256=digest(result[1]) if result[1] else None)
    check()
    return dict(head=head, counts=counts, pins=pins, outputs_executed=False,
                driver_sha256=digest(Path(__file__).read_bytes()),
                records_sha256=digest(json.dumps(rows, sort_keys=True, separators=(',', ':')).encode()),
                outside_profile=[r['path'] for r in rows if r['result'] == 'E_HIA_ASSEMBLY_PROFILE'])


if __name__ == '__main__':
    print(json.dumps(compare(*(Path(p).resolve(strict=True) for p in sys.argv[1:])), sort_keys=True, indent=2))
