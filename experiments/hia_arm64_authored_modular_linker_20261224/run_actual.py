"""Actual exact #1622 supplied pair objects enter native HIA relocation linker."""
import argparse,hashlib,json,os,platform,shutil,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE.parent/'hia_aarch64_stock_pure_cfg_20261224'))
from qualify import caprun
from validate import bind
sha=lambda b:hashlib.sha256(b).hexdigest()
EXPECTED={'hia_mod_a_entry':'c5b966adee75ca6fdb4e1557a5ff81147a85e52d7f218fd262f513954f634e87','hia_mod_a_helper':'c9be21068bb82d99110c8ce71155bbc3b6eeb449774784d91259fe477b4b0372','hia_mod_b_entry':'d7bbd3fcc6af970ef2c3d9768341bfb477642710ea805e930645bc2987348818','hia_mod_b_helper':'634fd7525895c7d53c5244986d88ad019c48d20d305d1c6dc56c4be9741dec3b'}
PIN={'linker':'9c7b39f4e977b9562110d75a292abcc988d8ed9583b7267ccf312da46ed6f255','observer':'36c9e9ae891bea346fabed223a69eb59563e451106394ee09f0f571fbf5e218f','qemu':'73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943','libc':'ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac','loader':'393ca646b316f6cb31dc82dc72becff344bf6491458f98c07036fea73f1db55e'}
def frame(a,b):return struct.pack('<4Q',int.from_bytes(b'HIAL64R1','little'),len(a),len(b),0)+a+b

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('tool-root','helpers','linker-build','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();root=a.tool_root.resolve();helpers=a.helpers.resolve();out=a.out.resolve();assert platform.machine()=='x86_64' and not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)) and int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))*1024>=1<<30
    cross=root/'usr/aarch64-linux-gnu';paths={'linker':a.linker_build.resolve()/'lowerer.so','observer':helpers/'observer','qemu':root/'usr/bin/qemu-aarch64','libc':cross/'lib/libc.so.6','loader':cross/'lib/ld-linux-aarch64.so.1'};assert {k:sha(v.read_bytes()) for k,v in paths.items()}==PIN
    src=HERE.parent/'hia_arm64_authored_modular_pure_20261224/evidence/actual-generated';objs={n:(src/(n+'.o')).read_bytes() for n in EXPECTED};assert {n:sha(b) for n,b in objs.items()}==EXPECTED
    out.mkdir();env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))}
    def invoke(data,folder):
        folder.mkdir();source=folder/'input.bin';source.write_bytes(data);raw=folder/'output.bin';ws=folder/'workspace.bin'
        o,g=caprun([str(paths['qemu']),'-cpu','max','-L',str(cross),'-E','LD_LIBRARY_PATH=/lib',str(paths['observer']),str(paths['linker']),str(source),str(raw),str(ws),'4104','8','90','165',str(paths['libc'])],folder,env)
        q=json.loads(o);output=raw.read_bytes();scratch=ws.read_bytes();assert source.read_bytes()==data and len(output)==4104 and len(scratch)==8 and q['abi_status']==0 and q['actual_abi_guards'] and q['source_unchanged'] and q['loaded_hia_glibc_before_after'] and q['actual_original_numeric_process_bounds']
        return q['core_u32'],output,scratch,{'actual_status':q['core_u32'],'input_sha256':sha(data),'actual_output_sha256':sha(output),'actual_workspace_sha256':sha(scratch),'actual_stdout_sha256':g['stdout_sha256'],'exact_host_guest_abi_guards':True}
    rows=[];controls=[]
    for letter,site in [('a',72),('b',48)]:
        name='hia_mod_'+letter+'_entry';callee='hia_mod_'+letter+'_helper';data=frame(objs[name],objs[callee]);status,b,w,r=invoke(data,out/name);assert status==0,(name,hex(status));size=struct.unpack_from('<Q',b)[0];obj=b[8:8+size];assert w==struct.pack('<Q',size+8) and b[size+8:]==b'\xa5'*(4104-size-8)
        texts,receipt=bind(obj,objs[name],objs[callee],name,callee,site);(out/(name+'.o')).write_bytes(obj);rows.append({'name':name,**r,**receipt})
    # Mutate complete original received object bytes, never launch outputs.
    a=objs['hia_mod_a_entry'];b=objs['hia_mod_a_helper'];base=32;second=32+len(a);data=frame(a,b);ah=struct.unpack_from('<Q',a,40)[0]
    def edit(at,fmt,v):m=bytearray(data);struct.pack_into(fmt,m,at,v);return bytes(m)
    cases=[('bad-magic',edit(0,'<Q',0)),('reserved',edit(24,'<Q',1)),('truncated',data[:-1]),('swap-objects',frame(b,a)),('wrong-caller-machine',edit(base+18,'<H',62)),('wrong-callee-machine',edit(second+18,'<H',62)),('wrong-section-alignment',edit(base+ah+64+48,'<Q',8)),('wrong-undefined-symbol-index',edit(base+472,'<I',4)),('wrong-relocation-kind',edit(base+360,'<Q',(4<<32)|282)),('wrong-relocation-addend',edit(base+368,'<Q',1)),('wrong-relocation-site',edit(base+352,'<Q',48)),('bad-placeholder',edit(base+64+72,'<I',0x94000001)),('extra-caller-BL',edit(base+64,'<I',0x94000000)),('callee-BL',edit(second+64,'<I',0x94000000)),('unmatched-import',edit(base+496+len('hia_mod_a_entry')+5,'<B',ord('x'))),('bad-callee-visibility',edit(second+352+77,'<B',2)),('bad-section-names',edit(base+496+len('hia_mod_a_entry')+len('hia_mod_a_helper')+6+1,'<B',ord('x'))),('nonzero-null-section',edit(base+ah,'<B',1)),('wrong-callee-symbol-size',edit(second+352+88,'<Q',284)),('bad-defined-name',edit(base+500,'<B',ord('!')))]
    for name,data in cases:
        status,b,w,r=invoke(data,out/('refuse-'+name));assert status==0xfffffffd and b==b'\xa5'*4104 and w==b'\x5a'*8,(name,hex(status));controls.append({'name':name,**r,'actual_output_workspace_unchanged':True})
    report={'actual_profile':'HIAL64R1 closed native A64 relocatable pair linker','actual_input_commit':'d913da2e27c8b658ff13b32136ea2cf3bbe5ae3f','actual_rows':rows,'actual_refusals':controls,'actual_helper_calls':len(rows)+len(controls),'actual_original_caps':True,'actual_native_relocation_and_object_layout':True,'actual_target_executed':False,'physical_arm64':False,'production':False}
    (out/'summary.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps(report,sort_keys=True))
if __name__=='__main__':main()
