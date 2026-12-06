#!/usr/bin/env python3
"""One create-only physical Android Linux-kernel observation of a static ELF.

PRIVATE outputs include serial, paths, PIDs and full raw RX bytes. Every native
attempt is one-shot, with original 3 s native owner and 600+3 s whole budget.
No installed App, network, global device policy or old observation is changed.
"""
import argparse
import ctypes
import hashlib
import json
import os
import re
from pathlib import Path
import stat
import struct
import sys
import time
import types

ENTRY_NS=time.monotonic_ns()
CODE_HASHES={
 'device_gate.py':'056193e26c344190b9a5434bb65665280c3a5a3cbbb65ee281451b28cd4f40eb',
 'inputs-bridge.py':'1e336e7f46cef9264ea78cb14e10904cb7baa89b6cbce2bb68c103be290dbf19',
 'build_hia_linux_kernel_probe.py':'d7015c9cd1d0e2d086103e5085977aa9a850c94b038065987bedced0f645c909',
 'read_hia_linux_kernel_probe.py':'ee563651ebd5cbe7a9a89ac488c64cf351759c9afc7de8171facd733015bd50b',
}
ARTIFACT_NAMES=('program.elf','business.o','BUILD.json','EMISSION.json')


def need(ok,why):
    if not ok:raise ValueError('Linux kernel observation: '+why)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--runner-sha256',required=True)
    ap.add_argument('--input-root',type=Path,required=True)
    ap.add_argument('--input-manifest',type=Path,required=True)
    ap.add_argument('--input-manifest-sha256',required=True)
    ap.add_argument('--device-inventory',type=Path,required=True)
    ap.add_argument('--adb-server-pid',type=int,required=True)
    ap.add_argument('--adb-server-start',type=int,required=True)
    ap.add_argument('--device-namespace',required=True)
    ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args()
    BASE=args.input_root.resolve(strict=True)
    DEVICE=args.device_namespace
    need(re.fullmatch(r'/data/local/tmp/hia-linux-rx-[a-z0-9][a-z0-9-]{0,79}',DEVICE) is not None,
         'one bounded ASCII project device namespace')
    need(args.input_root.is_absolute() and BASE==args.input_root and stat.S_ISDIR(BASE.lstat().st_mode),
         'ordinary absolute independent input root')

    need(sys.flags.isolated==1 and sys.dont_write_bytecode and not sys.flags.optimize,'isolated source')
    self_raw=Path(__file__).read_bytes();need(hashlib.sha256(self_raw).hexdigest()==args.runner_sha256,'runner source')
    def load(name,raw,path):
        module=types.ModuleType(name);module.__file__=str(path);sys.modules[name]=module
        exec(compile(raw,str(path),'exec',dont_inherit=True),module.__dict__);return module
    first=(BASE/'device_gate.py').read_bytes();need(hashlib.sha256(first).hexdigest()==CODE_HASHES['device_gate.py'],'unchanged original ADB gate')
    gate_module=load('linux_owned_adb_gate',first,BASE/'device_gate.py')
    manifest_raw,manifest_identity=gate_module.read_file(args.input_manifest,1<<20)
    need(re.fullmatch('[0-9a-f]{64}',args.input_manifest_sha256) is not None
         and hashlib.sha256(manifest_raw).hexdigest()==args.input_manifest_sha256,'exact selected input manifest')
    def unique(pairs):
        value={}
        for key,item in pairs:
            need(key not in value,'duplicate manifest member');value[key]=item
        return value
    selected=json.loads(manifest_raw,object_pairs_hook=unique,
                        parse_constant=lambda unused:(_ for _ in ()).throw(ValueError('nonfinite manifest')))
    need(type(selected) is dict and set(selected)=={'schema','files'}
         and selected['schema']=='hia.static-linux-kernel-probe-input.v1'
         and type(selected['files']) is dict
         and set(selected['files'])==set(CODE_HASHES)|set(ARTIFACT_NAMES),'closed selected input inventory')
    data={};identities={}
    for name,row in selected['files'].items():
        need(type(row) is dict and set(row)=={'bytes','sha256'} and type(row['bytes']) is int
             and 0<row['bytes']<=4<<20 and type(row['sha256']) is str
             and re.fullmatch('[0-9a-f]{64}',row['sha256']) is not None,'typed full input pin')
        if name in CODE_HASHES:need(row['sha256']==CODE_HASHES[name],'unchanged reviewed input code')
        raw,identity=gate_module.read_file(BASE/name,4<<20)
        need(gate_module.pin(raw)==row,'complete selected input '+name)
        data[name]=raw;identities[name]=identity
    bridge=load('linux_object_bridge',data['inputs-bridge.py'],BASE/'inputs-bridge.py')
    probe=load('linux_probe_adapter',data['build_hia_linux_kernel_probe.py'],BASE/'build_hia_linux_kernel_probe.py')
    reader=load('linux_probe_reader',data['read_hia_linux_kernel_probe.py'],BASE/'read_hia_linux_kernel_probe.py')
    build=reader.document(data['BUILD.json']);emission=reader.document(data['EMISSION.json'])
    need(build['status']=='PASS_BUILD_STATIC_LINUX_SYSCALL_PROBE' and build['passed'] is True and build['built'] is True
         and build['build_commands']==len(build['commands'])==7 and build['elapsed_ns']<=600000000000
         and all(c['returncode']==0 and c['timed_out'] is False and c['terminal_echild'] is True and c['cleanup_error'] is None for c in build['commands']), 'complete actual seven-command build')
    need(build['producer_manifest']['source_commit']=='f643bd588ef7bb3ef1b1385f4b4cc9bc59df9c1c'
         and build['producer_manifest']['source_tree']=='81c14eac81bedb81d98f093e6f6f2d0897a54e38'
         and len(build['producer_manifest']['files'])==58, 'public producer source closure')
    need(build['producer_manifest']['files']['tools/hia_android_aarch64_device_receipts.py']['sha256']==reader.PARENT_READER_SHA256,'exact original reader source lineage')
    need(build['adapter']==reader.pin(data['build_hia_linux_kernel_probe.py'])
         and build['source_unchanged'] is True and build['tools_unchanged'] is True
         and build['emission']==emission and emission['fresh_emission'] is True
         and emission['emitter_target']=='aarch64-unknown-linux-gnu' and emission['external_object_compiler_or_assembler'] is False
         and emission['llvm_imported'] is False and emission['object']==reader.pin(data['business.o']),'fresh direct business object')
    image=probe.inspect_linux(data['program.elf'],data['business.o'],bridge)
    need(image==build['image'],'full actual final ELF, source object and 131 CALL26 words')
    need(ctypes.CDLL(None,use_errno=True).prctl(36,1,0,0,0)==0,'own host subreaper')
    output=args.output.resolve()
    need(output!=BASE and BASE not in output.parents,'separate output from admitted inputs')
    output.mkdir(mode=0o700,parents=False,exist_ok=False)
    inventory_raw,inventory_identity=gate_module.read_file(args.device_inventory,1<<20)
    inventory=json.loads(inventory_raw,object_pairs_hook=unique)
    need(type(inventory) is list and len(inventory)==1 and type(inventory[0]) is list
         and len(inventory[0])>=2 and type(inventory[0][0]) is str
         and re.fullmatch('[A-Za-z0-9._:-]{1,128}',inventory[0][0]) is not None
         and inventory[0][1]=='device' and 'model:XT2551_3' in inventory[0]
         and 'device:leap' in inventory[0] and not inventory[0][0].startswith('emulator-'),
         'one explicitly observed named physical-device profile')
    g=gate_module.Gate(output,ENTRY_NS+600000000000,args.adb_server_pid,args.adb_server_start)
    g.serial=inventory[0][0]
    g.report.update(schema='hia.static-linux-aarch64-physical-kernel-observation.v1',
        scope='named Android Linux kernel, explicit Linux syscall ET_EXEC; independent of native GNU/Linux toolchain qualifier',
        entry_ns=ENTRY_NS,runner=reader.pin(self_raw),input_manifest=reader.pin(manifest_raw),device_inventory=reader.pin(inventory_raw),input_files=identities,build_receipt=reader.pin(data['BUILD.json']),
        emission=emission,image=image,native_records=[],control_refusals=[],current_business_outcome='NOT_ATTEMPTED',
        claims={'physical_android_linux_kernel_execution':False,'full_rx_before_after':False,
            'normal_gnu_linux_device_qualified':False,'original_native_linux_python_gcc_gate':False,
            'whole_common_installation':False,'self_hosted_compiler':False,'lan_recovery':False,
            'device_os_reboot':False})
    def refused(label,call):
        try:call()
        except ValueError as exc:
            g.report['control_refusals'].append({'label':label,'error_type':type(exc).__name__,'message':str(exc)});g.save()
        else:raise ValueError('mutated control accepted: '+label)
    try:
        observed={}
        properties=[('abi',['getprop','ro.product.cpu.abi']),('model',['getprop','ro.product.model']),
            ('device',['getprop','ro.product.device']),('sdk',['getprop','ro.build.version.sdk']),
            ('qemu',['getprop','ro.kernel.qemu']),('selinux',['getenforce']),
            ('page_size',['getconf','PAGESIZE']),('kernel',['uname','-srmo'])]
        for label,argv in properties:
            raw,err,_=g.adb('current-device-'+label,['exec-out',*argv],seconds=5)
            need(not err,'complete selected device property');observed[label]=raw.decode().strip()
        need(observed['abi']=='arm64-v8a' and observed['model']=='XT2551-3' and observed['device']=='leap'
             and observed['sdk']=='36' and observed['qemu'] in ('','0') and observed['selinux']=='Enforcing'
             and observed['page_size'] in ('4096','16384','65536') and observed['kernel'].startswith('Linux ')
             and 'aarch64' in observed['kernel'],'actual selected physical-device profile')
        g.report['observed_device']=observed;g.save()
        phoff=struct.unpack_from('<Q',data['program.elf'],32)[0]
        for label,at,value,width in [('ET_DYN_refused',16,3,2),('PT_DYNAMIC_refused',phoff+2*56,2,4),('executable_stack_refused',phoff+2*56+4,7,4)]:
            bad=bytearray(data['program.elf']);struct.pack_into('<H' if width==2 else '<I',bad,at,value)
            refused(label,lambda bad=bytes(bad):probe.inspect_linux(bad,data['business.o'],bridge))
        raw,err,_=g.adb('absence-before-create',['exec-out',"if [ -e "+DEVICE+" ] || [ -L "+DEVICE+" ]; then printf 'HIA_PRESENT\\n'; else printf 'HIA_ABSENT\\n'; fi"],seconds=5)
        need(raw==b'HIA_ABSENT\n' and not err,'new separate namespace absent')
        raw,err,_=g.adb('create-own-namespace',['exec-out',"umask 077; mkdir "+DEVICE+"; hia_status=$?; printf 'HIA_CREATE %s\\n' \"$hia_status\""],seconds=5,mutation=True)
        need(raw==b'HIA_CREATE 0\n' and not err,'exclusive own namespace created')
        target=DEVICE+'/program.elf'
        raw,err,_=g.adb('push-fresh-probe',['push','-Z',str(BASE/'program.elf'),target],seconds=15,mutation=True);need(not err,'completed push')
        raw,err,_=g.adb('readback-created-elf',['exec-out','cat',target],seconds=5);need(raw==data['program.elf'] and not err,'exact created final ELF')
        raw,err,_=g.adb('set-own-created-mode',['exec-out',"if [ -f "+target+" ] && ! [ -L "+target+" ]; then chmod 500 "+target+"; hia_status=$?; else hia_status=99; fi; printf 'HIA_MODE %s\\n' \"$hia_status\""],seconds=5,mutation=True)
        need(raw==b'HIA_MODE 0\n' and not err,'only own newly created executable mode')
        def identity(label):
            raw,err,_=g.adb(label,['exec-out',"stat -c '%a %s %u %g %h %i %d' "+target],seconds=5)
            p=raw.decode().strip().split();need(not err and len(p)==7 and all(x.isdigit() for x in p),'complete stat')
            mode,size,uid,gid,links,inode,dev=map(int,p)
            need(mode==500 and size==len(data['program.elf']) and uid==2000 and links==1 and inode>0,'owned file identity')
            return dict(mode_octal=p[0],size=size,uid=uid,gid=gid,links=links,inode=inode,device=dev)
        before=identity('installed-identity-before');g.report['installed_identity_before']=before
        inputs=[(True,0,0)]+[(False,a,b) for a,b in bridge.PAIR_INPUTS]
        for index,(finite,byte_value,size) in enumerate(inputs):
            arguments='--finite' if finite else str(byte_value)+' '+str(size)
            g.report.update(current_sequence=index,current_business_outcome='UNKNOWN');g.save()
            command='exec 3< '+target+'; if [ $? -ne 0 ]; then printf \'HIA_OPEN_FAILED\\n\'; exit 91; fi; /proc/self/fd/3 '+arguments+'; hia_status=$?; printf \'HIA_REMOTE_ELF_EXIT %s\\n\' "$hia_status"'
            raw,err,command_record=g.adb('native-'+str(index),['exec-out',command],seconds=10,mutation=True)
            suffix=b'HIA_REMOTE_ELF_EXIT 0\n';need(not err and raw.endswith(suffix),'exact explicit remote success marker')
            native=raw[:-len(suffix)]
            checked=reader.native_records_linux(native,image,byte_value=byte_value,size=size,finite=finite)
            need(checked['child']['inode']==before['inode'] and checked['child']['device']==before['device'],'actual RX maps to installed file inode/device')
            need(checked['child']['elf_type']==2 and checked['child']['load_bias']==0,'actual ET_EXEC zero bias')
            g.report['native_records'].append({'sequence':index,'finite':finite,'byte':byte_value,'size':size,
                'native_stdout':reader.pin(native),'command_stdout':command_record['stdout'],
                'business_word_calls':checked['business_word_calls'],'complete_loaded_bytes':checked['complete_loaded_bytes'],
                'child':{k:v for k,v in checked['child'].items() if k not in ('payload_before_hex','payload_after_hex')},'owner':checked['owner']})
            g.report['current_business_outcome']='PASS_EXACT_NATIVE_RECEIPT';g.save()
            if finite:
                lines=native[:-1].split(b'\n');child=reader.document(lines[-2]);owner_line=lines[-1]
                mutations=[('wrong_elf_type',lambda c:c.update(elf_type=3)),('nonzero_load_bias',lambda c:c.update(load_bias=4096)),
                    ('missing_elf_type',lambda c:c.pop('elf_type')),('boolean_elf_type',lambda c:c.update(elf_type=True)),
                    ('changed_loaded_byte',lambda c:c.update(payload_before_hex=('1' if c['payload_before_hex'][0]!='1' else '0')+c['payload_before_hex'][1:]))]
                for label,change in mutations:
                    changed=dict(child);change(changed)
                    mutated=b'\n'.join(lines[:-2]+[gate_module.canonical(changed).rstrip(b'\n'),owner_line])+b'\n'
                    refused(label,lambda mutated=mutated:reader.native_records_linux(mutated,image,byte_value=0,size=0,finite=True))
        after=identity('installed-identity-after');need(after==before,'same installed inode after all native observations')
        raw,err,_=g.adb('readback-terminal-elf',['exec-out','cat',target],seconds=5);need(raw==data['program.elf'] and not err,'terminal full ELF bytes')
        for name,identity_value in identities.items():need(gate_module.read_file(BASE/name,4<<20)[1]==identity_value,'terminal host input '+name)
        need(gate_module.read_file(args.input_manifest,1<<20)[1]==manifest_identity
             and gate_module.read_file(args.device_inventory,1<<20)[1]==inventory_identity,'terminal selected manifest and device inventory')
        need(Path(__file__).read_bytes()==self_raw,'terminal runner source')
        records=g.report['native_records'];need(len(records)==10 and sum(r['business_word_calls'] for r in records)==72,'complete finite and nine-input denominator')
        need(len({r['child']['pid'] for r in records})==len({r['owner']['pid'] for r in records})==10,'ten distinct observed native children and owners')
        need(len(g.report['commands'])==26 and len(g.report['control_refusals'])==8,'complete command/control denominator')
        need(all(c['terminal_echild'] and c['process_group_empty'] and not c['timed_out'] for c in g.report['commands']),'all original ADB client terminals')
        g.report['claims'].update(physical_android_linux_kernel_execution=True,full_rx_before_after=True)
        g.report.update(status='PASS_STATIC_LINUX_KERNEL_RX_AND_SHA',elapsed_ns=time.monotonic_ns()-ENTRY_NS,
            native_children=10,business_word_calls=72,full_payload_bytes=40472,full_payload_snapshots=20,
            installed_identity_after=after,automatic_retry=False,all_client_terminal_echild=True,all_client_groups_empty=True)
        need(g.report['elapsed_ns']<=600000000000,'original whole deadline');g.save()
        print(json.dumps({k:g.report[k] for k in ['status','elapsed_ns','native_children','business_word_calls','full_payload_bytes','full_payload_snapshots','all_client_terminal_echild','all_client_groups_empty']},sort_keys=True))
    except BaseException as exc:
        g.report.update(status='FAIL',error={'type':type(exc).__name__,'message':str(exc)},elapsed_ns=time.monotonic_ns()-ENTRY_NS);g.save();raise

if __name__=='__main__':main()
