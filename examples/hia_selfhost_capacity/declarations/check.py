"""Check exact source edits, native reproduction and nominal declaration accounting."""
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

PINS = '6828f1af06a268949cce8f0868d66268b3747302c944d5684e3d0851eb40b25e'
FOLD = 'a73a8995fca0cd7e5802b2d4de8dbadef73f9e1a5af21034141ceba190a17a8e'
IMAGES = {'compiler':'1c92bc0efa3059bbecb4a8ccbb64eab6ae655d2ae38bf1aa5b65f453d5a50367',
          'wide':'33758efb2748dce71af98d70e57d60f18e45e80951e2ef4898c49d166e5e3315'}
CHANGED = {'qtyped','qresponse'}
ADDED = ['qdeclaration_counts']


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
    for name in ('declarations.hia.inc','declarations.len','probe.hia.inc','definition.v3.fixture','view.v4.fixture','caller.v4.fixture'):
        need((HERE/name).read_bytes() == (out/name).read_bytes(), name+' recipe')


def apply(out, call):
    def raw(name):
        return (out/name).read_bytes()
    for source,tool in [('resize.hepta','resize'),('editor.hepta','editor')]:
        need(call(out/'base-compiler', raw(source)) == raw(tool), 'author '+source)
    need(call(out/'resize', raw('declarations.len')+raw('author.hepta')) == raw('editor.hepta'), 'editor source')
    need(call(out/'base-wide',raw('reader.hepta')) == raw('reader'), 'reader image')
    bundle = raw('original')
    plan = raw('declarations.hia.inc')
    request = bundle+plan
    count, size = raw('declarations.len')[:6], raw('declarations.len')[6:]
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
    need(edits == 6 and output == raw('controller') == call(out/'editor',request), 'exact author replay')
    for name,at in [('compiler',1668636),('wide',1668722)]:
        prior = raw('prior-'+name+'.hepta')
        need(prior[at:at+len(bundle)] == bundle, 'parent source window')
        expected = prior[:at]+output+prior[at+len(bundle):]
        need(expected == raw(name+'.hepta'), 'exact source')
    return edits


def declarations(old,new):
    before = {fn['name']:fn for fn in old['functions']}
    after = {fn['name']:fn for fn in new['functions']}
    names = list(before)
    where = names.index('qtyped')+1
    need(len(names)==938 and list(after)==names[:where]+ADDED+names[where:],'ordered declarations')
    need({k for k in before if before[k]!=after[k]}==CHANGED,'changed controller functions')
    for key in CHANGED:
        for field in ('effects','returns'):
            need(before[key][field]==after[key][field],'same effects and result')
    def calls(name,target):
        return [op['args'] for block in after[name]['blocks'] for op in block['ops']
                if op['op']=='call' and op['attrs']['function']==target]

    need(calls('qresponse','qtyped')==[['d','n','s','first']],'exact type session')
    need(calls('qtyped','qdeclaration_counts')==[['session','initial','word32','word48']],
         'response counters')
    helper = after['qdeclaration_counts']
    constants = {op['attrs']['value'] for block in helper['blocks'] for op in block['ops']
                 if op['op']=='const'}
    need({32768,128,3544424549871339848}.issubset(constants),'session and limits')
    need([k for k in after if calls(k,'qdeclaration_counts')]==['qtyped'],'only initializer')
    need(calls('pipeline','a0')==[['s','c','d','bounded']],'required Core checker')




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
    need(checked['bodies'](doc)==939,'full declarations')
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


def run(out, prior, fold_path, *extra):
    cold = extra[:2]
    base = Path(extra[2]).resolve(strict=True) if len(extra)>2 else HERE.parent/'elaborate/controls.py'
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
    need(digest(controls.read_bytes())=='2b8aeaf9301c3214a87b0b1edec2a76536222191040f67ad746148deb10e6ec6','controls')
    need(digest(base.read_bytes())=='2e01e2cb35192d80a0b64ba93ded2fd821cc773ba33e8640069d3c11450b0e56','earlier composite cases')
    origin = Path(extra[3]).resolve(strict=True) if len(extra)>3 else HERE.parent/'origins/controls.py'
    need(digest(origin.read_bytes())=='c8ef60b611df1393c0b589d546b8f7a3a22e832adb677c882fce9f124d5ae251','previous origin cases')
    original = (out/'compiler.hepta').read_bytes().split(b'\n',1)
    source = original[0]+b'\n'+(HERE/'probe.hia.inc').read_bytes()+original[1]
    need(source==(out/'probe.hepta').read_bytes(),'probe source')
    probe = (out/'probe').read_bytes()
    need(probe==call(out/'second/wide',source) and digest(probe)=='e2376a0de708e3ff8c18e1e2f161bfe3d892dbabe9fdbf741fc8f62dbe1783c5','probe image')
    tests = runpy.run_path(str(controls))['run'](
        out,runpy.run_path(str(base)),runpy.run_path(str(origin)),call)
    inputs(out)
    return dict(schema='hepta.hia.selfhost-capacity.declarations.v1',compiler=outputs,
                probe_sha256=digest(probe),edits=edits,changed=sorted(CHANGED),added=ADDED,tests=tests,inputs_sha256=PINS,
                b3_flat_sha256=digest(b3),driver_sha256=digest(Path(__file__).read_bytes()),
                bootstrap=checked['custody'](Path(cold[0]).resolve(strict=True),cold[1]) if cold else None,
                released=False,default_changed=False,arbitrary_composite_equivalence=False,
                whole_machine_code_refinement_proven=False)


if __name__=='__main__':
    if len(sys.argv) not in (2,4,6,8):
        raise SystemExit('Usage: python3 -IB check.py BUILD [PRIOR_CAPACITY FOLD_CHECK [COLD SHA [ELABORATE_CONTROLS ORIGINS_CONTROLS]]]')
    prior = Path(sys.argv[2]).resolve(strict=True) if len(sys.argv)>=4 else HERE.parent
    fold = Path(sys.argv[3]).resolve(strict=True) if len(sys.argv)>=4 else HERE.parent/'fold/check.py'
    with patch.dict(os.environ,{'PATH':'/usr/bin:/bin'},clear=True):
        report = run(Path(sys.argv[1]).resolve(strict=True),prior,fold,*sys.argv[4:])
    print(json.dumps(report,indent=2,sort_keys=True))
