"""Retain and compile the actual HIA record owner with a fixed native B3."""
from pathlib import Path
import argparse,ctypes,dataclasses,hashlib,importlib.util,json,shlex,shutil,subprocess,sys,sysconfig,time
from tools.qualify_hia_selfhost import compile_stage

def pin(p):
    raw=Path(p).read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def frozen_owner_profile():
    """Observe generated metadata without executing any generated method body."""
    before=type('RecordBuildProfile',(object,),{
        '__annotations__':{'canonical_bytes':bytes,'structured_bytes':bytes|None},
        'structured_bytes':None})
    after=dataclasses.dataclass(before,frozen=True,slots=True)
    if before is after:raise AssertionError('dataclasses slots did not create a new type')
    closures={}
    for name in ('__setattr__','__delattr__'):
        function=vars(after)[name]
        cells=dict(zip(function.__code__.co_freevars,function.__closure__ or ()))
        owners=[(key,'final' if cell.cell_contents is after else 'pre_slots')
                for key,cell in cells.items() if cell.cell_contents is before or cell.cell_contents is after]
        if len(owners)!=1:raise AssertionError('unsupported dataclasses frozen closure owner')
        closures[name]={'owner_cell':owners[0][0],'owner':owners[0][1],
                        'freevars':list(function.__code__.co_freevars)}
    if closures['__setattr__']['owner']!=closures['__delattr__']['owner']:
        raise AssertionError('dataclasses frozen setters use different owners')
    return {'owner':closures['__setattr__']['owner'],'closures':closures,
            'generated_method_bodies_executed':False}

def build(root,compiler,compiler_sha,output,cc=None):
    source=root/'examples/hia_bootstrap/verified_record.hepta'
    carrier=root/'hepta/native/verified_record_mechanical.c'
    dataclass_source=Path(dataclasses.__file__).resolve()
    inputs={str(p):pin(p) for p in (compiler,source,carrier,dataclass_source)}
    profile=frozen_owner_profile()
    if inputs[str(compiler)]['sha256']!=compiler_sha:raise AssertionError('native compiler identity')
    if not hasattr(ctypes.pythonapi,'_PyUnicode_JoinArray'):raise AssertionError('required original full ABI')
    include=Path(sysconfig.get_path('include'))
    headers={str(p.relative_to(include)):pin(p) for p in sorted(include.rglob('*.h')) if p.is_file()}
    output.mkdir(mode=0o700,exist_ok=False);(output/'inputs').mkdir()
    for p in (compiler,source,carrier,dataclass_source):(output/'inputs'/p.name).write_bytes(p.read_bytes())
    begin=time.monotonic_ns()
    report=dict(schema='hepta.verified-record-native-build.v1',passed=False,
                inputs=inputs,python=sys.version,python_binary=pin(Path(sys.executable).resolve()),
                executable=sys.executable,python_headers=headers,include_root=str(include),
                dataclasses_frozen_owner_profile=profile)
    def save():(output/'build.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    save()
    image,receipt=compile_stage(output,'verified_record',compiler,source.read_bytes())
    report['native_compile_receipt']=receipt;report['image']=pin(image);save()
    assembly=output/'policy.S'
    assembly.write_text('.section .text\n.balign 16\n.global hia_verified_record_policy\n.hidden hia_verified_record_policy\n'
        '.type hia_verified_record_policy,@function\nhia_verified_record_policy:\n.incbin '+json.dumps(str(image))+'\n'
        '.global hia_verified_record_policy_end\n.hidden hia_verified_record_policy_end\nhia_verified_record_policy_end:\n'
        '.size hia_verified_record_policy,.-hia_verified_record_policy\n.section .note.GNU-stack,"",@progbits\n')
    ext=output/('_hia_verified_record_mechanical'+sysconfig.get_config_var('EXT_SUFFIX'))
    command=shlex.split(cc or sysconfig.get_config_var('CC'))+['-shared','-fPIC','-O2','-Wall','-Wextra','-Werror',
        '-DHIA_FROZEN_SLOT_OWNER_IS_FINAL='+str(int(profile['owner']=='final')),
        '-I'+str(include),str(carrier),str(assembly),'-Wl,-z,noexecstack,-z,relro,-z,now','-o',str(ext)]
    compiler_path=shutil.which(command[0])
    if compiler_path is None:raise FileNotFoundError(command[0])
    report.update(command=command,cc_binary=pin(Path(compiler_path).resolve()))
    process=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
    (output/'compile.stdout').write_bytes(process.stdout);(output/'compile.stderr').write_bytes(process.stderr)
    report.update(cc_returncode=process.returncode,cc_stdout=pin(output/'compile.stdout'),cc_stderr=pin(output/'compile.stderr'));save()
    if process.returncode:raise AssertionError(process.stderr.decode(errors='backslashreplace'))
    spec=importlib.util.spec_from_file_location('_hia_verified_record_mechanical',ext)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    if module.policy_image()!=image.read_bytes():raise AssertionError('embedded HIA bytes differ')
    segments=subprocess.check_output(['readelf','-lW',str(ext)],text=True);(output/'segments.txt').write_text(segments)
    if 'GNU_STACK' not in segments or any('RWE' in row for row in segments.splitlines()):raise AssertionError('executable writable mapping')
    if any(pin(Path(p))!=v for p,v in inputs.items()):raise AssertionError('source changed')
    if any(pin(include/p)!=v for p,v in headers.items()):raise AssertionError('headers changed')
    report.update(passed=True,extension=pin(ext),embedded_image_equal=True,source_and_compiler_unchanged=True,
                  total_wall_ns=time.monotonic_ns()-begin)
    save();print(json.dumps(dict(passed=True,image=report['image'],extension=report['extension'])),flush=True)
    return ext

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('root','compiler','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--compiler-sha',required=True);p.add_argument('--cc');a=p.parse_args()
    build(a.root,a.compiler,a.compiler_sha,a.output,a.cc)
