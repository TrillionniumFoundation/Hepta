"""Inspect the standard route's shared refusals, keeping each alternative separate."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

here = Path(__file__).resolve().parent
root, work = [Path(p).resolve(strict=True) for p in sys.argv[1:]]
sys.path.insert(0,str(root))
from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program_native import emit_program_machine, HIAProgramNativeRejected

def need(ok, text):
    if not ok:
        raise ValueError(text)

def git(*args):
    return subprocess.check_output(['git','-C',root,*args]).decode().strip()

def digest(data):
    return sha256(data).hexdigest()

def load(name):
    return json.loads((here/name).read_bytes())

def measure():
    head = git('rev-parse','HEAD')
    inputs = load('joined-1d4bfca.json')
    wide = load('wide-1d4bfca.json')
    reference = json.loads((root/'experiments/hia_wide_direct/direct.json').read_bytes())['products']
    need(not git('status','--porcelain') and head==inputs['head']==wide['head'], 'source')
    for key in ('wide3','bounded3'):
        need(digest((work/key).read_bytes())==wide['compiler_images'][key], 'unreviewed test compiler')
    rows = []
    counts = Counter()
    for name in inputs['both_refused']:
        path = root/name
        src = path.read_bytes()
        core = assemble_program(src)
        program = core.as_dict()
        text = render_assembly(core).encode()
        fns = program['functions']
        entry = fns[0]
        row = dict(path=name, sha256=digest(src), core_sha256=core.sha256,
                   schema=program['schema'], module=program['module'], functions=len(fns),
                   blocks=sum(len(f['blocks']) for f in fns),
                   operations=sum(len(b['ops']) for f in fns for b in f['blocks']),
                   first_function=entry['name'],parameters=[p['type'] for p in entry['params']],
                   returns=entry['returns'], exports=program.get('exports'))
        is_metered = path.stem in wide['metered']
        compiler = 'bounded3' if is_metered else 'wide3'
        if is_metered:
            need(row['sha256']==reference[path.stem]['source'] and text==src, 'metered input')
        r = subprocess.run([work/compiler],input=(b'HBR1' if is_metered else b'')+text,
                           env={'PATH':''},cwd=work,timeout=20,capture_output=True)
        need(r.returncode in (0,2,3) and not r.stderr and (r.returncode==0)==bool(r.stdout),name)
        row['development'] = dict(compiler=compiler, metered=is_metered, exit=r.returncode)
        if r.returncode==0:
            row['development'].update(bytes=len(r.stdout),sha256=digest(r.stdout))
            if path.stem in reference and row['sha256']==reference[path.stem]['source']:
                need(digest(r.stdout)==reference[path.stem]['flat_sha256'], 'reference changed')
            counts['development_emitted'] += 1
        else:
            counts['development_refused'] += 1
        try:
            image = emit_program_machine(core)
        except HIAProgramNativeRejected as exc:
            row['hosted'] = dict(status='refused',code=str(exc).partition(':')[0],detail=str(exc))
            counts['hosted_refused'] += 1
        else:
            need(image.core_sha256==core.sha256 and image.object_bytes[:4]==b'\x7fELF'
                 and digest(image.object_bytes)==image.sha256, 'hosted identity')
            row['hosted'] = dict(status='emitted',sha256=image.sha256,bytes=len(image.object_bytes),
                                 exports=list(image.exports),machine_bytes=len(image.text_bytes))
            counts['hosted_emitted'] += 1
        if r.returncode and row['hosted']['status']=='refused':
            counts['neither_emitted'] += 1
        rows.append(row)
    need(not git('status','--porcelain') and head==git('rev-parse','HEAD'), 'source changed')
    print(json.dumps(dict(head=head,rows=rows,counts=counts,
        scope='Separate opt-in tests. No change to the default, no automatic fallback, no execution or proof of produced bytes.'),
        sort_keys=True,indent=2))

if __name__=='__main__':
    measure()
