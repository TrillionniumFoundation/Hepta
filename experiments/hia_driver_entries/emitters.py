"""Consume verified scalar Core and compare outputs as bytes. Never load them."""
from functools import lru_cache
import json
from drive import BOOT,need,word,q,record,digest


@lru_cache
def hosted():
    import drive
    for name,sha in REFERENCE.items():
        drive.rs.pin(drive.rs.root/'hepta'/('hia_'+name+'.py'),sha)


REFERENCE={
    'android_arm64_scalar':'d6509a26e58a873d8397f67613af8fa1d6361ba7634cd46d80033c348bf9cf1b',
    'arm64_scalar':'226f408e170451a44d63d59ef355ec58c56925b6aebbf938ecd410966a281f66',
    'machine_aarch64_elf':'5de61dd4d97d902708392a7916686b7ae02548c9b688ee20f07fa79f77fae30c',
    'machine_aarch64_macho':'1bb62a114f63f63f8d88701df5119bc0751e43eb371095b5d5ac5447f5690fe5',
    'arm64_scalar_lowering_native':'32e335c6bff858d68398ca0a6d3a3ad5eaff9617dba6809012ab96a380b75689',
    'scalar_leaf':'c14331019d253dace845e3d4f072ecfb2e2611faf482a71efbfd4ce0d8a3659b',
}


def core(width,value,op='int.add.wrap'):
    from hepta.hia_program import verify_program
    typ='u'+str(width)
    x,k,y=[dict(name=name,type=typ) for name in ('x','k','y')]
    ops=[dict(op='const',args=[],out=[k],attrs=dict(value=value)),
         dict(op=op,args=['x','k'],out=[y],attrs={})]
    block=dict(id='e',params=[x.copy()],ops=ops,term=dict(op='ret',values=['y']))
    f=dict(name='bounded_'+typ,params=[x],returns=[typ],effects=[],entry='e',blocks=[block])
    return verify_program(dict(schema='hepta.hia.program.v8',module='sample',functions=[f]))


def a64(d):
    hosted()
    from hepta.hia_arm64_scalar import emit_macos_arm64_scalar_object
    from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object
    from hepta.hia_arm64_scalar_lowering_native import scalar_lowering_packet
    packet='packet' in d.path
    lowering='lowering' in d.path
    for w,value,op in [(8,97,'add'),(32,65537,'sub'),(64,2**64-1,'mul')]:
        checked=core(w,value,'int.'+op+'.wrap')
        f=checked.as_dict()['functions'][0]
        name=f['name'].encode()
        label='u'+str(w)+'-'+op
        if packet:
            data=json.dumps(checked.as_dict(),separators=(',',':'),sort_keys=True).encode()
            expected=scalar_lowering_packet(f,f['blocks'][0])
            d.expect(label,data,expected,out=65536,work=131072)
            a64.packets[w]=d.prior[0][:len(expected)]
            continue
        if lowering:
            expected=emit_macos_arm64_scalar_object(checked)
            raw=q(len(expected.text_bytes),expected.frame_bytes)+expected.text_bytes
            native=d.expect(label,a64.packets[w],raw.ljust(2480,b'\xa5'),code=0,out=2480,work=8,
                            initial=b'Z'*8,saved=b'\xa5'*2480)
            need(native==q(len(raw)),'lowering cursor')
            a64.texts[w]=d.prior[0][16:len(raw)]
            d.facts(text=digest(expected.text_bytes),frame=expected.frame_bytes,length=len(expected.text_bytes))
            continue
        for tag,writer in [(1,emit_android_arm64_scalar_object),(2,emit_macos_arm64_scalar_object)]:
            expected=writer(checked)
            machine=a64.texts[w]
            need(machine==expected.text_bytes,'lowering differs')
            wire=b'HIAA64O1'+q(tag,len(name),len(machine),0,0,0,0)+name+machine
            raw=record(expected.object_bytes)
            native=d.expect(f'{label}-{tag}',wire,raw.ljust(4104,b'\xa5'),code=0,out=4104,work=8,
                            initial=b'Z'*8,saved=b'\xa5'*4104)
            need(native==q(len(raw)),'writer cursor')
            d.facts(text=digest(machine),product=digest(expected.object_bytes),size=len(raw)-8)
    if packet:
        d.expect('wrong-shape',b'[]',b'',code=0xfffffffb,out=65536,work=131072,denied=True)
    else:
        if lowering:
            n=2480
            bad=a64.packets[8][:40]+q(1)+a64.packets[8][48:]
        else:
            n=4104
            bad=wire[:8]+q(3)+wire[16:]
        state=d.expect('refuse',bad,b'\xa5'*n,code=0xfffffffd,out=n,work=8,initial=b'Z'*8,
                       saved=b'\xa5'*n,denied=True)
        need(state==b'Z'*8,'refusal work')


a64.packets={}
a64.texts={}


def x64(d):
    hosted()
    from hepta.hia_scalar_leaf import emit_scalar_leaf
    v=2 if 'immediates' in d.path else 1
    for value in (97,227):
        checked=core(8,value)
        plan=dict(schema=f'hepta.hia.scalar-leaf-plan.v{v}',profile=f'hepta.hia.pure-u8-sysv-leaf.x86_64.v{v}',
                  core_sha256=checked.sha256,value_registers={'x':'rdx','k':'r8','y':'r9'})
        form=0
        if v==2:
            form=1 if value<128 else 2
            plan.update(constant_forms={'k':'embedded_only'},operation_forms={'y':'rhs_simm8' if form==1 else 'rhs_simm32'})
        reference=emit_scalar_leaf(checked,machine_plan=plan)
        name=b'bounded_u8'
        header=f'HIALFV0{v}'.encode()+q(v,2,2,len(name),2,0,0)
        packet=header+q(1,8,0,0,value,int(v==2),0,0)+q(2,9,0,1,0,form,0,0)+name
        d.expect(f'scalar-{value}',packet,reference.object_bytes,out=4096)
        d.facts(text=digest(reference.text_bytes),length=len(reference.text_bytes),product=digest(reference.object_bytes))
        if v==1:
            x64.baseline[value]=len(reference.text_bytes)
        else:
            need(len(reference.text_bytes)<x64.baseline[value],'immediate form text size')
    bad=packet[:40]+q(8)+packet[48:]
    d.expect('overlap',bad,b'',out=4096,code=0xffffffff,denied=True)


x64.baseline={}


def tests():
    cases=dict(arm64_scalar_packet=a64,arm64_scalar_lowering=a64,arm64_object_container=a64,
               scalar_leaf_native=x64,scalar_leaf_immediates_native=x64)
    return {BOOT+k+'.hepta':v for k,v in cases.items()}
