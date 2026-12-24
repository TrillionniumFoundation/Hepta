"""Native emit + static proof only. Generated ET_EXEC is never executed."""
from pathlib import Path
import argparse,hashlib,json,os,platform,struct,sys
import z3
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
wide=HERE.parent/'hia_arm64_authored_stream_register_dag_20261224';sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha((wide/'run_actual.py').read_bytes())=='6ba2b20e764d3bf0774939dadf202fa9ff9e56436ff54ab33e5eb525200cac27'
sys.path.insert(0,str(wide))
from run_actual import PIN_TOOL,caprun,resource_ok,OP
from hepta.hia_program import verify_program,execute_program
from tools.qualify_hia_program import constant,operation,function,block,ret
from experiments.hia_arm64_host_scalar_codegen_20261224 import audit_link
MAGIC=int.from_bytes(b'HIAA64E1','little');REFUSAL=0xfffffffd;READY=b'ORIGINAL_RESOURCE_GATES_READY\n'
HELPERS={'container':'45dc2005be14f1251d2426ac5342da127f107efc5aa93a16018a3d6a7fec1fe0','object':'c6fe147d398c5830a1752f40e5c2114085bd1e0d55649290db087d80c2221ac0','observer':'36c9e9ae891bea346fabed223a69eb59563e451106394ee09f0f571fbf5e218f','libc':'ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac','loader':'393ca646b316f6cb31dc82dc72becff344bf6491458f98c07036fea73f1db55e'}
ALU={1:0x8b010000,2:0xcb010000,3:0x9b017c00,4:0x8a010000,5:0xaa010000,6:0xca010000}
def packet(op,a,b):
    return struct.pack('<8Q',MAGIC,1,op,a,b,0,0,0)
def source(op,a,b):
    f=function('exit_status',[],['u64'],[],[block('entry',[],[constant('a','u64',a),constant('b','u64',b),operation(OP[op],['a','b'],[('v','u64')]),constant('mask','u64',255),operation('bit.and',['v','mask'],[('r','u64')])],ret('r'))])
    return verify_program({'schema':'hepta.hia.program.v8','module':'pure_exit_status','exports':['exit_status'],'functions':[f]})
def calc(op,a,b):return {1:lambda:a+b,2:lambda:a-b,3:lambda:a*b,4:lambda:a&b,5:lambda:a|b,6:lambda:a^b}[op]()
def geometry_proof():
    a,b=z3.BitVecs('a16 b16',16);x=z3.ZeroExt(48,a);y=z3.ZeroExt(48,b);r=[]
    for op in ALU:
        v=calc(op,x,y);actual=z3.ZeroExt(56,z3.Extract(7,0,v));source_value=v&z3.BitVecVal(255,64);q=z3.Solver();q.set(timeout=10000);q.add(actual!=source_value);assert q.check()==z3.unsat
        r.append({'op':op,'actual_result':'UNSAT','query_sha256':sha(q.sexpr().encode()),'scope':'all 16-bit admitted constant pairs, exact template u64 wrapping result/low8'})
    q=z3.Solver();q.add(z3.Not(z3.And(64+2*56==176,176+6*4==200,0x400000%65536==0,0x4000b0==0x400000+176,176%4==0,200<4096)))
    assert q.check()==z3.unsat;r.append({'actual_result':'UNSAT','query_sha256':sha(q.sexpr().encode()),'scope':'static entry/text/program-header geometry'})
    return r
def exact_image(b,op,a,c):
    assert len(b)==200;header=struct.unpack_from('<16sHHIQQQIHHHHHH',b)
    ident=b'\x7fELF\x02\x01\x01'+bytes(9)
    expected_header=(ident,2,183,1,0x4000b0,64,0,0,64,56,2,0,0,0);assert header==expected_header
    p=struct.unpack_from('<II6Q',b,64);s=struct.unpack_from('<II6Q',b,120)
    assert p==(1,5,0,0x400000,0x400000,200,200,65536) and s==(0x6474e551,6,0,0,0,0,0,16)
    w=struct.unpack_from('<6I',b,176);assert w[0]&0xffe0001f==0xd2800000 and ((w[0]>>5)&65535)==a
    assert w[1]&0xffe0001f==0xd2800001 and ((w[1]>>5)&65535)==c and w[2]==ALU[op]
    assert w[3]==0xd3401c00 and ((w[3]>>16)&63)==0 and ((w[3]>>10)&63)==7 and w[3]&31==0 and (w[3]>>5)&31==0
    assert w[4]&0xffe0001f==0xd2800008 and ((w[4]>>5)&65535)==93 and w[5]==0xd4000001
    ref=struct.pack('<16sHHIQQQIHHHHHH',*expected_header)+struct.pack('<II6Q',*p)+struct.pack('<II6Q',*s)+struct.pack('<6I',0xd2800000|(a<<5),0xd2800001|(c<<5),ALU[op],0xd3401c00,0xd2800008|(93<<5),0xd4000001);assert ref==b
    core=source(op,a,c);out=execute_program(core,'exit_status',[],max_steps=32);value=calc(op,a,c)&255;assert out['status']=='returned' and out['values']==[value]
    return {'image_sha256':sha(b),'image_bytes':len(b),'core_sha256':core.sha256,'actual_static_instruction_words':[f'{x:08x}' for x in w],'expected_exit_status':value,'actual_full_static_reference_equal':True,'static_ELF_machine':183,'static_entry':0x4000b0,'static_phdrs':2,'actual_target_execution':False}
def controls():
    b=packet(1,65535,1)
    def change(off,q):x=bytearray(b);struct.pack_into('<Q',x,off,q);return bytes(x)
    return [(k,change(off,q),4104,8) for k,off,q in [('magic',0,0),('version',8,2),('op0',16,0),('op7',16,7),('a65536',24,65536),('b65536',32,65536),('reserved0',40,1),('reserved1',48,1),('reserved2',56,1)]]+[('truncated',b[:-1],4104,8),('trailing',b+b'x',4104,8),('output-cap',b,4103,8),('workspace-cap',b,4104,7)]
def static_controls(b):
    tests=[('entry',24,0x4000b4,8),('RWX',68,7,4),('interpreter',64,3,4),('stack-exec',124,7,4),('wrong-op',184,ALU[2],4),('wrong-bounds',188,0xd3402000,4),('wrong-exit-nr',192,0xd2800008|(94<<5),4),('wrong-svc',196,0xd503201f,4)]
    rows=[]
    for name,off,v,n in tests:
        x=bytearray(b);x[off:off+n]=v.to_bytes(n,'little')
        try:exact_image(bytes(x),1,0,0)
        except AssertionError:rows.append({'control':name,'actual_static_refusal':True,'mutant_sha256':sha(x),'executed':False})
        else:raise AssertionError(name)
    return rows
def cases():
    return [(op,a,b) for op in ALU for a,b in ((0,0),(65535,1),(12345,54321))]
def main():
    p=argparse.ArgumentParser()
    for k in ('tool-root','helpers','build','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();root=a.tool_root.resolve();h=a.helpers.resolve();build=a.build.resolve();out=a.out.resolve();assert platform.machine()=='x86_64' and not out.exists();resource_ok(out.parent)
    assert all(sha((root/k).read_bytes())==v for k,v in PIN_TOOL.items())
    usr=root/'usr';cross=usr/'aarch64-linux-gnu';lib=cross/'lib';qemu=usr/'bin/qemu-aarch64'
    paths={'container':build/'lowerer.so','object':build/'lowerer.o','observer':h/'observer','libc':lib/'libc.so.6','loader':lib/'ld-linux-aarch64.so.1'};assert {k:sha(v.read_bytes()) for k,v in paths.items()}==HELPERS
    audit_link.INVENTORIES['native_exit_elf']=(5,37,4);br=json.loads((build/'build.json').read_bytes());assert audit_link.audit(paths['object'].read_bytes(),paths['container'].read_bytes(),'native_exit_elf')==br['actual_independent_link_audit']
    proof=geometry_proof();out.mkdir();env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))}
    def invoke(body,folder,cap=4104,w=8):
        resource_ok(out);folder.mkdir();source=folder/'input.bin';source.write_bytes(body);raw=folder/'output.bin';ws=folder/'workspace.bin'
        o,g=caprun([str(qemu),'-cpu','max','-L',str(cross),'-E','LD_LIBRARY_PATH=/lib',str(paths['observer']),str(paths['container']),str(source),str(raw),str(ws),str(cap),str(w),'90','165',str(paths['libc'])],folder,env)
        q=json.loads(o);b=raw.read_bytes();scratch=ws.read_bytes();assert source.read_bytes()==body and len(b)==cap and len(scratch)==w and q['abi_status']==0 and q['actual_abi_guards'] and q['source_unchanged'] and q['loaded_hia_glibc_before_after'] and q['actual_original_numeric_process_bounds']
        return q['core_u32'],b,scratch,{'status':q['core_u32'],'input_sha256':sha(body),'output_sha256':sha(b),'workspace_sha256':sha(scratch),'actual_gate':g,'output_cap':cap,'workspace_cap':w}
    outputs=[]
    for op,x,y in cases():
        name=f'op{op}-{x}-{y}';folder=out/name;folder.mkdir();st,b,w,r=invoke(packet(op,x,y),folder/'serialize');assert st==0 and struct.unpack_from('<Q',b)[0]==200 and w==struct.pack('<Q',208) and b[208:]==b'\xa5'*(4104-208)
        img=b[8:208];m=exact_image(img,op,x,y);(folder/'actual-static-only.elf').write_bytes(img);assert not ((folder/'actual-static-only.elf').stat().st_mode&0o111);(folder/'canonical-source.core').write_bytes(source(op,x,y).canonical_bytes)
        outputs.append({'name':name,'op':op,'a':x,'b':y,'actual_static':m,'serializer':r})
        print('native emitted STATIC ONLY',name,m['expected_exit_status'],flush=True)
    bad=static_controls((out/outputs[0]['name']/'actual-static-only.elf').read_bytes())
    refuses=[]
    for name,payload,cap,w in controls():
        st,b,ws,r=invoke(payload,out/('refusal-'+name),cap,w);assert st==REFUSAL and b==b'\xa5'*cap and ws==b'\x5a'*w;refuses.append({'control':name,'actual_no_write':True,**r})
    v={'schema':'hepta.audit.hia-arm64-native-exit-elf.static-only.v1','build':br,'actual_helper_pins':HELPERS,'actual_tool_pins':PIN_TOOL,'actual_native_static_ELF_images':len(outputs),'actual_native_serializer_calls':len(outputs)+len(refuses),'actual_atomic_refusals':len(refuses),'actual_static_mutant_refusals':bad,'static_all_input_queries':proof,'actual_rows':outputs,'actual_refusals':refuses,'actual_target_ET_EXEC_executions':0,'original_target_READY_Y_guest_resource_gate_supported_by_exit_only_program':False,'original_gate_replaced_or_weakened':False,'reason':'Exit-only program has no guest six-limit readback or ORIGINAL_RESOURCE_GATES_READY/Y handshake. No target attempted, rather than weakening original gate. Native producer helper only ran under original exact gate.','physical_execution':False,'production':False}
    (out/'summary.json').write_text(json.dumps(v,sort_keys=True,indent=2)+'\n');print({k:x for k,x in v.items() if type(x) in (int,bool)})
if __name__=='__main__':main()
