"""Independent actual Wave20 extracted-sdist author qualification observer.

The original source contract remains the full checkout declaration. The
observed partial sdist domain is not original source admission.
"""
if not __debug__:raise SystemExit("active assertions required")
import ast,gzip,hashlib,json,os,runpy,sys
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()
INITIAL_SYS_PATH=tuple(sys.path)
DIRECT_TOOLS=('tools/generate_hia_selfhost.py','tools/hia_selfhost_limits.py','tools/hia_selfhost_owned_elf.py','tools/hia_selfhost_chain_elf.py','tools/hia_selfhost_effects.py','tools/hia_selfhost_multi_results.py','tools/hia_selfhost_keywords.py','tools/hia_selfhost_signed.py','tools/hia_selfhost_traps.py','tools/hia_selfhost_returned_loans.py','tools/hia_selfhost_cli.py','tools/hia_selfhost_names.py','tools/hia_selfhost_exports.py','tools/hia_selfhost_word_memory.py')
CANONICAL_TOOLS=DIRECT_TOOLS+('tools/generate_hia_author_cache.py',)

def read_exact(root,relative,digest):
    p=root/relative
    if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(root):
        raise ValueError("bounded sdist member absent/nonregular: "+relative)
    raw=p.read_bytes()
    if sha(raw)!=digest:raise ValueError("bounded sdist member digest differs: "+relative)
    return raw

def preflight(r,package,expected_support):
    raw=(r/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()
    if sha(raw)!=expected_support:raise ValueError("full checkout declaration digest differs")
    support=json.loads(raw)['source_identity']['files']
    assert len(support)==5475 and support['tools/generate_hia_selfhost.py']=='17473729914cbfce4a1776c533c3f5dbcd773a361685d8bc79d78cf5c62e95e4'
    assert support['tools/qualify_hia_author_canonical_ast_api.py']=='333c5d2d0f0601138cde6657d87ef3a899a46bc1a399a85d913eb2d34f096c20'
    assert support['tests/test_hia_author_cache_native.py']=='fb52c52a7c98fb647cc5ef33bebac935be06336bec77d8ebd998d9ae17e840ff'
    assert support['tools/generate_hia_author_cache.py']=='02044c45f23578148d02383f24531139d71bfeb9b40bf41005358f4d43859acb'
    # Actual eager imports are finite; no arbitrary lazy qualification graph.
    for name in CANONICAL_TOOLS+('tools/qualify_hia_author_seven_owner_api.py','tools/qualify_hia_author_canonical_ast_api.py','tests/test_hia_author_seven_owner_api.py','tests/test_hia_author_cache_native.py','tests/test_hia_author_canonical_ast.py','examples/hia_bootstrap/selfhost.hepta','MANIFEST.in'):
        read_exact(r,name,support[name])
    read_exact(r,'tests/__init__.py',sha(b''))
    present=[];missing=[]
    for name,digest in sorted(support.items()):
        if not (r/name).exists():missing.append(name)
        else:read_exact(r,name,digest);present.append(name)
    assert len(present)==2272 and len(missing)==3203 and 'tools/hia_selfhost_contract.py' in missing
    hepta={name:digest for name,digest in support.items() if name.startswith('hepta/')}
    assert len(hepta)==422
    for name,digest in hepta.items():read_exact(package,name,digest)
    return support,tuple(present),tuple(missing)

def observe_modules(r,package,support,route):
    rows=[]
    for n,m in sorted(sys.modules.items()):
        family=n.split('.')[0]
        if family not in ('hepta','tools','tests'):continue
        base=package if family=='hepta' else r
        path=getattr(m,'__file__',None)
        if path is None:
            namespace={str(Path(x).resolve()) for x in getattr(m,'__path__',())}
            assert namespace=={str(base/family)},(n,namespace)
            rows.append({'module':n,'origin_kind':'exact_namespace','relative_path':family})
        else:
            path=Path(path).resolve();assert path.is_relative_to(base/family),(n,path)
            relative=path.relative_to(base).as_posix()
            if relative=='tests/__init__.py':assert path.read_bytes()==b''
            else:assert relative in support and sha(path.read_bytes())==support[relative],(n,relative)
            rows.append({'module':n,'origin_kind':'exact_file','relative_path':relative,'sha256':sha(path.read_bytes())})
    actual={x['relative_path'] for x in rows if x['module'].startswith('tools.') and x['origin_kind']=='exact_file'}
    expected=set(DIRECT_TOOLS if route=='seven' else CANONICAL_TOOLS)
    assert actual==expected,(actual,expected)
    test='tests/test_hia_author_seven_owner_api.py' if route=='seven' else 'tests/test_hia_author_cache_native.py'
    assert any(x['relative_path']==test for x in rows)
    assert {Path(x).resolve() for x in sys.path if x}=={Path(x).resolve() for x in INITIAL_SYS_PATH if x}|{r,package}
    return rows

def run():
    route=sys.argv[1];r,package,out,observer=map(lambda p:Path(p).resolve(),sys.argv[2:6]);expected_support=sys.argv[6]
    args=list(map(lambda p:Path(p).resolve(),sys.argv[7:]))
    assert not out.exists() and not observer.exists()
    assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and os.environ.get('PATH')==''
    version=sys.version_info[:3];assert version in ((3,12,16),(3,14,4))
    assert route in ('seven','canonical') and (route!='seven' or version==(3,12,16))
    support,present,missing=preflight(r,package,expected_support)
    if route=='seven':
        selections,expression,join,prior=args
        priorraw=gzip.decompress(prior.read_bytes());assert sha(priorraw)=='5ad8ee4563fbb4b1ba42081171f6aceb8a98d01a8053b19ba4843b1a9e4fe0a1'
        pins={k:selections/k/'manifest.json' for k in ('totality','memo','liveness','forward','fold')};pins.update(expression=expression,join=join)
        assert {k:sha(v.read_bytes()) for k,v in pins.items()}==json.loads(priorraw)['manifest_sha256']
        assert all(not x.is_relative_to(r) for x in pins.values())
        original=r/'tools/qualify_hia_author_seven_owner_api.py';sys.argv=[str(original),str(r),str(package),*map(str,args),str(out)]
    else:
        pinmap,priorcanonical,priorlegacy=args;m=json.loads(pinmap.read_bytes());assert m['all_six_fixed_manifest_and_image_hashes_exact']
        assert set(m['selections'])=={'totality','memo','expression','liveness','forward','fold'}
        current={}
        for k,v in m['selections'].items():
            p=Path(v['manifest']).resolve();image=Path(v['image_path']).resolve();assert not p.is_relative_to(r) and not image.is_relative_to(r)
            assert sha(p.read_bytes())==v['manifest_sha256'] and sha(image.read_bytes())==v['image_sha256']
            current[k]={'manifest_sha256':v['manifest_sha256'],'image_sha256':v['image_sha256']}
        canonicalraw=gzip.decompress(priorcanonical.read_bytes());assert sha(canonicalraw)=='75b33bfdf9b3df68565794eac4bed5b9677f3305e612dbf0a0c8136c5492182c'
        assert current==json.loads(canonicalraw)['selection_hashes']
        legacyraw=gzip.decompress(priorlegacy.read_bytes());assert sha(legacyraw)==('ebb16741b6111f871271b7ac2ac28a319e7ba39a7724de3890754401d4a7be83' if version==(3,12,16) else 'd40bd7855f12f4eebb68cb7f777b681a823162895360f09c4ed49256f525be89')
        assert sha(gzip.decompress(Path(m['prior_wave16_source_report']).read_bytes()))=='ef38037d16e4e855ac12891e02a41446d8f27a244702adf85126ffd60b13ada8'
        assert sha(gzip.decompress(Path(m['prior_expression_2033_report']).read_bytes()))=='66084778580284548d052811acd322477ef68f6371d84a7006edd22f626d93a0'
        original=r/'tools/qualify_hia_author_canonical_ast_api.py';sys.argv=[str(original),str(r),str(package),*map(str,args),str(out)]
    runpy.run_path(str(original),run_name='__main__')
    observed=observe_modules(r,package,support,route)
    assert preflight(r,package,expected_support)==(support,present,missing)
    if route=='seven':
        raw=out.read_bytes();proof=json.loads(gzip.decompress(raw))
        assert proof['source_support_sha256']==expected_support and proof['actual_functions']==126 and proof['targeted_methods']==3 and len(proof['refusals'])==7
        assert proof['matching_current_cold'] is False and proof['default_changed'] is False and proof['all_seven_receipts_exact_prior_2063'] is True
        reports={'selected_seven':{'gzip_sha256':sha(raw),'raw_sha256':sha(gzip.decompress(raw))}}
    else:
        proof=json.loads((out/'summary.json').read_bytes());assert proof['current_source_support_sha256']==expected_support
        assert proof['prior_2044_canonical_receipt_exact_except_support'] and proof['prior_2044_original_legacy_receipt_exact']
        assert proof['legacy_totality_full_receipt_exact']==proof['legacy_expression_full_receipt_exact']==(version==(3,12,16))
        assert proof['native_expression_events']==4218 and proof['raw_refusals']==41 and proof['canonical_distinct_controls']==6 and proof['canonical_refusal_controls']==9
        reports={}
        for filename in ('canonical-module.json.gz','canonical-receipt.json.gz','original-legacy-receipts.json.gz'):
            raw=(out/filename).read_bytes();reports[filename]={'gzip_sha256':sha(raw),'raw_sha256':sha(gzip.decompress(raw))}
    observer.write_text(json.dumps({'status':'ACTUAL_WAVE20_EXTRACTED_SDIST_BOUNDED_DEVELOPER_AUTHOR_ONLY','route':route,
        'runtime':sys.version,'runtime_executable_sha256':sha(Path(sys.executable).read_bytes()),'actual_package_origin':'source' if package==r else 'isolated-installed',
        'declared_full_support_sha256':expected_support,'declared_full_source_count':5475,'actual_present_exact':len(present),'actual_missing_full_source_members':len(missing),
        'actual_tool_module_count':len(DIRECT_TOOLS if route=='seven' else CANONICAL_TOOLS),'actual_imported_modules_exact':observed,
        'actual_report_hashes':reports,'full_source_admitted':False,'full_original_author_current_inherited':False,'matching_current_cold':False,
        'ordinary_default_changed':False,'runtime_authority':False},sort_keys=True,indent=2)+'\n')

if __name__=='__main__':run()
