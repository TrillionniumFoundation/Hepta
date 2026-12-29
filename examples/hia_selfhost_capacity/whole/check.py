"""Independent source and byte comparisons for the selected Linux x86-64 development emitter."""
from pathlib import Path
import json
import re
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = Path.cwd()
sys.path[:0] = [str(ROOT),str(HERE.parent)]
from cases import functions,blocks
from hepta import hia_agent_assembly as asm
from hepta.hia_program import HIAProgramRejected,verify_program
from tools.generate_hia_native_filter import template
from tools.hia_selfhost_capacity import count_nodes,instruction_capacity_source
from tools.qualify_hia_selfhost import invoke
from hashlib import sha256

MIB = 1<<20
BOOTSTRAP = ROOT/'examples/hia_bootstrap'
CLI = 'a3d4dcfcb67b22d43cfa59fe2c2ce41d37487dc1f6d00d4e677642d57554e84c'
FLOW = 'f4fbaf5ecc15e94b1623f00f3a8d6cb829eb37a77e01842bd540d3b9fccbd8e8'
WIRE = '8cfbc99bd11104d563abaf834baca8069bbac137dcc34da472cdf4f0ff67258f'


def digest(raw):
    return sha256(raw).hexdigest()


def need(value,label):
    if not value:
        raise ValueError(label)


def command(tool,data,status=0,output=True):
    run = subprocess.run([tool],input=data,env={'PATH':''},capture_output=True,timeout=180)
    need(run.returncode==status and not run.stderr and bool(run.stdout)==(output and status==0),
         'unexpected result for '+tool.name+' and '+digest(data))
    return run.stdout


def layout():
    regions = [
        ('header',0,4096),('functions',4096,768*320),
        ('locals',536576,2048*16),('arguments',569344,1024),
        ('capabilities',875776,2048*24),('temporary',926464,16),
        ('queue',926480,256*8),('origins',928528,2048),
        ('names',955152,2048*24),('block_names',1004304,256*24),
        ('exports',1010448,128*48),('keywords',1016592,5536),
        ('literals',1022128,2048*8),('flags',1038512,2048),
        ('rax',1040560,16),('schema',1048568,8),
        ('blocks',MIB,9216*320),('call_graph',4000000,768*768),
        ('call_state',4589824,768*8),('known',4595968,9216),
        ('block_origins',4605184,9216*16),('relocations',4800000,64000*24)]
    end = 0
    for name,start,size in regions:
        need(start>=end and start%8==0 and size>0,'region '+name)
        end = start+size
    bound = 2*768 + 40960 + 2*9216 + 2
    need(end<=16*MIB and bound<=64000,'scratch and relocation limits')
    return dict(intervals={n:[a,a+b] for n,a,b in regions},
                bytes=16*MIB,relocation_bound=bound,
                actual_wire_must_fit=True,wire_bytes=8*MIB)


def compiler(out):
    regular = (BOOTSTRAP/'selfhost.hepta').read_bytes()
    need(regular==(out/'selfhost.hepta').read_bytes(),'B3 source')
    reference = asm.assemble_program(regular).as_dict()
    # Rebuild the expected AST by type and role, independently of splice offsets.
    constants = {45056:MIB,570368:4800000,858368:4000000,874752:4589824,
                 17408:768*(768+8),924928:4595968,930576:4605184,
                 1536:9216,8192:40960,12000:64000,262144:1<<20}
    reads = stores = remapped = 0
    for index,fn in enumerate(reference['functions']):
        for block in fn['blocks']:
            affected,ops = set(),[]
            for op in block['ops']:
                if op['op']=='const':
                    value = op['attrs']['value']
                    outvar = op['out'][0]
                    if value in (64,72) and outvar['type']=='usize':
                        affected.add(outvar['name'])
                    if value in constants:
                        op['attrs']['value'] = constants[value]
                        remapped += 1
                    elif value==128 and index in (1,6,12,114):
                        op['attrs']['value'] = 768
                        remapped += 1
                    elif index==0 and value==MIB:
                        op['attrs']['value'] = (16 if outvar['name']=='v6' else 8)*MIB
                        remapped += 1
                if op['op']=='int.cast' and ops and ops[-1]['op']=='buffer.load' and ops[-1]['args'][1] in affected:
                    previous = ops.pop()
                    need(op['args']==[previous['out'][0]['name']] and op['out'][0]['type']=='u64',
                         'function header read')
                    op = dict(op='buffer.load.u64.le',args=previous['args'],attrs={},out=op['out'])
                    reads += 1
                if op['op']=='buffer.store' and op['args'][1] in affected:
                    cast = ops.pop()
                    need(cast['op']=='int.cast' and cast['out'][0]['name']==op['args'][2],
                         'function header write')
                    op = dict(op='buffer.store.u64.le',args=op['args'][:2]+cast['args'],attrs={},out=[])
                    stores += 1
                ops.append(op)
            block['ops'] = ops
    source = (out/'backend.hepta').read_bytes()
    checked = asm.assemble_program(source)
    need((reads,stores,remapped)==(25,2,48) and checked.as_dict()==reference,'reviewed source delta')
    kernel = (out/'kernel').read_bytes()
    original = (BOOTSTRAP/'native_filter_packer.hepta').read_bytes()
    need((out/'packer.hepta').read_bytes()==original.replace(b' native_filter_packer\n',b' selfhost_exec\n',1),
         'unchanged transport')
    need((out/'frame').read_bytes()==b'HIAFLT01'+struct.pack('<Q',len(kernel))+kernel,'kernel frame')
    header,hole = template()
    expected = bytearray(header+kernel)
    struct.pack_into('<QQ',expected,96,len(expected),len(expected))
    struct.pack_into('<I',expected,hole,len(header)-hole-4)
    for name in ('emitter','first','second'):
        need((out/name).read_bytes()==expected,'embedded application '+name)
        need(command(out/name,source)==kernel,'self reproduction')
    prior = (out/'recovered.flat').read_bytes()
    need(digest(prior)=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
         and command(out/'second',regular)==prior,'original B3')
    return dict(layout=layout(),reads=reads,stores=stores,constants=remapped,
                core_sha256=checked.sha256,source_sha256=digest(source),
                executable_sha256=digest(expected),kernel_sha256=digest(kernel),
                recovered_b3_sha256=digest(prior))


def whole(out):
    raw = (out/'controller.hepta').read_bytes()
    header = raw.splitlines(keepends=True)[0]
    expected = asm._parse_assembly_document(raw)
    parts = [raw]
    images = {name:(source,image) for _,name,source,image in
              (line.split() for line in (HERE.parent/'composite/images.list').read_text().splitlines())}
    providers = []
    for line in (HERE/'providers.list').read_text().splitlines():
        alias,name,source_hash,body_hash,fragment_hash = line.split()
        name += '.hepta'
        source = (BOOTSTRAP/name).read_bytes()
        need(digest(source)==source_hash==images[name][0],'provider source')
        image = command(out/'second',source)
        need(digest(image)==images[name][1],'unchanged standalone provider')
        fns = asm.assemble_program(source).as_dict()['functions']
        mapping = {fn['name']:(alias if i==0 else 'module'+alias+'_'+fn['name'])
                   for i,fn in enumerate(fns)}
        for fn in fns:
            fn['name'] = mapping[fn['name']]
            for b in fn['blocks']:
                for op in b['ops']:
                    if op['op']=='call':
                        attrs = op['attrs']
                        attrs['function'] = mapping[attrs['function']]
        part = (out/(alias+'.inc')).read_bytes()
        need(digest(part)==body_hash and asm.assemble_program(header+part).as_dict()['functions']==fns,
             'renamed declarations and all calls')
        expected['functions'].extend(fns)
        providers.append(dict(alias=alias,functions=len(fns),source_sha256=source_hash,
                              standalone_sha256=images[name][1],bytes=len(part)))
        parts.append(part)
    source = b''.join(parts)
    wire = (out/'checked.json').read_bytes()
    need(source==(out/'whole.hepta').read_bytes() and len(source)==2038791 and
         digest(wire)==WIRE and json.loads(wire)==expected and count_nodes(expected)==542082,
         'full assembly and admitted document')
    try:
        verify_program(wire)
    except HIAProgramRejected as exc:
        need(exc.code=='E_HIA_LIMIT','public rejection')
    else:
        raise ValueError('public qualification changed')
    need(digest((out/'candidate').read_bytes())==CLI,'independent checker')
    command(out/'candidate',wire,0,False)
    machine = command(out/'second',source)
    need(digest(machine)==FLOW and all(machine==(out/name).read_bytes() for name in ('flow','direct','replay')),
         'independent direct output')
    command(out/'second',b''.join(parts[:-1]),2)
    command(out/'second',b''.join(parts[:2]+parts[1:]),2)
    fns = expected['functions']
    blocks = [b for f in fns for b in f['blocks']]
    return dict(providers=providers,functions=len(fns),blocks=len(blocks),
                operations=sum(len(b['ops']) for b in blocks),nodes=count_nodes(expected),
                source_bytes=len(source),source_sha256=digest(source),
                wire_bytes=len(wire),wire_sha256=digest(wire),machine_bytes=len(machine),
                machine_sha256=digest(machine),missing_provider_refused=True,duplicate_provider_refused=True,
                original_core_refusal='E_HIA_LIMIT')


def operations(count):
    # A new 1024-op function contributes 1022 increments plus its one and its call.
    source,value = instruction_capacity_source(8192)
    start,stop = source.index(b'fn f1('),source.index(b'fn f2(')
    original = source[start:stop]
    additions = []
    for i in range(32):
        name = ('additional%d' % i).encode()
        target = ('additional%d' % (i+1)).encode() if i<31 else b'f1'
        additions.append(original.replace(b'fn f1(',b'fn '+name+b'(').replace(b'"f2"',b'"'+target+b'"'))
    before = source[:start].replace(b'"f1"',b'"additional0"',1)
    result = before+b''.join(additions)+source[start:]
    if count==40961:
        at = result.rindex(b'  ret(')
        result = result[:at]+b'  extra:u32 = const() {"value":5}\n'+result[at:]
    return result,value+32*1022


def document(source):
    # Split at function boundaries for transport and function-inventory budgets.
    # Parse complete functions, then check the original document limit without altering it.
    header,body = source.split(b'\n',1)
    parts = re.split(rb'(?m)(?=^fn )',body)
    docs = [asm._parse_assembly_document(header+b'\n'+part) for part in parts if part]
    need(all(doc['module']==docs[0]['module'] and doc['schema']==docs[0]['schema'] for doc in docs),
         'fixture headers')
    return dict(docs[0],functions=[fn for doc in docs for fn in doc['functions']])


def boundaries(out):
    results = []
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        for key,fixture,counts,limit in [
                ('functions',functions,(192,193,255,256,257,745,768,769),768),
                ('blocks',blocks,(9216,9217),9216),
                ('operations',operations,(40960,40961),40960)]:
            for count in counts:
                source,expected = fixture(count)
                doc = document(source)
                fns = doc['functions']
                regions = [block for fn in fns for block in fn['blocks']]
                measurement = dict(functions=len(fns),blocks=len(regions),
                                   operations=sum(len(b['ops']) for b in regions),nodes=count_nodes(doc))
                need(measurement[key]==count,'fixture count')
                wire = json.dumps(doc,separators=(',',':')).encode()
                command(out/'candidate',wire,0,False)
                try:
                    verified = verify_program(doc)
                except HIAProgramRejected as exc:
                    need(exc.code=='E_HIA_LIMIT' and measurement['nodes']>262144,'unchanged Core policy')
                    public = exc.code
                    command(out/'hia-verify-core',wire,3,False)
                else:
                    public = verified.sha256
                    command(out/'hia-verify-core',wire,0,False)
                accepted = count<=limit
                executable = command(out/'second',source,0 if accepted else 2)
                if key=='functions':
                    previous = command(out/'borrowed',source,0 if count==192 else 2)
                    if count==192:
                        need(previous==executable,'prior output at the old limit')
                result = None
                if accepted:
                    label = key+str(count)
                    image = folder/(label+'.flat')
                    image.write_bytes(executable)
                    status,_ = invoke(folder,label,image,b'',capacity=8,workspace_size=8)
                    result = status['core_u32']
                    need(status['status']=='returned' and result==expected and status['abi_status']==0
                         and status['artifact_sha256']==digest(executable) and status['source_unchanged'],
                         'bounded machine execution')
                results.append(dict(measurement,group=key,accepted=accepted,source_sha256=digest(source),
                                    source_bytes=len(source),wire_sha256=digest(wire),public_core=public,
                                    image_bytes=len(executable),image_sha256=digest(executable) if accepted else None,
                                    native_return=result))
    return results


def run(out):
    need(digest((out/'emitter').read_bytes())==
         '4cbe4f9fcad3c9b5156622e170a05a5aae1ab70fb63a2bac77d3d443975590ad','experimental emitter')
    need(digest((out/'whole.hepta').read_bytes())==
         '84c38469df2dcffc328707aa6f1b05633f35c04bf1727e47ed8cd853a339aff3','aggregate text')
    need(digest((out/'borrowed').read_bytes())==
         'a4d8a66057e9660690d5251ab71c8753740bb35700898c1cac3d127a7376d3cb','prior compiler')
    need(digest((out/'hia-verify-core').read_bytes())==
         '1c306778d03dac0e21b5027864b55d908126b7c9dcb152e5be2ac37d7062869b','old verifier')
    result = dict(schema='hepta.hia.selfhost-capacity.whole-emission.v1',
                  default_changed=False,public_release_admitted=False,
                  full_machine_code_refinement_proven=False,
                  compiler=compiler(out),whole=whole(out),boundaries=boundaries(out),
                  driver_sha256=digest(Path(__file__).read_bytes()))
    return result


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,indent=2))
