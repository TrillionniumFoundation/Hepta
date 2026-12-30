"""Bounded module ABI comparisons. All emitted data stays inert."""
from pathlib import PurePosixPath
from struct import unpack_from
from drive import BOOT,MIB,word,q,record,digest,need

E='experiments/'
PROFILES={
    BOOT+'scalar_module_object':(b'HIAMODC1',1),
    BOOT+'scalar_helper_module_object':(b'HIAMODC2',2),
    BOOT+'core_loan_module_object':(b'HIACOLN1',1),
    BOOT+'borrowed_module_object':(b'HIABORR1',1),
    BOOT+'borrowed_write_module_object':(b'HIABORW2',2),
    BOOT+'borrowed_cfg_module_object':(b'HIABORC3',3),
    E+'hia_compiler_modules_v4/sources/compiler_module_v4':(b'HIACMPC4',4),
    E+'hia_compiler_modules_v5/sources/compiler_module_v5':(b'HIACMPC5',5),
    E+'hia_compiler_owners_modular/object_complete_ops':(b'HIACMPC5',5),
    E+'hia_compiler_owners_modular/object_recursive_ops':(b'HIACMPC5',5),
    E+'hia_compiler_owners_modular/object_recursive_bool_ops':(b'HIACMPC5',5),
    E+'hia_word64_consumers/word64_sources/object_precise_word64':(b'HIACMPC5',5),
    E+'hia_word64_consumers/word64_sources/object_recursive_bool_word64':(b'HIACMPC5',5),
}


def symbols(raw):
    need(raw[:7]==b'\x7fELF\x02\x01\x01' and unpack_from('<HH',raw,16)==(1,62),'ET_REL x86-64')
    table=word(raw,40)
    stride,count,strings=unpack_from('<3H',raw,58)
    need(stride==64 and count>2 and table+count*64<=len(raw),'section header')
    sections=[unpack_from('<IIQQQQIIQQ',raw,table+i*stride) for i in range(count)]
    def payload(i):
        a,n=sections[i][4:6]
        need(a+n<=len(raw),'payload span')
        return raw[a:a+n]
    names=payload(strings)
    text=b''
    found=[]
    for i,s in enumerate(sections):
        if names[s[0]:].startswith(b'.text\0'):
            text=payload(i)
        elif s[1]==2:
            tab=payload(i)
            need(s[9]==24 and len(tab)%24==0,'symbol table')
            strings=payload(s[6])
            for j in range(24,len(tab),24):
                idx,info,other,sec,value,size=unpack_from('<IBBHQQ',tab,j)
                if idx and sec and info&15==2:
                    name=strings[idx:strings.index(b'\0',idx)].decode('ascii')
                    need(size>0 and value+size<=sections[sec][5],'function range')
                    found.append(name)
    need(text and any('sample' in n and 'identity' in n for n in found),(found,len(text)))
    return text,found


def module(d):
    magic,version=PROFILES[d.path.removesuffix('.hepta')]
    borrowed=magic.startswith((b'HIABOR',b'HIACMP'))
    params='buf:mutbuf,x:u64' if borrowed else 'x:u64'
    effects='read,write,trap' if borrowed else ''
    document=(f'hia-asm.v1 hepta.hia.program.v8 sample\n'
              f'fn identity({params}) -> (u64) effects({effects}) entry(start)\n'
              f'block start({params})\n  ret(x)\nend\n').encode()
    frame=magic+q(version,6,0,1,len(document),0,0)+b'sample'+q(8,8)+b'identityidentity'+document
    n,out,state=d('identity',frame,out=MIB,work=MIB,saved=b'\xa5'*MIB)
    need(64<=n<=MIB and out[n:]==b'\xa5'*(MIB-n),(n,state[32:56]))
    text,names=symbols(out[:n])
    d.facts(product=digest(out[:n]),text=digest(text),symbols=names)
    bad=frame[:48]+q(1)+frame[56:]
    d.expect('reserved',bad,b'\xa5'*MIB,out=MIB,work=MIB,saved=b'\xa5'*MIB,code=0xffffffff,denied=True)


def tests():
    return {k+'.hepta':module for k in PROFILES}
