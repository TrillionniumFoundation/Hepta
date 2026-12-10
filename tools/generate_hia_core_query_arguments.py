"""Move the existing query argv and hexadecimal policy into its HIA owner.

All existing query functions and the assembly body after read_input are retained
byte for byte. The adapter only transports bounded argv bytes, invokes HIA and
copies its fixed result. Complete predecessor inverses bind the source, adapter
object, template and existing link policy; no compiler or input limit changes.
"""
from __future__ import annotations
import argparse,json,re,struct
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from hepta.hia_agent_assembly import _parse_assembly_document
from hepta.hia_program import verify_program
from tools.generate_hia_core_register_bindings import wrappers,function,replace_word

ROOT=Path(__file__).resolve().parents[1]
SOURCE='examples/hia_bootstrap/core_edit/query.hepta'
ADAPTER='tools/hia_core_edit_query.S'
TEMPLATE='examples/hia_bootstrap/core_edit/nominal_adapters_b.hepta'
LINK='examples/hia_bootstrap/source_core_edit_link.hepta'
FIXTURE='tests/fixtures/hia_core_query_arguments_before.S'
MAGIC=b'HIAQAR01'
BASE_SHA={
 SOURCE:'2adde7c6905f772f0f15dbf264071c8cc63b39c9e53a35cfd2e7c653b26d1d9f',
 ADAPTER:'e1be1a4c086c8bd68ab180ce08fbb0d84bf5e6e5373a2fbe9cd52752fbe012e9',
 TEMPLATE:'e44c79faa61fded327301b83327cac0c92be8af4316808e1a74953d2bafbac87',
 LINK:'708b0ed2d1d02dba48fbf65928f1478e4e4232731f948e746a948dc7429c9cf7'}
DIGEST_VARIABLES=('v141','v147','v154','v161','v192','v198','v205','v212')
OLD_WORDS=(15459568928771718881,15614255923336360330,13704236202866439499,16794733330437756316,
 15406771083248059507,16507189179610653179,2528318494078451838,4099151742938605425)

POLICY='''def f0(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) == 136:
        if query_argument_word(s, 0) == MAGIC_WORD:
            return query_arguments(s, o, w)
    return f0_before_arguments(s, o, w)

def query_arguments(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 136 or length(o) != 48 or length(w) != 0:
        return 64
    if query_argument_word(s, 0) != MAGIC_WORD:
        return 64
    argc = query_argument_word(s, 8)
    if argc < 1 or argc > 3:
        return 64
    mode = argc - 1
    diagnostic = 0
    if argc > 1:
OPTION_CHECKS
ALIAS_CHECK
    if argc == 3:
        if query_argument_word(s, 128) != 0:
            return 64
        i = 0
        while i < 64:
            if query_argument_nibble(byte(s, 64 + i)) == 256:
                return 64
            i = i + 1
    query_argument_put(o, 0, mode)
    query_argument_put(o, 8, diagnostic)
    i = 0
    while i < 32:
        value = 0
        if argc == 3:
            value = query_argument_nibble(byte(s, 64 + i * 2)) * 16 + query_argument_nibble(byte(s, 65 + i * 2))
        store(o, 16 + i, value)
        i = i + 1
    return 0

def query_argument_nibble(value:u64) -> u64:
    if value >= 48 and value <= 57:
        return value - 48
    if value >= 97 and value <= 102:
        return value - 87
    return 256

def query_argument_word(s:readbuf, at:u64) -> u64:
    value = 0
    i = 0
    while i < 8:
        value = value | (byte(s, at + i) << (i * 8))
        i = i + 1
    return value

def query_argument_put(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 8:
        store(o, at + i, value & 255)
        value = value >> 8
        i = i + 1
    return 0
'''
def policy():
    option=b'--agent-compact\0'
    alias=b'hia-prepare-agent-edit-query\0'.ljust(32,b'\0')
    checks='\n'.join(f'        if query_argument_word(s, {48+at}) != {int.from_bytes(option[at:at+8],"little")}:\n            return 64' for at in (0,8))
    alias_condition=' and '.join(f'query_argument_word(s, {16+at}) == {int.from_bytes(alias[at:at+8],"little")}' for at in (0,8,16,24))
    return POLICY.replace('MAGIC_WORD',str(int.from_bytes(MAGIC,'little'))).replace('OPTION_CHECKS',checks).replace('ALIAS_CHECK','        if '+alias_condition+':\n            diagnostic = 1')

TRANSPORT='''_start:
 # Transport bounded argv prefixes to the existing HIA query owner.
 add rsp,8
 mov r15,rsp
 sub rsp,224
 mov r14,rsp
 mov rdi,r14
 mov ecx,28
 xor eax,eax
 rep stosq
 movabs rax,MAGIC_WORD
 mov [r14],rax
 mov rax,[r15]
 mov [r14+8],rax
 cmp rax,1
 jb arguments_captured
 mov rsi,[r15+8]
 lea rdi,[r14+16]
 mov ecx,32
 call capture_argument_bytes
 cmp QWORD PTR [r15],2
 jb arguments_captured
 mov rsi,[r15+16]
 lea rdi,[r14+48]
 mov ecx,16
 call capture_argument_bytes
 cmp QWORD PTR [r15],3
 jb arguments_captured
 mov rsi,[r15+24]
 lea rdi,[r14+64]
 mov ecx,65
 call capture_argument_bytes
arguments_captured:
 mov rdi,r14
 mov esi,136
 lea rdx,[r14+144]
 mov ecx,48
 xor r8d,r8d
 xor r9d,r9d
 call edit_query_start
 test rax,rax
 jnz HIA_status
 xor edi,edi
 mov esi,TOTAL_N
 mov edx,3
 mov r10d,34
 mov r8,-1
 xor r9d,r9d
 mov eax,9
 syscall
 cmp rax,-4095
 jae io_failure
 mov r12,rax
 lea rbp,[r12+SCR_AT]
 mov rax,[r14+144]
 mov [rbp+COMPACT_MODE],rax
 mov rax,[r14+152]
 mov [rbp+AGENT_DIAGNOSTICS],rax
 lea rsi,[r14+160]
 lea rdi,[rbp+ORIGIN_DIGEST]
 mov ecx,4
 rep movsq
 add rsp,224
 jmp read_input
capture_argument_bytes:
 test ecx,ecx
 jz capture_argument_done
 mov al,[rsi]
 inc rsi
 mov [rdi],al
 inc rdi
 dec ecx
 test al,al
 jnz capture_argument_bytes
capture_argument_done:
 ret
'''.replace('MAGIC_WORD',str(int.from_bytes(MAGIC,'little')))

def checked_base(raw,name):
    if sha256(raw).hexdigest()!=BASE_SHA[name]:raise ValueError('complete predecessor differs: '+name)
    return raw

def source_transform(base):
    checked_base(base,SOURCE)
    text=base.decode('ascii')
    if text.count('fn f0(')!=1 or '"function":"f0"' in text:raise ValueError('original entry identity differs')
    header,body=text.split('\n',1)
    body=body.replace('fn f0(','fn f0_before_arguments(',1)
    retained=header+'\n'+body
    new=wrappers(retained,policy(),'query_argument_policy')
    return (header+'\n'+new+body).encode('ascii')

def source_predecessor(raw):
    if sha256(raw).hexdigest()==BASE_SHA[SOURCE]:return raw
    text=raw.decode('ascii')
    at=text.find('\nfn f0_before_arguments(')
    if at<0:raise ValueError('complete retained query entry missing')
    header=text.split('\n',1)[0]
    base=(header+text[at:].replace('\nfn f0_before_arguments(','\nfn f0(',1)).encode('ascii')
    checked_base(base,SOURCE)
    if source_transform(base)!=raw:raise ValueError('complete query policy successor differs')
    return base

def adapter_transform(base):
    checked_base(base,ADAPTER)
    text=base.decode('ascii')
    prefix,tail=text.split('_start:\n',1)
    before,body=tail.split('\nread_input:\n',1)
    if any(x in before for x in ('register_relay','capture_argument_bytes')):raise ValueError('old adapter boundary differs')
    return (prefix+TRANSPORT+'read_input:\n'+body).encode('ascii')

def adapter_predecessor(raw,root=ROOT):
    base=checked_base((Path(root)/FIXTURE).read_bytes(),ADAPTER)
    if raw not in (base,adapter_transform(base)):raise ValueError('complete query adapter successor differs')
    return base

def object_words(base,current):
    from tools.generate_hia_relocatable_templates import assemble
    values=[]
    for source in (base,current):
        with TemporaryDirectory(prefix='hia-query-complete-object-') as tmp:
            obj=assemble(Path(tmp),ADAPTER,source)
        values.append(struct.unpack('<8Q',sha256(source).digest()+sha256(obj).digest()))
    if values[0]!=OLD_WORDS:raise ValueError('original complete adapter object differs')
    return values

def link_transform(base,words):
    checked_base(base,LINK);text=base.decode('ascii')
    for var,old,new in zip(DIGEST_VARIABLES,*words,strict=True):
        text=replace_word(text,'pin_0',var,old,new)
    return text.encode('ascii')

def link_predecessor(raw,words):
    if sha256(raw).hexdigest()==BASE_SHA[LINK]:return raw
    text=raw.decode('ascii')
    for var,old,new in zip(DIGEST_VARIABLES,*words,strict=True):
        text=replace_word(text,'pin_0',var,new,old)
    base=checked_base(text.encode('ascii'),LINK)
    if link_transform(base,words)!=raw:raise ValueError('complete query link pin successor differs')
    return base

def template_render(root,query_source):
    from tools.build_hia_core_edit import NOMINAL_ADAPTER,NOMINAL_ADAPTER_ROLES,REGISTER_RELAY,expand_register_relay
    from tools.generate_hia_relocatable_templates import render_objects
    if NOMINAL_ADAPTER_ROLES[ADAPTER]!=(TEMPLATE,1):raise ValueError('original query role differs')
    roles=tuple((name,role,b'.set HIA_NOMINAL_BUILD,1\n' if name==NOMINAL_ADAPTER else b'') for name,(path,role) in NOMINAL_ADAPTER_ROLES.items() if path==TEMPLATE)
    def read(name):
        raw=query_source if name==ADAPTER else (root/name).read_bytes()
        return expand_register_relay(raw,(root/REGISTER_RELAY).read_bytes())
    return render_objects(TEMPLATE,roles,read_source=read,zero_fill=False,literal_words=2).encode('ascii')

def generated(root=ROOT):
    root=Path(root);base_adapter=adapter_predecessor((root/ADAPTER).read_bytes(),root)
    adapter=adapter_transform(base_adapter);words=object_words(base_adapter,adapter)
    base_source=source_predecessor((root/SOURCE).read_bytes())
    base_link=link_predecessor((root/LINK).read_bytes(),words)
    old_template=checked_base(template_render(root,base_adapter),TEMPLATE)
    new_template=template_render(root,adapter)
    if (root/TEMPLATE).read_bytes() not in (old_template,new_template):raise ValueError('complete query template differs')
    result={SOURCE:source_transform(base_source),ADAPTER:adapter,TEMPLATE:new_template,LINK:link_transform(base_link,words)}
    if source_predecessor(result[SOURCE])!=base_source or link_predecessor(result[LINK],words)!=base_link:
        raise ValueError('complete query predecessor inverse failed')
    for name,raw in result.items():
        if len(raw)>1<<20:raise ValueError('original input bound exceeded: '+name)
        if name.endswith('.hepta'):
            doc=_parse_assembly_document(raw);verify_program(doc)
            counts=(len(doc['functions']),sum(len(f['blocks']) for f in doc['functions']),
              sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']),
              max(len(f['blocks']) for f in doc['functions']))
            if any(a>b for a,b in zip(counts,(128,1536,8192,256),strict=True)):
                raise ValueError('original compiler bound exceeded: '+name+' '+str(counts))
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true')
    args=parser.parse_args();outputs=generated();rows=[]
    for name,raw in outputs.items():
        path=ROOT/name;changed=path.read_bytes()!=raw
        if args.check and changed:raise ValueError('query source endpoint differs: '+name)
        if not args.check and changed:path.write_bytes(raw);path.chmod(0o644)
        rows.append({'path':name,'bytes':len(raw),'sha256':sha256(raw).hexdigest(),'changed':changed})
    print(json.dumps({'outputs':rows,'complete_predecessor_inverse':True,'native_paths_added':[],
     'native_paths_deleted':[],'compiler_limits_changed':False,'whole_cold_qualified':False},sort_keys=True))

if __name__=='__main__':main()
