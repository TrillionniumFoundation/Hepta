"""Produce a v2 authoring view only after a checked, byte-identical Core round trip."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

def authoring(core, asm):
    text = asm.render_assembly(core)
    rows = text.splitlines()
    rows[0] = rows[0].replace('hia-asm.v1 ', 'hia-asm.v2 ', 1)
    counts = Counter()
    entry = None
    for i, row in enumerate(rows):
        if row.startswith("fn "):
            fn = asm._FUNCTION.fullmatch(row)
            entry = (fn[5], fn[2])
        elif row.startswith("block "):
            block = asm._BLOCK.fullmatch(row)
            if entry == (block[1],block[2]) and block[2]:
                rows[i] = f'block {block[1]}(*)'
                counts['entry'] += 1
        elif match := re.fullmatch(r'(  [^=]+ = const)\(\) \{"value":(-?[0-9]+|true|false|null)\}',row):
            rows[i] = f'{match[1]} {match[2]}'
            counts['const'] += 1
        elif match := re.fullmatch(r'(  [^=]+ = call)\(([^()]*)\) \{"function":"([A-Za-z_0-9]+)"\}',row):
            rows[i] = f'{match[1]} {match[3]}({match[2]})'
            counts['call'] += 1
    source = '\n'.join(rows)+'\n'
    rebuilt = asm.assemble_program(source)
    if rebuilt.canonical_bytes != core.canonical_bytes:
        raise ValueError('authoring view changed canonical Core')
    return text, source, counts

def git(root,*args):
    return subprocess.check_output(['git','-C',root,*args])

def run(root, single):
    from hepta import hia_agent_assembly as asm
    from hepta.hia_program import verify_program, HIAProgramRejected
    if single:
        core = asm.assemble_program(single.read_bytes())
        print(authoring(core, asm)[1], end='')
        return
    head = git(root,'rev-parse','HEAD').decode().strip()
    if git(root,'status','--porcelain'):
        raise ValueError('clean source required')
    names = git(root,'ls-files','-z','--','*.hepta').decode().split('\0')[:-1]
    sizes, forms, results = Counter(), Counter(), Counter()
    excluded = {}
    ordered = sha256()
    for name in names:
        raw = (root/name).read_bytes()
        is_json = raw.lstrip().startswith(b'{')
        kind = 'json' if is_json else 'assembly'
        try:
            core = verify_program(raw) if is_json else asm.assemble_program(raw)
        except (asm.HIAAssemblyRejected, HIAProgramRejected) as err:
            results[kind+'_refused'] += 1
            excluded[name] = dict(stage='admission', code=err.code)
            continue
        results[kind+'_accepted'] += 1
        ordered.update(name.encode()+b'\0'+sha256(core.canonical_bytes).digest())
        if is_json:
            continue
        try:
            normal, short, counts = authoring(core, asm)
        except asm.HIAAssemblyRejected as err:
            results['representation_refused'] += 1
            excluded[name] = dict(stage='representation', code=err.code)
            continue
        results['assembly_round_trip'] += 1
        forms.update(counts)
        sizes.update(v1=len(normal.encode()), v2=len(short.encode()))
        ordered.update(sha256(normal.encode()).digest()+sha256(short.encode()).digest())
    if git(root,'status','--porcelain') or git(root,'rev-parse','HEAD').decode().strip() != head:
        raise ValueError('source changed')
    print(json.dumps(dict(head=head, files=len(names), results=results, accepted_assembly_bytes=sizes,
          authoring_forms=forms, exceptions=excluded, ordered_sha256=ordered.hexdigest(),
          scope='Hosted admission only. JSON inputs do not enter the assembly rendering comparison.'),
          indent=2,sort_keys=True))

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('--show',type=Path,help='print a reviewed assembly input as v2, without comments')
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    sys.path.insert(0,str(root))
    run(root,args.show)
