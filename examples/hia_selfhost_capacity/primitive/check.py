"""Cross-check the native JSON pipeline against the original schema, renderer and ABI choices."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0,str(ROOT))
from hepta import hia_agent_assembly as asm
from hepta.hia_program import verify_program, HIAProgramRejected

HEAD = '12e3f4f69129d92593fc5a3c87b5bb4a3cd3e992'
RENDER = 'fa9af76760a8eed8638e55b79b7dbc526bfe4333470e8389ac722d7a7004ff6e'
BORROWED = 'a4d8a66057e9660690d5251ab71c8753740bb35700898c1cac3d127a7376d3cb'
PREVIOUS = 'f5f2049d94439e6f6a6d60358bd9b1fce4195705a3b58df893fa839b450e2ece'
PLANS = 'f06b718644c062df7770877a9e3d41938158053699aeea4790f0b57e199337e7'


def need(ok,label):
    if not ok:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def git(*args):
    return subprocess.check_output(['git','--no-optional-locks',*args]).decode()


def snapshot(build):
    need(git('rev-parse','HEAD').strip()==HEAD and not git('status','--porcelain'),'snapshot')
    pins = {
        build/'render':RENDER,build/'tuples':PREVIOUS,build/'borrowed':BORROWED,
        HERE/'plans.list':PLANS,
        HERE/'rebuild.sh':'a4a6553198208feac0bf2e119cd309f42609b613b07336fd5ed0235cd9257e78',
        HERE/'replay.sh':'05a0677116b4ecd37db432c35bdff94a7e4a6401dbb711d744c8ce934ca896a4',
        build/'borrowed.render.hepta':'8c06a14c5316a537676fc1fb25c182789959bbde055c565d5bc3bbbc0ead6366',
        BASE/'borrowed/execution.json':'77c079f374c81c4efb7d64a90352f5b8135c1e0c8fdf8ae13c190be3dfb5d98f',
        BASE/'legacy/execution.json':'ba9eaed512019cb4a2ba90518ba9331ccb2b182f6cfbbd7f9a5198b1dcd3ac47',
        BASE/'exports/execution.json':'4dfcc66e58f9d7cd921ab0b66dcc4a71baea668477aead1189ea76fd518a6123',
        BASE/'residual/audit.json':'de912b7332fc55ccebf8a024ac3b2e1eaf5a90de3f7db8811aa4f479a7490665',
        BASE/'normalize/plans.json':'1b5f74ab816935fda7e62045564f3d1c127cbf68fe9eb17b7dccb619fab37191',
    }
    for path,pin in pins.items():
        need(digest(path.read_bytes())==pin,'changed '+path.name)


def call(tool,raw,cwd,status=0):
    p = subprocess.run([tool],input=raw,cwd=cwd,env={'PATH':''},capture_output=True,timeout=20)
    need(not p.stderr and p.returncode==status and bool(p.stdout)==(status==0),'native '+tool.name)
    return p.stdout


def controls(build,cwd):
    raw = (ROOT/'examples/hia_safe_core/read_byte.core.hepta').read_bytes()
    render = build/'render'
    logs = {}
    invalid = dict(duplicate=raw.replace(b'{',b'{"module":"x",',1),unknown=raw.replace(b'"params"',b'"unknown"',1),
                   syntax=raw[:30],oversize=raw.ljust(196609),ambiguous=raw.replace(b'program.v8',b'program.v2'))
    for label,wire in invalid.items():
        call(render,wire,cwd,2)
        logs[label] = digest(wire)
    header = b'bufat64(read_byte)\n'
    semantic = dict(wrong_entry=raw.replace(b'"entry": "entry"',b'"entry": "gone"'),
                    wrong_result=raw.replace(b'"u32"',b'"u64"',1),
                    wrong_operation=raw.replace(b'"buffer.load"',b'"absent"'))
    for label,wire in semantic.items():
        try:
            verify_program(wire)
        except HIAProgramRejected:
            pass
        else:
            raise ValueError('source verifier accepted '+label)
        text = call(render,wire,cwd)
        call(build/'borrowed',header+text,cwd,2)
        logs[label] = digest(wire)
    padded = raw.ljust(196608)
    need(call(render,padded,cwd)==asm.render_assembly(verify_program(padded)).encode(),'maximum input')
    logs['maximum'] = digest(padded)
    return logs


def verify(build,replay):
    snapshot(build)
    body = (ROOT/'examples/hia_bootstrap/assembly_renderer.hepta').read_bytes()
    source = (build/'borrowed.render.hepta').read_bytes()
    need(source==(HERE/'entry.hia.inc').read_bytes()+body.split(b'\n',1)[1],'renderer body')
    core = asm.assemble_program(source)
    original = asm.assemble_program(body)
    need(core.as_dict()['functions'][1:]==original.as_dict()['functions'],'renderer functions')
    # Worst-case bounds from arena_sizes, also valid when fewer nodes are representable.
    need(64+56*14336+196608<=2**20 and 8*32768<=2**20 and 128+48*129<=2**20,'bound')

    def load(name):
        return json.loads((BASE/name).read_bytes())
    history = load('residual/audit.json')['rows']
    scalar = {r['name']:r for r in load('exports/execution.json')['rows']+load('legacy/execution.json')['rows']
              if r.get('explicit_selection',True)}
    names = {r['name']:r['products'][0]['exports'] for r in history if r['name'] in scalar}
    borrowed = {r['name']:r for r in load('borrowed/execution.json')['observations']}
    outside = {r['name']:r for r in load('normalize/plans.json')}
    lines = (HERE/'plans.list').read_text().splitlines()
    counts,schemas,log = Counter(),Counter(),[]
    with tempfile.TemporaryDirectory() as cwd:
        for name in git('ls-files','-z','--','*.hepta').split('\0')[:-1]:
            raw = (ROOT/name).read_bytes()
            if not raw.lstrip().startswith(b'{'):
                continue
            checked = verify_program(raw)
            try:
                assembly = asm.render_assembly(checked).encode()
            except asm.HIAAssemblyRejected as exc:
                fallback = outside.pop(name)
                need(exc.code=='E_HIA_ASSEMBLY_PROFILE' and digest(raw)==fallback['source'],'renderer refusal')
                call(build/'render',raw,cwd,2)
                counts['refused_'+fallback['mode']] += 1
                continue
            need(asm.assemble_program(assembly).canonical_bytes==checked.canonical_bytes,'Core round trip')
            schemas[checked.as_dict()['schema']] += 1
            if name in scalar:
                choice = 'exports('+','.join(names[name])+')'
                expected = scalar[name]['sha256']
                counts['explicit_scalar'] += 1
            elif name in borrowed:
                plan = borrowed[name]
                choice = plan['mode']+'('+plan['entry']+')'
                expected = plan['sha256']
                counts['explicit_borrowed'] += 1
            else:
                choice = '-'
                expected = digest(call(build/'tuples',assembly,cwd))
                counts['ordinary'] += 1
            request = (b'' if choice=='-' else (choice+'\n').encode())+assembly
            i = len(log)
            need(lines[i].split()==[name,digest(raw),choice,digest(assembly),expected],'plan '+name)
            local = {ext:(replay/f'{i}.{ext}').read_bytes() for ext in ('raw','asm','request','product')}
            need(local['raw']==raw and local['request']==request and
                 local['asm']==call(build/'render',raw,cwd)==assembly,'intermediate')
            need(digest(local['product'])==expected and
                 local['product']==call(build/'borrowed',request,cwd),'output')
            log.append([digest(raw),checked.sha256,digest(assembly),digest(request),expected])
        tests = controls(build,cwd)
    snapshot(build)
    need(not outside and len(lines)==len(log)==42 and len(tests)==9,'coverage')
    return dict(schema='hepta.hia.selfhost-capacity.primitive.v1',head=HEAD,counts=counts,schemas=schemas,
                render_core=core.sha256,renderer_sha256=RENDER,compiler_sha256=BORROWED,plans_sha256=PLANS,
                controls=tests,records_sha256=digest(json.dumps(log,separators=(',',':')).encode()),
                products_executed=False,default_changed=False,driver_sha256=digest(Path(__file__).read_bytes()))


if __name__=='__main__':
    print(json.dumps(verify(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),sort_keys=True,indent=2))
