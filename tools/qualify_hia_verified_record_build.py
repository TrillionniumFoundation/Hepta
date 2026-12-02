"""Retain and compile the actual HIA record owner with a fixed native B3."""
from pathlib import Path
import argparse,ctypes,dataclasses,dis,hashlib,importlib.util,inspect,json,shlex,shutil,subprocess,sys,sysconfig,time,warnings,weakref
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

def runtime_semantics_profile():
    """Select already-authored HIA policies from actual standard-library metadata.

    Wire values 12 and 14 identify the two existing semantic policies, not an
    open-ended minor-version admission. Existing ABI refusal controls remain
    unchanged. Generator lifetime is observed separately because maintenance
    releases have backported its behavior across minor-version boundaries.
    """
    if sys.implementation.name!='cpython' or sys.version_info[:2] not in ((3,11),(3,12),(3,13),(3,14)):
        raise AssertionError('CPython 3.11 through 3.14 is required')
    record=dataclasses.dataclass(type('RecordSemanticsProfile',(object,),{
        '__annotations__':{'canonical_bytes':bytes,'structured_bytes':bytes|None},
        'structured_bytes':None}),frozen=True,slots=True)
    equality=vars(record)['__eq__']
    representation=vars(record)['__repr__'].__wrapped__
    eq=list(dis.get_instructions(equality));rep=list(dis.get_instructions(representation))
    tuples=sum(row.opname=='BUILD_TUPLE' for row in eq)
    identities=sum(row.opname=='IS_OP' for row in eq)
    concatenates=any(row.opname=='BINARY_OP' and row.argrepr=='+' for row in rep)
    if tuples==2 and identities==1 and concatenates:
        policy=12
    elif tuples==0 and identities==2 and not concatenates and any(value is True for value in equality.__code__.co_consts):
        policy=14
    else:
        raise AssertionError('unrecognized actual dataclasses equality/representation policy')
    replace=vars(record).get('__replace__')
    if (replace is not None)!=(policy==14):
        raise AssertionError('unrecognized actual replacement protocol')
    original_replace=replace if replace is not None else dataclasses.replace
    if ('TypeError' if policy==14 else 'ValueError') not in original_replace.__code__.co_names:
        raise AssertionError('replacement exception metadata differs')
    params=tuple(inspect.signature(dataclasses._DataclassParams).parameters)
    short=('init','repr','eq','order','unsafe_hash','frozen')
    if params not in (short,short+('match_args','kw_only','slots','weakref_slot')):
        raise AssertionError('unrecognized dataclass parameter metadata')
    class Token:pass
    value=Token();reference=weakref.ref(value)
    generator=(item for item in (value,));del value
    generator.close();retains=reference() is not None
    del generator
    if reference() is not None:raise AssertionError('generator lifetime probe retained its token')
    # A suspended genexpr has a separate host close fast path. Some maintenance
    # releases retain its frame after close even though next/send are finished.
    value=Token();reference=weakref.ref(value)
    generator=(item for item in (value,));del value
    next(generator);generator.close();started_retains=reference() is not None
    del generator
    if reference() is not None:raise AssertionError('started generator lifetime probe retained its token')
    generator=(item for item in ())
    with warnings.catch_warnings(record=True) as observed:
        warnings.simplefilter('always')
        try:generator.throw(ValueError,'profile-probe',None)
        except ValueError as error:
            if error.args!=('profile-probe',):raise AssertionError('generator throw probe differs')
        else:raise AssertionError('generator throw probe did not raise')
    warning='the (type, exc, tb) signature of throw() is deprecated, use the single-arg signature instead.'
    if observed and (len(observed)!=1 or observed[0].category is not DeprecationWarning or str(observed[0].message)!=warning):
        raise AssertionError('unrecognized generator throw warning')
    events=[]
    class Iterator:
        def __iter__(self):events.append('iter');return self
        def __next__(self):events.append('next');raise StopIteration
    generator=(item for item in Iterator())
    if events!=['iter']:raise AssertionError('unrecognized generator argument iteration')
    next(generator,None)
    if events not in (['iter','next'],['iter','iter','next']):
        raise AssertionError('unrecognized generator resume iteration')
    reiterates=len(events)==3
    generator=(item for item in ())
    marker=StopIteration('profile-probe')
    try:generator.throw(marker)
    except BaseException as error:
        converts=(type(error) is RuntimeError and error.args==('generator raised StopIteration',)
                  and error.__cause__ is marker and error.__context__ is marker)
        if not converts and error is not marker:raise AssertionError('unrecognized unstarted generator throw')
    else:raise AssertionError('unstarted generator throw did not raise')
    generator_profile={(False,False):1,(True,False):2,(False,True):3}.get((reiterates,converts))
    if generator_profile is None:raise AssertionError('unsupported generator effect profile')
    return {'policy_profile':policy,'has_replace':int(replace is not None),
            'dataclass_params_legacy':int(params==short),
            'generator_close_created_retains':int(retains),
            'generator_close_started_retains':int(started_retains),'generator_throw_warn':int(bool(observed)),
            'generator_policy_profile':generator_profile,
            'generator_reiterates_argument':reiterates,'generator_converts_unstarted_stop':converts,
            'equality_instructions':[[row.opname,row.argrepr] for row in eq],
            'repr_instructions':[[row.opname,row.argrepr] for row in rep],
            'dataclass_params':list(params),'generated_method_bodies_executed':False}

def build(root,compiler,compiler_sha,output,cc=None):
    source=root/'examples/hia_bootstrap/verified_record.hepta'
    carrier=root/'hepta/native/verified_record_mechanical.c'
    dataclass_source=Path(dataclasses.__file__).resolve()
    inputs={str(p):pin(p) for p in (compiler,source,carrier,dataclass_source)}
    profile=frozen_owner_profile()
    semantics=runtime_semantics_profile()
    defines={'HIA_FROZEN_SLOT_OWNER_IS_FINAL':int(profile['owner']=='final'),
             'HIA_RECORD_POLICY_PROFILE':semantics['policy_profile'],
             'HIA_RECORD_HAS_REPLACE':semantics['has_replace'],
             'HIA_DATACLASS_PARAMS_LEGACY':semantics['dataclass_params_legacy'],
             'HIA_GENERATOR_CLOSE_CREATED_RETAINS':semantics['generator_close_created_retains'],
             'HIA_GENERATOR_CLOSE_STARTED_RETAINS':semantics['generator_close_started_retains'],
             'HIA_GENERATOR_THROW_WARN':semantics['generator_throw_warn'],
             'HIA_GENERATOR_POLICY_PROFILE':semantics['generator_policy_profile']}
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
                dataclasses_frozen_owner_profile=profile,runtime_semantics_profile=semantics,
                primitive_build_defines=defines)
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
        *['-D'+name+'='+str(value) for name,value in sorted(defines.items())],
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
    expected_profile={'python_minor':sys.version_info.minor,'frozen_owner_is_final':int(profile['owner']=='final'),
                      **{name:semantics[name] for name in ('policy_profile','has_replace','dataclass_params_legacy',
                         'generator_close_created_retains','generator_close_started_retains',
                         'generator_throw_warn','generator_policy_profile')}}
    if module.build_profile()!=expected_profile:raise AssertionError('compiled host profile differs')
    report['compiled_host_profile']=module.build_profile()
    segments=subprocess.check_output(['readelf','-lW',str(ext)],text=True);(output/'segments.txt').write_text(segments)
    if 'GNU_STACK' not in segments or any('RWE' in row for row in segments.splitlines()):raise AssertionError('executable writable mapping')
    if any(pin(Path(p))!=v for p,v in inputs.items()):raise AssertionError('source changed')
    if any(pin(include/p)!=v for p,v in headers.items()):raise AssertionError('headers changed')
    if runtime_semantics_profile()!=semantics or frozen_owner_profile()!=profile:
        raise AssertionError('actual runtime semantics changed during build')
    report.update(passed=True,extension=pin(ext),embedded_image_equal=True,source_and_compiler_unchanged=True,
                  total_wall_ns=time.monotonic_ns()-begin)
    save();print(json.dumps(dict(passed=True,image=report['image'],extension=report['extension'])),flush=True)
    return ext

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('root','compiler','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--compiler-sha',required=True);p.add_argument('--cc');a=p.parse_args()
    build(a.root,a.compiler,a.compiler_sha,a.output,a.cc)
