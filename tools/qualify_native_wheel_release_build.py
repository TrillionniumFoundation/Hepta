"""Native compiler/ELF construction and real isolated transport controls."""
from pathlib import Path
import argparse,ctypes,hashlib,json,os,resource,struct,subprocess,time,traceback
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.qualify_hia_selfhost import compile_stage
from tools import generate_hia_native_wheel_release_packer as author
from tools.qualify_native_wheel_release import elf,package,request

def sha(raw):return hashlib.sha256(raw).hexdigest()
def pin(path):
    raw=path.read_bytes()
    return {'bytes':len(raw),'sha256':sha(raw)}

def build(root,compiler,compiler_sha,output):
    assert pin(compiler)['sha256']==compiler_sha
    output.mkdir(mode=0o700,exist_ok=False)
    names=('native_wheel_release','native_wheel_release_packer')
    sources={name:root/'examples/hia_bootstrap'/f'{name}.hepta' for name in names}
    inputs={str(path):pin(path) for path in (*sources.values(),compiler,root/'tools/hia_native_wheel_release_syscalls.S')}
    subprocess.run(['as','--64','-o',str(output/'carrier.o'),str(root/'tools/hia_native_wheel_release_syscalls.S')],check=True)
    subprocess.run(['objcopy','-O','binary','--only-section=.text',str(output/'carrier.o'),str(output/'carrier.bin')],check=True)
    assert (output/'carrier.bin').read_bytes()==author.BRIDGE
    symbols=subprocess.check_output(['nm','-P',str(output/'carrier.o')],text=True)
    assert [int(row.split()[2],16) for row in symbols.splitlines() if row.startswith('release_hole ') ]==[author.RELEASE_HOLE]
    images={};receipts={}
    for name,path in sources.items():
        image,receipt=compile_stage(output,name,compiler,path.read_bytes())
        images[name]=image.read_bytes();receipts[name]=receipt
    policy=images[names[0]];packer=images[names[1]]
    expected=author.reference(policy)
    wire=struct.pack('<8sQ',b'HIANRP01',len(policy))+policy
    native=NativeHiaJsonImage(packer,sha(packer))
    s=ctypes.create_string_buffer(b'S'*16+wire+b'S'*16,len(wire)+32)
    o=ctypes.create_string_buffer(b'O'*16+b'\xa7'*(len(expected)+17)+b'O'*16,len(expected)+49)
    w=ctypes.create_string_buffer(8)
    result=native._entry(ctypes.addressof(s)+16,len(wire),ctypes.addressof(o)+16,len(expected)+17,ctypes.addressof(w),8)
    assert result==len(expected) and o.raw[16:16+result]==expected
    assert s.raw==b'S'*16+wire+b'S'*16 and o.raw[:16]==o.raw[-16:]==b'O'*16 and o.raw[16+result:-16]==b'\xa7'*17
    binary=output/'hia-wheel-release';binary.write_bytes(expected);binary.chmod(0o500)
    report={'schema':'hepta.native-wheel-release-ELF-qualification.v1','passed':False,
            'scope':'native release transition component and mechanical transport; no Python API retirement',
            'inputs':inputs,'compile_receipts':receipts,'elf':pin(binary),'carrier':pin(output/'carrier.bin'),
            'native_ELF_equal_independent_reference':True,'cases':[]}
    def save():(output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    def run(name,payload,rc,want,*,args=(),limit=600,closed_input=False,broken_output=False):
        def resources():
            resource.setrlimit(resource.RLIMIT_AS,(limit<<20,limit<<20))
            if closed_input:os.close(0)
        (output/(name+'.input')).write_bytes(payload)
        kwargs={'stdout':subprocess.PIPE}
        wfd=None
        if broken_output:
            rfd,wfd=os.pipe();os.close(rfd);kwargs['stdout']=wfd
        started=time.monotonic_ns()
        try:
            process=subprocess.run([str(binary),*args],input=payload,stderr=subprocess.PIPE,
                                   env={'PATH':''},timeout=30,preexec_fn=resources,**kwargs)
        finally:
            if wfd is not None:os.close(wfd)
        actual=process.stdout or b''
        (output/(name+'.stdout')).write_bytes(actual)
        (output/(name+'.stderr')).write_bytes(process.stderr)
        row={'name':name,'returncode':process.returncode,'expected_returncode':rc,
             'stdout_bytes':len(actual),'stdout_sha256':sha(actual),'stderr_bytes':len(process.stderr),
             'input_sha256':sha(payload),'wall_ns':time.monotonic_ns()-started,'passed':False}
        report['cases'].append(row);save()
        assert process.returncode==rc and actual==want and process.stderr==b'',row
        row['passed']=True;save()
    save()
    try:
        old=elf(211,7);new=elf(313,29)
        entries=[(b'empty',0o400,b''),(b'hia',0o500,old),(b'last',0o400,b'keep')]
        raw=package(entries);payload=request(raw,old,new)
        want=package([(n,m,new if n==b'hia' else b) for n,m,b in entries])
        run('actual-native-empty-PATH',payload,0,want)
        run('measure',request(raw,old,new,0),0,struct.pack('<8sQQQ',b'HIANDR01',len(want),3,len(old)))
        run('extra-argument',payload,64,b'',args=('unexpected',))
        run('empty-input',b'',65,b'')
        run('truncated-input',payload[:-1],65,b'')
        changed=bytearray(payload);changed[32]^=1
        run('wrong-source-digest',bytes(changed),65,b'')
        run('closed-input',b'',74,b'',closed_input=True)
        run('broken-output',payload,74,b'',broken_output=True)
        run('real-memory-limit',payload,74,b'',limit=500)
        assert all(pin(Path(path))==before for path,before in inputs.items())
        report.update(passed=True,source_and_compiler_unchanged=True,actual_process_cases=len(report['cases']))
    except BaseException:
        report['error']=traceback.format_exc();raise
    finally:save()
    print(json.dumps({'passed':True,'elf':report['elf'],'cases':len(report['cases'])}),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True);parser.add_argument('--compiler',type=Path,required=True)
    parser.add_argument('--compiler-sha',required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();build(args.root,args.compiler,args.compiler_sha,args.output)
