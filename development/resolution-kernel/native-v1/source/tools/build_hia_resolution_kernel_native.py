"""Build the isolated resolution kernel with the admitted D32 B3 compiler."""
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import sys

BASE = Path('/home/alex/HeptaRuntimeTasks/hia-resolution-kernel-native-a0c846c577cc-v1')
SOURCE = Path('/home/alex/HeptaRuntimeTasks/hia-d32-original-cold-a0c846c577cc-v1/source')
COLD = Path('/home/alex/HeptaRuntimeTasks/hia-d32-original-cold-a0c846c577cc-v1/original-cold-v1/runtime/hia-cold.json')
sys.path.insert(0, str(SOURCE))

def pin(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

def save(path, raw):
    with path.open('xb') as stream:
        assert stream.write(raw) == len(raw)

def shared_inventory(raw, flat):
    assert len(raw) >= 64
    ident,kind,machine,version,entry,phoff,shoff,flags,ehsize,phsize,phnum,shsize,shnum,names_index = struct.unpack_from('<16sHHIQQQIHHHHHH',raw)
    assert ident == b'\x7fELF\x02\x01\x01\0'+b'\0'*8
    assert (kind,machine,version,entry,flags,ehsize,phsize,shsize)==(3,62,1,0,0,64,56,64)
    assert 0 < phnum <= 64 and 0 < shnum <= 128 and 0 < names_index < shnum
    assert phoff+phnum*56 <= len(raw) and shoff+shnum*64 <= len(raw)
    program=[struct.unpack_from('<IIQQQQQQ',raw,phoff+56*i) for i in range(phnum)]
    sections=[struct.unpack_from('<IIQQQQIIQQ',raw,shoff+64*i) for i in range(shnum)]
    names=sections[names_index]
    assert names[1]==3 and names[4]+names[5] <= len(raw)
    table=raw[names[4]:names[4]+names[5]]
    def name(offset):
        assert offset < len(table)
        end=table.index(b'\0',offset)
        return table[offset:end].decode('ascii')
    indexed={}
    for i,row in enumerate(sections):
        label=name(row[0])
        assert label not in indexed
        indexed[label]=(i,row)
        if row[1]!=8:
            assert row[4]+row[5] <= len(raw)
    text_index,text=indexed['.text']
    assert text[1]==1 and text[2]==6 and text[5]==len(flat)
    assert raw[text[4]:text[4]+text[5]]==flat
    loads=[r for r in program if r[0]==1]
    assert loads and all(r[1]&3 != 3 and r[5]<=r[6] and r[2]+r[5]<=len(raw) for r in loads)
    executable=[r for r in loads if r[1]&1]
    assert len(executable)==1
    segment=executable[0]
    assert segment[2] <= text[4] and text[4]+text[5] <= segment[2]+segment[5]
    assert text[3]-segment[3]==text[4]-segment[2]
    stack=[r for r in program if r[0]==0x6474e551]
    relro=[r for r in program if r[0]==0x6474e552]
    assert len(stack)==1 and not stack[0][1]&1 and len(relro)==1
    assert not [r for r in sections if r[1] in (4,9) and r[5]]
    symbols=[]
    for table_name in ('.dynsym','.symtab'):
        _,symbols_section=indexed[table_name]
        strings=sections[symbols_section[6]]
        assert symbols_section[9]==24 and symbols_section[5]%24==0 and strings[1]==3
        strings_raw=raw[strings[4]:strings[4]+strings[5]]
        exported=[]
        for at in range(symbols_section[4],symbols_section[4]+symbols_section[5],24):
            n,info,other,section,value,size=struct.unpack_from('<IBBHQQ',raw,at)
            assert n < len(strings_raw)
            symbol_name=strings_raw[n:strings_raw.index(b'\0',n)].decode('ascii')
            assert section!=0 or not symbol_name
            if symbol_name=='f0':
                assert (info,other,section,value)==(18,0,text_index,text[3]) and 0<size<=len(flat)
                exported.append(dict(name=symbol_name,value=value,size=size))
        assert len(exported)==1
        symbols.append(dict(table=table_name,export=exported[0]))
    _,dynamic=indexed['.dynamic']
    assert dynamic[9]==16 and dynamic[5]%16==0
    tags=[struct.unpack_from('<QQ',raw,at) for at in range(dynamic[4],dynamic[4]+dynamic[5],16)]
    assert not any(tag==1 for tag,_ in tags)
    assert any(tag==30 and value&8 for tag,value in tags)
    return dict(format='ELF64-ET_DYN',machine='EM_X86_64',text_offset=text[4],text_address=text[3],
                text_bytes=text[5],text_sha256=hashlib.sha256(flat).hexdigest(),
                load_segments=[dict(type=r[0],flags=r[1],offset=r[2],vaddr=r[3],filesz=r[5],memsz=r[6],align=r[7]) for r in loads],
                nonexecuting_stack=True,relro=True,bind_now=True,needed_libraries=[],relocations=[],symbols=symbols)

def main():
    from tools.hia_cold_compiler import read_cold_build_inputs
    from tools.qualify_hia_selfhost import CAPACITY, compile_stage, release_compiler_calls, inspect_selfhost_object, observe_native_tool, with_selfhost_module
    from hepta.hia_agent_assembly import render_assembly
    assert CAPACITY==1048576
    author_path=BASE/'source/tools/generate_hia_resolution_kernel.py'
    author_raw=author_path.read_bytes()
    assert pin(author_raw)['git_blob']=='eb6ca6a286334f5c2dd5f6e330d6412c0b28ede6'
    spec=importlib.util.spec_from_file_location('explicit_resolution_kernel_author',author_path)
    author=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(author)
    policy=author.policy_source().encode()
    assert pin(policy)['sha256']=='5ea9d8925adb1aa5821e7fad2bcd65c016434da65c12b4989d087117412cf83c'
    document=author.source_document()
    original=render_assembly(document).encode()
    assert pin(original)['sha256']=='33070b68fd736e8bd7684720b9380ab9e3cf14a9e399b8eeff737c295eb7efa8'
    assert document['module']=='resolution_kernel'
    header,newline,body=original.partition(b'\n')
    assert newline and header==b'hia-asm.v1 hepta.hia.program.v9 resolution_kernel'
    flat_source=b'hia-asm.v1 hepta.hia.program.v9 selfhost\n'+body
    object_source=with_selfhost_module(flat_source,b'selfhost_elf')
    assert flat_source.split(b'\n',1)[1]==object_source.split(b'\n',1)[1]==body
    output=BASE/'build'
    output.mkdir(mode=0o700)
    save(output/'resolution.policy.py',policy)
    save(output/'resolution.core.json',(json.dumps(document,sort_keys=True,separators=(',',':'))+'\n').encode())
    save(output/'resolution.authored.hepta',original)
    save(output/'resolution.flat.hepta',flat_source)
    save(output/'resolution.elf.hepta',object_source)
    inputs=read_cold_build_inputs(COLD)
    assert inputs.source_head=='495810ff84ad91b2dd5547251274af2658d09f05'
    assert pin(inputs.compiler_bytes)==dict(bytes=641344,git_blob='a652a44503fbc81e17e64b5f35b6968f5e62f3f7',sha256='acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9')
    cold_inputs=[dict(path=str(path),pin=pin(raw)) for path,raw in inputs.files]
    with release_compiler_calls(inputs.report_bytes):
        flat,flat_receipt=compile_stage(output,'resolution-flat',inputs.compiler,flat_source)
        obj,object_receipt=compile_stage(output,'resolution-object',inputs.compiler,object_source,output_extension='.o')
    flat_raw=flat.read_bytes()
    object_raw=obj.read_bytes()
    inventory=inspect_selfhost_object(object_raw)
    assert object_raw[inventory['text_offset']:inventory['text_offset']+inventory['text_bytes']]==flat_raw
    tools=[observe_native_tool(output,'object-readelf','readelf',['-W','-h','-S','-s','-r',obj]),
           observe_native_tool(output,'object-objdump','objdump',['-d','--disassemble=f0',obj])]
    linked=output/'resolution.so'
    tools.append(observe_native_tool(output,'shared-link','ld',['-m','elf_x86_64','-shared','-z','defs','-z','noexecstack','-z','relro','-z','now','--build-id=none',obj,'-o',linked]))
    tools.append(observe_native_tool(output,'shared-readelf','readelf',['-W','-h','-l','-S','-s','-r','-d',linked]))
    shared=shared_inventory(linked.read_bytes(),flat_raw)
    inputs.unchanged()
    assert author_path.read_bytes()==author_raw
    artifacts={path.name:pin(path.read_bytes()) for path in sorted(output.iterdir()) if path.is_file()}
    result=dict(schema='hepta.resolution-kernel.native-build.v1',status='BUILT_NOT_YET_REPLAYED',
                source_head=inputs.source_head,cold_inputs=cold_inputs,author=pin(author_raw),policy=pin(policy),
                ordinary_compiler_workspace_bytes=CAPACITY,only_explicit_module_headers_changed=True,
                authored_assembly=pin(original),flat_source=pin(flat_source),object_source=pin(object_source),
                flat_compile=flat_receipt,object_compile=object_receipt,object_inventory=inventory,
                shared_inventory=shared,independent_tools=tools,artifacts=artifacts,
                all_input_refinement_proved=False,existing_qualification_inventory_changed=False,installed_qualified=False)
    save(output/'build.json',(json.dumps(result,sort_keys=True,indent=2)+'\n').encode())
    print(json.dumps(dict(status=result['status'],report=pin((output/'build.json').read_bytes()),flat=pin(flat_raw),shared=pin(linked.read_bytes()))),flush=True)

if __name__=='__main__':
    main()
