"""Functional checks for the 29 additional three-buffer interfaces."""
from extension import MIB,digest,entry_raw,need,pin,q,root,rows,source
import json

PACKERS={25:1,2:2,11:3,9:4,15:5,13:6}
REGISTER=b'HIAREG01 2 sum\n'
OBJECTS={}
EXAMPLES={
  3:('hia_recursive_chain/composite_v2','3acb9f0f58e8074db0a3fb1f3348ba3aa273d44e267c28bc5df8d59b0a541d95'),
  8:('hia_program/cooperative_task','dad759d0798266bbdb8238a861197b41bc841ccf5832eeb9b532db40541c367d'),
 10:('hia_program/partial_record','9c9f18f21e7d202ba9f3a75c7fb23df41e53aa1df85989ec87d50d6289d5558d'),
 14:('hia_program/generic_owned_enum','c798851110ea65ab48a04ee8e92bbb3abe007058af87f6fb35f92031e31788b1'),
 57:('hia_program/offset_copy_v5','dcab8716d7478b73ee6be9b67bd58dc946e1333467f967e3b9b1da343a36a809'),
}


def example(k):
    name,expected=EXAMPLES[k]
    return pin(root/'examples'/(name+'.hepta'),expected)


def packet(t,label,arg,o=65536,w=65536,budget=3_000_000):
    n,a,_,trace=t.buffers(label,arg,o,w,budget=budget)
    need(0<n<=o,(label,n))
    trace['used']=digest(a[:n])
    return bytes(a[:n])


def reject(t,label,data,o=65536,w=65536):
    n,_,_,_=t.buffers(label,data,o,w,denied=True)
    need(n==0xffffffff,(label,n))


def elf(obj,machine):
    need(len(obj)>64 and obj[:7]==b'\x7fELF\x02\x01\x01' and
         obj[16:20]==b'\x01\0'+machine.to_bytes(2,'little'),'ELF machine')


def macho(obj):
    need(len(obj)>32 and obj[:16]==bytes.fromhex('cffaedfe0c0000010000000001000000'),'arm64 Mach-O')


def composite(t):
    from hepta.hia_program import verify_program
    from hepta.hia_program_composite import _Elaborator
    i=t.idx
    src=example(8 if i==55 else i)
    doc=json.loads(src)
    if i==55:
        task=next(item for item in doc['types'] if item['kind']=='task')
        oracle=_Elaborator(doc)
        oracle.serial=0
        oracle._reference_helper(oracle.types.resolve(task['name']),'start')
        request=json.dumps(dict(document=doc,op='start',serial='0'),separators=(',',':')).encode()
        reply=packet(t,'start-helper',request,MIB,3*MIB,10_000_000)
        need(json.loads(reply)==dict(serial=oracle.serial,helper=oracle.helpers[-1]),'start graph')
    else:
        expected=verify_program(doc).canonical_bytes
        actual=packet(t,'lower-'+EXAMPLES[i][0].split('/')[-1],src,MIB,3*MIB,40_000_000)
        need(actual==expected,'canonical Core')
    reject(t,'missing-schema',b'{}',MIB,3*MIB)


def run(t):
    i=t.idx
    if i in (3,8,10,14,55):
        return composite(t)
    if i in PACKERS:
        tag=b'HIAXKL0'+str(PACKERS[i]).encode()
        start=packet(t,'startup',tag+q(0))
        body=entry_raw(26)
        wrap=packet(t,'embed-prefix',tag+q(1)+body)
        elf(start,62)
        elf(wrap,62)
        from check_link import parts
        _,symbols,imports=parts(start)
        wrapped,exports,fixups=parts(wrap)
        need(symbols=={'hia_probe':0} and {'hia_emit','hia_normalize'}<={s for _,s in imports},'startup ABI')
        need(exports=={'hia_prefix':0} and not fixups and wrapped==body,'packer payload')
        return reject(t,'unknown-mode',tag+q(999))
    if i in (0,1):
        spec=[(b'HIA64RT1'+q(0),'76263fcb609bd7ae69170f9f2e30408093b82bcf7c5f23da670e8d5b9eb804e4'),
              (b'HIA64ST1'+q(9320),'e71ddfb6227bd130b3ebb8c30484caa321c335ab670a048437685e3f3a3cf06b')]
        req,expected=spec[i]
        obj=packet(t,['arm-runtime','arm-start'][i],req,MIB,MIB)
        elf(obj,183)
        need(digest(obj)==expected,'support object')
        return reject(t,'truncated-request',req[:-1],MIB,MIB)
    if i in (7,58):
        from check_link import parts
        tag=b'HIAALC01'
        alloc=packet(t,'allocator',tag+q(1))
        elf(alloc,62)
        need(digest(alloc)=='6eed00d4fa4a41a37824d4d862dfaf37a43b2ccee60a81aa479f17a55add8463','allocator')
        if i==7:
            label=b'commit_word'
            payload=q(2,2,0,len(label),17,4,0,17,0)
            position=135
        else:
            label=b'work'
            payload=q(2,1,21,len(label),17,4,0,0,0)
            position=62
        probe=packet(t,'call-'+label.decode(),tag+payload+label)
        elf(probe,62)
        _,symbols,relocations=parts(probe)
        need(symbols=={'hia_probe':0} and relocations==[(position,label.decode())],'probe ABI')
        return reject(t,'unknown-mode',tag+q(0))
    if i in (6,12,20):
        body=entry_raw(26)
        req=q(1) if i==6 else q(8,128,32,64,8,76)
        reply=packet(t,'observe-prefix',req+body)
        need(reply[{6:15,12:111,20:79}[i]:]==body,'observer payload')
        return reject(t,'missing-body',req)
    if i==19:
        obj=packet(t,'mask-linefeeds',b'HIAVEC01\x01\n'+source(23))
        elf(obj,62)
        return reject(t,'missing-mask-source',b'HIAVEC01\x01\n')
    if i==22:
        for arch,machine in [('x86_64g',62),('linux64',183),('android',183),('macos13',0),('ios16.0',0)]:
            obj=packet(t,'scan-'+arch,arch.encode()+b'\n'+source(23))
            if machine:
                elf(obj,machine)
            else:
                macho(obj)
        return reject(t,'unknown-target',b'unknown\n'+source(23))
    if i==40:
        arm=bytes.fromhex('a0048052c0035fd6')
        data=b'HIASIM16'+q(4,8)+b'demo'+arm
        obj=packet(t,'simulator-demo',data)
        macho(obj)
        need(obj[320:328]==arm and obj.endswith(b'demo\0'),'simulator payload')
        return reject(t,'truncated-code',data[:-1])
    if i in (16,56):
        text=source(17)
        need(packet(t,'crlf',text.replace(b'\n',b'\r\n'),MIB,MIB)==text,'normalization')
        return reject(t,'invalid-text',b'!\0! j!',MIB,MIB)
    if i==26:
        for label,header,src in [('raw',b'HBR1',17),('read',bytes.fromhex(rows[23]['header']),23),
                                 ('read-write',bytes.fromhex(rows[44]['header']),44)]:
            need(packet(t,label,header+source(src))==header,'prefix length')
        n,_,_,_=t.buffers('plain',source(17))
        need(n==0,'no prefix')
        return reject(t,'incomplete-prefix',b'HBE1\xff\xff')
    if i==57:
        doc=example(i)
        need(packet(t,'copy-v5',doc)==doc.replace(b'hepta.hia.program.v5"',b'hepta.hia.program.v8"'),'version')
        return reject(t,'missing-version',b'{}')
    if i in (53,54):
        obj=packet(t,'assemble-sum',REGISTER+b'mov r0 r1\nadd r0 r2\nret\n')
        elf(obj,183 if i==53 else 62)
        need(b'sum\0' in obj,'register symbol')
        OBJECTS[i]=obj
        return reject(t,'unknown-instruction',REGISTER+b'unknown r0\nret\n')
    if i in (4,5):
        obj=OBJECTS[54 if i==4 else 53]
        receipt=packet(t,'check-sum',REGISTER+obj)
        need(receipt[:16]==b'HIAOKR01'+q(2) and receipt[64:]==obj,'checker receipt')
        return reject(t,'changed-object',REGISTER+obj[:-1]+bytes([obj[-1]^1]))
    raise ValueError(('no packet',t.path))
