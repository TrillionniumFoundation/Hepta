"""Repeat the non-flat subset with its declared ELF object or executable output."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
root, build = [Path(p).resolve(strict=True) for p in sys.argv[1:]]
sys.path[:0] = [str(root),str(here)]
from hepta import hia_agent_assembly as asm
from authoring import authoring, git

def need(ok,msg):
    if not ok:
        raise ValueError(msg)

def digest(data):
    return sha256(data).hexdigest()

def call(program, data):
    r = subprocess.run([program],input=data,capture_output=True,timeout=30,cwd=build,env={'PATH':''})
    need(not r.stderr and r.returncode>=0 and ((r.returncode==0)==bool(r.stdout)), 'unclean exit')
    return r.returncode,r.stdout

def run(work):
    expected = json.loads((here/'../../examples/hia_native_rebuild/evidence.json').read_bytes())
    head = git(root,'rev-parse','HEAD').decode().strip()
    need(head==expected['revision'] and not git(root,'status','--porcelain'), 'source')
    base = build/'replay'
    paths = {'parse':base/'filters/parse','exec':base/'filters/exec',
             'direct':build/'direct/selfhost.exec'}
    for k in ('parse','exec'):
        need(digest(paths[k].read_bytes())==expected['native_filters'][k]['sha256'], k)
    for name in ('core_json_frontend.flat','selfhost.flat','core_json_cli_packer.exec','selfhost.exec'):
        need(digest((base/name).read_bytes())==expected['direct_reference'][name]['sha256'],name)
    need(paths['direct'].read_bytes()==(base/'selfhost.exec').read_bytes(), 'direct compiler')
    frontend, core = [(base/name).read_bytes() for name in ('core_json_frontend.flat','selfhost.flat')]
    frame = struct.pack('<8s3Q',b'HIAJCLI1',len(frontend),len(core),1)+frontend+core
    rc, elf = call(base/'core_json_cli_packer.exec',frame)
    need(rc==0 and digest(elf)=='66425974d6e689a5d47ea09760df03566120691117dc2e3f73b9c691bd352245',
         'ELF producer must match the independently built Core JSON CLI')
    paths['elf'] = work/'elf'
    paths['elf'].write_bytes(elf)
    paths['elf'].chmod(0o500)
    pins = {k:digest(p.read_bytes()) for k,p in paths.items()}
    rows = []
    counters = Counter()
    for name in git(root,'ls-files','-z','--','*.hepta').decode().split('\0')[:-1]:
        source = (root/name).read_bytes()
        if source.lstrip().startswith(b'{'):
            continue
        if b'selfhost_exec' not in source and b'exports(' not in source:
            continue
        checked = asm.assemble_program(source)
        document = checked.as_dict()
        if document['module']=='selfhost_exec':
            route, expected_type = 'exec', 2
        elif 'exports' in document:
            route, expected_type = 'elf', 1
        else:
            continue
        normal, view, _ = authoring(checked,asm)
        a, first = call(paths['parse'],normal.encode())
        b, second = call(paths['parse'],view.encode())
        need(a==b==0 and first==second, name+' wire')
        x, direct = call(paths['direct'],normal.encode())
        y, image = call(paths[route],second)
        need((x==0)==(y==0) and direct==image, name+' compiler disagreement')
        row = dict(path=name,profile=route,core=checked.sha256,wire_sha256=digest(first),
                   direct_exit=x,selected_exit=y)
        if x==0:
            need(image.startswith(b'\x7fELF') and struct.unpack_from('<H',image,16)[0]==expected_type,
                 name+' output kind')
            row.update(bytes=len(image),machine_sha256=digest(image))
            counters[route+'_same_bytes'] += 1
        else:
            counters[route+'_refused'] += 1
        rows.append(row)
        if len(rows)%10==0:
            print(len(rows),dict(counters),file=sys.stderr,flush=True)
    need(head==git(root,'rev-parse','HEAD').decode().strip() and not git(root,'status','--porcelain')
         and pins=={k:digest(p.read_bytes()) for k,p in paths.items()}, 'inputs changed')
    return dict(head=head,producers=pins,counts=counters,rows=rows,
                scope='Explicit non-flat profiles only. Compared bytes remain unexecuted.')

with tempfile.TemporaryDirectory(dir=build) as folder:
    print(json.dumps(run(Path(folder)),sort_keys=True,indent=2))
