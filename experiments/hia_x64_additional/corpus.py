"""Bind the remaining 61 source files to the x86-64 build without executing outputs."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

if not __debug__:
    raise RuntimeError('assertions required')

ROOT, BIN, NOMINAL, LEDGER, OUT = (Path(arg).resolve() for arg in sys.argv[1:])
sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import verify_program


def digest(data):
    return sha256(data).hexdigest()


def run(tool,args,data):
    proc = subprocess.run([BIN/tool,*args],input=data,capture_output=True,timeout=130,
                          env={'LC_ALL':'C','PATH':'/usr/bin:/bin'})
    assert not proc.stderr and not proc.returncode, (tool,args,proc.returncode,proc.stderr[:80])
    return proc.stdout


def build(key, raw):
    origin = 'assembly_v2'
    payload = raw
    if raw.startswith(b'hia-asm.v2 '):
        checked = assemble_program(raw)
        parent = 'hia-x64'
        assembly = run('normalize',[],raw)
    else:
        assert raw.startswith(b'{')
        parsed = json.loads(raw)
        checked = verify_program(parsed)
        origin = parsed['schema']
        if origin.startswith('hepta.hia.composite.'):
            payload = (NOMINAL/(Path(key).stem+'.core.json')).read_bytes()
            assert payload==checked.canonical_bytes
        parent = 'hia-json-core'
        old = checked.as_dict()
        assert not run('admit4',[],payload)
        upgraded = run('version',[],payload)
        assert not run('admit4',[],upgraded)
        new = dict(old,schema='hepta.hia.program.v9' if old['schema'].endswith('.v9') else 'hepta.hia.program.v8')
        assert json.loads(upgraded)==new
        assert upgraded==payload.replace(old['schema'].encode(),new['schema'].encode())
        checked = verify_program(new)
        assembly = run('render' if 'exports' in new else 'render-flat',[],upgraded)
    assert assemble_program(assembly).canonical_bytes==checked.canonical_bytes
    core = checked.as_dict()
    if 'exports' in core:
        names = core['exports']
        args = ['elf']
    else:
        names = sorted(checked.scalar_entrypoints) or [f['name'] for f in core['functions']]
        args = ['exports','1048576',','.join(names)]
    product = run(parent,args,payload)
    assert product.startswith(b'\x7fELF\x02\x01\x01') and product[16:20]==b'\1\0\x3e\0'
    assert product==run('hia-x64',args,assembly)
    target = OUT / (digest(key.encode())+'.o')
    with target.open('xb') as stream:
        stream.write(product)
    table = subprocess.check_output(['readelf','-W','-s',target],env={'PATH':'/usr/bin:/bin','LC_ALL':'C'})
    funcs=[s.split() for s in table.splitlines() if b' FUNC ' in s and b' GLOBAL ' in s]
    exported = [s[-1].decode() for s in funcs if s[-2]==b'1']
    imports = [s[-1].decode() for s in funcs if s[-2]==b'UND']
    assert sorted(exported)==sorted(names)
    assert set(imports)<={'calloc','free','abort'} and len(imports)+len(exported)==len(funcs)
    return dict(path=key,source_sha256=digest(raw),profile=origin,payload_sha256=digest(payload),
                core_sha256=checked.sha256,command=[parent,*args],exports=names,imports=imports,
                bytes=len(product),sha256=digest(product))


def main():
    raw_ledger=LEDGER.read_bytes()
    assert digest(raw_ledger)=='271a1cdb2d21929b7ec883e59285c04a31fcaa6445ad9e3e4e2ac4227a848681'
    assert subprocess.check_output(['git','-C',ROOT,'rev-parse','HEAD']).strip()==b'13127fddfeb53bae9c595f2df8f5b1cc92237fd9'
    assert not subprocess.check_output(['git','-C',ROOT,'status','--porcelain','--untracked-files=no'])
    previous={row['path']:row['v1_sha256'] for row in map(json.loads,raw_ledger.splitlines())}
    paths=subprocess.check_output(['git','-C',ROOT,'ls-files','*.hepta']).decode().splitlines()
    assert len(paths)==502 and len(previous)==441
    OUT.mkdir(mode=0o700, exist_ok=False)
    rows=[]
    for path in paths:
        data = (ROOT/path).read_bytes()
        if path in previous:
            assert digest(data)==previous.pop(path) and data.startswith(b'hia-asm.v1 ')
            continue
        try:
            rows.append(build(path,data))
        except Exception as error:
            raise ValueError(path) from error
    assert not previous and len(rows)==61
    print(json.dumps(dict(schema='hia.additional-native-inputs.v1',paired_ledger=digest(raw_ledger),
                          inputs=len(paths),counts=Counter(r['profile'] for r in rows),
                          products=rows,emitter=digest((BIN/'emit').read_bytes()),
                          export_count=sum(len(row['exports']) for row in rows),
                          size=sum(row['bytes'] for row in rows)),indent=2,sort_keys=True))


if __name__=='__main__':
    main()
