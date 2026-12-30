# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Cross-check new HIA sources independently from the pinned 502-source ledger."""
import argparse
import json
from pathlib import Path
import runpy
import re
import struct
import sys

LATEST="157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('branch', 'root', 'assembler', 'base', 'latest'):
        cli.add_argument('--'+name, type=Path, required=True)
    args = cli.parse_args()
    exp=args.branch/"experiments"
    sys.path.insert(0,str(exp/"hia_inprocess_build"))
    from variation import SELF, BASE, checked, digest, require
    checked(args.latest, LATEST)
    checked(args.assembler, SELF)
    checked(args.base, BASE)
    nom = exp/'hia_complete_nominal'
    alloc = exp/'hia_x64_allocator'
    checked(alloc/'limits.py', 'f44e1ad2bca8dc41041061dc075e94f9d4421b20d329438b5b9df031eb6d0c26')
    checked(nom/'batch.py', 'd1221d938e052f1f4a4839f2b892c7889fd50fd2f1333008236ea5351cb83b72')
    helpers = runpy.run_path(str(nom/'batch.py'))
    sys.path[:0] = [str(args.root),str(alloc)]
    from limits import limited
    from hepta.hia_agent_assembly import assemble_program
    shorten = helpers['load_shorten'](exp/'hia_v2_corpus/replay.py')
    pairs = checked(nom/'native-pairs.jsonl', helpers['PAIRS'])
    inv = checked(exp/'hia_x64_additional/products.json', helpers['INVENTORY'])
    seen = {row['path']:row['v1_sha256'] for row in map(json.loads, pairs.splitlines())}
    seen.update({row['path']:row['source_sha256'] for row in json.loads(inv)['products']})
    require(len(seen) == 502, 'wrong original inventory')
    for name, pin in seen.items():
        checked(args.branch/name,pin)
    extra = []
    exports = 0
    for path in sorted(args.branch.rglob('*.hepta')):
        name = path.relative_to(args.branch).as_posix()
        if name in seen:
            continue
        raw = path.read_bytes()
        bodies = [raw]
        if raw.startswith(b'hia-asm.v1 '):
            bodies.append(shorten(raw)[0])
        header = b''
        if name == 'experiments/hia_mobile_native/scan.hepta':
            header = b'HBE1'+struct.pack('<I',65535)+b'exports(both)\n'
        if path.parent in (exp/'hia_portable_buffer',exp/'hia_portable_mutable',
                           exp/'hia_portable_sdk_corpus',exp/'hia_mobile_app'):
            # These units deliberately omit exports in the supplied text. This
            # task requests the sole function with an explicit 65,535-byte cap.
            symbol,=re.findall(rb'^fn ([A-Za-z_][A-Za-z0-9_]*)\(',raw,re.M)
            require(b'\nexports(' not in raw and b':readbuf' in raw, name)
            header=b'HBE1'+struct.pack('<I',65535)+b'exports('+symbol+b')\n'
        exports+=int(bool(header))
        outputs = set()
        for text in bodies:
            core = assemble_program(text).canonical_bytes
            for tool in (args.assembler, args.base, args.latest):
                r = limited(tool, header+text, build=True, mib=128)
                require(r.returncode == 0 and r.stdout and not r.stderr, (name,r.returncode))
                outputs.add((digest(core), digest(r.stdout),len(r.stdout)))
        require(len(outputs) == 1, 'different output '+name)
        core, obj, size = outputs.pop()
        extra.append(dict(path=name, source=digest(raw), header=header.hex(), spellings=len(bodies),
                          core=core, output=obj, output_bytes=size))
    print(json.dumps(dict(latest=LATEST,explicit_buffer_requests=exports,
                          additional_emissions=3*sum(r["spellings"] for r in extra),
                          baseline_files=len(seen), additional_files=len(extra),
                          branch_files=len(seen)+len(extra), seed=SELF, previous=BASE,
                          additional=extra), indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
