"""Native positive controls for publication frame/result policy and byte emission."""
from __future__ import annotations
import argparse
import ctypes
from hashlib import sha256
import json
import mmap
import os
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import traceback
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools import generate_hia_publication_env_admission as first
from tools import generate_hia_publication_loader_admission as previous
from tools import generate_hia_publication_frame_policy as frame
from tools.generate_hia_core_register_bindings import wrappers, function
from tools.generate_hia_relocatable_templates import assemble
from tools.qualify_hia_selfhost import compile_stage

COMPILER = {'bytes':646696,'sha256':'cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03'}
WORK_BYTES = 0x20000000
FORMATS = ((1,b'HIAGPBO1',0),(2,b'HIAGPBO1',0),(2,b'HIAGPBO2',1))

def pin(raw):
    return {'bytes':len(raw),'sha256':sha256(raw).hexdigest()}

def identity(path):
    s=path.lstat()
    return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)

def native_image(raw):
    return NativeHiaJsonImage(raw,sha256(raw).hexdigest())

def text_section(source):
    with TemporaryDirectory(prefix='hia-frame-control-') as directory:
        obj=assemble(Path(directory),'frame_control.S',source.encode('ascii'))
    if obj[:7]!=b'\x7fELF\x02\x01\x01' or struct.unpack_from('<HH',obj,16)!=(1,62):
        raise ValueError('frame control object type differs')
    at=struct.unpack_from('<Q',obj,40)[0]
    width,count,names_index=struct.unpack_from('<HHH',obj,58)
    if width!=64 or not 0<names_index<count:
        raise ValueError('frame control section table differs')
    rows=[struct.unpack_from('<IIQQQQIIQQ',obj,at+width*i) for i in range(count)]
    names=rows[names_index];spellings=obj[names[4]:names[4]+names[5]]
    for row in rows:
        if row[1] in (4,9) and row[5]:
            raise ValueError('unbound frame control relocation')
        end=spellings.find(b'\0',row[0])
        if spellings[row[0]:end]==b'.text':
            result=obj[row[4]:row[4]+row[5]]
    return result

def observation_stub(address):
    return text_section(f''' .intel_syntax noprefix
 .section .text
 .globl frame_observation
frame_observation:
 movabs r10,{address}
 mov [r10+136],rsi
 mov [r10+144],rcx
 mov [r10+152],r8
 mov [r10+160],r9
 mov [r10+168],rdi
 mov [r10+176],rdx
 mov r11,rdx
 mov rsi,rdi
 mov rdi,r10
 mov ecx,128
 cld
 rep movsb
 mov rdi,r11
 xor eax,eax
 mov ecx,128
 rep stosb
 movabs rax,{int.from_bytes(b'HIAGPBR1','little')}
 mov [r11],rax
 mov QWORD PTR [r11+88],1
 mov QWORD PTR [r11+96],1
 mov rax,[r10+128]
 ret
 .section .note.GNU-stack,"",@progbits
''')

def frame_probe(carrier, policy, observer_address):
    """Run the complete public frame functions with a bounded bind-child observer."""
    result=bytearray(carrier)
    if len(result)!=14684:
        raise ValueError('complete frame carrier size differs')
    stub_at=(len(result)+15)&~15
    result+=bytes(stub_at-len(result))+observation_stub(observer_address)
    for entry in (0x1710,0x2d08):
        if result[entry:entry+3]!=b'\x45\x31\xd2':
            raise ValueError('original public bind entry differs')
        result[entry:entry+5]=b'\xe9'+struct.pack('<i',stub_at-(entry+5))
    owner=(len(result)+15)&~15
    result+=bytes(owner-len(result))+policy
    struct.pack_into('<i',result,first.OWNER_HOLE,owner-(first.OWNER_HOLE+4))
    # Exercise ordinary positive and negative signed rel32 bindings to code
    # contained in this same owned image. These addresses are only serialized.
    struct.pack_into('<i',result,frame.ADDRESS_HOLES[0],owner-(frame.ADDRESS_HOLES[0]+4))
    struct.pack_into('<i',result,frame.ADDRESS_HOLES[1],-(frame.ADDRESS_HOLES[1]+4))
    return bytes(result),owner

def owner_buffer(profile):
    result=ctypes.create_string_buffer(2048)
    pointer=ctypes.addressof(result)
    values={0:int.from_bytes(b'HIAGLOW1','little'),8:os.getpid(),16:pointer,
            24:profile+1,40:101+profile*17,48:pointer+512,56:256,80:1,
            664:7001+profile*31}
    for at,value in values.items():
        struct.pack_into('<Q',result,at,value)
    return result

def expected_frame(owner,version,flag,first_address,second_address):
    result=bytearray(256)
    result[:8]=b'HIAGPBI2' if version==1 else b'HIAGPBI3'
    values={8:ctypes.addressof(owner),16:struct.unpack_from('<Q',owner,40)[0],
            24:struct.unpack_from('<Q',owner,48)[0],32:256,
            40:struct.unpack_from('<Q',owner,664)[0]}
    if version==2:
        values.update({48:struct.unpack_from('<Q',owner,24)[0],56:first_address,64:second_address,72:flag})
    for at,value in values.items():
        struct.pack_into('<Q',result,at,value)
    return bytes(result)

def prefix_control(source):
    """Keep the complete production helper environment and use a small caller."""
    text=source.decode('ascii')
    if text.count('fn f0(')!=1 or '"function":"f0"' in text:
        raise ValueError('production packer entry differs')
    header,body=text.split('\n',1)
    header=header.rsplit(' ',1)[0]+' publication_frame_prefix_control'
    body=body.replace('fn f0(','fn f0_retained_production_packer(',1)
    policy='''def f0(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 8 or length(w) != 0:
        return 0
    base = word_load(s, 0)
    if base > 64 or length(o) != base + 14748:
        return 0
'''
    for index in range(5,17):
        policy+='    f'+str(index)+'(o, base)\n'
    policy+='    return 14748\n'
    added=wrappers(header+'\n'+body,policy,'publication_frame_prefix_control')
    return (header+'\n'+added+body).encode('ascii')

def direct_policy_controls(policy,report):
    dummy=ctypes.create_string_buffer(8)
    for version,magic,flag in FORMATS:
        wire=ctypes.create_string_buffer(magic+bytes(8),16)
        metadata=ctypes.create_string_buffer(frame.MAGIC+struct.pack('<Q',version),16)
        before=(bytes(wire),bytes(metadata),bytes(dummy))
        result=policy._entry(wire,16,dummy,0,metadata,16)
        if result!=flag+1 or before!=(bytes(wire),bytes(metadata),bytes(dummy)):
            raise AssertionError('ordinary frame command differs')
        report['policy_observations'].append({'kind':'command','version':version,'magic':magic.decode(),
                                              'result':result,'input_and_metadata_unchanged':True})
    response=bytearray(128);response[:8]=b'HIAGPBR1'
    struct.pack_into('<Q',response,88,1);struct.pack_into('<Q',response,96,1)
    wire=ctypes.create_string_buffer(bytes(response),128)
    metadata=ctypes.create_string_buffer(frame.MAGIC+struct.pack('<Q',3),16)
    before=(bytes(wire),bytes(metadata),bytes(dummy))
    result=policy._entry(wire,128,dummy,0,metadata,16)
    if result!=0 or before!=(bytes(wire),bytes(metadata),bytes(dummy)):
        raise AssertionError('ordinary frame result differs')
    report['policy_observations'].append({'kind':'result','result':0,'input_and_metadata_unchanged':True})
    for profile in (0,1):
        owner=owner_buffer(profile)
        for version,magic,flag in FORMATS:
            first_address=ctypes.addressof(owner)+128
            second_address=ctypes.addressof(owner)+256
            metadata=ctypes.create_string_buffer(frame.MAGIC+struct.pack('<5Q',version+3,
                 ctypes.addressof(owner),first_address,second_address,flag),48)
            output=ctypes.create_string_buffer(bytes([0xa5])*256,256)
            before=(bytes(owner),bytes(metadata))
            result=policy._entry(owner,2048,output,256,metadata,48)
            wanted=expected_frame(owner,version,flag,first_address,second_address)
            if result!=1 or bytes(output)!=wanted or before!=(bytes(owner),bytes(metadata)):
                raise AssertionError('ordinary HIA frame serialization differs')
            report['policy_observations'].append({'kind':'bind-frame','profile':profile,
                 'version':version,'flag':flag,'result':1,'output':pin(wanted),
                 'input_and_metadata_unchanged':True})

def qualify(root,compiler,output):
    root,compiler,output=Path(root).resolve(strict=True),Path(compiler).resolve(strict=True),Path(output).absolute()
    if output.exists():
        raise ValueError('a fresh create-only evidence directory is required')
    sources=(*frame.NATIVE_PATHS,first.FIXTURE,previous.FIXTURE,frame.FIXTURE,
             'tools/generate_hia_publication_env_admission.py',
             'tools/generate_hia_publication_loader_admission.py',
             'tools/generate_hia_publication_frame_policy.py',
             'tools/qualify_hia_publication_frame_policy.py',
             'tests/test_hia_publication_frame_policy.py')
    paths=[root/p for p in sources]+[compiler]
    before={p:(p.read_bytes(),identity(p)) for p in paths}
    if pin(before[compiler][0])!=COMPILER:
        raise ValueError('current retained native compiler identity differs')
    output.mkdir(mode=0o700,parents=True)
    report={'schema':'hepta.hia.publication-frame-policy-component.v1','passed':False,
            'compiler':pin(before[compiler][0]),
            'sources':{str(p):{'content':pin(raw),'identity':list(stat)} for p,(raw,stat) in before.items()},
            'native_compiles':[],'policy_observations':[],'abi_observations':[],'serializer_observations':[],
            'abi_scope':'complete public frame functions and real getpid; bind child replaced by a bounded observation control',
            'serializer_scope':'exact production constant-function bodies with an ordinary independent caller',
            'complete_publication_semantics_qualified':False,'whole_native_release_qualified':False,
            'installed_worker_qualified':False}
    images=[];work=None
    try:
        current=frame.generated(root);old=frame.fixture(root)
        _,old_carrier,new_carrier,obj=frame.adapter_transform(old[frame.ADAPTER])
        _,prefix=frame.packer_transform(old[frame.PACKER],new_carrier,root)
        (output/'before-carrier.flat').write_bytes(old_carrier)
        (output/'after-carrier.flat').write_bytes(new_carrier)
        (output/'after-carrier.o').write_bytes(obj)
        (output/'expected-prefix.bin').write_bytes(prefix)
        compiled={}
        for label,path in (('policy',frame.SOURCE),('packer',frame.PACKER)):
            values=[]
            for run in (1,2):
                product,receipt=compile_stage(output,label+'-'+str(run),compiler,current[path])
                raw=product.read_bytes();values.append(raw)
                report['native_compiles'].append({'label':label,'run':run,'source':pin(current[path]),
                    'image':pin(raw),'stats':previous.check_program(current[path]),'receipt':receipt})
            if values[0]!=values[1]:
                raise AssertionError('double native compilation differs: '+label)
            compiled[label]=values[0]
        control=prefix_control(current[frame.PACKER])
        (output/'serializer-control.hepta').write_bytes(control)
        product,receipt=compile_stage(output,'serializer-control',compiler,control)
        control_image=native_image(product.read_bytes());images.append(control_image)
        report['native_compiles'].append({'label':'serializer-control','run':1,'source':pin(control),
                                          'image':pin(product.read_bytes()),'receipt':receipt})
        for base in (0,64):
            source=ctypes.create_string_buffer(struct.pack('<Q',base),8)
            destination=ctypes.create_string_buffer(bytes([0xa5])*(len(prefix)+base),len(prefix)+base)
            scratch=ctypes.create_string_buffer(8)
            source_before=bytes(source);scratch_before=bytes(scratch)
            result=control_image._entry(source,8,destination,len(destination),scratch,0)
            if result!=len(prefix) or bytes(destination)!=bytes([0xa5])*base+prefix:
                raise AssertionError('native exact carrier serializer differs')
            if bytes(source)!=source_before or bytes(scratch)!=scratch_before:
                raise AssertionError('native serializer changed non-output views')
            report['serializer_observations'].append({'base':base,'result':result,
                 'exact_output':pin(bytes(destination)),'input_and_workspace_unchanged':True})
        policy=native_image(compiled['policy']);images.append(policy)
        direct_policy_controls(policy,report)
        work=mmap.mmap(-1,WORK_BYTES,flags=mmap.MAP_PRIVATE|mmap.MAP_ANONYMOUS,
                       prot=mmap.PROT_READ|mmap.PROT_WRITE)
        work_address=ctypes.addressof(ctypes.c_char.from_buffer(work))
        work_before=sha256(work).hexdigest()
        observer=ctypes.create_string_buffer(192)
        controls=[]
        for name,carrier in (('before',old_carrier),('after',new_carrier)):
            raw,owner_offset=frame_probe(carrier,compiled['policy'],ctypes.addressof(observer))
            (output/(name+'-frame-probe.bin')).write_bytes(raw)
            image=native_image(raw);images.append(image);controls.append((name,image,owner_offset))
        signature=ctypes.CFUNCTYPE(ctypes.c_uint64,*([ctypes.c_void_p,ctypes.c_uint64]*3))
        for profile in (0,1):
            owner=owner_buffer(profile);owner_before=bytes(owner)
            for version,magic,flag in FORMATS:
                wire=ctypes.create_string_buffer(magic+bytes(8),16);wire_before=bytes(wire)
                for child_status in (0,17):
                    for name,image,owner_offset in controls:
                        ctypes.memset(ctypes.addressof(observer),0xa5,len(observer))
                        struct.pack_into('<Q',observer,128,child_status)
                        entry=signature(image._image_address+frame.FUNCTION_SPANS[version-1][0])
                        result=entry(wire,16,work_address,WORK_BYTES,owner,2048)
                        wanted=expected_frame(owner,version,flag,image._image_address+owner_offset,image._image_address)
                        received=bytes(observer)
                        args=struct.unpack_from('<6Q',received,136)
                        if result!=child_status or received[:128]!=wanted[:128]:
                            raise AssertionError('ordinary public frame control differs: '+name)
                        if args[:4]!=(128,128,work_address,WORK_BYTES) or args[5]!=args[4]+128:
                            raise AssertionError('public bind-child ABI values differ: '+name)
                        if bytes(wire)!=wire_before or bytes(owner)!=owner_before:
                            raise AssertionError('public frame source or owner changed: '+name)
                        if struct.unpack_from('<Q',received,128)[0]!=child_status:
                            raise AssertionError('observation status control changed')
                        report['abi_observations'].append({'generation':name,'profile':profile,'version':version,
                            'magic':magic.decode(),'flag':flag,'child_status':child_status,'result':result,
                            'exact_frame_matches_reference':True,'child_abi_preserved':True,
                            'source_and_owner_unchanged':True,'signed_address_bindings_preserved':True})
        report['complete_workspace_unchanged']=sha256(work).hexdigest()==work_before
        if not report['complete_workspace_unchanged']:
            raise AssertionError('complete frame workspace changed')
        for path,(raw,stat) in before.items():
            if path.read_bytes()!=raw or identity(path)!=stat:
                raise AssertionError('source or compiler changed: '+str(path))
        report.update({'passed':True,'source_and_compiler_unchanged':True,
                       'actual_native_compiles':len(report['native_compiles']),
                       'double_product_compilation_identical':True,
                       'positive_policy_count':len(report['policy_observations']),
                       'positive_abi_count':len(report['abi_observations']),
                       'positive_serializer_count':len(report['serializer_observations'])})
    except BaseException as exc:
        report['error']=repr(exc);report['traceback']=traceback.format_exc()
        raise
    finally:
        for image in images:
            image._mapping.close()
        if work is not None:
            work.close()
        (output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--compiler',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();r=qualify(args.root,args.compiler,args.output)
    print(json.dumps({k:r[k] for k in ('passed','actual_native_compiles','positive_policy_count',
                                     'positive_abi_count','positive_serializer_count')},sort_keys=True))

if __name__=='__main__':
    main()
