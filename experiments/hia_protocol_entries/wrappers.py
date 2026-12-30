"""Feed linked and emitted readbacks into packaging stages. All products inert."""
from struct import pack_into
import runpy
import drive
from drive import BOOT,MIB,Driver,digest,need,word,q,record
from link_chain import IMAGES,E,OWNERS

BRIDGE=E+'hia_compiler_modules_v5_install/'
ARM=E+'hia_a64_'


def bridge(d):
    slot=d.path.endswith('slot_bridge.hepta')
    if slot:
        path=OWNERS+'generate_slot_bridge.py'
        code='f7bb673b177f9905a18f016cc2b6291fe8aaeb297bc7fd6c4a7365a88b0ceb96'
    else:
        path=BRIDGE+'generate_bridge.py'
        code='83a364878d6da6818c7ef33b10f4b78205cb19b35292b764a638f1dd0c474a45'
    drive.rs.pin(drive.rs.root/path,code)
    template=runpy.run_path(str(drive.rs.root/path))['template']
    prefix,hole=template()
    off=hole if slot else hole['call_displacement']
    image=IMAGES[5]
    raw=image[:-256]
    entry=word(image,len(raw)+32)
    envelope=(b'HIASLC01'+q(1,len(raw),entry) if slot else b'HIAV5AB1'+q(len(raw),entry,0))+raw
    target=bytearray(prefix)+raw
    pack_into('<I',target,off,len(prefix)+entry-off-4)
    d.expect('linked-v5',envelope,bytes(target),out=MIB)
    d.facts(product=digest(target),source=digest(image),entry=entry,length=len(target))
    at=24 if slot else 16
    d.expect('entry-limit',envelope[:at]+q(255)+envelope[at+8:],b'',out=MIB,denied=True,code=0xffffffff)


def embed(d):
    image=IMAGES[6]
    label=b'component_image'
    packet=b'HIAEMB01'+q(len(label),len(image),0)+label+image
    n,out,_=d('embedded',packet,out=MIB,work=0)
    need(64+len(image)<n<=MIB and out[64:64+len(image)]==image and out[:7]==b'\x7fELF\2\1\1' and
         out[16:20]==b'\1\0\x3e\0' and label in out[64+len(image):n] and not any(out[n:]),('embedded',n))
    d.facts(source=digest(image),product=digest(out[:n]))
    d.expect('bad-label',packet[:32]+b'/'+packet[33:],b'',out=MIB,work=0,code=0xffffffff,denied=True)


def writer(d):
    from samples import ARM as asm,scalar_arm,a64_words
    drive.rs.pin(drive.rs.root/'hepta/hia_machine_aarch64_elf.py',
                 '5de61dd4d97d902708392a7916686b7ae02548c9b688ee20f07fa79f77fae30c')
    from hepta.hia_machine_aarch64_elf import write_elf_object
    reader=Driver(ARM+'self/reader.hepta')
    emitter=Driver(ARM+'self/compiler.hepta')
    cap=590856
    for value in (6,73):
        text=asm.replace(b'"value":6',b'"value":'+str(value).encode())
        reader.expect(str(value),text,scalar_arm(value),out=MIB,work=MIB)
        emitter.expect(str(value),reader.prior[0][:232],a64_words(value,False),out=MIB,work=MIB)
        body=emitter.prior[0][:len(a64_words(value,False))]
        raw=write_elf_object(body,[dict(name='f0',offset=0,size=len(body),**{'global':True})],[])
        packet=b'HIA64SE1'+q(1,2,len(body),0,0,0,0)+b'f0'+body
        state=d.expect(str(value),packet,record(raw),out=cap,work=8,code=0)
        need(word(state)==8+len(raw),'ELF cursor')
        d.facts(product=digest(raw),size=len(raw),text=digest(body))
    d.helpers.extend((reader.report(),emitter.report()))
    d.expect('wrong-interface',b'HIAA64O1'+packet[8:],b'',out=cap,work=8,code=0xfffffffd,denied=True)


def image(d,label,payload,text,bss,meta=None):
    n,out,_=d(label,payload,out=MIB,work=MIB)
    used=8192+len(text)
    need(n==65536 and out[:7]==b'\x7fELF\2\1\1' and out[16:20]==b'\2\0\xb7\0' and word(out,24)==0x4000f0,
         ('header',n,word(out,24)))
    need(out[96:120]==q(used,used,65536) and word(out,160)==bss and out[8192:used]==text and not any(out[used:n]),
         (label,'A64 layout',word(out,96),word(out,160)))
    if meta is not None:
        need(out[8160:8184]==q(*meta),'service record')
    d.facts(product=digest(out[:n]),text=digest(text),bss=bss,length=n,service=meta)
    return out[:n]


def cli(d):
    from samples import ARM as assembly,a64_words
    cli.code=a64_words(6,True)
    cli.out=image(d,'assembly',assembly,cli.code,0x540000)
    altered=image(d,'changed',assembly.replace(b'"value":6',b'"value":73'),a64_words(73,True),0x540000)
    need(altered[:8192]==cli.out[:8192] and altered!=cli.out,'unchanged launcher')
    d.expect('missing-end',assembly[:-4],b'',out=MIB,work=MIB,code=0xffffffff,denied=True)


def launch(d):
    role='role_link' in d.path
    if role:
        profiles=[(82,None)]
    else:
        profiles=[(i,(i,*sizes)) for i,sizes in enumerate(((8389120,33554432),(8388608,23085120),
                                                            (160,32768),(8389120,28311616)),1)]
    for tag,meta in profiles:
        wire=bytes([tag])+cli.out
        image(d,str(tag),wire,cli.code,440*MIB if role else 0x3400000,meta)
    d.expect('dirty-padding',wire[:-1]+b'a',b'',out=MIB,work=MIB,code=0xffffffff,denied=True)


def tests():
    return {BRIDGE+'bridge_packer.hepta':bridge,OWNERS+'slot_bridge.hepta':bridge,BOOT+'elf_embed_image.hepta':embed,
            ARM+'self/writer.hepta':writer,ARM+'cli/cli.hepta':cli,ARM+'exec/exec_link.hepta':launch,
            ARM+'roles/role_link.hepta':launch}
