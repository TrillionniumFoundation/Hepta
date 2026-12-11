"""Move two publication admission regions into their existing HIA owner.

The full predecessor is retained. Pointer bounds, overlap checks, locks,
system calls, owner dispatch, call holes, and carrier size are unchanged.
This component does not qualify the remaining publication bridge policies.
"""
from __future__ import annotations
import argparse,json,re,struct
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from hepta.hia_agent_assembly import _parse_assembly_document
from hepta.hia_program import verify_program
from tools.generate_hia_core_register_bindings import wrappers,function
from tools.generate_hia_relocatable_templates import assemble

ROOT=Path(__file__).resolve().parents[1]
SOURCE='examples/hia_bootstrap/generation_lease_owner_runtime_policy.hepta'
PACKER='examples/hia_bootstrap/generation_runtime_owned_fusion_packer.hepta'
ADAPTER='tools/hia_generation_runtime_publication_env_root_bridge.S'
FIXTURE='tests/fixtures/hia_publication_env_admission_predecessor.json'
NATIVE_PATHS=(SOURCE,PACKER,ADAPTER)
MAGIC=b'HIAPEA01'
SPANS=((0x184e,0x19d9,0x1d43,1),(0x2e73,0x3097,0x3740,2))
OWNER_HOLE=0x1134
OWNER_WRAPPER_BYTES=0
BASE_BYTES={SOURCE:35814,PACKER:345967,ADAPTER:77539}
BASE_SHA={SOURCE:'97a4513e2a3567b404ea273380d8dfc9b9bf4117c427135884cb8cef3f947cf2',PACKER:'d3b8ab15a450f35be0fa11d062452794b4cce169edf43ac4c225572f8a56996b',ADAPTER:'63e319898d07a40971deba9473e4ffd9a3ea9f5669c448220ea08832ecd79b0f'}

POLICY='''def f0(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) == 48:
        if f13(w, 0) == MAGIC_WORD:
            return publication_admission(s, o, w)
    return f0_before_publication_admission(s, o, w)

def publication_word(s:readbuf, at:u64) -> u64:
    value = 0
    index = 0
    while index < 8:
        value = value | (byte(s, at + index) << (8 * index))
        index = index + 1
    return value

def publication_admission(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) != 48 or length(o) != 0:
        return 0
    if f13(w, 0) != MAGIC_WORD or f13(w, 40) != 0:
        return 0
    version = f13(w, 8)
    if version != 1 and version != 2:
        return 0
    mode = f13(w, 16)
    capacity = f13(w, 24)
    aliased = f13(w, 32)
    if aliased > 1:
        return 0
    if version == 2 and mode >= 5:
        if mode > 6 or length(s) != 16:
            return 0
        if publication_word(s, 0) != UNPUBLISH_MAGIC:
            return 0
        if publication_word(s, 8) != mode - 5:
            return 0
        return 1
    if mode == 4:
        if length(s) < 256 or capacity < 4096:
            return 0
        magic = publication_word(s, 0)
        if magic != EXTENSION1_MAGIC and magic != EXTENSION2_MAGIC and magic != EXTENSION3_MAGIC:
            if version != 2 or magic != EXTENSION4_MAGIC or aliased != 0:
                return 0
        if publication_word(s, 8) > 6:
            return 0
        return 1
    if mode == 2:
        if length(s) < 256 or capacity < 2048:
            return 0
        if publication_word(s, 0) != FILESYSTEM_MAGIC or publication_word(s, 8) > 2:
            return 0
        return 1
    if length(s) != 128:
        return 0
    if mode == 0:
        return publication_bind_admission(s, version)
    if mode == 3:
        if publication_word(s, 0) != EFFECT_MAGIC or publication_word(s, 8) > 1:
            return 0
    else:
        if publication_word(s, 0) != QUERY_MAGIC:
            return 0
        operation = publication_word(s, 8)
        if operation < 1 or operation > 2:
            return 0
    index = 16
    while index < 128:
        if byte(s, index) != 0:
            return 0
        index = index + 1
    return 1

def publication_bind_admission(s:readbuf, version:u64) -> u32:
    if version == 1:
        if publication_word(s, 0) != BIND2_MAGIC:
            return 0
    else:
        if publication_word(s, 0) != BIND3_MAGIC:
            return 0
    if publication_word(s, 8) == 0 or publication_word(s, 16) == 0:
        return 0
    if publication_word(s, 32) != 256 or publication_word(s, 40) == 0:
        return 0
    start = 48
    if version == 2:
        if publication_word(s, 48) == 0 or publication_word(s, 56) == 0 or publication_word(s, 64) == 0:
            return 0
        if publication_word(s, 72) > 1:
            return 0
        start = 80
    while start < 128:
        if byte(s, start) != 0:
            return 0
        start = start + 1
    return 1
'''

MAGICS={'MAGIC_WORD':MAGIC,'UNPUBLISH_MAGIC':b'HIAGPUQ1','EXTENSION1_MAGIC':b'HIAMVGX1',
        'EXTENSION2_MAGIC':b'HIAMVGX2','EXTENSION3_MAGIC':b'HIAMVGX3','EXTENSION4_MAGIC':b'HIAMVGX4',
        'FILESYSTEM_MAGIC':b'HIAMVGF2','EFFECT_MAGIC':b'HIAMVGE1','QUERY_MAGIC':b'HIAGPBQ1',
        'BIND2_MAGIC':b'HIAGPBI2','BIND3_MAGIC':b'HIAGPBI3'}

def checked(raw,path):
    if type(raw) is not bytes or len(raw)!=BASE_BYTES[path] or sha256(raw).hexdigest()!=BASE_SHA[path]:
        raise ValueError('complete publication predecessor differs: '+path)
    return raw

def fixture(root=ROOT):
    item=json.loads((Path(root)/FIXTURE).read_bytes())
    if set(item)!={'schema','sources'} or item['schema']!='hepta.hia.publication-env-admission-predecessor.v1':
        raise ValueError('publication predecessor schema differs')
    if set(item['sources'])!={PACKER,ADAPTER}:
        raise ValueError('complete publication predecessor domain differs')
    return {name:checked(value.encode('ascii'),name) for name,value in item['sources'].items()}

def source_transform(base):
    text=checked(base,SOURCE).decode('ascii')
    if text.count('fn f0(')!=1 or '"function":"f0"' in text:
        raise ValueError('original publication owner entry differs')
    header,body=text.split('\n',1)
    body=body.replace('fn f0(','fn f0_before_publication_admission(',1)
    policy=POLICY
    for name,value in MAGICS.items():policy=policy.replace(name,str(int.from_bytes(value,'little')))
    additions=wrappers(header+'\n'+body,policy,'publication_env_admission')
    return (header+'\n'+additions+body).encode('ascii')

def source_predecessor(raw):
    if sha256(raw).hexdigest()==BASE_SHA[SOURCE]:return checked(raw,SOURCE)
    text=raw.decode('ascii');at=text.find('\nfn f0_before_publication_admission(')
    if at<0:raise ValueError('complete retained publication owner is absent')
    base=(text.split('\n',1)[0]+text[at:].replace('\nfn f0_before_publication_admission(',
                                                        '\nfn f0(',1)).encode('ascii')
    checked(base,SOURCE)
    if source_transform(base)!=raw:raise ValueError('complete publication admission source differs')
    return base

def original_text(source):
    checked(source,ADAPTER);raw=bytearray();counts=[]
    for line in source.decode('ascii').splitlines():
        line=line.strip()
        if line.startswith('.byte '):
            raw.extend(int(value,0) for value in line[6:].split(','))
        elif line=='movl $8320, %ecx':
            counts.append(len(raw));raw.extend(b'\xb9'+struct.pack('<I',8320))
    if counts!=[1217] or len(raw)!=14684 or raw[OWNER_HOLE:OWNER_HOLE+4]!=bytes(4):
        raise ValueError('complete publication carrier layout differs')
    return bytes(raw)

def bytes_lines(raw):
    return ''.join(' .byte '+','.join(str(v) for v in raw[p:p+24])+'\n'
                   for p in range(0,len(raw),24))

def admission_transport(start,end,refusal,version):
    return f'''# Caller keeps its validated read view; private stack metadata is 48 bytes.
 movabs rax,{int.from_bytes(MAGIC,'little')}
 mov [rsp],rax
 mov QWORD PTR [rsp+8],{version}
 mov rax,[rsp+0x98]
 mov [rsp+16],rax
 mov [rsp+24],rbp
 lea rax,[r14+0x1e000000]
 cmp r12,rax
 sete al
 movzx eax,al
 mov [rsp+32],rax
 mov QWORD PTR [rsp+40],0
 mov rdi,r12
 mov rsi,r15
 mov rdx,r13
 xor ecx,ecx
 mov r8,rsp
 mov r9d,48
# Original fusion binding targets the bare typed-policy HIA entry.
 lea rax,[rip+.Lpublication_base+{OWNER_HOLE+4}]
 movsxd r10,DWORD PTR [rip+.Lpublication_base+{OWNER_HOLE}]
 add rax,r10
 call rax
 cmp eax,1
 jne .Lpublication_base+{refusal}
 jmp .Lpublication_base+{end}
 .org {end},0x90
'''

def adapter_transform(base):
    raw=original_text(base)
    parts=['.intel_syntax noprefix\n.section .text\n.globl hia_generation_runtime_publication_env_root_bridge\n',
           '.type hia_generation_runtime_publication_env_root_bridge,@function\n',
           'hia_generation_runtime_publication_env_root_bridge:\n.Lpublication_base:\n',bytes_lines(raw[:1217]),
           '.globl hia_generation_runtime_publication_value_output_view\n',
           'hia_generation_runtime_publication_value_output_view:\n mov ecx,8320\n']
    last=1222
    for start,end,refusal,version in SPANS:
        parts.extend((bytes_lines(raw[last:start]),admission_transport(start,end,refusal,version)))
        last=end
    parts.extend((bytes_lines(raw[last:]),'.size hia_generation_runtime_publication_env_root_bridge, .-hia_generation_runtime_publication_env_root_bridge\n',
                  '.section .note.GNU-stack,"",@progbits\n'))
    return ''.join(parts).encode('ascii')

def assembled_text(source):
    with TemporaryDirectory(prefix='hia-publication-admission-') as directory:
        obj=assemble(Path(directory),ADAPTER,source)
    if obj[:7]!=b'\x7fELF\x02\x01\x01' or struct.unpack_from('<HH',obj,16)!=(1,62):
        raise ValueError('publication carrier object type differs')
    at=struct.unpack_from('<Q',obj,40)[0];width,count,names_index=struct.unpack_from('<HHH',obj,58)
    if width!=64 or not 0<names_index<count or at+width*count>len(obj):
        raise ValueError('publication carrier section table differs')
    rows=[struct.unpack_from('<IIQQQQIIQQ',obj,at+width*i) for i in range(count)]
    def body(row):
        if row[4]+row[5]>len(obj):raise ValueError('incomplete publication carrier section')
        return obj[row[4]:row[4]+row[5]]
    names=body(rows[names_index]);sections={}
    for index,row in enumerate(rows):
        end=names.find(b'\0',row[0])
        if end<0:raise ValueError('incomplete carrier section name')
        name=names[row[0]:end].decode('ascii')
        if name in sections:raise ValueError('duplicate carrier section name')
        sections[name]=(index,row)
        if row[1] in (4,9) and row[5]:raise ValueError('unbound publication carrier relocation')
    index,row=sections['.text'];raw=body(row);symbols={}
    wanted={'hia_generation_runtime_publication_env_root_bridge':0,
            'hia_generation_runtime_publication_value_output_view':1217}
    for row in rows:
        if row[1]!=2:continue
        if row[9]!=24 or row[5]%24 or row[6]>=len(rows):raise ValueError('carrier symbol table differs')
        table=body(row);spellings=body(rows[row[6]])
        for offset in range(0,len(table),24):
            name,info,other,owner,value,size=struct.unpack_from('<IBBHQQ',table,offset)
            end=spellings.find(b'\0',name)
            if end<0:raise ValueError('incomplete carrier symbol name')
            spelling=spellings[name:end].decode('ascii')
            if spelling in wanted:
                if spelling in symbols or owner!=index:raise ValueError('carrier entry symbol differs')
                symbols[spelling]=value
    if symbols!=wanted or len(raw)!=14684 or raw[OWNER_HOLE:OWNER_HOLE+4]!=bytes(4):
        raise ValueError('publication carrier entry, size or owner call hole changed')
    return raw,obj

def original_prefix(base,carrier):
    text=checked(base,PACKER).decode('ascii');output=bytearray(14748)
    for index in range(5,17):
        values={'v1':0}
        for line in function(text,'f'+str(index)).group().splitlines():
            m=re.fullmatch(r'  (\w+):u64 = const\(\) \{"value":([0-9]+)\}',line)
            if m:values[m[1]]=int(m[2]);continue
            m=re.fullmatch(r'  (\w+):u64 = int.add.wrap\((\w+),(\w+)\)',line)
            if m:values[m[1]]=(values[m[2]]+values[m[3]])&((1<<64)-1);continue
            m=re.fullmatch(r'  (\w+):u32 = call\(v0,(\w+),(\w+)(?:,(\w+))?\) \{"function":"(f17|f18)"\}',line)
            if not m:continue
            target=values[m[2]];value=values[m[3]]
            if m[5]=='f17':
                if m[4] is not None or target+8>len(output):raise ValueError('original carrier word bounds differ')
                output[target:target+8]=struct.pack('<Q',value)
            else:
                size=values[m[4]]
                if max(target,value)+size>len(output):raise ValueError('original carrier copy bounds differ')
                for at in range(size):output[target+at]=output[value+at]
            values[m[1]]=0
    if output[:7]!=b'\x7fELF\x02\x01\x01' or output[64:]!=carrier:
        raise ValueError('whole original HIA packer carrier differs')
    # Its typed-policy binding is at object offset 4468, pointing to input role 3.
    original=function(text,'f0').group()
    expected='  v1475:u64 = const() {"value":4468}\n  v1476:u64 = const() {"value":536}\n  v1477:u64 = call(v1290,v1476) {"function":"f3"}\n  v1478:u32 = call(v1289,v1475,v1477) {"function":"f4"}'
    if expected not in original:
        raise ValueError('original owner rel32 binding changed')
    return bytes(output)

def packer_transform(base,old_carrier,new_carrier):
    original_prefix(base,old_carrier)
    text=checked(base,PACKER).decode('ascii')
    if text.count('fn f0(')!=1 or '"function":"f0"' in text:raise ValueError('original fusion entry differs')
    header,body=text.split('\n',1);body=body.replace('fn f0(','fn f0_before_publication_admission(',1)
    policy=['def f0(s:readbuf, o:mutbuf, w:mutbuf) -> u32:',
            '    result = publication_pack_status(f0_before_publication_admission(s, o, w))',
            '    if result == 4294967295 or result == 4294967294:',
            '        return result']
    helpers=['def publication_pack_status(status:u64) -> u64:\n    return status']
    for index,(start,end,refusal,version) in enumerate(SPANS):
        name='publication_patch_'+str(index)
        policy.append('    '+name+'(o)');lines=['def '+name+'(o:mutbuf) -> u64:']
        code_end=end
        while code_end>start and new_carrier[code_end-1]==0x90:code_end-=1
        if code_end<end:
            lines.append('    fill_range(o, '+str(64+code_end)+', '+str(end-code_end)+', 144)')
        for at in range(start,code_end,8):
            value=new_carrier[at:min(at+8,code_end)]
            lines.append('    f28(o, '+str(64+at)+', '+str(int.from_bytes(value,'little'))+', '+str(len(value))+')')
        lines.append('    return 0');helpers.append('\n'.join(lines))
    policy.append('    return result')
    additions=wrappers(header+'\n'+body,'\n'.join(policy)+'\n\n'+'\n\n'.join(helpers)+'\n',
                       'publication_env_carrier_binding')
    return (header+'\n'+additions+body).encode('ascii')

def generated(root=ROOT):
    root=Path(root);original=fixture(root)
    source=source_predecessor((root/SOURCE).read_bytes())
    adapter=adapter_transform(original[ADAPTER]);old=original_text(original[ADAPTER]);new,obj=assembled_text(adapter)
    cursor=0
    for start,end,refusal,version in SPANS:
        if new[cursor:start]!=old[cursor:start]:raise ValueError('retained publication carrier bytes changed')
        cursor=end
    if new[cursor:]!=old[cursor:]:raise ValueError('retained publication carrier tail changed')
    result={SOURCE:source_transform(source),ADAPTER:adapter,
            PACKER:packer_transform(original[PACKER],old,new)}
    for name,raw in result.items():
        if (root/name).read_bytes() not in (source if name==SOURCE else original[name],raw):
            raise ValueError('unrelated complete publication endpoint: '+name)
        if len(raw)>1<<20:raise ValueError('original publication source limit exceeded')
        if name.endswith('.hepta'):
            doc=_parse_assembly_document(raw);verify_program(doc)
            counts=(len(doc['functions']),sum(len(f['blocks']) for f in doc['functions']),
                    sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']),
                    max(len(f['blocks']) for f in doc['functions']))
            if any(value>bound for value,bound in zip(counts,(128,1536,8192,256),strict=True)):
                raise ValueError('original publication compiler limit exceeded: '+name+' '+str(counts))
    if source_predecessor(result[SOURCE])!=source:raise ValueError('complete publication owner inverse differs')
    return result

def predecessor(path,raw,root=ROOT):
    if type(raw) is not bytes:raise ValueError('publication source must be complete bytes')
    if path==SOURCE:return source_predecessor(raw)
    old=fixture(root)
    if path not in old:raise ValueError('publication source outside predecessor domain')
    if raw==old[path]:return raw
    adapter=adapter_transform(old[ADAPTER])
    if path==ADAPTER:
        expected=adapter
    else:
        carrier=original_text(old[ADAPTER]);current,_=assembled_text(adapter)
        expected=packer_transform(old[PACKER],carrier,current)
    if expected!=raw:raise ValueError('unrelated publication endpoint')
    return old[path]

def retained_reader(read,root=ROOT):
    """Compose the complete inverse with an already selected source reader."""
    def previous(path):
        raw=read(path)
        return predecessor(path,raw,root) if path in NATIVE_PATHS else raw
    return previous

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true')
    args=parser.parse_args();rows=[]
    for name,raw in generated().items():
        path=ROOT/name;changed=path.read_bytes()!=raw
        if args.check and changed:raise ValueError('current publication admission endpoint differs: '+name)
        if not args.check and changed:path.write_bytes(raw);path.chmod(0o644)
        rows.append({'path':name,'bytes':len(raw),'sha256':sha256(raw).hexdigest(),'changed':changed})
    print(json.dumps({'outputs':rows,'complete_predecessor_inverse':True,'native_paths_added':[],
                     'native_paths_deleted':[],'native_limits_changed':False,
                     'whole_publication_bridge_policy_closed':False,'whole_cold_qualified':False},sort_keys=True))

if __name__=='__main__':main()
