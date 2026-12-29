"""Check the original composite schema, replay native owners and recheck the detached core."""
from collections import Counter
from contextlib import ExitStack, contextmanager
import ctypes as ct
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path[:0] = [str(BASE/'normalize'),str(BASE),str(HERE)]
from check import (execute,prepare,need,digest,ROOT,asm,verify_program,HIAProgramRejected,
                   IMPORTS,inspect_object_symbols)
from primitive.check import call,snapshot,HEAD,BORROWED
from build import admit
from hepta import hia_program_composite as composite
from hepta.hia_json_preflight_native import _INPUT_IMAGE_OBSERVERS
from hepta.hia_nominal_json_native import installed_nominal_json,packet_buffer_sizes
from hepta.hia_composite_function_tokens import detached_packet_index
from hepta.hia_instruction_policy_native import transport

PACKET = '3f0a2afdb7ae38b4d8323557c950616424defdf980f90387f3b2ef51dff342b5'
LIST = '25ab3618be04fd70246b56b1d6c2c1166866dc893107d6c3f5c7b7bd995f7072'
SELECT = dict(COMPOSITE_TYPES='composite-types',TASK_HELPERS='task-helpers',
              COMPOSITE_FUNCTIONS='functions',COMPOSITE_CONSTRUCTOR='constructor',
              COMPOSITE_OUTER='outer')


def inputs(cold,pin,owners,build):
    snapshot(build)
    pins = {
        build/'packet':PACKET,
        build/'borrowed.packet.hepta':'e09a1ebd0d65d6fc0c75aa1647a204ccf69d90826c67348ca4fbe34502b86856',
        HERE/'images.list':LIST,
        HERE/'rebuild.sh':'9a0472472e1fbab438791f366f6774f4cc475e7cc38c182d3fc80a22e8b6aabb',
        HERE/'build.py':'f642675250b9effdb62050f12551c0a6edd29a4ef12deaa21dd121655d29b192',
        HERE/'body.hepta':'0bdd7d82c26fa4808e09e3a32f4adf4d5c256f55830888d8fef39001489592ee',
        HERE/'entry.hia.inc':'77ad89325ed42c447a3befca264c4135edccc01548a7370f58d6a3888e1eee95',
        BASE/'primitive/check.py':'bea59e954d51c0a2c2c7cefff14719cecfc44126fc8ab3559421317a5cb3c985',
        BASE/'normalize/check.py':'88a351dab1b9668d35e8298fbea22bf4db34a777478ab898d8a34cf323c1865e',
        BASE/'normalize/normalize.py':'e18c5c95eb476d37d7770b4102eeaa3a25358352d60c1fca0defcc6f370a9da9',
        BASE/'normalize/execution.json':'059929f25e4ca6bb50c16e72f0ccc7ac057e505d9dd86c5d6d99f05b5a175d5d',
        BASE/'residual/exercise.py':'4a45ef1bb7414093fdf670afae84d896f3a42cf54c1a4f2bc703d7a6f9dabfd0',
    }
    for path,expected in pins.items():
        need(digest(path.read_bytes())==expected,'changed '+path.name)
    compiler,sources = admit(cold,pin)
    b3 = digest(compiler.read_bytes())
    roles,manifests = {},{}
    for line in (HERE/'images.list').read_text().splitlines():
        role,file,source,image = line.split()
        src = 'examples/hia_bootstrap/'+file
        meta = (owners/role/'manifest.json').read_bytes()
        m = json.loads(meta)
        need(m['compiler_sha256']==b3 and m['image_sha256']==image and
             m['source_sha256']==source==sources[src]==digest((build/file).read_bytes()),role+' source')
        flat = (build/(file+'.flat')).read_bytes()
        need(flat==(owners/role/m['image_path']).read_bytes() and digest(flat)==image,role+' image')
        roles[image] = role
        manifests[role] = digest(meta)
    need(len(roles)==len(manifests)==12,'native set')
    for name in ('functions','constructor','outer'):
        manifests[name] = digest((owners/name/'manifest.json').read_bytes())
    return roles,dict(compiler_sha256=b3,source_count=len(sources),cold_sha256=pin,manifests=manifests)


def selectors(owners):
    return {'HEPTA_HIA_'+key+'_MANIFEST':str(owners/mode/'manifest.json') for key,mode in SELECT.items()}


@contextmanager
def observed(owners,roles,packet,counts):
    """Count real image calls and refuse entry to retained reference elaborators."""
    with ExitStack() as stack:
        wrapped = set()

        def observe(path,source,schema,factory,image):
            role = roles[image.image_sha256]
            need(Path(path).resolve()==owners/role/'manifest.json','unexpected selection')
            if image in wrapped:
                return
            wrapped.add(image)
            original = image._entry

            def counted(*args):
                if role=='constructor/owner' and not counts[role]:
                    need(args[1]==len(packet) and ct.string_at(args[0],args[1])==packet,
                         'constructor input differs from native stdin packet')
                counts[role] += 1
                return original(*args)
            stack.enter_context(patch.object(image,'_entry',counted))

        stack.enter_context(patch.dict(os.environ,selectors(owners),clear=True))
        token = _INPUT_IMAGE_OBSERVERS.set((observe,))
        stack.callback(_INPUT_IMAGE_OBSERVERS.reset,token)
        stack.enter_context(patch.object(composite,'_Types',side_effect=AssertionError('reference types')))
        for hook in ('_reference_initialize','_reference_parameters','_reference_check_task','loan_origins',
                     '_reference_helper','_reference_lower','_reference_function','function'):
            stack.enter_context(patch.object(composite._Elaborator,hook,side_effect=AssertionError(hook)))
        yield


def native(build,owners,roles,cwd,raw,counts):
    packet = call(build/'packet',raw,cwd)
    with observed(owners,roles,packet,counts):
        codec = installed_nominal_json(owners/'nominal-json'/'manifest.json')
        other = codec.encode(raw,constructor_wrapper=True,integer_digit_limit=4300)
        need(other.wire==packet and other.input_sha256==digest(raw),'native JSON packet')
        tree,_ = detached_packet_index(packet)
        need(tree==[json.loads(raw),False] and transport(tree)==packet,'decoded packet')
        checked = verify_program(composite.elaborate_program(tree[0]))
        return checked,packet


def invalid(name,raw):
    doc = json.loads(raw)
    if name in ('cooperative_task','composite_v2'):
        label = 'poll' if name=='cooperative_task' else 'cancel'
        next(t for t in doc['types'] if t['kind']=='task')[label] = 'missing'
    elif name in ('generic_owned_enum','partial_record'):
        op,label = ('enum.make','variant') if name=='generic_owned_enum' else ('record.insert','field')
        operations = (o for f in doc['functions'] for b in f['blocks'] for o in b['ops'])
        next(o for o in operations if o['op']==op)['attrs'][label] = 'missing'
    elif name=='stored_loan_record':
        label = 'type'
        doc['types'][0]['fields'][0][label] = 'Missing'
    else:
        raise ValueError('uncovered negative case')
    return label,json.dumps(doc,separators=(',',':')).encode()


def refusal(fn,*args):
    try:
        fn(*args)
    except HIAProgramRejected as exc:
        return exc.code
    raise ValueError('expected a semantic refusal')


def controls(build,cwd):
    tool = build/'packet'
    out,work = packet_buffer_sizes(49920)
    need(out<=1048576 and work<=2097152,'workspace contract')
    data = b'{"a":1}'
    need(call(tool,data,cwd)==call(tool,data.ljust(49920),cwd),'byte limit')
    cases = dict(duplicate=b'{"a":1,"\\u0061":2}',truncated=b'{"a":',empty=b'',utf8=b'"\xff"',
                 integer=b'['+b'9'*4301+b']',oversize=data.ljust(49921),depth=b'['*130+b']'*130)
    for raw in cases.values():
        call(tool,raw,cwd,2)
    deep = b'['*66+b']'*66
    call(tool,deep,cwd)
    need(refusal(verify_program,deep)=='E_HIA_LIMIT','the public program depth gate must still reject')
    return dict(limit=49920,output_bound=out,workspace_bound=work,depth_control=digest(deep),
                refused={k:digest(v) for k,v in cases.items()})


def run(cold,pin,owners,build):
    roles,custody = inputs(cold,pin,owners,build)
    previous = {r['name']:r for r in json.loads((BASE/'normalize/execution.json').read_bytes())['rows']}
    plans = [p for p in json.loads((BASE/'normalize/plans.json').read_bytes()) if p['mode']=='elaborated-core']
    totals,rows,hits = Counter(),[],Counter()
    with tempfile.TemporaryDirectory() as cwd:
        limits = controls(build,cwd)
        for i,p in enumerate(plans):
            name = p['name']
            raw = (ROOT/name).read_bytes()
            need(digest(raw)==p['source'],'plan source')
            call(build/'render',raw,cwd,2)
            with patch.dict(os.environ,{},clear=True):
                source,core,selected,header,wire = prepare(raw,p['mode'],p['entries'])
                label,bad = invalid(Path(name).stem,raw)
                expected = refusal(verify_program,bad)
            # Run once through the normal entry with the same manifest set and no instrumentation.
            with patch.dict(os.environ,selectors(owners),clear=True):
                public = verify_program(raw)
                need(public.structured_bytes==source.structured_bytes and
                     public.canonical_bytes==source.canonical_bytes and
                     refusal(verify_program,bad)==expected,'public native selection')
            counts,negative = Counter(),Counter()
            actual = refusal(native,build,owners,roles,cwd,bad,negative)
            need(actual==expected and negative['constructor/owner']>0,'native refusal '+name)
            checked,packet = native(build,owners,roles,cwd,raw,counts)
            need(counts['constructor/owner']>0 and checked.canonical_bytes==core.canonical_bytes and
                 not header,'checked core')
            assembly = call(build/'render',checked.canonical_bytes,cwd)
            need(assembly==wire and asm.assemble_program(assembly).canonical_bytes==core.canonical_bytes,
                 'independent assembly round trip')
            obj = call(build/'borrowed',assembly,cwd)
            need(digest(obj)==p['sha256'],'object')
            table = inspect_object_symbols(obj,'ELF64',62)
            need(table['defined']==selected.scalar_entrypoints and table['undefined']<=IMPORTS,'ELF contract')
            file = Path(cwd)/f'{i}.o'
            image = file.with_suffix('.so')
            file.write_bytes(obj)
            subprocess.run(['/usr/bin/ld','-shared','-z','noexecstack','-z','now','-o',image,file],
                           cwd=cwd,env={'PATH':'/usr/bin:/bin'},check=True,timeout=20)
            result = execute(image,source,selected)
            need(all(previous[name][k]==v for k,v in result.items()),'execution')
            totals.update(files=1,public_replays=1,entrypoints=len(selected.scalar_entrypoints),calls=result['cases'],
                          traps=result['traps'],semantics_refused=1,raw_render_refused=1)
            hits.update(counts)
            rows.append(dict(name=name,raw_sha256=digest(raw),packet_sha256=digest(packet),packet_bytes=len(packet),
                             source_schema=source.normalization_report['input_schema'],core_sha256=core.sha256,
                             target_schema=core.as_dict()['schema'],native_calls=counts,assembly_sha256=digest(assembly),
                             product_sha256=p['sha256'],product_bytes=len(obj),**result,
                             negative=dict(field=label,sha256=digest(bad),code=actual,native_calls=negative)))
    need(len(rows)==5 and set(hits)==set(roles.values()),'coverage')
    need(inputs(cold,pin,owners,build)==(roles,custody),'input drift')
    return dict(schema='hepta.hia.selfhost-capacity.composite.v1',head=HEAD,counts=totals,rows=rows,
                controls=limits,images_list_sha256=LIST,packet_sha256=PACKET,cold=custody,native_calls=hits,
                compiler_sha256=BORROWED,driver_sha256=digest(Path(__file__).read_bytes()),
                python_transport=True,python_verifier=True,default_changed=False)


if __name__=='__main__':
    cold,pin,owners,build = sys.argv[1:]
    with patch.dict(os.environ,{'PATH':'/usr/bin:/bin'},clear=True):
        report = run(Path(cold).resolve(strict=True),pin,Path(owners).resolve(strict=True),
                     Path(build).resolve(strict=True))
    print(json.dumps(report,sort_keys=True,indent=2))
