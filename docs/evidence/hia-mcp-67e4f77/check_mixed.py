"""Check profile exclusion without submitting a Worker request."""
import json
from hashlib import sha256
from pathlib import Path
import sys,subprocess


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def digest(b):
    return sha256(b).hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def check(h,r,binary,complete,owned,d):
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'Python -IB')
    require(digest(binary.read_bytes())=='d261922517ce9639795906e47fa20fcd8ed71ab8e30f25a89a08c449cb9147f7',
            'Rust binary')
    sys.path.insert(0,str(h))
    import tools.hia_candidate_preflight as support
    support.configure_runtime(r,'38390c14a411840473924fc1e4f115adc921e4ca')
    support.source_identity(h,'67e4f7714b5761a7d63ad91ecd181858b5827835')
    d.mkdir(mode=0o700)
    config=read(complete)
    product=config['hia_worker']
    managed=read(owned)['hia_worker']
    require(len(support.profile_selection(product))==6 and
            set(support.profile_selection(managed))=={'native_helpers_manifest','native_helpers_sha256'},
            'separate original selections')
    for k in ('native_helpers_manifest','native_helpers_sha256'):
        product[k]=managed[k]
    config['state_dir']=str(d/'controller')
    config['controller_workspace_roots']=[str(d)]
    config['hosts']['development']['remote_state_dir']=str(d/'owner')
    config['hosts']['development']['allowed_write_path_prefixes']=[str(d)]
    product.update(state_root=str(d/'state'),artifact_roots=[str(d/'inputs')])
    for name in ('controller','owner','state','inputs'):
        (d/name).mkdir(mode=0o700)
    f=d/'runtime-config.json'
    with f.open('xb') as out:
        out.write(support.json_bytes(config))
    try:
        support.profile_selection(product)
    except ValueError as exc:
        require(str(exc)=='complete pipeline requires all six fields exclusively','Hepta refusal')
    else:
        raise ValueError('invalid mixed selection')
    result=subprocess.run([str(binary),'mcp','--runtime-config',str(f)],cwd=d,input=b'',capture_output=True,timeout=20)
    (d/'stderr.log').write_bytes(result.stderr)
    (d/'stdout.log').write_bytes(result.stdout)
    require(result.returncode!=0 and not result.stdout and
            b'HIA complete pipeline source delivery excludes other helpers' in result.stderr,
            'Rust refusal')
    require(not any((d/'state').iterdir()) and not any((d/'owner').iterdir())
            and not list((d/'controller/jobs').glob('*.json')),'zero Worker effects')
    print(json.dumps(dict(schema='hepta.audit.incompatible-profiles.v1',hepta_rejected=True,
         runtime_rejected=True,worker_jobs=0,stderr_sha256=digest(result.stderr),exit_code=result.returncode,
         complete_sha256=digest(complete.read_bytes()),selected_sha256=digest(owned.read_bytes()),
         mixed_sha256=digest(f.read_bytes()),production=False),sort_keys=True))


if __name__=='__main__':
    check(*(Path(name).absolute() for name in sys.argv[1:]))
