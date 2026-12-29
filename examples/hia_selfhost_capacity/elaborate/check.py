"""Validate the source edit, complete self-reproduction and both composite outputs."""
from hashlib import sha256
from pathlib import Path
import json
import os
import runpy
import sys
from unittest.mock import patch

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from hepta import hia_agent_assembly as asm
from hepta import hia_program as core
from tools.hia_selfhost_capacity import count_nodes

PINS = '1a60d4a4345b29509158ceb1e0f31f2c132d46f5b4804526d8dbea239bd893d5'
FOLD = 'a73a8995fca0cd7e5802b2d4de8dbadef73f9e1a5af21034141ceba190a17a8e'
IMAGES = {'compiler':'67658659e04e696bc7de1c2b28e76eb7e0a06185eccb5945cf5fc551029c8f43',
          'wide':'1558fd42792eaa2d5530f8310ca1805375f4f9e75692a22af70a957977acdcdd'}
CHANGED = {'translate','primitive','composite','prior_admission','dispatch','assemble','compile_core',
           'pipeline','a0','modulea0_f1','qf0'}


def digest(raw):
    return sha256(raw).hexdigest()


def need(ok, message):
    if not ok:
        raise ValueError(message)


def inputs(out):
    raw = (HERE/'input.sha256').read_bytes()
    need(digest(raw) == PINS and (out/'input.sha256').read_bytes() == raw, 'manifest')
    for line in raw.decode('ascii').splitlines():
        pin,name = line.split()
        need(digest((out/name).read_bytes()) == pin, 'input '+name)
    for name in ('policy.hia.inc','policy.len'):
        need((HERE/name).read_bytes() == (out/name).read_bytes(), name+' recipe')


def apply(out, call):
    def raw(name):
        return (out/name).read_bytes()
    for source,tool in [('resize.hepta','resize'),('editor.hepta','editor')]:
        need(call(out/'base-compiler', raw(source)) == raw(tool), 'author '+source)
    need(call(out/'resize', raw('policy.len')+raw('author.hepta')) == raw('editor.hepta'), 'editor source')
    need(call(out/'base-wide',raw('reader.hepta')) == raw('reader'), 'reader image')
    providers, decoder = raw('providers.inc'), raw('decoder.inc')
    header = raw('prior-compiler.hepta')[:100000]
    bundle = header+providers[:300000]
    plan = raw('policy.hia.inc')
    request = bundle+plan
    count, size = raw('policy.len')[:6], raw('policy.len')[6:]
    need(int(count) == len(request) and int(size) == len(bundle), 'splice dimensions')
    output = bytearray()
    last = edits = 0
    while plan:
        line,plan = plan.split(b'\n',1)
        start,stop,length = map(int,line.split())
        need(last<=start<stop<=len(bundle) and 0<length<=len(plan),'ordered intervals')
        output.extend(bundle[last:start]+plan[:length])
        last,plan,edits = stop,plan[length:],edits+1
    output.extend(bundle[last:])
    need(edits == 48 and output == raw('bound') == call(out/'editor',request), 'exact author replay')
    header_out = bytes(output[:101703])
    providers_out = bytes(output[101703:])+providers[300000:]
    fn = providers.index(b'fn qf0(')
    end = providers.index(b'\nend\n',fn)
    old = b'  v277:u64 = const() {"value":128}'
    new = old.replace(b'128',b'64')
    part = providers[fn:end]
    need(part.count(old)==1 and providers[:fn]+part.replace(old,new)+providers[end:]==providers_out,
         'only nominal JSON depth changed in providers')
    for name in IMAGES:
        original = raw('prior-'+name+'.hepta')
        need(original.startswith(header) and original.endswith(providers+decoder), 'source windows')
        body = original[100000:-(len(providers)+len(decoder))]
        need(raw(name+'.hepta') == header_out+body+providers_out+decoder, 'exact source')
    return edits


def declarations(old, new):
    before = {fn['name']:fn for fn in old['functions']}
    after = {fn['name']:fn for fn in new['functions']}
    need(list(before)==list(after) and len(before)==928, 'same declarations and order')
    need({k for k in before if before[k]!=after[k]} == CHANGED, 'exact changed functions')
    for key in CHANGED:
        need(after[key]['effects']==before[key]['effects'] and after[key]['returns']==before[key]['returns'],
             'same effects and return types')
    def blocks(name):
        return {b['id']:b for b in after[name]['blocks']}

    def literal(op):
        need(op['op']=='const','literal')
        return op['attrs']['value']

    def callsite(name,target):
        return [(b['id'],op['args']) for b in after[name]['blocks'] for op in b['ops']
                if op['op']=='call' and op['attrs']['function']==target]

    table = blocks('translate')
    left,right = [literal(op).to_bytes(8,'little') for op in table['inspect']['ops']
                  if op['out'] and op['out'][0]['name'] in ('prefix_head','prefix_tail')]
    need(left+right[-2:]==b'elaborate\n' and left[2:]==right[:6], 'complete mode spelling')
    modes = {op['out'][0]['name']:literal(op) for op in table['emit']['ops'] if op['op']=='const'}
    need((modes['letter'],modes['check_mode'],modes['emit_mode'])==(101,2,1), 'explicit selections')
    need(callsite('translate','composite')==[('emit',['source','image','arena','operation'])],
         'shared entry')
    need(callsite('composite','qhandoff')==[('begin',['s','o','w'])] and
         callsite('composite','uunpack')==[('expand',['packet','o2','w2'])] and
         callsite('composite','primitive')==[('check',['source','o4','w4','mode4'])],
         'same source to primitive expansion')
    need(callsite('pipeline','a0')==[('begin',['s','c','d','bounded'])], 'single required checker')
    p = blocks('pipeline')
    gate = p['begin']['term']
    decision = p['choose']['term']
    need((gate['cond'],gate['then']['target'],gate['else']['target'])==('admitted','choose','reject')
         and literal(p['choose']['ops'][0])==2
         and (decision['cond'],decision['then']['target'],decision['else']['target'])==
             ('report','publish','render'), 'denial before either output mode')
    need([op['op'] for op in p['publish']['ops']]==['buffer.len','buffer.copy','int.cast']
         and p['publish']['ops'][1]['args']==['reply','accepted','count'], 'checked result only')
    for block, label in ((blocks('modulea0_f1')['b4'],'v28'), (p['render'],'nodes')):
        ops = block['ops']
        i = next(i for i,op in enumerate(ops) if op['out'] and op['out'][0]['name']==label)
        need([literal(op) for op in ops[i-2:i]]==[core.MAX_NODES,1048576] and ops[i]['op']=='select'
             and ops[i]['args'][1:]==[op['out'][0]['name'] for op in ops[i-2:i]],
             'limited output nodes or opt-in developer capacity')
    for module,block,name in [('qf0','b26','v277'), ('modulea0_f1','b4','v31'), ('pipeline','render','depth')]:
        value, = [literal(op) for op in blocks(module)[block]['ops'] if op['out'] and op['out'][0]['name']==name]
        need(value==core.MAX_DEPTH==64,'depth '+module)


def profile(out, name, full, checked, call):
    source = (out/(name+'.hepta')).read_bytes()
    wire = (out/(name+'.json')).read_bytes()
    doc = json.loads(wire)
    old = full['document']((out/('prior-'+name+'.hepta')).read_bytes())
    declarations(old,doc)
    need(doc==full['document'](source) and call(out/'reader',source)==wire, 'native parser')
    need(checked['refusal'](asm._parse_assembly_document, source)=='E_HIA_ASSEMBLY_LIMIT','public text')
    need(checked['refusal'](core.verify_program,wire)=='E_HIA_LIMIT','public Core')
    call(out/'candidate',wire,0,False)
    call(out/'hia-verify-core',wire,3,False)
    need(checked['bodies'](doc)==928,'full declarations')
    image = (out/'second'/name).read_bytes()
    need(digest(image) == IMAGES[name] and call(out/'prior-wide',source)==image,'seed')
    for stage in ('seed','first','second'):
        need((out/stage/name).read_bytes()==image,stage+' image')
        if stage!='seed':
            for kind in ('hepta','json'):
                need((out/stage/(name+'.from-'+kind)).read_bytes()==image,stage+' '+kind)
    for representation in (source,wire):
        need(call(out/'second/wide',representation)==image,'new reproduction')
    original = (out/('prior-'+name+'.hepta')).read_bytes()
    need(call(out/'second/wide',original)==(out/('prior-'+name)).read_bytes(), 'prior command')
    blocks = [b for fn in doc['functions'] for b in fn['blocks']]
    return dict(source_sha256=digest(source),source_bytes=len(source),wire_sha256=digest(wire),
                wire_bytes=len(wire),image_sha256=digest(image),image_bytes=len(image),
                functions=len(doc['functions']),blocks=len(blocks),operations=sum(len(b['ops']) for b in blocks),
                nodes=count_nodes(doc))


def run(out, prior, fold_path, *cold):
    inputs(out)
    need(digest(fold_path.read_bytes())==FOLD,'fixture helper')
    fold = runpy.run_path(str(fold_path))
    call = fold['call']
    full,checked = fold['fixtures'](prior)
    for name,pin in IMAGES.items():
        fold['data'](out/'second'/name,pin)
    edits = apply(out,call)
    outputs = {name:profile(out,name,full,checked,call) for name in IMAGES}
    b3 = call(out/'second/compiler',(out/'selfhost.hepta').read_bytes())
    need(digest(b3)=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96','B3')
    controls = HERE/'controls.py'
    need(digest(controls.read_bytes())=='2e01e2cb35192d80a0b64ba93ded2fd821cc773ba33e8640069d3c11450b0e56','controls')
    tests = runpy.run_path(str(controls))['run'](out)
    inputs(out)
    return dict(schema='hepta.hia.selfhost-capacity.elaborate.v1',compiler=outputs,
                edits=edits,changed=sorted(CHANGED),tests=tests,inputs_sha256=PINS,
                b3_flat_sha256=digest(b3),driver_sha256=digest(Path(__file__).read_bytes()),
                bootstrap=checked['custody'](Path(cold[0]).resolve(strict=True),cold[1]) if cold else None,
                released=False,default_changed=False,arbitrary_composite_equivalence=False,
                whole_machine_code_refinement_proven=False)


if __name__=='__main__':
    if len(sys.argv) not in (2,4,6):
        raise SystemExit('Usage: python3 -IB check.py BUILD [PRIOR_CAPACITY FOLD_CHECK [COLD SHA]]')
    prior = Path(sys.argv[2]).resolve(strict=True) if len(sys.argv)>=4 else HERE.parent
    fold = Path(sys.argv[3]).resolve(strict=True) if len(sys.argv)>=4 else HERE.parent/'fold/check.py'
    with patch.dict(os.environ,{'PATH':'/usr/bin:/bin'},clear=True):
        report = run(Path(sys.argv[1]).resolve(strict=True),prior,fold,*sys.argv[4:])
    print(json.dumps(report,indent=2,sort_keys=True))
