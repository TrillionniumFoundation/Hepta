"""Bounded Linux x86-64 tests of the six additional HIA source files."""
from argparse import ArgumentParser
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json
import sys

HERE=Path(__file__).resolve().parent
CROSS='eef7cacf109ed28c0cb2f40854965f80f48e3950d2d1dba363c830c89bc8191a'
FULL='1f585cc2d999763fad8468afc984d4f53f880cd1872e6ebab7aa97202618fa73'
REVISED='953070dd4216840b2f87fd7bbd73f082c49f355127b3f9a49f5f82e95b14a566'
CROSS_WRITE='0509d9849004970579408c8db52c07ac2cabf01924055b1827ee94ee96213d60'
WRITE=[
 dict(path='wmut.hepta',header='',output_bytes=646078,
      source='0998b3555736b5d57c3fcb34035b46d3e3d2e858646ba84efaec5693107d7a02',
      core='02ce2c21000f7d2bfe418831f9f86cd71af8ffada16a4192653c33b943517a2b',
      output='f4c40ddb2d04569b2e89d62fafb48875ec7a25977171071d767927dd386690fb'),
 dict(path='wback.hepta',header='',output_bytes=649830,
      source='0a89be0a8e92165aa13817e7865ee837cc8c013251fcf3f7ecd171e8c6bd76aa',
      core='54e1101219dffb1971503e9463bbdb3a8242e18926fda08f8a4398ee64d74e4a',
      output='385d52ddf4280f50aea9ab63614bf27d481b7f01be197183352a7613e37dd844'),
]
PREV={
 'extension.py':'2d2fd35bf5b782822ce50e2b83f7e266ff5f441a1f8c0a1f51c9b9f28a0e229b',
 'channels.py':'acce5f02e5f1762abdd5e5b193cf547946a8407b9714117ce9627880b8faad96',
 'samples_extra.py':'2562c3349ddd027b2eb53afe3a134fecfacc3d11e74c719cd9447943d70aa19e',
}
NAMES=['cross_native/pack','cross_native/route','native_help/help',
       'win64_buffer/assemble','win64_coff/assemble','win64_source/assemble']
MIB=1<<20
WINDOWS=b'x86_64-pc-windows-msvc'


def need(ok,why):
    if not ok:
        raise ValueError(why)


def parse():
    p=ArgumentParser(description=__doc__)
    for key in ('root','compiler','scratch','cross','previous'):
        p.add_argument('--'+key,type=lambda x:Path(x).resolve(strict=True),required=True)
    p.add_argument('--modules',type=lambda x:Path(x).resolve(strict=True))
    p.add_argument('--manifest',type=lambda x:Path(x).resolve(strict=True))
    p.add_argument('--replay-60',action='store_true')
    return p.parse_args()


def inventory(root):
    exp=root/'experiments'
    full=json.loads(e.pin(manifest,REVISED if revised else FULL))
    rows=full['additional']
    names=['experiments/hia_'+s+'.hepta' for s in NAMES]
    tail=[r for r in rows if r['path'] in names]
    head=[r for r in rows if r['path'] not in names]
    need([r['path'] for r in tail]==names and len(head)==60,'six sources')
    prev=dict(full,additional=head,additional_files=60,additional_emissions=276,branch_files=562)
    need(e.digest((json.dumps(prev,sort_keys=True,indent=2)+'\n').encode())==e.EXTRA,'562-file manifest')
    first=e.pin(exp/'hia_complete_nominal/native-pairs.jsonl',e.ORIGINAL)
    more=e.pin(exp/'hia_x64_additional/products.json',e.MORE)
    baseline={r['path']:r['v1_sha256'] for r in map(json.loads,first.splitlines())}
    baseline.update({r['path']:r['source_sha256'] for r in json.loads(more)['products']})
    need(len(baseline)==502,'baseline')
    baseline.update({r['path']:r['source'] for r in rows})
    need(len(baseline)==568,'disjoint')
    for name,pin in baseline.items():
        e.pin(root/name,pin)
    return head+tail


@contextmanager
def setup(args):
    global e,cross,revised,manifest
    revised=args.modules is not None
    manifest=args.manifest or args.root/'experiments/hia_dispatch_release/additional.json'
    for name,pin in PREV.items():
        need(sha256((args.previous/name).read_bytes()).hexdigest()==pin,'changed dependency '+name)
    sys.path.insert(0,str(args.previous))
    import extension as helpers
    e=helpers
    with patch.object(e,'inventory',inventory),e.setup(args):
        cross=e.entry.private(e.entry.SCRATCH/'hia-cross',e.pin(args.cross,CROSS_WRITE if revised else CROSS))
        if not revised:
            yield
            return
        # The two generated modules are separate from all 568 repository paths.
        original=e.source
        supplemental=[e.pin(args.modules/r['path'],r['source']) for r in WRITE]
        e.rows.extend(WRITE)
        def source(k):
            return original(k) if k<66 else supplemental[k-66]
        with patch.object(e,'source',source):
            yield


def prior():
    import samples_extra
    lines=[]
    for k in (53,54,*(i for i in range(60) if i not in (53,54))):
        t=e.Trial(k)
        samples_extra.run(t)
        lines.append(json.dumps(t.report(),sort_keys=True,separators=(',',':')))
    raw=('\n'.join(lines)+'\n').encode()
    need(e.digest(raw)=='4ba126e9fb6b0054e439ffca4dff7377ba9b2b04bcbda1a8bb4dc6bd247d4d1c','prior calls')
    sys.stdout.buffer.write(raw)


def frontend():
    src=e.pin(e.root/'examples/hia_bootstrap/assembly_core_frontend.hepta',
              '645052056e0678a871a88e35fe2423c7ab06530bb4a30e95668e7445fd08fc2e')
    raw=e.entry.build(e.entry.COMPILER_PATH,src.replace(b' assembly_core_frontend\n',b' pipeline_native\n',1))
    need(e.digest(raw)=='bf493b94b0ff3fe54757dd34632185a5675f8901a5d0b630dda67ac82aead323','front')
    return e.entry.private(e.entry.SCRATCH/'frontend',e.entry.filtered(raw))


def fixture(i):
    if i==64:
        return e.pin(e.exp/'hia_win64_coff/weighted.reg',
                     '67af19a188e230f3b0758011bef181ff450826a5c0f68d201d22d8d5da3f117a')
    return e.source({63:32,65:38}[i])


def core(tool,src):
    from hepta.hia_agent_assembly import assemble_program
    raw=e.entry.build(tool,src)
    need(json.loads(raw)==assemble_program(src).as_dict(),'front Core')
    return raw


def compare(t,label,payload,*,denied=False,budget=3_000_000,out=MIB):
    need(0<budget<=4_000_000,'bounded interpreter')
    n,a,b,trace=t.buffers(label,payload,out,MIB,budget=budget,denied=denied)
    need(n==0xffffffff if denied else 0<n<=out,('status',label,n))
    trace.update(nonzero_output=len(a)-a.count(0),nonzero_work=len(b)-b.count(0))
    if denied:
        # Compare the full state but consume no partial output after refusal.
        return None
    result=bytes(a[:n])
    trace.update(used=e.digest(result))
    return result


def assembled(t,request,expected):
    # The linked command uses the existing prctl-enabled startup profile.
    child=e.entry.limited_entry(cross,request,True)
    status=2 if expected is None else 0
    need(child.returncode==status and not child.stderr and
         child.stdout==(expected or b''),('integrated response',request[:40],child.returncode))
    t.checks[-1]['integrated']=dict(status=child.returncode,request=e.digest(request),
                                    response=e.digest(child.stdout),output_bytes=len(child.stdout))


def pack_checks(t,tests):
    from check_link import parts
    tag=b'HIACRS01'
    start=compare(t,'dispatch',tag+e.q(0))
    pin=('15480f22db2e481bf7099fc840cefbf05d93c96162623b48669dd009ef9eded6' if revised
         else '85ed0431b68efb6a691d3e4f2bb69a2308a50dc542689ff849a3d23e6191b782')
    need(e.digest(start)==pin,'dispatcher')
    _,symbols,calls=parts(start)
    modules='route frontend flow buffer mutable win xreg areg wreg xcheck acheck guide rollback wbuf'.split()
    if revised:
        modules+=['wmut','wback']
    need(symbols=={'hia_probe':0} and len(calls)==len(modules) and
         {name for _,name in calls}=={'hia_'+name for name in modules},'dispatch calls')
    cases=(
        (1,61,'2bfff12d806bb3e474b35790598984976d924aeebdd3467c322741adecd0a8c7'),
        (6,65,'e8b58464d73b8792398d6f90bb045d29b578d062d97e8de95a253078e6a7c2df'),
        (9,64,'408de747b2ac50478d4f97f163010c38ac4bd65add225a5d59a2ecde7798b936'),
        (12,62,'4270c1a18a1e3ea63d3329e9451861778ce6b842dbfe1f54305576d82c9b440a'),
        (14,63,'1a03639bc3938491ddc5e0fe8d6766313b4ed6db10f37decf465f1daba6827a7'))
    if revised:
        cases=(
            (1,61,'518b76a8693d948ee1d95655e793e0fd6269d69a27263453deb7cb8d457d2141'),
            (6,65,'42cb6c054671fee8ca8ae60ec5bb0bc7a51dd03dc5318a4f08984bae5263e8bd'),
            (9,64,'6040b04071f5ead8e4ddbab9771aae3054a8ed31556a6222774890fae34807b4'),
            (12,62,'dff9e51fdebc578c390d5f0ad52e26901b19ab82d80b082ba0321ca322bb52f7'),
            (14,63,'d7efbe813f92b153af8489dce7067167309f6f7a4bf39537e1fb82a49833ff69'),
            (15,66,'0d947b12ed12d18d812ef70bab5d4583ace994ab952225889f1cb01efd64fb97'),
            (16,67,'8c93a603b98efcceff5de77ce0375d30cc80b3e12b3f317d4e5fb42e8b3350a8'))
    for mode,index,pin in cases:
        name=modules[mode-1]
        body=tests[index].body
        obj=compare(t,'pack-'+name,tag+e.q(mode)+body)
        text,symbols,calls=parts(obj)
        need(text==body and symbols=={'hia_'+name:0} and not calls and e.digest(obj)==pin,'ELF '+name)
    compare(t,'unknown-mode',tag+e.q(len(modules)+1),denied=True)


def request(profile,target,src):
    return profile.encode()+b' '+target+b'\n'+src


def route_checks(t):
    raw=compare(t,'catalog',b'targets')
    catalog=json.loads(raw[16:])
    x=b'x86_64-unknown-linux-gnu'
    arm=b'aarch64-unknown-linux-gnu'
    all_targets=[x,arm,b'aarch64-linux-android',b'arm64-apple-macos13',b'arm64-apple-ios16.0',WINDOWS]
    names=[s.decode() for s in all_targets]
    expected=dict(flow=names,buffer=names,mutable=names[:5],rollback=names[:5],
                  reg=[names[0],names[1],names[5]],check=names[:2])
    if revised:
        expected.update(mutable=names,rollback=names)
    need(raw[:16]==bytes(16) and catalog['profiles']==expected and catalog['max_request_bytes']==1048560
         and catalog['effects']==dict(executes_output=False,automatic_fallback=False),'target matrix')
    assembled(t,b'targets',raw[16:])
    query=b'spec int.add.wrap'
    need(compare(t,'guide',query)==e.q(12,0)+query,'guide selector')
    tags=[b'x86_64g\n',b'linux64\n',b'android\n',b'macos13\n',b'ios16.0\n',bytes(8)]
    for j,target in enumerate(all_targets):
        src=fixture(65)
        result=compare(t,'flow-'+str(j),request('flow',target,src))
        need(result==e.q(6 if j==5 else 3)+tags[j]+src,'flow selector')
    for profile,j,mode,src in [('buffer',5,14,fixture(63)),('reg',5,9,fixture(64)),
                                ('mutable',0,5,e.source(42)),('rollback',1,13,e.source(42))]:
        result=compare(t,'select-'+profile,request(profile,all_targets[j],src))
        need(result==e.q(mode)+tags[j]+src,'profile selector')
    header=b'HIAREG01 2 sum\n'
    plan=header+b'mov r0 r1\nadd r0 r2\nret\n'
    result=e.entry.limited_entry(cross,request('reg',x,plan),True)
    need(result.returncode==0 and not result.stderr and
         e.digest(result.stdout)=='b33e9f5542c8a34bcb45b7df4ed5673ea129ccfc1182653e66db637d18dec3e0','known sum')
    inspect=header+result.stdout
    prefix=request('check',x,inspect)
    need(compare(t,'check-elf',prefix)==e.q(10)+tags[0]+inspect,'check selector')
    for profile in ('mutable','rollback','check'):
        data=request(profile,WINDOWS,inspect if profile=='check' else e.source(42))
        if revised and profile!='check':
            result=compare(t,'win-'+profile,data)
            need(result==e.q(15 if profile=='mutable' else 16,0)+e.source(42),'write selector')
            continue
        compare(t,'forbid-'+profile,data,denied=True)
        assembled(t,data,None)


def help_checks(t):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_opcodes import OPCODES
    raw=compare(t,'help',b'help')
    guide=json.loads(raw)
    keys=sorted(OPCODES)
    need(guide['opcodes']==keys and len(keys)==54,'opcodes')
    assembled(t,b'help',raw)
    demo=compare(t,'demo',b'demo')
    need(demo==guide['example'].encode() and assemble_program(demo).sha256==guide['example_core'],'demo')
    assembled(t,b'demo',demo)
    for label,query,expected in [('find',b'find buffer.',[s for s in keys if s.startswith('buffer.')]),
                                 ('near',b'near int.add.warp',['int.add.wrap'])]:
        out=compare(t,label,query)
        need(json.loads(out)==expected,label)
        assembled(t,query,out)
    spec=compare(t,'spec',b'spec int.add.wrap')
    need(json.loads(spec)['name']=='int.add.wrap','contract')
    assembled(t,b'spec int.add.wrap',spec)
    wrong=b'spec int.add.warp'
    compare(t,'unknown-opcode',wrong,denied=True)
    assembled(t,wrong,None)


def coff(obj,name,abi):
    """Read the complete envelope independently, including fixups and names."""
    from struct import pack,unpack_from
    unwind={
        'buffer':'01 07 02 00 07 01 91 00',
        'flow':'01 07 02 00 07 01 49 00',
        'framed':'01 06 03 00 06 02 02 60 01 70 00 00',
        'leaf':'',
    }
    if abi in ('mutable','rollback'):
        # Recover the unwind actions for pushes, page probes and the frame.
        pages=16 if abi=='rollback' else 0
        end=9+11*pages
        info=bytes([1,end,4+2*pages,0,end,1,145,0])
        info+=b''.join(bytes([9+11*i,1,0,2]) for i in reversed(range(pages)))
        info+=bytes([2,0x60,1,0x70])
    else:
        info=bytes.fromhex(unwind[abi])
    head=144 if info else 64
    count=3 if info else 1
    n,=unpack_from('<I',obj,36)
    text=obj[head:head+n]
    need(0<n<=8192 and len(text)==n,'text size')
    aligned=(head+n+3)&~3
    pdata=aligned+len(info)
    symbols=pdata+42 if info else aligned
    expected=bytearray(pack('<HHIIIHH',0x8664,count,0,symbols,2 if info else 1,0,0))

    def section(label,size,start,flags,reloc=0,fixups=0):
        expected.extend(pack('<8sIIIIIIHHI',label,0,0,size,start,reloc,0,fixups,0,flags))

    section(b'.text',n,head,0x60500020)
    if info:
        section(b'.xdata',len(info),aligned,0x40300040)
        section(b'.pdata',12,pdata,0x40300040,pdata+12,3)
    expected.extend(bytes(head-len(expected))+text+bytes(aligned-head-n))
    if info:
        expected.extend(info+pack('<III',0,n,0))
        for at,symbol in ((0,0),(4,0),(8,1)):
            expected.extend(pack('<IIH',at,symbol,3))
    long=name.encode()+b'\0' if len(name)>8 else b''
    label=pack('<II',0,4) if long else name.encode()
    expected.extend(pack('<8sIhHBB',label,0,1,32,2,0))
    if info:
        expected.extend(pack('<8sIhHBB',b'UWDATA',0,2,0,3,0))
    expected.extend(pack('<I',len(long)+4)+long)
    need(obj==expected,'COFF '+name)
    return dict(name=name,sections=count,text_sha256=e.digest(text),text_bytes=n)


def register_checks(t):
    for label,plan,name in [('framed',fixture(64),'weighted_fold'),
                            ('leaf',b'HIAREG01 2 sum\nmov r0 r1\nadd r0 r2\nret\n','sum')]:
        result=compare(t,label,plan)
        t.checks[-1]['coff']=coff(result,name,label)
        assembled(t,request('reg',WINDOWS,plan),result)
    wrong=b'HIAREG01 2 sum\nbad\nret\n'
    compare(t,'unknown-instruction',wrong,denied=True)
    assembled(t,request('reg',WINDOWS,wrong),None)


def source_checks(t,tool):
    profile='buffer' if t.idx==63 else 'flow'
    for i,name in [(27,'byte_at'),(32,'fold_bytes'),(38,'flow_exchange')]:
        data=e.source(i)
        doc=core(tool,data)
        accepted=(i==38)==(profile=='flow')
        label=('emit-' if accepted else 'refuse-')+name
        # Verify the two exhaustion cases under the old limit first.
        budget=3_000_000
        if i==32:
            from hepta.hia_program_runtime import HIAProgramBudgetExceeded
            symbol,=t.symbols
            try:
                t.reference(symbol,[doc,bytes(MIB),bytes(MIB)],budget)
            except HIAProgramBudgetExceeded as exc:
                need('E_HIA_BUDGET_STEPS' in str(exc),'different limit')
            else:
                raise ValueError('old limit no longer exceeded')
            budget=4_000_000
        obj=compare(t,label,doc,budget=budget,denied=not accepted)
        trace=t.checks[-1]
        if i==32:
            trace.update(exhausted_at=3_000_000)
        if accepted:
            trace['coff']=coff(obj,name,profile)
        assembled(t,request(profile,WINDOWS,data),obj)
    compare(t,'missing-core-schema',b'{}',denied=True)


def writes(t,tool):
    profile='mutable' if t.idx==66 else 'rollback'
    for index,symbol in ((42,'commit_word'),(45,'paint_bytes'),(38,None)):
        src=e.source(index)
        doc=core(tool,src)
        obj=compare(t,'emit-'+symbol if symbol else 'refuse-flow',doc,denied=symbol is None)
        if symbol:
            t.checks[-1]['coff']=coff(obj,symbol,profile)
        assembled(t,request(profile,WINDOWS,src),obj)


def run():
    tests={i:e.Trial(i) for i in range(60,68 if revised else 66)}
    front=frontend()
    for i,t in tests.items():
        if i==60:
            pack_checks(t,tests)
        elif i==61:
            route_checks(t)
        elif i==62:
            help_checks(t)
        elif i==64:
            register_checks(t)
        elif i>65:
            writes(t,front)
        else:
            source_checks(t,front)
        record=t.report()
        record['source_group']='module' if i>65 else 'repository'
        print(json.dumps(record,sort_keys=True,separators=(',',':')),flush=True)


def main():
    args=parse()
    with setup(args):
        if args.replay_60:
            prior()
        else:
            run()


if __name__=='__main__':
    main()
