"""Release metadata, tool frame translations and immutable ownership transitions."""
import json
from struct import unpack_from
import drive
from drive import BOOT,Driver,MIB,source,digest,need,q,word

E='experiments/hia_'
SHA='acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'
LIMIT=0xffffffff
SMALL=dict(out=4096,work=0)
BIG=dict(out=MIB,work=0)


def encode(data,pretty=False):
    if pretty:
        return (json.dumps(data,sort_keys=True,indent=2)+'\n').encode()
    return json.dumps(data,sort_keys=True,separators=(',',':')).encode()


def reject(d,payload,label='bad-input',**opts):
    d.expect(label,payload,b'',denied=True,code=LIMIT,**opts)


def pin(name,expected):
    return json.loads(drive.rs.pin(drive.rs.root/name,expected))


def manifest(d):
    if 'store_current' in d.path:
        cases=[('agent-store-transport',b'',SHA,
                '0ce9b620ae71bc0771323b6f17de7fa59e65885538a6b6d65980f307506375e7',
                '141e8714639e7f20fcad2a4247012e819eede4703dbe33a24a827efe19139877')]
    elif 'artifacts' in d.path:
        cases=[('worker-request',b'',SHA,
                '79cae843c3fa7080805b283be88eacaa9ef3cd735614aaa5cbfc6b31a9ec3997',
                'e418b275005ab2a48a582c1ef3d67d31cefad32d41317ba0e675923442482af4')]
    else:
        cases=[]
        for tag,kind in enumerate(('object','linker'),145):
            name=BOOT+'core_loan_module_'+kind+'.hepta'
            cases.append(('core-loan-module-'+kind,bytes([tag]),digest(drive.rs.e.COMPILER_PATH.read_bytes()),
                          drive.inventory[0][name]['sha256'],digest(source(name))))
    for role,tag,compiler,image,src in cases:
        data=dict(compiler_sha256=compiler,image_path=role+'.image.bin',image_sha256=image,
                  schema='hepta.hia.'+role+'-native.v1',source_sha256=src)
        raw=tag+bytes.fromhex(compiler+image+src)
        out=encode(data,True)
        d.expect(role,raw,out,**SMALL)
        d.facts(manifest=digest(d.prior[0][:len(out)]),role=role)
    reject(d,b'\0'+raw[1:],**SMALL)


def controller(d):
    head=E+'direct_controller/'
    before=pin(head+'original.json','b0d17b125aa3a97e6439e3ea994d52fc2ceb5a55263ff58353e335726423be7f')['files']
    after=pin(head+'products.json','52f2ba91f32472545b8fb2ed1ca18a9eaaa37575540ac52ff22784ffdd47bb85')['products']
    members={k:after[k]['sha256'] if k in after else before[k] for k in sorted(before)}
    payload=bytes.fromhex(''.join(members.values()))
    expected=encode(dict(schema='hepta.hia.mcp.controller.v26',files=members))+b'\n'
    d.expect('members',payload,expected,**SMALL)
    d.facts(count=len(members),manifest=digest(d.prior[0][:len(expected)]))
    reject(d,payload[32:]+payload[:32],**SMALL)


def store(d):
    plan=pin(BOOT+'agent_store/build-plan.json','1c869c510ad64df0a0221a85365b942a7aaa01f71fe5aaeb80f60c82562b233d')
    payload=b'M'
    manifest=b'HIAMSI01'+q(1,4,0)
    for i,m in enumerate(plan['modules']):
        name=f'module-{i}.bin'.encode()
        size=96+sum(plan['units'][n]['image_bytes'] for n in m['units'])
        bound=bytes.fromhex(m['sha256'])
        payload+=f'{size:08d}'.encode()+bound
        manifest+=name.ljust(64,b'\0')+q(size)+bound+q(m['workspace'],m['output'],m['role'])
    d.expect('module-set',payload,manifest,**BIG)
    store.wire=d.prior[0][:len(manifest)]
    d.facts(manifest=digest(store.wire),modules=4)
    reject(d,payload[:-1]+bytes([payload[-1]^1]),**BIG)


def selector(d):
    if 'stream' in d.path:
        modes=b'P'
    elif 'controller' in d.path:
        modes=b'P'
    else:
        modes=b'foFO'
    raw=source(BOOT+'bytesum.hepta')
    for mode in modes:
        text=raw
        if mode in b'oO' or 'controller' in d.path:
            role=b'selfhost_elf' if mode in b'oO' else b'selfhost_exec'
            text=raw.replace(b' selfhost\n',b' '+role+b'\n',1)
        if mode in b'FO':
            text=b'HBR1'+text
        if 'stream' in d.path:
            text=b'\4'+text
        d.expect(chr(mode),bytes([mode])+raw,text,**BIG)
        d.facts(framed=digest(d.prior[0][:len(text)]),bytes=len(text))
    reject(d,bytes([mode])+raw.replace(b'.v8 ',b'.v7 ',1),**BIG)


def pack(d):
    # Use an admitted tiny HIA executable for layout. No released roles are installed.
    path=BOOT+'bytesum.hepta'
    row=drive.inventory[0][path]
    image,_=drive.rs.e.package(row,source(path),False)
    need(digest(image)==drive.inventory[1][path],'fixture ELF')
    names='hia-compiler hia-mcp-service hia-native hia-pack hia-planner hia-release hia-select hia-writer'.split()
    assembled=b''
    for i,name in enumerate(names):
        meta=(f'{i:08d}'+'00000000'+f'{len(image):08d}'*8).encode()
        header=b'' if i else b'HIAREL01'+q(8,0)
        expected=header+q(len(name),320,len(image))+name.encode()+image
        d.expect(name,meta+image,expected,**BIG)
        assembled+=d.prior[0][:len(expected)]
        d.facts(index=i,bytes=len(expected),joined=digest(assembled))
    need(len(assembled)==len(image)*8+303,'assembled length')
    pack.blob=assembled
    reject(d,meta+b'?'+image[1:],**BIG)


def frame(d):
    helper=Driver(BOOT+'sqlite_component_adapters.hepta')
    artifact='artifacts' in d.path
    offset=2 if artifact else 0
    helper.name+='-adapters-'+str(offset)
    for i,tag in enumerate((b'S',b'T'),offset):
        d.expect('request-'+str(i),str(i).encode(),q(i),**BIG)
        n,out,_=helper(str(i),d.prior[0][:8],out=4096,work=2048)
        data=out[:n]
        body=data[72:]
        need(n==word(data,64)+72 and digest(body)==data[32:64].hex() and body[:4]==b'\x7fELF','adapter')
        helper.facts(object=digest(body),frame=digest(data))
        d.expect('body-'+str(i),tag+data,body,**BIG)
        d.facts(frame=digest(data),object=digest(d.prior[0][:len(body)]))
    d.helpers.append(helper.report())
    reject(d,tag+bytes(32)+data[32:],**BIG)


def ownership(d):
    owner=(1,0,0,b'user:local',b'')
    identity=(1,0,0,b'lease-a',b'')
    lease=(1,1,2,b'acquire-b',b'')
    call=(1,1,0,b'call-a',b'')
    def wire(step):
        ids=[identity] if step>=2 else []
        if step>=3:
            ids.append((1,0,0,b'lease-b',b''))
        owners=[(1+int(step>=7)+int(step>=8),*owner[1:])] if step>=1 else []
        leases=[lease if step<6 else (2,1,2,lease[3],b'released')] if step>=3 else []
        calls=[call if step<5 else (2,1,0,call[3],b'confirmed')] if step>=4 else []
        groups=ids,owners,leases,calls
        head=q(int(step>=1),*map(len,groups))
        body=b''
        for group in groups:
            for state,parent,link,key,receipt in group:
                head+=q(state,parent,link,len(key),len(receipt))
                body+=key+receipt
        return head+body
    def pair(a,b):
        return b'HIAOWN01'+q(16+len(a))+a+b
    for i,action in enumerate((1,3,4,5,6,7,8,9)):
        a,b=wire(i),wire(i+1)
        d.expect('event-'+str(i),pair(a,b),q(action),**SMALL)
        d.facts(before=digest(a),after=digest(b),event=action)
        reject(d,pair(b,a),'reverse-'+str(i),**SMALL)


def tests():
    return {E+'direct_artifacts/helper.hepta':manifest,E+'store_current/codec.hepta':manifest,
            BOOT+'core_loan_module_build.hepta':manifest,E+'direct_controller/manifest.hepta':controller,
            E+'direct_store/store_frame.hepta':store,E+'wide_direct/selector.hepta':selector,
            E+'direct_controller/frame.hepta':selector,E+'workspace_stream/frame.hepta':selector,
            E+'mcp_release/pack.hepta':pack,E+'direct_artifacts/artifact_frame.hepta':frame,
            E+'direct_companions/companion.hepta':frame,E+'owner_transition/gate.hepta':ownership}
