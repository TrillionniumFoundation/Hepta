"""Measure direct acceptance, then separately replay pinned plans on admitted Core."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
BLOCK = ROOT/'examples/hia_block_arguments'
sys.path[:0] = [str(HERE), str(ROOT), str(BLOCK), str(ROOT/'experiments/hia_agent_audit')]
from authoring import authoring
from hepta import hia_agent_assembly as asm
from hepta.hia_program import verify_program
from hepta.hia_program_native import inspect_object_symbols, IMPORTS
from recipes import prepare, need
from tools.hia_selfhost_loans import loan_refusals
from tools.hia_selfhost_returned_loans import refusals
from tools.hia_selfhost_tailcalls import tail_refusals


def digest(data):
    return sha256(data).hexdigest()


def audit(base, wide, pipeline, out):
    def git(*args):
        return subprocess.check_output(['git', *args], env={**os.environ, 'GIT_OPTIONAL_LOCKS': '0'}).decode().strip()

    head = git('rev-parse','HEAD')
    original = json.loads((HERE.parent/'corpus.json').read_bytes())
    manifest = ROOT/'experiments/hia_wide_direct/native.list'
    inputs = {
        HERE/'plans.json': 'd717bc43a2cdc2df2f46c9da2a52da17cc41fda31ec5b9c28d8c17c9b6b2c1f2',
        HERE.parent/'corpus.json': 'bad7e44b6ce0015e7eba088e28a1cd01211d3dc6229c4861f7beb0b6d466c3d4',
        HERE.parent/'json.json': '7dbac030ec6bf508fc6830992b2cf0b3512596b35c731d33dafe3cf61662af8b',
        BLOCK/'plans.json': '9998b05424a5874d1a79697f1be0af821c2f9fd09c21bf0f08e9c6e20f7d902a',
        BLOCK/'evidence.json': 'b5df60316cc7d0a87c43ee68f90029b645207e0daf0809f2a21bccd172e547fd',
        base: '9a30762e5d68da1394f36a8168df5eccfe21c99413d971ea38b131bc6d918e59',
        wide/'second': '34c20c3745ac26b636b7bebbee3e528009af1b8a3736f6595298d5a7c2837c7c',
        wide/'backend.inc': 'a9796d726954295af7f5e68325c22e013777626daec4ad7af21b7843b7c70d1c',
        manifest: 'f8cf254f984ac241abe9e12f7c1121a51418eccd9416b1f2c7aeb923b28497d0',
    }
    prior = json.loads((HERE.parent/'json.json').read_bytes())
    for key in ('parse', 'flat', 'elf'):
        inputs[pipeline/key] = prior['pins'][key]

    def checks():
        need(git('rev-parse','HEAD') == head and not git('status','--porcelain'), 'clean checkout required')
        for p, expected in inputs.items():
            need(digest(p.read_bytes()) == expected, 'input changed ' + p.name)

    checks()
    need(not any(out.is_relative_to(p) for p in (ROOT, HERE, base.parent, wide, pipeline)),
         'use an external output')
    out.mkdir(mode=0o700)
    def call(tool, data, code=0):
        p = subprocess.run([tool], input=data, capture_output=True, env={'PATH': ''}, cwd=out, timeout=30)
        need(not p.stderr and p.returncode == code and bool(p.stdout) == (code == 0),
             'unexpected result ' + tool.name + ' ' + digest(data))
        return p.stdout

    second = wide/'second'
    probe = out/'observe'
    hook = (HERE/'diagnose.hia.inc').read_bytes() + (wide/'backend.inc').read_bytes()
    need(digest(hook) == '555398a6e069fc1a6afb9df2ac998190c3b42bee0bd98f083f704f4e69be18b7', 'observation entry')
    machine = call(second, hook)
    need(digest(machine) == '0349e4fb82eb907b40aae87464927f52ccbcac02440134f54ab1a27aff4c1666', 'probe')
    probe.write_bytes(machine)
    probe.chmod(0o500)
    records = json.loads((HERE/'plans.json').read_bytes())
    refused = {r['path'] for r in original['differences'] if r['outcome'] == 'both_refused'}
    need({p['name'] for p in records if p['kind'] == 'assembly'} == refused and len(refused) == 26
         and len({p['name'] for p in records}) == len(records) == len(refused) + prior['counts']['refused'],
         'input coverage')
    known = {line.split()[0]: line.split()[1:] for line in manifest.read_text().splitlines()}
    counts = Counter()
    for i, row in enumerate(records):
        path = Path(row['name'])
        raw = path.read_bytes()
        print(i, path.name, file=sys.stderr, flush=True)
        is_json = row['kind'] == 'json'
        need(digest(raw) == row['sha256'] and raw.lstrip().startswith(b'{') == is_json, 'source')
        core = verify_program(raw) if is_json else asm.assemble_program(raw)
        need(core.sha256 == row['core'], 'source Core')
        v1, v2, _ = authoring(core, asm)
        source = v1.encode() if is_json else raw
        accepted = row['profile'] == 'wide'
        call(base, source, 2)
        original_output = call(second, source, 0 if accepted else 2)
        need(call(second, v2.encode(), 0 if accepted else 2) == original_output, 'v2 disagreement')
        fields = struct.unpack('<13Q', call(probe, v1.encode()))
        need(fields[5] == row['error'] and fields[-1] == (len(original_output) if accepted else 0xffffffff),
             'compiler diagnostic ' + str(fields))
        row.update(original_exit=0 if accepted else 2, v1_cursor=fields[0], products=[])
        counts[row['kind'] + ('_accepted' if accepted else '_refused')] += 1
        if row['profile'] in ('wide','HBR1'):
            need(not is_json, 'raw assembly only')
            mode, source_pin, flat_pin, _ = known[path.stem]
            need(source_pin == digest(raw) and (mode == 'ordinary') == accepted, 'profile mismatch')
            if not accepted:
                call(base, b'HBR1' + raw, 2)
            data = original_output if accepted else call(second, b'HBR1' + raw)
            need(digest(data) == flat_pin, 'historical flat bytes')
            row.update(flat_sha256=flat_pin, flat_bytes=len(data))
            counts['ordinary_flat' if accepted else 'explicit_HBR1'] += 1
            continue
        for kind, key, data, old, detail in prepare(row, core):
            if 'flat' in detail:
                flat, pin = detail.pop('flat')
                code = call(second, flat)
                need(digest(code) == pin and code == call(pipeline/'flat', call(pipeline/'parse', flat)), 'block plan')
                detail['flat_sha256'] = pin
            planned = asm.assemble_program(data)
            wire = call(pipeline/'parse', data)
            need(verify_program(wire).canonical_bytes == planned.canonical_bytes, 'different Core')
            product = call(second, data)
            need(product == call(base, data) == call(pipeline/'elf', wire), 'object bytes differ')
            if old:
                need(old['source'] == digest(data) and old['wire'] == digest(wire)
                     and old['object_sha256'] == digest(product), 'historical evidence')
            exports = sorted(planned.as_dict()['exports'] if key == 'scalar' else ['f0'])
            table = inspect_object_symbols(product, 'ELF64', 62)
            need(table['defined'] == set(exports) and table['undefined'] <= IMPORTS, 'symbol contract')
            stem = str(i) + '-' + str(len(row['products']))
            (out/(stem + '.o')).write_bytes(product)
            (out/(stem + '.hepta')).write_bytes(data)
            row['products'].append(dict(stem=stem, key=key, kind=kind, exports=exports, source=digest(data),
                                        core=planned.sha256, wire=digest(wire), sha256=digest(product),
                                        size=len(product), **detail))
            counts['replayed_objects' if old else 'new_objects'] += 1
        counts['historical_sources' if row['profile'] == 'existing' else 'new_sources'] += 1
    # Unmodified negative examples remain refused by both compilers.
    negative = {**loan_refusals(), **{k:r[0] for k,r in tail_refusals().items()},
                **{r['id']: r['source'].encode() for r in refusals()}}
    need(len(negative) == 61, 'negative coverage')
    for data in negative.values():
        call(base, data, 2)
        call(second, data, 2)
    checks()
    return dict(schema='hepta.hia.selfhost-capacity.residual.v1', head=head, counts=counts, rows=records,
                compiler_sha256=inputs[second], compact_sha256=inputs[base], observer_sha256=digest(machine),
                plans_sha256=inputs[HERE/'plans.json'], products_executed=False, release_default_changed=False,
                preserved_refusals={k:digest(v) for k,v in negative.items()},
                drivers={p.name:digest(p.read_bytes()) for p in HERE.iterdir()
                         if p.suffix == '.inc' or p.name in ('audit.py', 'recipes.py', 'reborrow.py')})


if __name__ == '__main__':
    print(json.dumps(audit(*(Path(p).resolve() for p in sys.argv[1:])), indent=2, sort_keys=True))
