"""Native HIA sidecar callback frame and result policy with whole predecessors."""
from __future__ import annotations
import argparse,json,re,struct
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from hepta.hia_agent_assembly import _parse_assembly_document
from hepta.hia_program import verify_program
from tools.generate_hia_core_register_bindings import wrappers,function,replace_word
from tools.generate_hia_relocatable_templates import assemble
ROOT=Path(__file__).resolve().parents[1]
SOURCE='examples/hia_bootstrap/generation_sidecar_generator_capability_owner.hepta'
PACKER='examples/hia_bootstrap/generation_sidecar_canonical_future_packer.hepta'
ADAPTER='tools/hia_generation_canonical_sidecar_native_bridges.S'
FIXTURE='tests/fixtures/hia_sidecar_callback_predecessor.json'
FIXTURE_PIN=(212942, 'c59ee1d6ef2f65a933b9db9af02cafd43fa56e833f558236185f7a1e3dfb7f43')
SYMBOL='hia_sidecar_generation_sidecar_canonical_future_packer'
MAGIC=b'HIASCB01'
BASE={
 SOURCE:(191402,'47887bd4d15442f08309a2e3a947306d6466e6a66744fd471b3929d4543ef360'),
 PACKER:(161938,'98fecba13c0ba2517fa5ef0986af17ff6a5de0743f87bf1bf9a7abd7120811b6'),
 ADAPTER:(38779,'d6df8db7b88414d5d1065f1f7f5c61a83de3d771e60937b5b4d596ed1b020d49')}
BASE_CARRIER=(5551,'dadfc5e9900bddfeb95fc2e1c04a4df7b65be44ac5f71cee9ac3fa1dbffbe8fc')
INTERVALS=((0x845,0x8cc),(0x8cc,0x948),(0x948,0x9c6))
POLICY="def f0(s:readbuf, o:mutbuf, w:mutbuf) -> u32:\n    if length(s) == 128:\n        if sidecar_callback_word(s, 0) == MAGIC_WORD:\n            return sidecar_callback_policy(s, o, w)\n    return f0_before_sidecar_callbacks(s, o, w)\n\ndef sidecar_callback_word(s:readbuf, at:u64) -> u64:\n    value = 0\n    i = 0\n    while i < 8:\n        value = value | (byte(s, at + i) << (i * 8))\n        i = i + 1\n    return value\n\ndef sidecar_callback_policy(s:readbuf, o:mutbuf, w:mutbuf) -> u32:\n    if length(s) != 128 or length(o) != 256 or length(w) != 0:\n        return 0\n    if sidecar_callback_word(s, 0) != MAGIC_WORD:\n        return 0\n    operation = sidecar_callback_word(s, 8)\n    if operation < 1 or operation > 6:\n        return 0\n    first = sidecar_callback_word(s, 16)\n    second = sidecar_callback_word(s, 24)\n    workspace = sidecar_callback_word(s, 32)\n    status = sidecar_callback_word(s, 40) & 4294967295\n    if operation > 3:\n        if workspace > 1:\n            return 0\n    i = 0\n    while i < 256:\n        f27(o, i, 0)\n        i = i + 8\n    if operation == 1 or operation == 2:\n        f27(o, 0, 192)\n        f27(o, 8, 32768)\n        f27(o, 16, workspace)\n        f27(o, 64, PUBLIC_WORD)\n        f27(o, 72, operation)\n        if operation == 1:\n            f27(o, 80, second)\n            f27(o, 88, first)\n        else:\n            f27(o, 80, first)\n        return 256\n    if operation == 3:\n        magic = NOTIFY_WORD\n        if (second & 1) != 0:\n            magic = magic | 288230376151711744\n        f27(o, 0, 64)\n        f27(o, 8, 8192)\n        f27(o, 16, second & 18446744073709551614)\n        f27(o, 64, magic)\n        f27(o, 72, first)\n        return 256\n    if operation != 5:\n        f27(o, 32, 2)\n    if status != 0:\n        return 256\n    if workspace == 0:\n        f27(o, 24, 2)\n        return 256\n    if operation == 4:\n        f27(o, 32, sidecar_callback_word(s, 72) & 4294967295)\n        return 256\n    if operation == 5:\n        if sidecar_callback_word(s, 112) == first:\n            f27(o, 24, 1)\n        return 256\n    if sidecar_callback_word(s, 56) == 0:\n        f27(o, 32, sidecar_callback_word(s, 80))\n    return 256\n"
CALLBACKS="\n.Lsidecar_notify_callback:\n push rbx\n sub rsp,416\n mov [rsp+384],r12\n mov [rsp+392],r13\n mov r13,rsp\n mov r12,rdi\n mov rbx,rsi\n mov eax,1\n mov r10,[rbx+184]\n xor r11d,r11d\n call .Lsidecar_policy_packet\n cmp eax,256\n jne .Lsidecar_notify_refused\n lea rsi,[r13+192]\n lea rdi,[rbx+512]\n mov ecx,24\n cld\n rep movsq\n lea rdi,[rbx+512]\n mov esi,192\n lea rdx,[rbx+1024]\n mov ecx,32768\n mov r8,[r13+144]\n mov r9d,256\n call .Lsidecar_callback_base+0x38f\n mov [r13+400],rax\n mov eax,4\n xor r10d,r10d\n mov r11,[r13+400]\n call .Lsidecar_policy_packet\n cmp eax,256\n jne .Lsidecar_notify_refused\n cmp QWORD PTR [r13+152],2\n jne .Lsidecar_notify_result\n mov QWORD PTR [r13+32],1\n lea rsi,[rbx+1024]\n lea rdi,[r13+48]\n mov ecx,10\n cld\n rep movsq\n call .Lsidecar_policy_call\n cmp eax,256\n jne .Lsidecar_notify_refused\n.Lsidecar_notify_result:\n mov rax,[r13+160]\n jmp .Lsidecar_notify_done\n.Lsidecar_notify_refused:\n mov eax,2\n.Lsidecar_notify_done:\n mov r12,[rsp+384]\n mov r13,[rsp+392]\n add rsp,416\n pop rbx\n ret\n\n.Lsidecar_cleanup_callback:\n push rbx\n sub rsp,416\n mov [rsp+384],r12\n mov [rsp+392],r13\n mov r13,rsp\n mov r12,rdi\n mov rbx,rdi\n mov eax,2\n mov r10,[rbx+184]\n xor r11d,r11d\n call .Lsidecar_policy_packet\n cmp eax,256\n jne .Lsidecar_cleanup_refused\n lea rsi,[r13+192]\n lea rdi,[rbx+512]\n mov ecx,24\n cld\n rep movsq\n lea rdi,[rbx+512]\n mov esi,192\n lea rdx,[rbx+1024]\n mov ecx,32768\n mov r8,[r13+144]\n mov r9d,256\n call .Lsidecar_callback_base+0x38f\n mov [r13+400],rax\n mov eax,5\n xor r10d,r10d\n mov r11,[r13+400]\n call .Lsidecar_policy_packet\n cmp eax,256\n jne .Lsidecar_cleanup_refused\n cmp QWORD PTR [r13+152],2\n jne .Lsidecar_cleanup_effect\n mov QWORD PTR [r13+32],1\n lea rsi,[rbx+1024]\n lea rdi,[r13+48]\n mov ecx,10\n cld\n rep movsq\n call .Lsidecar_policy_call\n cmp eax,256\n jne .Lsidecar_cleanup_refused\n.Lsidecar_cleanup_effect:\n mov r12,[r13+160]\n cmp QWORD PTR [r13+152],1\n jne .Lsidecar_cleanup_result\n mov rdi,rbx\n call .Lsidecar_callback_base+0xe0d\n.Lsidecar_cleanup_result:\n mov rax,r12\n jmp .Lsidecar_cleanup_done\n.Lsidecar_cleanup_refused:\n mov eax,2\n.Lsidecar_cleanup_done:\n mov r12,[rsp+384]\n mov r13,[rsp+392]\n add rsp,416\n pop rbx\n ret\n\n.Lsidecar_bridge_callback:\n push rbx\n sub rsp,8672\n mov [rsp+384],r12\n mov [rsp+392],r13\n mov r13,rsp\n mov r12,rdi\n mov rbx,rsi\n mov eax,3\n xor r10d,r10d\n xor r11d,r11d\n call .Lsidecar_policy_packet\n cmp eax,256\n jne .Lsidecar_bridge_refused\n lea rsi,[r13+192]\n lea rdi,[r13+416]\n mov ecx,8\n cld\n rep movsq\n lea rdi,[r13+416]\n mov esi,64\n lea rdx,[r13+480]\n mov ecx,8192\n mov r8,[r13+144]\n mov r9d,256\n lea rax,[rip+.Lsidecar_callback_base+0x9a5]\n movsxd r10,DWORD PTR [rip+.Lsidecar_callback_base+0x9a1]\n add rax,r10\n call rax\n mov [r13+400],rax\n mov eax,6\n xor r10d,r10d\n mov r11,[r13+400]\n call .Lsidecar_policy_packet\n cmp eax,256\n jne .Lsidecar_bridge_refused\n cmp QWORD PTR [r13+152],2\n jne .Lsidecar_bridge_result\n mov QWORD PTR [r13+32],1\n lea rsi,[r13+480]\n lea rdi,[r13+48]\n mov ecx,10\n cld\n rep movsq\n call .Lsidecar_policy_call\n cmp eax,256\n jne .Lsidecar_bridge_refused\n.Lsidecar_bridge_result:\n mov rax,[r13+160]\n jmp .Lsidecar_bridge_done\n.Lsidecar_bridge_refused:\n mov eax,2\n.Lsidecar_bridge_done:\n mov r12,[rsp+384]\n mov r13,[rsp+392]\n add rsp,8672\n pop rbx\n ret\n\n.Lsidecar_policy_packet:\n mov [r13+8],rax\n movabs rax,MAGIC_WORD\n mov [r13],rax\n mov [r13+16],r12\n mov [r13+24],rbx\n mov [r13+32],r10\n mov [r13+40],r11\n lea rdi,[r13+48]\n xor eax,eax\n mov ecx,10\n cld\n rep stosq\n.Lsidecar_policy_call:\n mov rdi,r13\n mov esi,128\n lea rdx,[r13+128]\n mov ecx,256\n lea r8,[r13+416]\n xor r9d,r9d\n lea rax,[rip+.Lsidecar_callback_base+0x10a]\n movsxd r10,DWORD PTR [rip+.Lsidecar_callback_base+0x106]\n add rax,r10\n sub rsp,8\n call rax\n add rsp,8\n ret\n"

def pin(raw):
    if type(raw)is not bytes:raise ValueError('complete immutable sidecar bytes required')
    return len(raw),sha256(raw).hexdigest()

def checked(raw,path):
    if pin(raw)!=BASE[path]:raise ValueError('complete sidecar predecessor differs: '+path)
    return raw

def fixture(root=ROOT):
    raw=(Path(root)/FIXTURE).read_bytes()
    if pin(raw)!=tuple(FIXTURE_PIN):raise ValueError('complete sidecar predecessor fixture differs')
    value=json.loads(raw)
    if set(value)!={'schema','sources'} or value['schema']!='hepta.hia.sidecar-callback-predecessor.v1':
        raise ValueError('sidecar predecessor fixture schema differs')
    if set(value['sources'])!={PACKER,ADAPTER}:raise ValueError('sidecar predecessor fixture domain differs')
    return {name:checked(text.encode('ascii'),name) for name,text in value['sources'].items()}

def source_transform(base):
    text=checked(base,SOURCE).decode('ascii')
    if text.count('fn f0(')!=1 or '"function":"f0"' in text:
        raise ValueError('original sidecar entry identity differs')
    header,body=text.split('\n',1)
    body=body.replace('fn f0(','fn f0_before_sidecar_callbacks(',1)
    retained=header+'\n'+body
    policy=POLICY.replace('MAGIC_WORD',str(int.from_bytes(MAGIC,'little')))
    policy=policy.replace('PUBLIC_WORD',str(int.from_bytes(b'HIAPFC01','little')))
    policy=policy.replace('NOTIFY_WORD',str(int.from_bytes(b'HIABFN02','little')))
    extra=wrappers(retained,policy,'sidecar_callbacks')
    return (header+'\n'+extra+body).encode('ascii')

def source_predecessor(raw):
    if pin(raw)==BASE[SOURCE]:return checked(raw,SOURCE)
    text=raw.decode('ascii')
    at=text.find('\nfn f0_before_sidecar_callbacks(')
    if at<0:raise ValueError('complete original sidecar entry is missing')
    old=(text.split('\n',1)[0]+text[at:].replace(
        '\nfn f0_before_sidecar_callbacks(','\nfn f0(',1)).encode('ascii')
    checked(old,SOURCE)
    if source_transform(old)!=raw:raise ValueError('complete sidecar policy successor differs')
    return old

def byte_lines(raw):
    return ''.join('.byte '+','.join(str(value) for value in raw[at:at+16])+'\n'
                   for at in range(0,len(raw),16))

def original_carrier(raw):
    text=checked(raw,ADAPTER).decode('ascii')
    start=text.index(SYMBOL+':\n')+len(SYMBOL)+2
    end=text.index('.size '+SYMBOL+',',start)
    payload=bytearray()
    for line in text[start:end].splitlines():
        if not line:continue
        if not line.startswith('.byte '):raise ValueError('unregistered original sidecar carrier directive')
        payload.extend(int(value) for value in line[6:].split(','))
    result=bytes(payload)
    if pin(result)!=BASE_CARRIER:raise ValueError('complete original sidecar carrier differs')
    return result

def adapter_transform(base):
    text=checked(base,ADAPTER).decode('ascii')
    raw=original_carrier(base)
    marker='.globl '+SYMBOL+'\n'
    start=text.index(marker)
    end=text.index('.size '+SYMBOL+',',start)
    end=text.index('\n',end)+1
    body=('.intel_syntax noprefix\n'+marker+'.type '+SYMBOL+',@function\n'+SYMBOL+':\n'
          '.Lsidecar_callback_base:\n'+byte_lines(raw[:0x845])+
          ' jmp .Lsidecar_notify_callback\n.fill '+str(0x8cc-0x845-5)+',1,0x90\n'+
          ' jmp .Lsidecar_cleanup_callback\n.fill '+str(0x948-0x8cc-5)+',1,0x90\n'+
          ' jmp .Lsidecar_bridge_callback\n.fill '+str(0x9a1-0x948-5)+',1,0x90\n'+
          '.long 0\n.fill '+str(0x9c6-0x9a5)+',1,0x90\n'+
          byte_lines(raw[0x9c6:])+CALLBACKS.replace(
              'MAGIC_WORD',str(int.from_bytes(MAGIC,'little')))+'\n'+
          '.size '+SYMBOL+',.-'+SYMBOL+'\n')
    result=(text[:start]+body+text[end:]).encode('ascii')
    if result[:start]!=base[:start] or not result.endswith(text[end:].encode('ascii')):
        raise ValueError('sidecar mechanical source outside the selected group changed')
    return result


def assembled_groups(source):
    with TemporaryDirectory(prefix='hia-sidecar-assembly-') as temporary:
        product=assemble(Path(temporary),ADAPTER,source)
        if isinstance(product,Path):data=product.read_bytes()
        elif isinstance(product,bytes):data=product
        else:raise ValueError('native assembly result type differs')
    if len(data)<64 or data[:7]!=b'\x7fELF\x02\x01\x01':
        raise ValueError('complete x86_64 relocatable assembly required')
    if struct.unpack_from('<HH',data,16)!=(1,62):
        raise ValueError('sidecar native machine/relocatable type differs')
    shoff=struct.unpack_from('<Q',data,40)[0]
    shsize,shcount,shnames=struct.unpack_from('<HHH',data,58)
    if shsize!=64 or not(0<shnames<shcount) or shoff+64*shcount>len(data):
        raise ValueError('complete assembly section table differs')
    sections=[struct.unpack_from('<IIQQQQIIQQ',data,shoff+64*i) for i in range(shcount)]
    def section_bytes(index):
        row=sections[index]
        if row[4]+row[5]>len(data):raise ValueError('assembly section exceeds complete object')
        return data[row[4]:row[4]+row[5]]
    names=section_bytes(shnames)
    def string_at(raw,at):
        if at>=len(raw):raise ValueError('assembly string outside complete table')
        end=raw.find(b'\0',at)
        if end<0:raise ValueError('assembly string terminator missing')
        return raw[at:end].decode('ascii')
    named={string_at(names,row[0]):i for i,row in enumerate(sections)}
    if '.text' not in named or '.symtab' not in named:
        raise ValueError('sidecar complete text/symbol table missing')
    for row in sections:
        if row[1] in (4,9) and row[5]:
            raise ValueError('sidecar callback carrier must be relocation free')
    text_index=named['.text'];raw_text=section_bytes(text_index)
    symbol_row=sections[named['.symtab']]
    if symbol_row[9]!=24 or symbol_row[5]%24:
        raise ValueError('sidecar symbol table framing differs')
    strings=section_bytes(symbol_row[6])
    raw_symbols=section_bytes(named['.symtab'])
    groups=[]
    for at in range(0,len(raw_symbols),24):
        name,info,other,section,value,size=struct.unpack_from('<IBBHQQ',raw_symbols,at)
        name=string_at(strings,name)
        if not name.startswith('hia_sidecar_'):continue
        if section!=text_index or size<=0 or value+size>len(raw_text) or info&15!=2:
            raise ValueError('sidecar native symbol framing differs')
        groups.append((value,name,raw_text[value:value+size]))
    groups.sort()
    if len(groups)!=10 or len({row[1] for row in groups})!=10:
        raise ValueError('exact ten sidecar carrier groups required')
    if b''.join(row[2] for row in groups)!=raw_text:
        raise ValueError('complete sidecar text must equal ten ordered groups')
    return {name:payload for _,name,payload in groups},data

def checked_carrier(before_source,after_source):
    before,old_object=assembled_groups(before_source)
    after,new_object=assembled_groups(after_source)
    if set(before)!=set(after) or any(before[name]!=after[name] for name in before if name!=SYMBOL):
        raise ValueError('one of nine retained native carrier groups changed')
    old=original_carrier(before_source);new=after[SYMBOL]
    if before[SYMBOL]!=old or not(len(old)<len(new)<=7616):
        raise ValueError('sidecar callback carrier prefix capacity differs')
    for at,value in enumerate(old):
        if not any(begin<=at<end for begin,end in INTERVALS) and value!=new[at]:
            raise ValueError('unselected original carrier byte changed: '+str(at))
    for at in (0x106,0x9a1):
        if new[at:at+4]!=b'\0'*4:
            raise ValueError('original HIA entry displacement slot changed')
    for begin,end in INTERVALS:
        target=begin+5+struct.unpack_from('<i',new,begin+1)[0]
        if new[begin]!=0xe9 or not(len(old)<=target<len(new)):
            raise ValueError('callback entry must branch to appended native transport')
    return old,new,old_object,new_object

def original_prefix(raw):
    text=checked(raw,PACKER).decode('ascii')
    result=bytearray(5615);written=set()
    for index in range(3,18):
        block=function(text,'f'+str(index)).group()
        lines=block.splitlines()
        if lines[0]!='fn f'+str(index)+'(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)':
            raise ValueError('original prefix writer ABI differs')
        values={'v1':0}
        for line in lines[1:]:
            line=line.strip()
            if not line or line=='block b0(v0:mutbuf,v1:u64)' or line=='end':continue
            if re.fullmatch(r'ret\(v\d+\)',line):continue
            match=re.fullmatch(r'(v\d+):u64 = const\(\) (.+)',line)
            if match:
                item=json.loads(match[2])
                if set(item)!={'value'} or type(item['value']) is not int:
                    raise ValueError('original prefix constant differs')
                values[match[1]]=item['value'];continue
            match=re.fullmatch(r'(v\d+):u64 = int.add.wrap\((v\d+),(v\d+)\)',line)
            if match:
                values[match[1]]=(values[match[2]]+values[match[3]])&((1<<64)-1);continue
            match=re.fullmatch(r'(v\d+):u64 = call\((v\d+),(v\d+),(v\d+),(v\d+)\) (.+)',line)
            if match:
                value=json.loads(match[6])
                if value!={'function':'f24'} or match[2]!='v0':
                    raise ValueError('original prefix has nonliteral operation')
                offset,word,width=(values[match[i]] for i in (3,4,5))
                if not 1<=width<=8 or offset+width>len(result):
                    raise ValueError('original prefix write range differs')
                if any(at in written for at in range(offset,offset+width)):
                    raise ValueError('original prefix writer overlaps')
                for delta in range(width):
                    result[offset+delta]=(word>>(delta*8))&255
                    written.add(offset+delta)
                continue
            raise ValueError('unregistered prefix writer instruction: '+line)
    return bytes(result)


def packer_transform(base,before_carrier,after_carrier):
    text=checked(base,PACKER).decode('ascii')
    original=original_prefix(base)
    if original[:7]!=b'\x7fELF\x02\x01\x01' or original[64:]!=before_carrier:
        raise ValueError('complete original sidecar prefix differs from actual carrier')
    prefix=original[:64]+after_carrier
    if not len(original)<len(prefix)<=7680:
        raise ValueError('sidecar prefix does not fit fifteen original writers')
    changed=replace_word(text,'f1','v1',5615,len(prefix))
    retained=changed
    for index in range(3,18):
        match=function(retained,'f'+str(index))
        retained=retained[:match.start()]+retained[match.end():]
    authored=[]
    for index in range(3,18):
        start=(index-3)*512;stop=min(start+512,len(prefix))
        lines=['def f'+str(index)+'(o:mutbuf, base:u64) -> u64:']
        for at in range(start,stop,8):
            part=prefix[at:min(at+8,stop)]
            lines.append('    f24(o, base + '+str(at)+', '+
                str(int.from_bytes(part,'little'))+', '+str(len(part))+')')
        lines.append('    return 0');authored.append('\n'.join(lines))
    replacements=wrappers(retained,'\n\n'.join(authored)+'\n','sidecar_callback_prefix')
    for index in range(3,18):
        name='f'+str(index);match=function(changed,name)
        changed=changed[:match.start()]+function(replacements,name).group()+changed[match.end():]
    for index in (0,2,18,19,20,21,22,23,24):
        name='f'+str(index)
        if function(text,name).group()!=function(changed,name).group():
            raise ValueError('complete original packer semantic function changed: '+name)
    return changed.encode('ascii')

def generated(root=ROOT):
    root=Path(root);original=fixture(root)
    source=source_predecessor((root/SOURCE).read_bytes())
    adapter=adapter_transform(original[ADAPTER])
    before_carrier,carrier,old_object,new_object=checked_carrier(original[ADAPTER],adapter)
    outputs={SOURCE:source_transform(source),ADAPTER:adapter,
             PACKER:packer_transform(original[PACKER],before_carrier,carrier)}
    for path,raw in outputs.items():
        current=(root/path).read_bytes()
        before=source if path==SOURCE else original[path]
        if current not in (before,raw):
            raise ValueError('unregistered complete sidecar source endpoint: '+path)
        if len(raw)>1<<20:raise ValueError('original sidecar source limit exceeded: '+path)
        if path.endswith('.hepta'):
            doc=_parse_assembly_document(raw);verify_program(doc)
            counts=(len(doc['functions']),sum(len(f['blocks']) for f in doc['functions']),
                    sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']),
                    max(len(f['blocks']) for f in doc['functions']))
            if any(value>bound for value,bound in zip(counts,(128,1536,8192,256),strict=True)):
                raise ValueError('original sidecar compiler limit exceeded: '+path+' '+str(counts))
    if source_predecessor(outputs[SOURCE])!=source:
        raise ValueError('complete original sidecar HIA inverse differs')
    return outputs

def predecessor(path,raw,root=ROOT):
    if path not in BASE:raise ValueError('unregistered sidecar source path')
    if pin(raw)==BASE[path]:return checked(raw,path)
    if path==SOURCE:return source_predecessor(raw)
    if generated(root)[path]!=raw:raise ValueError('complete sidecar current endpoint differs')
    return fixture(root)[path]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args();rows=[]
    for name,raw in generated().items():
        path=ROOT/name;changed=path.read_bytes()!=raw
        if args.check and changed:raise ValueError('current sidecar policy endpoint differs: '+name)
        if not args.check and changed:path.write_bytes(raw);path.chmod(0o644)
        rows.append({'path':name,'bytes':len(raw),'sha256':sha256(raw).hexdigest(),'changed':changed})
    print(json.dumps({'outputs':rows,'complete_predecessor_inverse':True,
        'native_paths_added':[],'native_paths_deleted':[],'native_limits_changed':False,
        'whole_cold_qualified':False},sort_keys=True))

if __name__=='__main__':main()
