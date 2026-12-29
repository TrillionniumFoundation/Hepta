"""Audit the four HIA splices, compare explicit exports and execute selected objects."""
from collections import Counter
import ctypes as ct
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
HISTORY = HERE.parent/'residual'
sys.path[:0] = [str(ROOT), str(HISTORY), str(ROOT/'experiments/hia_agent_audit')]
from exercise import scalar, controls, digest, need, verify_program
from authoring import authoring
from hepta import hia_agent_assembly as asm
from hepta.hia_program_native import IMPORTS, inspect_object_symbols


def structure(build):
    original = (build/'blocks.hepta').read_bytes()
    expected = original
    suffix = b'  jump b27(v210,v211,v212,v216)\n'
    for anchor, keep, name in (
            (b'  v224:u64 = call(v219,v221) {"function":"f30"}\n', b'', '01-begin'),
            (b'  v318:u64 = call(v311,v313) {"function":"f120"}\n', b'', '02-end'),
            (b'  jump b5(v22,v23,v24,v27)\n', b'', '03-prefix'),
            (b'  v216:u64 = const() {"value":0}\n', suffix, '04-copy')):
        need(expected.count(anchor+keep)==1, 'ambiguous HIA anchor')
        expected = expected.replace(anchor+keep, (HERE/(name+'.hia.inc')).read_bytes()+keep)
    changed = (build/'exports.hepta').read_bytes()
    need(expected+(HERE/'request.hia.inc').read_bytes()==changed, 'source differs')
    before = asm.assemble_program(original).as_dict()['functions']
    core = asm.assemble_program(changed)
    after = core.as_dict()['functions']
    delta = [f['name'] for f,g in zip(after[:-4],before,strict=True) if f!=g]
    added = [f['name'] for f in after[-4:]]
    need(delta==['f0','expand0'] and added==['has_selection','module_start','begin_header','end_header'],
         'unexpected function change')
    return dict(source=digest(changed), core=core.sha256, changed=delta, added=added, functions=len(after),
                blocks=sum(len(f['blocks']) for f in after),
                operations=sum(len(b['ops']) for f in after for b in f['blocks']))


def prefix(names):
    return ('exports('+','.join(names)+')\n').encode()


def many(names):
    head = 'hia-asm.v1 hepta.hia.program.v8 selected\n'
    body = ''.join(f'fn {name}() -> (u32) effects() entry(start)\nblock start()\n'
                   f'  value:u32 = const() {{"value":{i}}}\n  ret(value)\nend\n'
                   for i,name in enumerate(names))
    return (head+body).encode()


def invalid(leaf, large):
    selection = prefix(['adjust'])
    header, body = leaf.split(b'\n',1)
    borrowed = asm.render_assembly(verify_program((ROOT/'examples/hia_safe_core/read_byte.core.hepta').read_bytes()))
    return dict(empty=prefix([])+leaf, unknown=prefix(['ghost'])+leaf, duplicate=prefix(['adjust']*2)+leaf,
                missing_lf=selection[:-1]+leaf, trailing=b'exports(adjust,)\n'+leaf, no_module=selection,
                twice=selection*2+leaf, declared=selection+header+b'\n'+selection+body,
                reserved=(selection+leaf).replace(b'adjust',b'malloc'),
                borrowed=prefix(['read_byte'])+borrowed.encode(), exec=selection+leaf.replace(b'offsets',b'selfhost_exec'),
                tagged=b'HBR1'+selection+leaf, embedded=selection+b'HBR1'+leaf,
                version6=selection+leaf.replace(b'program.v8',b'program.v6'),
                version7=selection+leaf.replace(b'program.v8',b'program.v7'), over_limit=prefix(large)+many(large))


def run(build):
    old, new = build/'blocks', build/'exports'
    pins = {
        old: 'fe2a1129b0334ed084eec210c46f0af8204d586deb499277add5803c8d576b23',
        new: 'bab5af193ece2920751fc218a53bf71419ac7dc0c0b797fb1a89c372dfb7b825',
        build/'blocks.hepta': '299719ff3642fa3ecc0f403458dfaf190a533ef878fe29cc525ebc7fcc0d54ec',
        build/'exports.hepta': 'e39535ae99bdf46edefcd4aeeab52fbb560f08bed6599ffe0fad6a3380681c02',
        HISTORY/'audit.json': 'de912b7332fc55ccebf8a024ac3b2e1eaf5a90de3f7db8811aa4f479a7490665',
        HISTORY/'execution.json': '5faa0d788d4f0e556b8584a7bc07f254338744b804a061f95dd5928253505706',
        HISTORY/'exercise.py': '4a45ef1bb7414093fdf670afae84d896f3a42cf54c1a4f2bc703d7a6f9dabfd0',
    }
    history = json.loads((HISTORY/'audit.json').read_bytes())
    trials = {t['stem']:t for t in json.loads((HISTORY/'execution.json').read_bytes())['trials']}

    def verify():
        def git(*args):
            return subprocess.check_output(['git',*args], env={**os.environ,'GIT_OPTIONAL_LOCKS':'0'}).decode()
        need(git('rev-parse','HEAD').strip()==history['head'] and not git('status','--porcelain'),'source snapshot')
        for path, pin in pins.items():
            need(digest(path.read_bytes())==pin, 'input changed '+path.name)

    verify()
    compiler = structure(build)
    rows, counts, extra, negative = [], Counter(), [], {}
    with tempfile.TemporaryDirectory() as cwd:
        def call(app, wire, code):
            result = subprocess.run([app], input=wire, env={'PATH':''}, cwd=cwd, capture_output=True, timeout=30)
            need(result.returncode==code and not result.stderr and bool(result.stdout)==(code==0),'native command')
            return result.stdout

        def select(core, source, names):
            doc = core.as_dict()
            need('exports' not in doc,'already declared')
            planned = verify_program({**doc,'exports':names})
            explicit = asm.render_assembly(planned).encode()
            need(asm.assemble_program(explicit).as_dict()=={**doc,'exports':names},'non-metadata change')
            reference = call(old,explicit,0)
            need(reference==call(new,explicit,0),'declaration differs')
            v1,v2,_ = authoring(core,asm)
            for data in dict.fromkeys((source,v1.encode(),v2.encode())):
                call(old,data,2)
                call(new,data,2)
                call(old,prefix(names)+data,2)
                actual = call(new,prefix(names)+data,0)
                need(reference==actual,'selection differs')
                if data==source:
                    selected = actual
            table = inspect_object_symbols(selected,'ELF64',62)
            need(table['defined']==set(names) and table['undefined']<=IMPORTS,'symbol set')
            return planned, selected, digest(explicit)

        def link(key, obj):
            local = Path(cwd)/(key+'.o')
            image = local.with_suffix('.so')
            local.write_bytes(obj)
            subprocess.run(['/usr/bin/ld','-shared','-z','noexecstack','-z','now','-o',image,local],
                           cwd=cwd, check=True, timeout=20, env={'PATH':'/usr/bin:/bin'})
            return image

        for row in history['rows']:
            if row['error']!=5 or not any(p['key']=='scalar' for p in row['products']):
                continue
            p, = row['products']
            name = row['name']
            raw = (ROOT/name).read_bytes()
            is_json = row['kind']=='json'
            core = verify_program(raw) if is_json else asm.assemble_program(raw)
            need(core.sha256==row['core'] and digest(raw)==row['sha256'],'source '+name)
            source = asm.render_assembly(core).encode() if is_json else raw
            planned, obj, explicit = select(core,source,p['exports'])
            need(planned.sha256==p['core'] and digest(obj)==p['sha256'] and explicit==p['source'],'plan '+name)
            image = link(p['stem'],obj)
            if row['profile']=='existing':
                result = dict(cases=controls(ROOT,name,'scalar',image,None), traps=0)
            else:
                result = scalar(ct.CDLL(str(image)),core,planned,p['exports'])
            trial = dict(name=name, stem=p['stem'], sha256=digest(obj), **result)
            need(trial==trials[p['stem']],'behavior differs '+name)
            rows.append(dict(**trial,kind=row['kind'],source=digest(raw),names=p['exports'],
                             wire=digest(prefix(p['exports'])+source)))
            counts[row['kind']+'_explicit'] += 1
            counts['calls'] += result['cases']
            counts['traps'] += result['traps']
        need(len(rows)==10 and counts['traps']==30, 'historical coverage')

        components = (ROOT/'examples/hia_bootstrap/components.hepta').read_bytes()
        leaf = (ROOT/'examples/hia_optimized_leaf/original.hepta').read_bytes()
        large = [f'pick{i}' for i in range(129)]
        for key, data, names in [
                ('one', components, ['ascii_digit']),
                ('two', components, ['ascii_digit','ascii_space']),
                ('reverse', components, ['ascii_space','ascii_digit']),
                ('v9', leaf.replace(b'program.v8',b'program.v9'), ['adjust']),
                ('limit', many(large[:128]), large[:128])]:
            planned, obj, explicit = select(asm.assemble_program(data),data,names)
            lib = ct.CDLL(str(link(key,obj)))
            n = 0
            for j, name in enumerate(names):
                fn = getattr(lib,name)
                if key=='limit':
                    fn.argtypes,fn.restype = [],ct.c_uint32
                    need(fn()==j, 'scalar constant')
                    n += 1
                    continue
                fn.argtypes,fn.restype = [ct.c_uint8],ct.c_uint8
                for i in range(256):
                    answer = {'ascii_digit':48<=i<=57, 'ascii_space':i in (9,10,13,32), 'adjust':(2-i)%256}
                    need(fn(i)==answer[name], 'byte result')
                    n += 1
            counts['additional_calls'] += n
            extra.append(dict(key=key, entries=len(names), cases=n, wire=digest(prefix(names)+data),
                              explicit=explicit, core=planned.sha256, sha256=digest(obj)))
        for label,data in invalid(leaf,large).items():
            call(old,data,2)
            call(new,data,2)
            negative[label] = digest(data)
    verify()
    return dict(schema='hepta.hia.selfhost-capacity.exports.v1',head=history['head'],counts=counts,
                compiler=compiler,compiler_sha256=pins[new],previous_sha256=pins[old],rows=rows,
                additional=extra,refusals=negative,negative_exit=2,default_changed=False,
                driver_sha256=digest(Path(__file__).read_bytes()))


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve(strict=True)),indent=2,sort_keys=True))
