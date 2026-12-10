"""Explicit HIA Store argument/extent admission with complete predecessors."""
from __future__ import annotations
import argparse,json,re,struct,subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from hepta.hia_agent_assembly import _parse_assembly_document
from hepta.hia_program import verify_program
from tools.generate_hia_core_register_bindings import wrappers,function,replace_word
from tools.generate_hia_relocatable_templates import assemble

ROOT=Path(__file__).resolve().parents[1]
SOURCE='examples/hia_bootstrap/service_slot_lease_store_transport.hepta'
PACKER='examples/hia_bootstrap/service_slot_lease_store_packer.hepta'
ADAPTER='tools/hia_service_slot_lease_store_unique.S'
FIXTURE='tests/fixtures/hia_service_store_admission_predecessor.json'
MAGIC=b'HIASUA01'
HOLE=439
BASE_BYTES={SOURCE:191790,PACKER:33493,ADAPTER:5087}
BASE_SHA={SOURCE:'f10deac457ffbea9f538fc65b6c5f3e410ef9d5360b11fbb79629935c9682727',PACKER:'a88f0cc37877fe43b61bb68cb0f6c5dd024fb2dde3d63f2f608d8e67f79d77d8',ADAPTER:'30f9af5b11846faa3d5e3cd11ce714b0e81c2f3a9848eb5e1963c33d47bfa054'}
BASE_TEXT_SHA='aaa1457c56d8c514d998549ae600a1f2f88e68f029b6bbed78dae03f1921d9e6'

POLICY='''def f0(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) == 64:
        if f41(s, 0) == MAGIC_WORD:
            return store_admission(s, o, w)
    return f0_before_store_admission(s, o, w)

def store_admission(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 64 or length(o) != 32 or length(w) != 0:
        return 0
    if f41(s, 0) != MAGIC_WORD:
        return 0
    operation = f41(s, 8)
    value = f41(s, 16)
    if operation == 2:
        if value != 24:
            if value < 104 or value > 1000000080:
                return 0
        i = 24
        while i < 64:
            if byte(s, i) != 0:
                return 0
            i = i + 1
        f42(o, 0, 0)
        f42(o, 8, 0)
        f42(o, 16, 0)
        f42(o, 24, 0)
        return 32
    if operation != 1 or value < 2 or value > 3:
        return 0
    first = store_argument_descriptor(s, 24)
    if first == 0:
        return 0
    second = 4294967295
    if value == 3:
        second = store_argument_descriptor(s, 35)
        if second == 0 or second == first:
            return 0
    else:
        i = 35
        while i < 46:
            if byte(s, i) != 0:
                return 0
            i = i + 1
    i = 46
    while i < 64:
        if byte(s, i) != 0:
            return 0
        i = i + 1
    f42(o, 0, first)
    f42(o, 8, second)
    f42(o, 16, 0)
    f42(o, 24, 0)
    return 32

def store_argument_descriptor(s:readbuf, start:u64) -> u64:
    index = 0
    value = 0
    while index < 11:
        digit = byte(s, start + index)
        if digit == 0:
            if value < 3:
                return 0
            return value
        if index == 10 or digit < 48 or digit > 57:
            return 0
        value = value * 10 + digit - 48
        if value > 2147483647:
            return 0
        index = index + 1
    return 0
'''

ENTRY='''_start:
 mov r15,rsp
 sub rsp,0x4980
 mov r12,rsp
 cld
 mov rdi,r12
 mov ecx,12
 xor eax,eax
 rep stosq
 movabs rax,MAGIC_WORD
 mov [r12],rax
 mov QWORD PTR [r12+8],1
 mov rbx,[r15]
 mov [r12+16],rbx
 cmp rbx,2
 jb .Larguments_captured
 mov rsi,[r15+16]
 lea rdi,[r12+24]
 call .Lcapture_descriptor
 cmp rbx,3
 jb .Larguments_captured
 mov rsi,[r15+24]
 lea rdi,[r12+35]
 call .Lcapture_descriptor
.Larguments_captured:
 call .Ladmit
 cmp eax,32
 jne .Lreject
 mov r13d,[r12+64]
 mov r14d,[r12+72]
 mov [r12+0x4910],r14d
 jmp .Lsealed_control
 .org 0xa3,0x90
.Lsealed_control:
'''

EXTENSION='''.Lcapture_descriptor:
 mov ecx,11
.Lcapture_next:
 mov al,[rsi]
 inc rsi
 mov [rdi],al
 inc rdi
 dec ecx
 test al,al
 jz .Lcapture_done
 test ecx,ecx
 jnz .Lcapture_next
.Lcapture_done:
 ret
.Lextent:
 mov rdi,r12
 mov ecx,12
 xor eax,eax
 rep stosq
 movabs rax,MAGIC_WORD
 mov [r12],rax
 mov QWORD PTR [r12+8],2
 mov [r12+16],r14
 call .Ladmit
 cmp eax,32
 jne .Lreject
 jmp .Lprivate_output
.Ladmit:
 mov rdi,r12
 mov esi,64
 lea rdx,[r12+64]
 mov ecx,32
 lea r8,[r12+96]
 xor r9d,r9d
 lea rax,[rip+.Lpolicy_hole+4]
 movsxd r10,DWORD PTR [rip+.Lpolicy_hole]
 add rax,r10
 sub rsp,8
 call rax
 add rsp,8
 ret
'''

def checked(raw,path):
    if type(raw) is not bytes or len(raw)!=BASE_BYTES[path] or sha256(raw).hexdigest()!=BASE_SHA[path]:
        raise ValueError('complete Store predecessor differs: '+path)
    return raw

def fixture(root=ROOT):
    record=json.loads((Path(root)/FIXTURE).read_bytes())
    if set(record)!={'schema','sources'} or record['schema']!='hepta.hia.store-admission-predecessor.v1':
        raise ValueError('Store predecessor fixture schema differs')
    if set(record['sources'])!={PACKER,ADAPTER}:
        raise ValueError('complete Store predecessor fixture domain differs')
    return {name:checked(value.encode('ascii'),name) for name,value in record['sources'].items()}

def source_transform(base):
    text=checked(base,SOURCE).decode('ascii')
    if text.count('fn f0(')!=1 or '"function":"f0"' in text:
        raise ValueError('original Store entry identity differs')
    header,body=text.split('\n',1)
    body=body.replace('fn f0(','fn f0_before_store_admission(',1)
    retained=header+'\n'+body
    additions=wrappers(retained,POLICY.replace('MAGIC_WORD',str(int.from_bytes(MAGIC,'little'))),
                       'service_store_admission')
    return (header+'\n'+additions+body).encode('ascii')

def source_predecessor(raw):
    if sha256(raw).hexdigest()==BASE_SHA[SOURCE]:return checked(raw,SOURCE)
    text=raw.decode('ascii')
    at=text.find('\nfn f0_before_store_admission(')
    if at<0:raise ValueError('complete retained Store entry is absent')
    base=(text.split('\n',1)[0]+text[at:].replace(
        '\nfn f0_before_store_admission(','\nfn f0(',1)).encode('ascii')
    checked(base,SOURCE)
    if source_transform(base)!=raw:raise ValueError('complete Store admission source differs')
    return base

def original_text(source):
    checked(source,ADAPTER)
    output=bytearray()
    for line in source.decode('ascii').splitlines():
        stripped=line.strip()
        if stripped.startswith('.byte '):
            output.extend(int(value.strip(),0) for value in stripped[6:].split(','))
        elif stripped=='.long 0':
            if len(output)!=HOLE:raise ValueError('original Store call hole offset differs')
            output.extend(bytes(4))
    raw=bytes(output)
    if len(raw)!=1405 or sha256(raw).hexdigest()!=BASE_TEXT_SHA:
        raise ValueError('complete original Store carrier text differs')
    return raw

def bytes_lines(raw):
    return ''.join(' .byte '+','.join(str(value) for value in raw[at:at+16])+'\n'
                   for at in range(0,len(raw),16))

def adapter_transform(base):
    raw=original_text(base)
    magic=str(int.from_bytes(MAGIC,'little'))
    return ('/* Store admission is evaluated by the existing HIA owner. */\n'
        '.intel_syntax noprefix\n.text\n.global _start\n'+
        ENTRY.replace('MAGIC_WORD',magic)+bytes_lines(raw[0xa3:0xe8])+
        ' jmp .Lextent\n .org 0x105,0x90\n.Lprivate_output:\n'+
        bytes_lines(raw[0x105:HOLE])+
        '.global service_store_policy_hole\nservice_store_policy_hole:\n.Lpolicy_hole:\n .long 0\n'+
        bytes_lines(raw[HOLE+4:0x568])+'.Lreject:\n'+
        bytes_lines(raw[0x568:])+EXTENSION.replace('MAGIC_WORD',magic)+
        '.section .note.GNU-stack,"",@progbits\n').encode('ascii')

def assembled_text(source):
    with TemporaryDirectory(prefix='hia-store-admission-object-') as directory:
        obj=assemble(Path(directory),ADAPTER,source)
    if obj[:7]!=b'\x7fELF\x02\x01\x01' or struct.unpack_from('<HH',obj,16)!=(1,62):
        raise ValueError('Store adapter is not a complete x86-64 relocatable object')
    start=struct.unpack_from('<Q',obj,40)[0]
    width,count,strings=struct.unpack_from('<HHH',obj,58)
    if width!=64 or not 0<strings<count or start+count*width>len(obj):
        raise ValueError('Store object section directory differs')
    sections=[struct.unpack_from('<IIQQQQIIQQ',obj,start+width*index) for index in range(count)]
    def body(row):
        if row[4]+row[5]>len(obj):raise ValueError('Store object section is incomplete')
        return obj[row[4]:row[4]+row[5]]
    names=body(sections[strings]);named={}
    for index,row in enumerate(sections):
        end=names.find(b'\0',row[0])
        if end<0:raise ValueError('Store object section name is incomplete')
        name=names[row[0]:end].decode('ascii')
        if name in named:raise ValueError('Store object section names are not unique')
        named[name]=(index,row)
        if row[1] in (4,9) and row[5]:raise ValueError('Store carrier contains an unbound relocation')
    index,section=named['.text'];raw=body(section);symbols={}
    for row in sections:
        if row[1]!=2:continue
        if row[9]!=24 or row[5]%24 or row[6]>=len(sections):
            raise ValueError('Store symbol table shape differs')
        table,spellings=body(row),body(sections[row[6]])
        for at in range(0,len(table),24):
            name,info,other,owner,value,size=struct.unpack_from('<IBBHQQ',table,at)
            end=spellings.find(b'\0',name)
            if end<0:raise ValueError('Store symbol spelling is incomplete')
            spelling=spellings[name:end].decode('ascii')
            if spelling in ('_start','service_store_policy_hole'):
                if spelling in symbols or owner!=index:raise ValueError('Store entry symbol differs')
                symbols[spelling]=value
    if symbols!={'_start':0,'service_store_policy_hole':HOLE} or raw[HOLE:HOLE+4]!=bytes(4):
        raise ValueError('original Store entry and single call hole changed')
    return raw,obj

def original_prefix(packer,carrier):
    text=checked(packer,PACKER).decode('ascii')
    result,written=bytearray(1581),bytearray(1581)
    for name in ('f6','f7','f8'):
        values={}
        for line in function(text,name).group().splitlines():
            constant=re.fullmatch(r'  (\w+):u64 = const\(\) \{"value":([0-9]+)\}',line)
            if constant:
                values[constant[1]]=int(constant[2]);continue
            call=re.fullmatch(r'  (\w+):u64 = call\(v0,(\w+),(\w+),(\w+)\) \{"function":"f3"\}',line)
            if call:
                at,value,size=(values[variable] for variable in call.groups()[1:])
                if not 1<=size<=8 or at+size>len(result) or any(written[at:at+size]):
                    raise ValueError('complete original Store prefix write domain differs')
                result[at:at+size]=value.to_bytes(8,'little')[:size]
                written[at:at+size]=bytes([1])*size
                values[call[1]]=0
    if not all(written) or bytes(result[176:])!=carrier:
        raise ValueError('complete original HIA prefix does not equal its actual carrier')
    return bytes(result)

def packer_transform(base,before_source,after_source,after_carrier):
    before_carrier=original_text(before_source)
    prefix=original_prefix(base,before_carrier)[:176]+after_carrier
    if not 1536<len(prefix)<=2304:
        raise ValueError('Store prefix no longer fits its three original source functions')
    text=checked(base,PACKER).decode('ascii')
    changed=replace_word(text,'f0','v57',1581,len(prefix))
    changed=replace_word(changed,'f0','v101',1581,len(prefix))
    changed=replace_word(changed,'f0','v97',962,len(after_carrier)-HOLE-4)
    before_words=struct.unpack('<8Q',sha256(before_source).digest()+sha256(before_carrier).digest())
    after_words=struct.unpack('<8Q',sha256(after_source).digest()+sha256(after_carrier).digest())
    for index,(before,after) in enumerate(zip(before_words,after_words,strict=True)):
        changed=replace_word(changed,'adapter_binding','word'+str(index),before,after)
    changed=replace_word(changed,'adapter_binding','word8',1405,len(after_carrier))
    retained=changed
    for name in ('f6','f7','f8'):
        match=function(retained,name)
        retained=retained[:match.start()]+retained[match.end():]
    authored=[]
    for index,start in enumerate(range(0,len(prefix),768),6):
        lines=['def f'+str(index)+'(o:mutbuf) -> u64:']
        for at in range(start,min(start+768,len(prefix)),8):
            part=prefix[at:min(at+8,start+768,len(prefix))]
            lines.append('    f3(o, '+str(at)+', '+str(int.from_bytes(part,'little'))+', '+str(len(part))+')')
        lines.append('    return 0');authored.append('\n'.join(lines))
    replacements=wrappers(retained,'\n\n'.join(authored)+'\n','service_store_prefix')
    for name in ('f6','f7','f8'):
        match=function(changed,name)
        changed=changed[:match.start()]+function(replacements,name).group()+changed[match.end():]
    for name in ('f1','f2','f3','f4','f5'):
        if function(text,name).group()!=function(changed,name).group():
            raise ValueError('retained complete Store packer helper changed: '+name)
    return changed.encode('ascii')

def generated(root=ROOT):
    root=Path(root);original=fixture(root)
    source=source_predecessor((root/SOURCE).read_bytes())
    adapter=adapter_transform(original[ADAPTER])
    before_carrier=original_text(original[ADAPTER])
    carrier,obj=assembled_text(adapter)
    if (len(carrier)<=len(before_carrier) or carrier[0xa3:0xe8]!=before_carrier[0xa3:0xe8]
            or carrier[0x105:1405]!=before_carrier[0x105:]):
        raise ValueError('retained complete Store custody/syscall/deadline carrier differs')
    outputs={SOURCE:source_transform(source),ADAPTER:adapter,
             PACKER:packer_transform(original[PACKER],original[ADAPTER],adapter,carrier)}
    for path,raw in outputs.items():
        current=(root/path).read_bytes()
        before=source if path==SOURCE else original[path]
        if current not in (before,raw):
            raise ValueError('unrelated complete Store source endpoint: '+path)
        if len(raw)>1<<20:raise ValueError('original Store source limit exceeded: '+path)
        if path.endswith('.hepta'):
            doc=_parse_assembly_document(raw);verify_program(doc)
            counts=(len(doc['functions']),sum(len(f['blocks']) for f in doc['functions']),
                    sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']),
                    max(len(f['blocks']) for f in doc['functions']))
            if any(value>bound for value,bound in zip(counts,(128,1536,8192,256),strict=True)):
                raise ValueError('original Store compiler limit exceeded: '+path+' '+str(counts))
    if source_predecessor(outputs[SOURCE])!=source:
        raise ValueError('complete original Store HIA inverse differs')
    return outputs

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args();rows=[]
    for name,raw in generated().items():
        path=ROOT/name;changed=path.read_bytes()!=raw
        if args.check and changed:raise ValueError('current Store admission endpoint differs: '+name)
        if not args.check and changed:path.write_bytes(raw);path.chmod(0o644)
        rows.append({'path':name,'bytes':len(raw),'sha256':sha256(raw).hexdigest(),'changed':changed})
    print(json.dumps({'outputs':rows,'complete_predecessor_inverse':True,
        'native_paths_added':[],'native_paths_deleted':[],'native_limits_changed':False,
        'whole_cold_qualified':False},sort_keys=True))

if __name__=='__main__':main()
