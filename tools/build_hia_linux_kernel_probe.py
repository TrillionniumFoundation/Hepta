#!/usr/bin/env python3
"""Fresh direct business object plus a static Linux syscall RX observer.

The public f643 producer/source closure is a separate pinned input. NDK Clang
compiles only the finite allocator and observer; ld.lld performs a static Linux
link. This tool performs no device I/O and never calls the target ELF.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import time

SOURCE = 'f643bd588ef7bb3ef1b1385f4b4cc9bc59df9c1c'
TREE = '81c14eac81bedb81d98f093e6f6f2d0897a54e38'
MANIFEST_SHA = 'f35a37e8459dafd2894a242a669490678b0e5e1b3f6fbf41045092ed473ae479'
HELPER_SHA = '1b19e5495981cf4fa3496bfb07e87728c5f3a64051c512fcb13da32622ffddb1'
WORK_NS = 600000000000
LINK = b'''ENTRY(_start)
PHDRS {
 code PT_LOAD FILEHDR PHDRS FLAGS(5);
 data PT_LOAD FLAGS(6);
 stack PT_GNU_STACK FLAGS(6);
}
SECTIONS {
 . = 0x400000 + SIZEOF_HEADERS;
 .hia_payload : ALIGN(16) {
  HIDDEN(__hia_arm_payload_begin = .);
  KEEP(*business.o(.text))
  HIDDEN(__hia_arm_payload_end = .);
 } :code
 .text : ALIGN(16) { *(.text .text.*) } :code
 .rodata : ALIGN(16) { *(.rodata .rodata.*) } :code
 . = ALIGN(0x10000);
 .data : ALIGN(16) { *(.data .data.*) } :data
 .bss : ALIGN(16) { *(.bss .bss.*) *(COMMON) } :data
 /DISCARD/ : { *(.comment) *(.note.*) *(.eh_frame*) }
}
'''

def need(ok, why):
    if not ok:
        raise ValueError('Linux syscall probe: '+why)

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def canonical(value):
    return (json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode()

def observer_linux(original, recipes):
    """Exact inverse of the additional Linux container adaptations."""
    initial = recipes.observer_source(original)
    replacements = [
        (b'eh.e_type==ET_DYN', b'eh.e_type==ET_EXEC'),
        (b'"actual Android PIE header"', b'"actual static Linux ET_EXEC header"'),
        (b'need(ph.p_type!=PT_INTERP,"unexpected dynamic linker");',
         b'need(ph.p_type!=PT_INTERP&&ph.p_type!=PT_DYNAMIC,"unexpected dynamic ELF segment");'),
        (b'need(load_found&&begin>=vaddr,"load bias");',
         b'need(load_found&&begin==vaddr,"static ET_EXEC zero load bias");'),
        (b'key_number("page_size",page_size);\n',
         b'key_number("page_size",page_size);\n    key_number("elf_type",eh.e_type);\n'),
    ]
    raw = initial
    for old,new in replacements:
        need(raw.count(old)==1 and new not in raw, 'one exact observer replacement')
        raw = raw.replace(old,new)
    inverse=raw
    for old,new in reversed(replacements):
        need(inverse.count(new)==1, 'one exact observer inverse')
        inverse=inverse.replace(new,old)
    need(inverse==initial, 'whole observer inverse')
    return raw

def inspect_linux(binary, obj, bridge):
    binding,parsed = bridge.bind_payload(binary,obj,kind=2,anchors=True)
    header,sections,named,symbols,programs=parsed
    need(len(programs)==3, 'two loads and NX stack')
    need(not any(p[0] in (2,3) for p in programs), 'no dynamic segment or interpreter')
    need(not any(s[0] and s[3]==0 for s in symbols), 'no undefined symbol')
    need(not any(s[1] in (4,6,9,11,19) and s[5] for s in sections), 'no runtime relocations or dynamic symbol tables')
    loads=[p for p in programs if p[0]==1]
    need(len(loads)==2 and [p[1] for p in loads]==[5,6], 'RX and RW only')
    need([p[1] for p in programs if p[0]==0x6474e551]==[6], 'NX stack')
    need(loads[0][2]==0 and loads[0][3]==0x400000, 'fixed Linux text image')
    for p in loads:
        need(p[5]<=p[6] and p[2]<=len(binary) and p[5]<=len(binary)-p[2], 'complete load extent')
        need(p[7]==65536 and p[2]%65536==p[3]%65536, '64 KiB compatible load')
    entries=[s for s in symbols if s[0]=='_start']
    need(len(entries)==1 and entries[0][1]&15==2 and entries[0][5]>0 and header[4]==entries[0][4], 'exact process entry')
    for addr,size in [(header[4],entries[0][5]),(binding['payload_vaddr'],binding['payload_bytes'])]:
        need(sum(p[1]==5 and p[3]<=addr and size<=p[5] and addr-p[3]<=p[5]-size for p in loads)==1, 'one complete file-backed RX range')
    return {'schema':'hia.static-linux-aarch64-probe-image.v1',**binding,
        'final_elf':pin(binary),'elf_type':2,'machine':183,'entrypoint':header[4],
        'program_headers':[list(p) for p in programs],
        'no_interpreter':True,'no_dynamic_segment':True,'no_runtime_relocations':True,
        'no_needed_libraries':True,'no_undefined_symbols':True,'nx_stack':True,
        'live_rx_observed':False}

def main():
    started=time.monotonic_ns();deadline=started+WORK_NS
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--producer-source',type=Path,required=True)
    ap.add_argument('--producer-manifest',type=Path,required=True)
    ap.add_argument('--adapter-sha256',required=True)
    ap.add_argument('--core',type=Path,required=True)
    ap.add_argument('--original-runtime',type=Path,required=True)
    ap.add_argument('--ndk-toolchain',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args()
    need(sys.flags.isolated==1 and sys.dont_write_bytecode and not sys.flags.optimize, 'isolated source execution')
    self_raw=Path(__file__).read_bytes();need(pin(self_raw)['sha256']==args.adapter_sha256, 'exact adapter source')
    root=args.producer_source.resolve(strict=True)
    raw=args.producer_manifest.read_bytes();need(pin(raw)['sha256']==MANIFEST_SHA, 'exact public source manifest')
    manifest=json.loads(raw);need((manifest['source_commit'],manifest['source_tree'])==(SOURCE,TREE), 'public producer source pair')
    helper=root/'tools/hia_android_aarch64_current.py';need(pin(helper.read_bytes())['sha256']==HELPER_SHA, 'bootstrap helper source')
    spec=importlib.util.spec_from_file_location('closed_current_source',helper)
    current=importlib.util.module_from_spec(spec);spec.loader.exec_module(current)
    manifest,identity,texts=current.source_admission(root,args.producer_manifest,MANIFEST_SHA)
    helpers=current.load_helpers(root,texts);bridge=helpers['hia_android_aarch64_bridge'];recipes=helpers['hia_android_aarch64_sources']
    core,core_id=current.read_file(args.core,8<<20);need(pin(core)['sha256']==bridge.CORE_SHA256, 'same finite business Core')
    runtime,runtime_id=current.read_file(args.original_runtime,1<<20)
    need(pin(runtime)['sha256']==bridge.RUNTIME_SHA256, 'unchanged original Linux finite caller')
    output=args.output.resolve();need(output!=root and root not in output.parents, 'independent build output')
    output.mkdir(mode=0o700,parents=False,exist_ok=False)
    gate=helpers['build_hia_android_aarch64_app'].Gate(output,dict(os.environ));report=gate.report
    report.update(schema='hia.static-linux-aarch64-probe-build.v1',started_ns=started,
        original_deadline_ns=deadline,original_work_ns=WORK_NS,cleanup_ns=3000000000,
        adapter=pin(self_raw),producer_source=identity,producer_manifest=manifest,
        core=pin(core),original_runtime=pin(runtime),automatic_retry=False)
    def run(label,argv,seconds=120):
        need(time.monotonic_ns()+int(seconds*1e9)<=deadline, 'whole original build deadline before command')
        value=gate.run(label,argv,seconds=seconds)
        need(time.monotonic_ns()<=deadline, 'whole original build deadline after command')
        return value
    try:
        (output/'business-core.json').write_bytes(core)
        interpreter=Path(sys.executable).resolve(strict=True)
        _,interpreter_id=current.read_file(interpreter,128<<20,retain=False)
        report['producer_python']={'path':str(interpreter),**interpreter_id}
        run('fresh-direct-object',[sys.executable,'-I','-B',root/'tools/emit_hia_android_aarch64_current.py',
            '--source-manifest',args.producer_manifest,'--source-manifest-sha256',MANIFEST_SHA,
            '--core',output/'business-core.json','--output',output/'emission'],30)
        obj,obj_id=current.read_file(output/'emission/business.o',1<<20)
        emission_raw,emission_id=current.read_file(output/'emission/EMISSION.json',1<<20)
        emission=json.loads(emission_raw)
        need(emission['fresh_emission'] is True and emission['source_commit']==SOURCE and emission['source_tree']==TREE
            and emission['core']==pin(core) and emission['object']==pin(obj)
            and emission['llvm_imported'] is False and emission['external_object_compiler_or_assembler'] is False,
            'actual denied-process direct emission')
        bridge.object_contract(obj)
        retained=texts['examples/hia_android_aarch64/retained/caller.c']
        generated={'business.o':obj,'runtime.c':recipes.runtime_source(runtime),
            'observer.c':observer_linux(retained,recipes),'link.ld':LINK}
        for name,data in generated.items():(output/name).write_bytes(data)
        report.update(generated={k:pin(v) for k,v in generated.items()},emission=emission,emission_receipt=pin(emission_raw))
        toolchain=args.ndk_toolchain.resolve(strict=True)
        tools={n:toolchain/'bin'/p for n,p in [('compiler','clang'),('linker','ld.lld'),('readelf','llvm-readelf')]}
        tool_ids={}
        for name,path in tools.items():
            resolved=path.resolve(strict=True);_,row=current.read_file(resolved,512<<20,retain=False)
            tool_ids[name]={'selected_path':str(path),'resolved_path':str(resolved),**row}
        report['tools']=tool_ids;gate.save()
        flags=['--target=aarch64-linux-gnu','--sysroot='+str(toolchain/'sysroot'),
            '-isystem',str(toolchain/'sysroot/usr/include/aarch64-linux-android'),
            '-std=c11','-O2','-fno-pie','-fno-pic','-ffreestanding','-fno-builtin',
            '-fno-stack-protector','-fvisibility=hidden','-fno-unwind-tables','-fno-asynchronous-unwind-tables']
        for name in ('observer','runtime'):
            preprocessed=run('preprocess-'+name,[tools['compiler'],*flags,'-E','-P',output/(name+'.c')])
            need(0<len(preprocessed)<=4<<20, 'bounded full preprocessing')
            (output/(name+'.i')).write_bytes(preprocessed)
            run('compile-'+name,[tools['compiler'],*flags,'-c',output/(name+'.i'),'-o',output/(name+'.o')])
        run('static-linux-link',[tools['linker'],'-m','aarch64linux','-static','--no-dynamic-linker',
            '--no-undefined','--build-id=none','-z','noexecstack','-z','max-page-size=65536',
            '-T',output/'link.ld',output/'business.o',output/'observer.o',output/'runtime.o','-o',output/'program.elf'])
        binary,binary_id=current.read_file(output/'program.elf',64<<20)
        image=inspect_linux(binary,obj,bridge);report['image']=image
        run('inspect-final-elf',[tools['readelf'],'-h','-l','-S','-s',output/'program.elf'])
        for name,record in tool_ids.items():
            need(current.read_file(Path(record['resolved_path']),512<<20,retain=False)[1]=={k:v for k,v in record.items() if k not in ('selected_path','resolved_path')}, 'terminal compiler/linker/readelf identity')
        need(current.source_admission(root,args.producer_manifest,MANIFEST_SHA)[1]==identity, 'terminal complete producer source')
        need(current.read_file(args.core,8<<20)[1]==core_id and current.read_file(args.original_runtime,1<<20)[1]==runtime_id, 'terminal core/runtime inputs')
        need(current.read_file(interpreter,128<<20,retain=False)[1]==interpreter_id, 'terminal producer interpreter')
        need(current.read_file(output/'emission/business.o',1<<20)[1]==obj_id and (output/'business.o').read_bytes()==obj, 'fresh linked object terminal')
        need(current.read_file(output/'program.elf',64<<20)[1]==binary_id and Path(__file__).read_bytes()==self_raw, 'terminal final ELF and adapter source')
        report.update(status='PASS_BUILD_STATIC_LINUX_SYSCALL_PROBE',passed=True,built=True,
            elapsed_ns=time.monotonic_ns()-started,source_unchanged=True,tools_unchanged=True,
            build_commands=7,physical_device_execution=False,live_rx_bytes_observed=False,
            normal_gnu_linux_device_qualified=False,native_linux_toolchain_gate_qualified=False)
        need(len(report['commands'])==7 and report['elapsed_ns']<=WORK_NS, 'exact build commands and budget')
        gate.save();print(canonical({'status':report['status'],'commands':7,'elapsed_ns':report['elapsed_ns'],'image':pin(binary),'producer_source':SOURCE}).decode(),end='')
    except BaseException as exc:
        report.update(status='FAIL',error={'type':type(exc).__name__,'message':str(exc)},elapsed_ns=time.monotonic_ns()-started);gate.save();raise

if __name__=='__main__':
    main()
