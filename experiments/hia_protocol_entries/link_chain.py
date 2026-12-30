"""JSON → typed frame → provider & consumer ET_REL → static link. Data only."""
from pathlib import PurePosixPath
from struct import unpack_from
import json
from drive import BOOT,MIB,need,digest,q,record,word,Driver

E='experiments/'
P4=E+'hia_compiler_modules_v4/sources/compiler_module_v4'
P5=E+'hia_compiler_modules_v5/sources/compiler_module_v5'
OWNERS=E+'hia_compiler_owners_modular/'
FILES={
    1:BOOT+'borrowed_module',2:BOOT+'borrowed_write_module',3:BOOT+'borrowed_cfg_module',
    4:P4,5:P5,6:BOOT+'scalar_helper_module',7:BOOT+'core_loan_module',
}
MAGIC={1:b'HIABORR1',2:b'HIABORW2',3:b'HIABORC3',4:b'HIACMPC4',5:b'HIACMPC5',6:b'HIAMODC2',7:b'HIACOLN1'}
PARAMS={1:('mutbuf',),2:('mutbuf',),3:('mutbuf',),4:('readbuf','mutbuf'),
        5:('readbuf','mutbuf','mutbuf'),6:(),7:()}
TYPE={'u64':1,'u32':3,'readbuf':6,'mutbuf':7}
PACKETS={}
OBJECTS={}
IMAGES={}


def fixtures(v,provider):
    from hepta.hia_agent_assembly import _render_assembly_document
    module='lib' if provider else 'app'
    name='f1' if provider else 'f0'
    ty='u32' if v==5 else 'u64'
    args=[dict(name='a'+str(i),type=t) for i,t in enumerate(PARAMS[v])]
    effects=['read','write','trap'] if v<=5 else []
    value=dict(name='k',type=ty)
    op=dict(op='const',args=[],out=[value],attrs=dict(value=37)) if provider else dict(
        op='call',args=[a['name'] for a in args],out=[value],attrs=dict(function='dep'))
    block=dict(id='b0',params=args,ops=[op],term=dict(op='ret',values=['k']))
    fn=dict(name=name,params=args,returns=[ty],effects=effects,entry='b0',blocks=[block])
    core=dict(schema='hepta.hia.program.v8',module=module,functions=[fn])
    if not provider and v!=7:
        core['exports']=[name]
    schema=('module-json.v1' if v==6 else f'borrow-json.v{v}' if v<=3 else f'comp-json.v{v}')
    imports=[] if provider else [dict(alias='dep',module='lib',symbol='f1',params=list(PARAMS[v]),
                                     returns=[ty],effects=effects)]
    document=dict(schema='hepta.hia.'+schema,imports=imports,exports=[dict(local=name,symbol=name)],core=core)
    json_input=json.dumps(document,sort_keys=True,separators=(',',':')).encode()
    text=_render_assembly_document(core).encode()
    version={6:2,7:1}.get(v,v)
    frame=MAGIC[v]+q(version,len(module),len(imports),1,len(text),0,0)+module.encode()
    if not provider:
        types=[TYPE[n] for n in PARAMS[v]]
        frame+=q(3,3,2,len(types),TYPE[ty],*types,*([0]*(16-len(types))),14 if effects else 0)+b'deplibf1'
    return json_input,frame+q(2,2)+name.encode()*2+text


def frontend(d,v):
    outputs=[]
    kwargs=dict(work=131072,out=MIB,patch=((40,q(1,2048,48)),))
    for provider in (True,False):
        raw,expected=fixtures(v,provider)
        kwargs["patch"]=((40,q(int(not provider),2048,48)),)
        name='lib' if provider else 'app'
        d.expect(name,raw,expected,**kwargs)
        outputs.append(d.prior[0][:len(expected)])
        d.facts(frame=digest(outputs[-1]),profile=v)
    d.expect('invalid-schema',raw.replace(b'hepta.hia.',b'bad.',1),b'',code=0xfffffffb,denied=True,**kwargs)
    if v in PACKETS:
        need(PACKETS[v]==outputs,'alternate frontends')
    PACKETS[v]=outputs


def build(d,v,frames):
    source=FILES[v]+('' if v in (4,5) else '_object')+'.hepta'
    helper=Driver(source)
    objects=[]
    for label,frame in zip(('provider','consumer'),frames,strict=True):
        n,out,state=helper(label,frame,out=MIB,work=MIB,saved=b'Z'*MIB)
        need(64<=n<=MIB and out[:7]==b'\x7fELF\x02\x01\x01' and out[16:20]==b'\1\0\x3e\0'
             and out[n:]==b'Z'*(MIB-n),(label,n,word(state,40)))
        item=out[:n]
        need(b'lib' in item and b'f1' in item,(label,'provider dependency'))
        if label=='consumer':
            need(b'app' in item and b'f0' in item,'consumer definition')
        objects.append(item)
        helper.facts(product=digest(item))
    d.helpers.append(helper.report())
    return objects


def signature(v):
    if v==7:
        return b'HIACLLN1',b'.hia_core_loan_v1.m0003appf0002f0p00r01e00',1,b'HIACLAB1'
    if v==6:
        return b'HIALNK01',b'f0',0,b''
    argc=len(PARAMS[v])
    if v<=3:
        entry=f'.hia_borrowed_v{v}_m7_r1_e0e_p01.f0'
        return f'HIABRL0{v}'.encode(),entry.encode(),argc,f'HIABABI{v}'.encode()
    head='r6m7_r1' if v==4 else 'r6m7m7_r3'
    entry=f'.hia_compiler_v{v}_{head}_e0e_p0{argc}.f0'
    return f'HIACML0{v}'.encode(),entry.encode(),argc,f'HIACABI{v}'.encode()


def linked(d,v):
    frames=PACKETS[v] if v!=7 else [fixtures(v,p)[1] for p in (True,False)]
    objects=build(d,v,frames)
    OBJECTS[v]=objects
    magic,entry,argc,descriptor=signature(v)
    def pack(items):
        return magic+q(len(items),len(entry),argc)+entry+b''.join(map(record,items))
    options=dict(out=8*MIB,work=16*MIB,cap=(65536,128))
    n,out,state=d('resolve',pack(objects),**options)
    need(256<n<=65536 and out[:7]==b'\x7fELF\x02\x01\x01' and out[16:20]==b'\2\0\x3e\0',
         ('link',n,word(state,40)))
    need(word(out,24)==0x400000+232 and out[n:]==bytes(65536-n),('image',n,word(out,24)))
    image=out[:n]
    if descriptor:
        trailer=image[-256:]
        p=unpack_from('<32Q',trailer)
        need(trailer[:8]==descriptor and p[1:4]==(v if v<7 else 1,n-256,232) and 256<=p[4]<p[7]<=p[2],
             ('descriptor',trailer[:8],p[:8]))
        expected=tuple(TYPE[t] for t in PARAMS[v])
        need(p[8:12]==(len(expected),16,3 if v==5 else 1,14 if v!=7 else 0) and
             p[12:12+len(expected)]==expected,('slots',p[8:15]))
    IMAGES[v]=image
    d.facts(profile=v,product=digest(image),objects=list(map(digest,objects)),entry=entry.decode(),size=n)
    d.expect('unresolved-provider',pack(objects[1:]),bytes(65536),code=0xffffffff,denied=True,**options)


def tests():
    tests={FILES[v]+'_frontend.hepta':(lambda d,v=v:frontend(d,v)) for v in range(1,7)}
    tests.update({OWNERS+k+'.hepta':(lambda d:frontend(d,5))
                  for k in ('frontend_bool_ops','frontend_bool_word64_ops')})
    tests.update({(FILES[v]+'_linker' if v!=6 else BOOT+'elf_static_linker')+'.hepta':
                  (lambda d,v=v:linked(d,v)) for v in range(1,8)})
    return tests
