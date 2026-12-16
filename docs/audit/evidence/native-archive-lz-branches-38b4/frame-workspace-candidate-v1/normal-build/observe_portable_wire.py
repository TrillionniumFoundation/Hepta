"""Freeze portable wire references for the isolated frame candidate; no target execution."""
from pathlib import Path
import hashlib,json,os,stat,struct,sys,time
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
SOURCE=ROOT/'render-source'

def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def snapshot(path):
    st=path.lstat()
    assert stat.S_ISREG(st.st_mode) and not path.is_symlink()
    return {'pin':pin(path.read_bytes()),'physical':{k:getattr(st,k) for k in
            ('st_dev','st_ino','st_nlink','st_mode','st_size','st_mtime_ns','st_ctime_ns')}}

def main():
    os.umask(0o077)
    start=time.monotonic_ns()
    expected=json.loads((ROOT/'RENDER_DEPENDENCIES.json').read_bytes())['files']
    sources=[SOURCE/row['path'] for row in expected]
    sources.extend([SOURCE/'tools/hia_cold_frame_workspace.py',SOURCE/'hepta/hia_scalar_reference_native.py'])
    data=[ROOT/'render-observation-001'/f'{v}.{s}' for v in ('original','candidate')
          for s in ('author.core.json','canonical.core.json')]
    data.extend([HERE/'original/original_projected',ROOT/'render-observation-001/RESULT.json',
                 ROOT/'RENDER_DEPENDENCIES.json',HERE/'WIRE_SOURCE_RECOVERY.json',Path(__file__)])
    allpaths=sources+data
    before={str(p.relative_to(ROOT)):snapshot(p) for p in allpaths}
    for row in expected:
        assert before[str((SOURCE/row['path']).relative_to(ROOT))]['pin']=={k:row[k] for k in ('bytes','sha256','git_blob')}
    assert before['render-source/hepta/hia_scalar_reference_native.py']['pin']['git_blob']=='fd7eb62c6e499fab2b7b7584ec7a023a2dac38ba'
    render=json.loads((ROOT/'render-observation-001/RESULT.json').read_bytes())
    assert render['passed'] and render['whole_portable_core_and_roundtrip_passed']
    assert render['all_explicit_source_physical_and_bytes_unchanged'] and render['native_calls']==0
    assert not any(k.startswith('HEPTA_HIA_') for k in os.environ)
    events=[]
    def audit(event,args):
        if event in {'subprocess.Popen','os.system','os.exec','os.posix_spawn'}:
            events.append(event)
            raise RuntimeError('portable projection forbids process execution')
    sys.addaudithook(audit)
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(SOURCE))
    result={'schema':'hepta.frame-workspace-portable-wire-data.v1','status':'STARTED',
            'source_head':'1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0','native_calls':0,'vm_calls':0,
            'normal_reference_function':'hepta.hia_scalar_reference_wire.program_wire',
            'selected_native_projector_not_called':True,
            'function_execution_only_assigns_registers_and_freezes_CFG':True,
            'budget_equivalence_claimed':False,'rows':{}}
    error=None
    try:
        from hepta.hia_scalar_reference_wire import program_wire,TYPES,RESOURCE_KINDS
        from hepta import hia_native_helpers,hia_default_native_pin
        assert hia_native_helpers._SCOPE_OWNER is None and hia_default_native_pin.RELEASE_PIN is None
        for variant in ('original','candidate'):
            canonical=(ROOT/'render-observation-001'/(variant+'.canonical.core.json')).read_bytes()
            author=(ROOT/'render-observation-001'/(variant+'.author.core.json')).read_bytes()
            assert pin(canonical)==render['products'][variant+'.canonical.core.json']
            assert pin(author)==render['products'][variant+'.author.core.json']
            assert author==canonical+b'\n'
            compiled=program_wire(canonical,'f0',allow_resources=True)
            assert compiled is not None
            body,registers,bounce,returns,sites=compiled
            words=[int.from_bytes(b'HIAERW02','little'),registers,bounce,len(body),len(returns),int(sites),0,0]
            types=(*TYPES,*RESOURCE_KINDS[1:])
            projected=struct.pack('<8Q',*words)+body[64:]+struct.pack('<'+str(len(returns))+'Q',*[types.index(t) for t in returns])
            assert body[:64]==bytes(64) and len(projected)==len(body)+8*len(returns)
            if variant=='original':
                assert projected==(HERE/'original/original_projected').read_bytes()
            dest=HERE/(variant+'.expected-projection.bin')
            with dest.open('xb') as stream:stream.write(projected)
            os.chmod(dest,0o600)
            result['rows'][variant]={'canonical':pin(canonical),'author':pin(author),'projection':pin(projected),
                'header_words':words,'header_words_exact_decimal':[str(x) for x in words],
                'returns':list(returns)}
        result['old_native_projection_full_bytes_reproduced']=True
        result['status']='COMPLETE_PORTABLE_PROJECTION_DATA_PASS'
    except BaseException as exc:
        error=exc
        result['status']='FAIL'
        result['error']=type(exc).__name__+': '+str(exc)
    finally:
        after={str(p.relative_to(ROOT)):snapshot(p) for p in allpaths}
        result['complete_explicit_input_bytes_and_physical_identity_unchanged']=before==after
        result['source_before']=before
        result['source_after']=after
        result['observed_project_python']=sorted({str(Path(m.__file__).relative_to(SOURCE))
            for m in list(sys.modules.values()) if getattr(m,'__file__',None)
            and str(Path(m.__file__)).startswith(str(SOURCE)+'/')})
        assert set(result['observed_project_python']) <= {str(p.relative_to(SOURCE)) for p in sources}
        result['wire_author']=pin((SOURCE/'hepta/hia_scalar_reference_wire.py').read_bytes())
        result['forbidden_process_events']=events
        result['elapsed_ns']=time.monotonic_ns()-start
        result['python_version']=sys.version
        if before!=after or events:result['status']='FAIL'
        raw=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
        with (HERE/'PORTABLE_WIRE_READBACK.json').open('xb') as stream:stream.write(raw)
        print(json.dumps({k:v for k,v in result.items() if k not in ('source_before','source_after','observed_project_python')}))
    if error is not None:raise error
    assert result['status']=='COMPLETE_PORTABLE_PROJECTION_DATA_PASS'
if __name__=='__main__':main()
