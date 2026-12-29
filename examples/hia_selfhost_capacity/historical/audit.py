"""Check the old schema first, then all target artifacts, before executing the nine pinned objects."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path[:0] = [str(BASE/'normalize'),str(BASE)]
from check import (execute,prepare,need,digest,ROOT,asm,verify_program,HIAProgramRejected,
                   IMPORTS,inspect_object_symbols)
from primitive.check import call,git,snapshot,HEAD,BORROWED
from hepta.hia_opcodes import OPCODES

UPGRADE = '2bb13caa451bd91b4568a42aadbf0155ec115278e32f5ff419725da6e055ba5c'
PLANS = 'eb998497aed189e5bc456d1b73dbd1e23390808785d676972fe0534019fbc570'


def inputs(build):
    snapshot(build)
    pins = {
        build/'upgrade':UPGRADE,
        build/'borrowed.upgrade.hepta':'7bdd1e05c3a7e1415e5363dc39fb120ce7a0bd8b2cb3020bdf79c3f5e7717ab7',
        HERE/'plans.list':PLANS,
        HERE/'rebuild.sh':'5a1bc7d38b395a9c16e389cf97d9949819ac3611f91d26f7d20bc314dfd36833',
        HERE/'replay.sh':'edc35c6ec39da0c2ca8add84715034798b05edd5f163bf4a137b4d2379c395ba',
        BASE/'primitive/check.py':'bea59e954d51c0a2c2c7cefff14719cecfc44126fc8ab3559421317a5cb3c985',
        BASE/'normalize/check.py':'88a351dab1b9668d35e8298fbea22bf4db34a777478ab898d8a34cf323c1865e',
        BASE/'normalize/normalize.py':'e18c5c95eb476d37d7770b4102eeaa3a25358352d60c1fca0defcc6f370a9da9',
        BASE/'normalize/execution.json':'059929f25e4ca6bb50c16e72f0ccc7ac057e505d9dd86c5d6d99f05b5a175d5d',
        BASE/'residual/exercise.py':'4a45ef1bb7414093fdf670afae84d896f3a42cf54c1a4f2bc703d7a6f9dabfd0',
    }
    for file,pin in pins.items():
        need(digest(file.read_bytes())==pin,'input '+file.name)


def compare_versions(tool,compiler,cwd):
    # These 216 probes isolate version filtering. Their dummy operand lists
    # are deliberately not used as evidence of whole-program validity.
    raw = (ROOT/'examples/hia_safe_core/scalar_add.core.hepta').read_bytes()
    def schema(number):
        return raw.replace(b'program.v1',('program.v'+str(number)).encode())
    counts,log = Counter(),[]
    for version in (1,3,4,5):
        for name,spec in OPCODES.items():
            data = schema(version).replace(b'int.add.wrap',name.encode())
            passed = spec.since<=version
            call(tool,data,cwd,0 if passed else 2)
            counts['permitted_by_version' if passed else 'refused_by_version'] += 1
            log.append((version,name,spec.since,digest(data)))
        legal = schema(version)
        origin,core,_,_,wire = prepare(legal,'upgrade-v6',['calculate'])
        need(origin.as_dict()['schema']!=core.as_dict()['schema'] and
             call(tool,legal,cwd)==wire,'accepted historical schema')
    for number in (0,2,6,7,8,9,10):
        call(tool,schema(number),cwd,2)
        counts['other_schema'] += 1
    invalid = dict(loan=raw.replace(b'"name": "calculate"',b'"return_loans": [null],"name": "calculate"'),
                   argument=raw.replace(b'"type": "u32"',b'"type": "chain"',1),
                   result=raw.replace(b'"returns": [\n        "u32"',b'"returns": [\n        "chain"'),
                   escaped=raw.replace(b'int.add.wrap',b'buffer.\\u0063opy'),
                   too_large=raw.ljust(147457))
    for name,wire in invalid.items():
        need(raw!=wire,'invalid case '+name)
        call(tool,wire,cwd,2)
        counts['extra_refusals'] += 1
    # Two real valid higher-version examples must fail when relabelled lower.
    for example,original,earlier in [('overlap_move_v3',3,1),('offset_copy_v5',5,4)]:
        source = (ROOT/'examples/hia_program'/(example+'.hepta')).read_bytes()
        data = source.replace(f'program.v{original}'.encode(),f'program.v{earlier}'.encode())
        need(source!=data,'version control')
        try:
            verify_program(data)
        except HIAProgramRejected:
            pass
        else:
            raise ValueError('incorrect original schema')
        call(tool,data,cwd,2)
        counts['real_version_refusals'] += 1
    same_name = raw.replace(b'standalone_test',b'chain')
    need(call(tool,same_name,cwd)==prepare(same_name,'upgrade-v6',['calculate'])[-1],'module is not a type')
    need(call(tool,raw.ljust(147456),cwd)==call(tool,raw,cwd),'length limit')
    for token in (b'absent',b'int.sub.wrap'):
        data = raw.replace(b'int.add.wrap',token)
        if token!=b'absent':
            data = data.replace(b'"values": [\n              "r"',b'"values": [\n              "missing"')
        try:
            verify_program(data)
        except HIAProgramRejected:
            pass
        else:
            raise ValueError('expected semantic refusal')
        assembly = call(tool,data,cwd)
        call(compiler,b'exports(calculate)\n'+assembly,cwd,2)
        counts['backend_refusals'] += 1
    return dict(counts=counts,opcode_rows=digest(json.dumps(log,separators=(',',':')).encode()))


def run(build,replay):
    inputs(build)
    previous = {r['name']:r for r in json.loads((BASE/'normalize/execution.json').read_bytes())['rows']}
    plans = {r['name']:r for r in json.loads((BASE/'normalize/plans.json').read_bytes()) if r['mode']=='upgrade-v6'}
    lines = (HERE/'plans.list').read_text().splitlines()
    counts,rows,schemas = Counter(),[],Counter()
    with tempfile.TemporaryDirectory() as cwd:
        for name in git('ls-files','-z','--','*.hepta').split('\0')[:-1]:
            raw = (ROOT/name).read_bytes()
            if not raw.lstrip().startswith(b'{'):
                continue
            source = verify_program(raw)
            if name not in plans:
                call(build/'upgrade',raw,cwd,2)
                counts['refused_primitive' if source.structured_bytes is None else 'refused_composite'] += 1
                continue
            call(build/'render',raw,cwd,2)
            p = plans.pop(name)
            old,core,selected,header,text = prepare(raw,'upgrade-v6',p['entries'])
            expected = {**source.as_dict(),'schema':'hepta.hia.program.v6'}
            need(source.sha256==old.sha256 and core.as_dict()==expected,'payload changed')
            original = source.as_dict()['schema']
            schemas[original] += 1
            i = len(rows)
            need(lines[i].split()==[name,digest(raw),header.decode().strip() or '-',digest(text),p['sha256']],
                 'plan drift')
            local = {ext:(replay/f'{i}.{ext}').read_bytes() for ext in ('raw','asm','request','product')}
            need(local['raw']==raw and digest(raw)==p['source'] and
                 local['asm']==call(build/'upgrade',raw,cwd)==text,'native historical rendering')
            need(asm.assemble_program(local['asm']).as_dict()==expected and
                 local['request']==header+text,'target not identical')
            obj = local['product']
            need(digest(obj)==p['sha256'] and obj==call(build/'borrowed',local['request'],cwd),'object')
            table = inspect_object_symbols(obj,'ELF64',62)
            need(table['defined']==selected.scalar_entrypoints and table['undefined']<=IMPORTS,'ELF contract')
            file = Path(cwd)/f'{i}.o'
            image = file.with_suffix('.so')
            file.write_bytes(obj)
            subprocess.run(['/usr/bin/ld','-shared','-z','noexecstack','-z','now','-o',image,file],
                           cwd=cwd,env={'PATH':'/usr/bin:/bin'},check=True,timeout=20)
            result = execute(image,source,selected)
            need(all(previous[name][k]==v for k,v in result.items()),'execution')
            counts.update(files=1,entrypoints=len(selected.scalar_entrypoints),
                          calls=result['cases'],traps=result['traps'])
            rows.append(dict(name=name,source_core=source.sha256,target_core=core.sha256,
                             product_sha256=p['sha256'],**result))
        controls = compare_versions(build/'upgrade',build/'borrowed',cwd)
    inputs(build)
    need(len(lines)==len(rows)==9 and not plans and counts['refused_primitive']==42 and
         counts['refused_composite']==5,'coverage')
    return dict(schema='hepta.hia.selfhost-capacity.historical.v1',head=HEAD,counts=counts,schemas=schemas,
                upgrade_sha256=UPGRADE,compiler_sha256=BORROWED,plans_sha256=PLANS,rows=rows,
                controls=controls,default_changed=False,driver_sha256=digest(Path(__file__).read_bytes()))


if __name__=='__main__':
    print(json.dumps(run(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),sort_keys=True,indent=2))
