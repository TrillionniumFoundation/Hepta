"""Read and close the explicit v6 host-package resource set; no product execution."""
from pathlib import Path
import ast, base64, hashlib, json, os, stat, sys, time, traceback

START = time.monotonic()
OUT = Path('/home/qian-qi/hia-audit-96e358051fdd-root-v6-package-resource-closure-v1')
CONTRACT = Path('/home/qian-qi/hia-audit-96e358051fdd-runtime-campaign/agent-v6-host-controls-v2/after/hepta/hia_agent_contract.py')
HELD = {}
REPORT = {'schema':'hepta.audit.typed-v6-installed-resource-declaration-closure.v1',
          'passed':False, 'native_executions':0, 'worker_executions':0,
          'matching_installed_worker_qualified':False, 'errors':[]}

def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}

def physical(info):
    return [info.st_dev,info.st_ino,info.st_mode,info.st_nlink,info.st_uid,
            info.st_gid,info.st_size,info.st_mtime_ns,info.st_ctime_ns]

def read(path):
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_uid == os.getuid()
    assert before.st_size <= 1 << 20
    descriptor = os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        opened = os.fstat(descriptor)
        with os.fdopen(descriptor,'rb',closefd=False) as stream:
            raw = stream.read((1 << 20)+1)
        after = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    assert physical(before) == physical(opened) == physical(after) == physical(path.lstat())
    assert len(raw) == before.st_size
    return raw,physical(before)

def held(path,expected=None):
    raw,identity=read(path)
    if expected is not None:
        assert pin(raw)==expected, str(path)
    HELD[path]=(raw,identity)
    return raw

def write(path,raw):
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)
    path.chmod(0o600)
    assert read(path)[0]==raw

def main():
    OUT.mkdir(mode=0o700)
    try:
        assert len(sys.argv)==4
        inp=held(Path(sys.argv[1]),{'bytes':int(sys.argv[2]),'sha256':sys.argv[3]})
        data=json.loads(inp)
        held(Path(__file__),data['reader'])
        contract=held(CONTRACT,{'bytes':39578,'sha256':'45435016d00f20e6f0cf22c5a37e70bcbb510d212062470c471e677a8c6eabea'})
        root=OUT/'selected-inputs'
        decoded={}
        for name,row in data['files'].items():
            assert name in {'setup.py','hepta/hia_executable_capture.py','hepta/hia_nominal_program_native.py','PREVIOUS-CLOSURE.json'}
            raw=base64.b64decode(row['base64'],validate=True)
            assert pin(raw)=={key:row[key] for key in ('bytes','sha256')}
            write(root/name,raw)
            decoded[name]=raw
        assert len(decoded)==4
        write(root/'hepta/hia_agent_contract.py',contract)
        source=ast.parse(decoded['setup.py'])
        functions={'agent_resources','executable_capture_resources','nominal_program_resources','typed_program_resources'}
        constants=('VM_INTEGER_DIVREM_RESOURCES','VM_INTEGER_ARITHMETIC_RESOURCES',
                   'VM_INTEGER_SCALAR_RESOURCES','NOMINAL_BYTE_BOUNDARY_RESOURCES')
        body=[node for node in source.body if
              (isinstance(node,ast.FunctionDef) and node.name in functions)
              or (isinstance(node,ast.Assign) and any(isinstance(target,ast.Name)
                  and target.id in constants for target in node.targets))]
        assert len([node for node in body if isinstance(node,ast.FunctionDef)])==4
        namespace={'ROOT':root,'Path':Path,'ast':ast}
        exec(compile(ast.Module(body=body,type_ignores=[]),'frozen-setup-resource-functions','exec'),namespace)
        names=namespace['agent_resources']()
        existing=names+namespace['executable_capture_resources'](names)+namespace['nominal_program_resources'](names)
        for symbol in constants:
            existing+=namespace[symbol]
        added=namespace['typed_program_resources'](existing)
        complete=existing+added
        prior=json.loads(decoded['PREVIOUS-CLOSURE.json'])
        assert len(complete)==len(set(complete))==397
        assert len(added)==11 and sorted(added)==prior['missing_capsule_native_resources']
        assert set(prior['observed_old_setup_resource_union']).issubset(complete)
        assert all(name in complete for name in prior['missing_agent_resources'])
        declaration=[node for node in ast.parse(contract).body if isinstance(node,ast.Assign)
                     and any(isinstance(target,ast.Name) and target.id=='TYPED_PROGRAM_BUILD_FILES'
                             for target in node.targets)]
        assert len(declaration)==1
        typed=ast.literal_eval(declaration[0].value)
        assert len(typed)==38 and len(set(typed))==38 and set(typed).issubset(complete)
        REPORT.update(old_resource_union_count=384,complete_resource_union_count=len(complete),
                      typed_source_count=38,new_native_paths=sorted(added),
                      new_discovery_paths=prior['missing_agent_resources'],
                      complete_resource_union=sorted(complete),old_members_preserved=True,
                      setup=pin(decoded['setup.py']),contract=pin(contract),
                      scope='Actual source declaration union, preserving all old paths; no complete wheel build, installation or Worker execution.',
                      body_complete=True)
    except BaseException:
        REPORT['errors'].append(traceback.format_exc())
    finally:
        try:
            assert all(read(path)==value for path,value in HELD.items())
            REPORT['all_held_inputs_full_bytes_and_physical_unchanged']=True
            REPORT['held_input_pins']={str(path):pin(value[0]) for path,value in HELD.items()}
        except BaseException:
            REPORT['errors'].append(traceback.format_exc())
        REPORT['elapsed_seconds']=time.monotonic()-START
        REPORT['passed']=bool(REPORT.get('body_complete') and not REPORT['errors'] and REPORT['elapsed_seconds']<=30)
        write(OUT/'RESULT.json',(json.dumps(REPORT,indent=2,sort_keys=True)+'\n').encode())
        print(json.dumps(REPORT,sort_keys=True),flush=True)
    raise SystemExit(0 if REPORT['passed'] else 1)

if __name__=='__main__':
    main()
