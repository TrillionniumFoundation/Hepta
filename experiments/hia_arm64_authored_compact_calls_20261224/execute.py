"""Original 2/324 typed observer contract for exact compact native call objects."""
import argparse,hashlib,json,os,platform,shutil,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE.parent/'hia_aarch64_stock_pure_cfg_20261224'));sys.path.insert(0,str(HERE))
from qualify import caprun
from profile import fixtures
from prove import prove
from tools.qualify_hia_macos_arm64_scalar import _fixture_include
from tools.qualify_hia_android_arm64_scalar import elf_function,validate_android_observer
sha=lambda b:hashlib.sha256(b).hexdigest()
PIN={'aarch64-linux-gnu-ld':'bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a','aarch64-linux-gnu-gcc-14':'fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131','qemu-aarch64':'73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943'}
OBJECT={'alpha':'b840de1bf348ea4786bc8b8037927f36d12d48ba49ee9e642685dffe70066f5e','zeta':'521c6f5de31934fb73c227b34ff85fff8d3c22e3ad4bd1e0466254cf54399d69'}
def main():
    p=argparse.ArgumentParser();p.add_argument('--tool-root',type=Path,required=True);p.add_argument('--actual',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();root=a.tool_root.resolve();actual=a.actual.resolve();out=a.out.resolve();assert platform.machine()=='x86_64' and not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)) and int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))*1024>=1<<30
    tools={k:root/'usr/bin'/k for k in PIN};assert {k:sha(v.read_bytes()) for k,v in tools.items()}==PIN
    summary=json.loads((actual/'summary.json').read_bytes());negative=json.loads((actual/'negative.json').read_bytes());assert summary['actual_helper_calls']==17 and len(summary['actual_refusals'])==11 and all(x['actual_no_write'] and x['status']==0xfffffffd for x in summary['actual_refusals']) and len(summary['actual_rows'])==len(summary['actual_direct_proof'])==2 and sum(x['all_input_UNSAT'] for x in summary['actual_direct_proof'])==112 and negative['all_six_refused'] and len(negative['actual_controls'])==6 and negative['executed'] is False
    work=fixtures();texts=[];blobs=[];identities=[];assert len(work)==2 and sum(len(f['cases']) for f in work)==324
    for f,r,pf in zip(work,summary['actual_rows'],summary['actual_direct_proof']):
        n=f['name'];assert n==r['fixture']==pf['fixture'];obj=(actual/n/'actual.o').read_bytes();assert sha(obj)==OBJECT[n]==r['actual_object_sha256'];text=elf_function(obj,n,r['actual_text_bytes']);assert sha(text)==r['actual_text_sha256'] and text==(actual/n/'actual.text').read_bytes() and {'fixture':n,**prove(f['document'],text)}==pf;texts.append(text);blobs.append(obj);identities.append({'fixture':n,'actual_object_sha256':sha(obj),'actual_text_sha256':sha(text),'actual_text_bytes':len(text)})
    out.mkdir()
    for f,obj in zip(work,blobs):(out/(f['name']+'.o')).write_bytes(obj)
    (out/'fixture.inc').write_text(_fixture_include(work,texts));names=('android_arm64_scalar_observer.c','android_arm64_scalar_observer.S','android_arm64_scalar_link.ld','hia_linux_proc_maps.h','hia_linux_proc_maps_controls.c');source={k:(ROOT/'tools'/k).read_bytes() for k in names}
    for k,b in source.items():(out/k).write_bytes(b)
    # Exact prior 2/324 observer specialization; no original source edits and
    # all existing ABI/loaded-byte/canary checks remain.
    old=b'COUNT(targets) == 11 && COUNT(cases) == 868';new=b'COUNT(targets) == 2 && COUNT(cases) == 324';assert source[names[0]].count(old)==1;adapted=source[names[0]].replace(old,new);(out/'cfg-observer.c').write_bytes(adapted)
    assembly=source[names[1]];assert assembly.count(b'\n.endmacro\n')==1;(out/'gnu-observer.S').write_bytes(assembly.replace(b'\n.endmacro\n',b'\n.endm\n'))
    env=dict(os.environ,LD_LIBRARY_PATH=str(root/'usr/lib/x86_64-linux-gnu'));cross=root/'usr/aarch64-linux-gnu';base=[str(tools['aarch64-linux-gnu-gcc-14']),'--sysroot='+str(root),'-B',str(cross/'bin')+'/','-B',str(root/'usr/lib/gcc-cross/aarch64-linux-gnu/14')+'/']
    def run(label,cmd,timeout=35):
        z=subprocess.run(cmd,cwd=out,capture_output=True,env=env,timeout=timeout);(out/(label+'.stdout')).write_bytes(z.stdout);(out/(label+'.stderr')).write_bytes(z.stderr);assert z.returncode==0,(label,z.stderr.decode());return z.stdout
    cc=shutil.which('cc');assert cc;run('maps-compile',[cc,'-std=c11','-O2','-Wall','-Wextra','-Werror','hia_linux_proc_maps_controls.c','-o','mapping-controls']);assert run('maps-control',[str(out/'mapping-controls')],5)==b'HIA_PROC_MAPS_CONTROLS_PASS 24\n'
    flags=['-ffixed-x18','-mgeneral-regs-only','-ffreestanding','-nostdinc','-fno-builtin','-fno-stack-protector','-fno-pie','-fno-asynchronous-unwind-tables','-fno-unwind-tables','-O2','-Wall','-Wextra','-Werror','-std=c11'];run('observer-c',base+flags+['-Dobserver_main=stock_observer_main','-c','cfg-observer.c','-o','observer-c.o']);run('observer-s',base+['-c','gnu-observer.S','-o','observer-s.o'])
    gate=HERE.parent/'hia_arm64_guest_scalar_execution_20261224/resource_gate.c';assert sha(gate.read_bytes())=='af74436a8f572939d9e047ef78ff103ca6de6f268e72586b9f9f0cb6983bffec';run('resource-gate',base+flags+['-c',str(gate),'-o','resource-gate.o'])
    elf=out/'observer.elf';run('link',[str(tools['aarch64-linux-gnu-ld']),'-m','aarch64linux','-static','-z','noexecstack','-z','max-page-size=65536','-T','android_arm64_scalar_link.ld','observer-c.o','observer-s.o','resource-gate.o',*[f['name']+'.o' for f in work],'-o',str(elf)],45);image=elf.read_bytes();assert all(elf_function(image,f['name'],len(t),executable=True)==t for f,t in zip(work,texts))
    env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))};o,g=caprun([str(tools['qemu-aarch64']),'-cpu','max',str(elf)],out,env);observation=validate_android_observer(o.decode(),work,texts);assert observation.pop('android_integer_abi_observed');observation['linux_aarch64_integer_abi_observed']=True
    assert observation['cases']==324 and observation['programs']==2 and observation['actual_loaded_bytes_equal_before_after'] and elf.read_bytes()==image and all(sha((out/(f['name']+'.o')).read_bytes())==OBJECT[f['name']] for f in work)
    data={'actual_native_generated_objects':identities,'actual_generation_summary_sha256':sha((actual/'summary.json').read_bytes()),'actual_negative_summary_sha256':sha((actual/'negative.json').read_bytes()),'actual_linked_elf_sha256':sha(image),'actual_linked_elf_bytes':len(image),'actual_original_host_guest_caps':True,'actual_gate':g,'actual_observation':observation,'actual_original_object_link_loaded_text_equal':True,'source_observer_sha256':{k:sha(b) for k,b in source.items()},'adapted_observer_sha256':sha(adapted),'mapping_parser_controls':24,'actual_target_code_executed':True,'physical_arm64':False,'android_or_macos_execution':False,'production':False};(out/'summary.json').write_text(json.dumps(data,indent=2,sort_keys=True)+'\n');print(json.dumps(data,sort_keys=True))
if __name__=='__main__':main()
