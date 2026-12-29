"""Independent checks for two HIA developer commands, without issuing a release receipt."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import os
import struct
import subprocess
import sys
from unittest.mock import patch

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
SYS = ROOT/'examples/hia_bootstrap'
sys.path.insert(0,str(ROOT))
from hepta import hia_agent_assembly as asm
from hepta import hia_program as core
from tools.hia_selfhost_capacity import count_nodes
from tools.build_hia_json_preflight import admit_cold_build
from tests.test_hia_core_admission_native import wire,borrowed_owner
from tools.hia_word_memory_cases import owned_program

MIB = 1<<20
OLD = '1c306778d03dac0e21b5027864b55d908126b7c9dcb152e5be2ac37d7062869b'
CHECK = 'a3d4dcfcb67b22d43cfa59fe2c2ce41d37487dc1f6d00d4e677642d57554e84c'
LEGACY = '4cbe4f9fcad3c9b5156622e170a05a5aae1ab70fb63a2bac77d3d443975590ad'
FLOW = 'f4fbaf5ecc15e94b1623f00f3a8d6cb829eb37a77e01842bd540d3b9fccbd8e8'


def need(value,context):
    if not value:
        raise ValueError(context)


def digest(data):
    return sha256(data).hexdigest()


def call(tool,raw,status=0,output=True):
    result = subprocess.run([tool],input=raw,capture_output=True,env={'PATH':''},timeout=180)
    need(result.returncode==status and not result.stderr and
         (bool(result.stdout)==(status==0 and output)),tool.name+' on '+digest(raw))
    return result.stdout


def refusal(fn,*args):
    try:
        fn(*args)
    except core.HIAProgramRejected as error:
        return error.code
    raise ValueError('expected refusal')


def bodies(doc):
    # Compare only the declarations and bodies. Keep the public document limit in every test.
    functions,blocks = core._reference_primitive_structure(doc)
    interfaces = core._function_interfaces(functions)
    for name,fn in functions.items():
        core._verify_function(doc['schema'],fn,blocks[name],interfaces)
    return len(functions)


def old_source(path,expected):
    raw = path.read_bytes()
    need(digest(raw)==expected,'frozen '+path.name)
    return raw


def raised(original,fn_index,result,old,new):
    doc = asm.assemble_program(original).as_dict()
    changes = 0
    for block in doc['functions'][fn_index]['blocks']:
        for op in block['ops']:
            if op['op']=='const' and op['out'][0]['name']==result:
                need(op['attrs']=={'value':old},'unexpected budget')
                changes += 1
                op['attrs']['value'] = new
    need(changes==1,'budget cardinality')
    return doc


def literals(fn):
    need(len(fn['blocks'])==1,'single CLI template block')
    constants,values = {},bytearray()
    for op in fn['blocks'][0]['ops']:
        if op['op']=='const':
            constants[op['out'][0]['name']] = op['attrs']['value']
        if op['op']=='call' and op['attrs']['function']=='f45':
            value,width = (constants[arg] for arg in op['args'][2:])
            values.extend(value.to_bytes(width,'little'))
    return values


def expand(original,positions):
    # mmap, read capacity, input limit, output start and length, scratch start
    # and length, response limit, write start. All positions are literal operands.
    before = (3*MIB,MIB+1,MIB,MIB,MIB,2*MIB,MIB,MIB,MIB)
    after = (32*MIB,8*MIB+1,8*MIB,8*MIB,8*MIB,16*MIB,16*MIB,8*MIB,8*MIB)
    result = bytearray(original)
    for pos,old,new in zip(positions,before,after,strict=True):
        need(struct.unpack_from('<I',original,pos)[0]==old,'original CLI operand')
        struct.pack_into('<I',result,pos,new)
    return bytes(result)


def source_modules(out):
    expect = {
        'a0':raised((SYS/'core_admission.hepta').read_bytes(),1,'v28',262144,1048576),
        'r0':raised((SYS/'assembly_renderer.hepta').read_bytes(),19,'v5',MIB,8*MIB),
    }
    inputs = {'a0':'a0.source','r0':'r0.source','m0':'m0.source','larger':'extended.hepta'}
    docs = {}
    for name,item in inputs.items():
        doc = asm.assemble_program((out/item).read_bytes()).as_dict()
        if name in expect:
            need(doc==expect[name],'unchanged module except resource parameter')
        docs[name] = doc
    old_source(out/'m0.source','a8f034d5cf9e8045f647d12560eace9abf0582524c72f3b3f7894c435810c9d6')
    original = docs['m0']['functions'][107]
    enlarged = docs['larger']['functions'][107]
    need(expand(literals(original),(224,277,299,313,318,326,332,344,355))==literals(enlarged),
         'exact literal sequence')
    restored = deepcopy(docs['larger'])
    template = restored['functions'][107]['blocks'][0]
    old_ops = {op['out'][0]['name']:op for op in original['blocks'][0]['ops'] if op['out']}
    kept = []
    for op in template['ops']:
        name = op['out'][0]['name'] if op['out'] else None
        if name in ('input_hi','output_hi'):
            need(op['op']=='const' and op['out'][0]['type']=='u64','new CLI scalar')
            continue
        if name in ('v60','v83','v111','v113','v115','v117','v133'):
            need(op['op']=='const','CLI parameter')
            op['attrs'] = old_ops[name]['attrs']
        if name in ('v101','v140'):
            need(op['args'][2]==('input_hi' if name=='v101' else 'output_hi'),'CLI reused scalar')
            op['args'][2] = old_ops[name]['args'][2]
        kept.append(op)
    template['ops'] = kept
    need(restored==docs['m0'],'no other compiler changes')
    return docs


def contents(out,docs,name):
    entry = (HERE/'entry.hia.inc').read_bytes()
    expected = asm._parse_assembly_document(entry)
    pieces = [entry]
    checks = {}
    for key in ('a0','r0','m0' if name=='compiler' else 'larger'):
        alias = 'm0' if key=='larger' else key
        fns = deepcopy(docs[key]['functions'])
        mapping = {fn['name']:(alias if i==0 else 'module'+alias+'_'+fn['name'])
                   for i,fn in enumerate(fns)}
        for fn in fns:
            fn['name'] = mapping[fn['name']]
            for block in fn['blocks']:
                for op in block['ops']:
                    if op['op']=='call':
                        attrs = op['attrs']
                        attrs['function'] = mapping[attrs['function']]
        piece = (out/(key+'.inc')).read_bytes()
        rendered = asm.assemble_program(entry.splitlines(keepends=True)[0]+piece)
        need(rendered.as_dict()['functions']==fns,'provider renaming')
        pieces.append(piece)
        expected['functions'].extend(fns)
        checks[alias] = rendered.sha256
    source = (out/(name+'.hepta')).read_bytes()
    raw = (out/(name+'.json')).read_bytes()
    document = json.loads(raw)
    need(source==b''.join(pieces) and document==expected and bodies(document)==244,'whole checked program')
    need(refusal(core.verify_program,raw)=='E_HIA_LIMIT','unchanged document gate')
    call(out/'hia-verify-core',raw,3,False)
    call(out/'candidate',raw,0,False)
    flat = b'hia-asm.v1 hepta.hia.program.v9 selfhost\n'+source.split(b'\n',1)[1]
    call(out/'emitter',flat,2)
    ordinary = call(out/'emitter',source)
    actual = (out/'seed'/name).read_bytes()
    need(expand(ordinary,(242,301,341,366,371,379,385,413,430))==actual,
         'only the nine selected CLI operands changed')
    for stage in ('seed','first','second'):
        need((out/stage/name).read_bytes()==actual,'changed generation')
    need(call(out/'second/wide',raw)==actual,'single-command reproduction')
    need(call(out/'second/wide',json.dumps(document,sort_keys=True,separators=(',',':')).encode())==actual,
         'independent JSON key order')
    functions = document['functions']
    blocks = [b for fn in functions for b in fn['blocks']]
    return dict(components=checks,functions=len(functions),blocks=len(blocks),
                instructions=sum(len(b['ops']) for b in blocks),nodes=count_nodes(document),
                wire_bytes=len(raw),wire_sha256=digest(raw),source_bytes=len(source),
                source_sha256=digest(source),image_bytes=len(actual),image_sha256=digest(actual),
                ordinary_output_sha256=digest(ordinary),original_refusal='E_HIA_LIMIT',
                flat_refused=True,sorted_reproduction=True)


def custody(cold,pin):
    report = old_source(cold,pin)
    outer = json.loads(report)
    nested = old_source(Path(outer['nested_report']),outer['nested_report_sha256'])
    last = json.loads(nested)['generations'][-1]
    compiler = old_source(Path(last['produced_image']),last['produced_sha256'])
    inputs = admit_cold_build(compiler,report)
    for stem in ('selfhost','core_admission','assembly_renderer','native_filter_packer','assembly_core_frontend'):
        path = SYS/(stem+'.hepta')
        old_source(path,inputs[path.relative_to(ROOT).as_posix()])
    return dict(cold_sha256=pin,b3_sha256=digest(compiler),base_sources=len(inputs))


def controls(out):
    command = out/'second/compiler'
    wide = out/'second/wide'
    wrong = wire(borrowed_owner())
    need(refusal(core.verify_program,wrong)=='E_HIA_LOAN','loan refusal')
    for tool in (command,wide):
        call(tool,wrong,2)
        for label in ('missing','duplicate','entry'):
            call(tool,(out/(label+'.json')).read_bytes(),2)
        call(tool,b' '*(8*MIB+1),3)
    doc = owned_program()
    for v in (6,7,8):
        changed = wire(dict(doc,schema='hepta.hia.program.v'+str(v)))
        refusal(core.verify_program,changed)
        call(command,changed,2)
    source = (SYS/'selfhost.hepta').read_bytes()
    document = call(out/'parse',source)
    need(core.verify_program(document).sha256==asm.assemble_program(source).sha256,'B3 source')
    image = call(command,document)
    need(digest(image)=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96' and
         call(wide,document)==image,'B3 flat image')
    aggregate = old_source(out/'aggregate.json','8cfbc99bd11104d563abaf834baca8069bbac137dcc34da472cdf4f0ff67258f')
    flow = call(command,aggregate)
    need(digest(flow)==FLOW and flow==(out/'second/flow').read_bytes(),'original application image')
    extended = call(wide,aggregate)
    need(expand(flow,(242,301,341,366,371,379,385,413,430))==extended,'second application envelope')
    return dict(aggregate_sha256=digest(aggregate),filter_sha256=digest(flow),
                filter_bytes=len(flow),large_filter_sha256=digest(extended),
                b3_core_wire_sha256=digest(document),b3_image_sha256=digest(image),
                ownership_refused=True,old_word_schemas_refused=[6,7,8],oversized_input_refused=True)


def audit(out,*extra):
    for name,pin in {
        'emitter':LEGACY,'candidate':CHECK,'hia-verify-core':OLD,
        'parse':'ccffbb8013a829b0bfe30b1e4f93c63460248fcc89f6ab228a05b5504b49ae9c',
        'second/compiler':'771a407c6c4a4cf232552c7f98d6d7f07bdee65bbcfb7d8a4560fe8bb2a98fc8',
        'second/wide':'54febb609ebd03efa6bbb5bef8f842a455d0dc79726e5f1f65b9bcbe75a01d0d',
        'compiler.json':'bf73bdb0068852592a58d074e60f54609a066b70af0067747d49f57fd62fc4c1',
        'wide.json':'94fa91cdc554a7fe6a5474997090580fcbc0770e3817b3e862c8d2f1e960850e',
    }.items():
        old_source(out/name,pin)
    docs = source_modules(out)
    return dict(schema='hepta.hia.selfhost-capacity.checked-command.v1',
                bootstrap=custody(Path(extra[0]).resolve(strict=True),extra[1]) if extra else None,
                compiler=contents(out,docs,'compiler'),wide=contents(out,docs,'wide'),
                controls=controls(out),driver_sha256=digest(Path(__file__).read_bytes()),
                default_changed=False,public_release_admitted=False,
                whole_machine_code_refinement_proven=False)


if __name__=='__main__':
    if len(sys.argv) not in (2,4):
        raise SystemExit('Usage: python3 -IB check.py BUILD [COLD SHA]')
    with patch.dict(os.environ,{'PATH':'/usr/bin:/bin'},clear=True):
        result = audit(Path(sys.argv[1]).resolve(strict=True),*sys.argv[2:])
    print(json.dumps(result,indent=2,sort_keys=True))
