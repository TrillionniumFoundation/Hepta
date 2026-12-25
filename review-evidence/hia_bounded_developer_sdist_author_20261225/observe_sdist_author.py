"""Independent bounded developer sdist qualification observer; no full-source admission.

This external evidence harness invokes the original exact extracted-sdist
qualifier with its existing explicit historical inputs. It does not alter
the original native author or support validator, and does not treat its
subset observation as production/current source admission.
"""
if not __debug__:raise SystemExit("active assertions required")
import gzip, hashlib, json, os, runpy, stat, sys
from pathlib import Path

AUDIT_SHA256="68c1fc5619692794140e09bc24c11e2f408edd4fcfdc8df69f3986679c0ebc5c"
ROLE_NAMES=('totality','memo','liveness','forward','fold','expression','join')
sha=lambda b:hashlib.sha256(b).hexdigest()

def read_exact(root, relative, digest):
    p=root/relative
    if not p.is_file() or p.is_symlink():
        raise ValueError("bounded developer sdist member absent/nonregular: "+relative)
    if not p.resolve().is_relative_to(root):
        raise ValueError("bounded developer sdist member escapes root: "+relative)
    raw=p.read_bytes()
    if sha(raw)!=digest:
        raise ValueError("bounded developer sdist member digest differs: "+relative)
    return raw

def preflight(r,package,audit,expected_support):
    # The declaration is a recorded full-checkout artifact. Never generate
    # a smaller declaration from the incomplete extracted source.
    raw=(r/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()
    if sha(raw)!=expected_support:raise ValueError("full checkout declaration digest differs")
    support=json.loads(raw)['source_identity']['files']
    if len(support)!=5471:raise ValueError("full declaration source count differs")
    direct={x['path']:x['sha256'] for x in audit['actual_missing_import_time_tools']}
    if len(direct)!=14:raise ValueError("explicit author tool roster differs")
    for name,digest in direct.items():
        if support[name]!=digest:raise ValueError("original tool pin differs")
        read_exact(r,name,digest)
    for name in ('tools/qualify_hia_author_seven_owner_api.py',
                 'tests/test_hia_author_seven_owner_api.py',
                 'examples/hia_bootstrap/selfhost.hepta','MANIFEST.in'):
        read_exact(r,name,support[name])
    read_exact(r,'tests/__init__.py',sha(b''))
    present=[];missing=[]
    for name,digest in sorted(support.items()):
        if not (r/name).exists():missing.append(name)
        else:read_exact(r,name,digest);present.append(name)
    if len(present)!=2268 or len(missing)!=3203:
        raise ValueError("expected partial source distribution domain differs")
    if 'tools/hia_selfhost_contract.py' not in missing:
        raise ValueError("unexpected complete-checkout validator source inclusion")
    hepta={name:digest for name,digest in support.items() if name.startswith('hepta/')}
    if len(hepta)!=421:raise ValueError("original package support pin count differs")
    for name,digest in hepta.items():read_exact(package,name,digest)
    return support,tuple(sorted(direct)),tuple(present),tuple(missing)

def run():
    if len(sys.argv)!=11:
        raise SystemExit("R PACKAGE SELECTIONS EXPRESSION JOIN PRIOR OUTPUT OBSERVER_OUTPUT AUDIT EXPECTED_SUPPORT_SHA256")
    r,package,selections,expression,join,prior,output,observer,audit_path=map(lambda p:Path(p).resolve(),sys.argv[1:10])
    expected_support=sys.argv[10]
    assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and os.environ.get('PATH')==''
    assert sys.version_info[:3]==(3,12,16)
    assert not output.exists() and not observer.exists()
    audit_raw=audit_path.read_bytes();assert sha(audit_raw)==AUDIT_SHA256;audit=json.loads(audit_raw)
    support,direct,present,missing=preflight(r,package,audit,expected_support)
    p0=json.loads(gzip.decompress(prior.read_bytes()))
    assert sha(gzip.decompress(prior.read_bytes()))=='5ad8ee4563fbb4b1ba42081171f6aceb8a98d01a8053b19ba4843b1a9e4fe0a1'
    pins={k:selections/k/'manifest.json' for k in ROLE_NAMES[:5]}
    pins.update(expression=expression,join=join)
    assert {k:sha(v.read_bytes()) for k,v in pins.items()}==p0['manifest_sha256']
    assert all(not p.resolve().is_relative_to(r) for p in pins.values())
    original=r/'tools/qualify_hia_author_seven_owner_api.py'
    sys.argv=[str(original),str(r),str(package),str(selections),str(expression),str(join),str(prior),str(output)]
    runpy.run_path(str(original),run_name='__main__')
    observed=[]
    for n,m in sorted(sys.modules.items()):
        family=n.split('.')[0]
        if family not in ('hepta','tools','tests'):continue
        base=package if family=='hepta' else r
        path=getattr(m,'__file__',None)
        if path is None:
            namespace={str(Path(x).resolve()) for x in getattr(m,'__path__',())}
            assert namespace=={str(base/family)},(n,namespace)
            observed.append({'module':n,'origin_kind':'exact_namespace','relative_path':family})
        else:
            path=Path(path).resolve();assert path.is_relative_to(base/family),(n,path)
            relative=path.relative_to(base).as_posix()
            if relative=='tests/__init__.py':assert path.read_bytes()==b''
            else:assert relative in support and sha(path.read_bytes())==support[relative],(n,relative)
            observed.append({'module':n,'origin_kind':'exact_file','relative_path':relative,'sha256':sha(path.read_bytes())})
    actual_tools={x['relative_path'] for x in observed if x['module'].startswith('tools.') and x['origin_kind']=='exact_file'}
    assert actual_tools==set(direct),(actual_tools,set(direct))
    assert any(x['relative_path']=='tests/test_hia_author_seven_owner_api.py' for x in observed)
    assert all(Path(x).resolve().is_relative_to(r) or Path(x).resolve().is_relative_to(package) or Path(x).resolve().is_relative_to(Path(sys.base_prefix).resolve()) for x in sys.path if x)
    # Independent after-observation checks, not a cache.
    assert preflight(r,package,audit,expected_support)==(support,direct,present,missing)
    raw=output.read_bytes();proof=json.loads(gzip.decompress(raw))
    assert proof['source_support_sha256']==expected_support and proof['actual_functions']==126 and proof['targeted_methods']==3
    assert proof['matching_current_cold'] is False and proof['default_changed'] is False
    assert len(proof['refusals'])==7 and proof['all_seven_receipts_exact_prior_2063'] is True
    report={'status':'ACTUAL_EXTRACTED_SDIST_BOUNDED_DEVELOPER_AUTHOR_ONLY','actual_package_origin':proof['actual_package_origin'],
        'declared_full_support_sha256':expected_support,'declared_full_source_count':len(support),
        'actual_present_exact':len(present),'actual_missing_full_source_members':len(missing),
        'missing_full_source_members':missing,'present_exact_members':present,
        'actual_imported_modules_exact':observed,'actual_tool_module_count':len(actual_tools),
        'original_proof_gzip_sha256':sha(raw),'original_proof_raw_sha256':sha(gzip.decompress(raw)),
        'actual_functions':126,'actual_fourteen_tools_exact':True,'prior_2063_raw_report_sha256':proof['prior_2063_raw_sha256'],
        'full_source_admitted':False,'full_original_author_current_inherited':False,'matching_current_cold':False,
        'ordinary_default_changed':False,'runtime_authority':False}
    observer.write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')

if __name__=='__main__':run()
