"""Actual source-only public LLVM rebuild with sealed native tools and empty PATH."""
from pathlib import Path
import os,sys,fcntl,hashlib,subprocess,struct,json,traceback,argparse
sys.dont_write_bytecode=True
ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True);ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
a=ap.parse_args();root=a.root;candidate=a.candidate;out=a.output;out.mkdir(parents=True,exist_ok=False)
base=Path('/tmp/hia-620a-llvm-public')
report=dict(schema='hepta.hia.program-llvm-public-native-release-qualification.v1',passed=False,full_release_pass=False,production_activated=False,calls=[])
fds=[]
def pin(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save():(out/'qualification.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
def seal(name,raw):
    fd=os.memfd_create(name,os.MFD_ALLOW_SEALING|os.MFD_CLOEXEC);at=0
    while at<len(raw):at+=os.write(fd,raw[at:])
    os.fchmod(fd,0o500);fcntl.fcntl(fd,fcntl.F_ADD_SEALS,15);assert fcntl.fcntl(fd,fcntl.F_GET_SEALS)==15
    fds.append(fd);return fd
def run(name,fd,argv,data):
    p=subprocess.run(['/proc/self/fd/'+str(fd),*argv],pass_fds=(fd,),input=data,capture_output=True,timeout=30 if argv==['compile']else 180,env={'PATH':'','LANG':'C','LC_ALL':'C'})
    (out/(name+'.stdout')).write_bytes(p.stdout);(out/(name+'.stderr')).write_bytes(p.stderr)
    report['calls'].append(dict(name=name,image=pin(os.pread(fd,os.fstat(fd).st_size,0)),argv=argv,input=pin(data),returncode=p.returncode,stdout=pin(p.stdout),stderr=pin(p.stderr)))
    save();assert p.returncode==0 and not p.stderr,(name,p.returncode,p.stderr[:2000])
    return p.stdout
try:
    sys.path.insert(0,str(root))
    import tools
    tools.__path__.append('/home/qian-qi/hia-native-followthrough-20261126-620a/tools')
    from tools.build_hia_source_build import _named_source_request
    from tools.build_hia_native_store_release import _kit_with_objects
    from tools.generate_hia_native_controller_release import BOOT,FILTER_POLICY
    from tools import generate_hia_program_llvm_public_components as component_pack
    from tools import generate_hia_program_llvm_public_final_packer as public_pack
    from tools import generate_hia_program_llvm_public_native_release as declaration
    layout=json.loads((candidate/'native-leaf-layout.json').read_text());build=json.loads((candidate/'build.json').read_text())
    assert layout['passed']and layout['unique_leaf_sources']==61 and layout['recursive_algorithm_leaves']==64
    leafpaths=[r['path']for r in layout['modules']]
    expected={r['path']:r['flat']for r in layout['modules']}
    expected[BOOT+'program_llvm_public_components.hepta']=json.loads((base/'public-native-components-v3/build.json').read_text())['flat']
    expected[BOOT+'program_llvm_public_final_packer.hepta']={k:build['native_build_tools']['packer'][k]for k in('bytes','sha256')}
    expected[BOOT+'multiversion_runtime_linker.hepta']={k:build['native_build_tools']['linker'][k]for k in('bytes','sha256')}
    compiler_raw=Path('/home/qian-qi/hia-followthrough-evidence-20261126-620a/shared-custody/hia-source-build-494833.bin').read_bytes()
    assert pin(compiler_raw)==build['compiler']==dict(bytes=813129,sha256='494833999e25ac74ea6ad1de41235c01bfa036951f212604026cb8be686c78af')
    compiler=seal('llvm-public-source-builder',compiler_raw)
    paths=set(leafpaths)|{BOOT+n+'.hepta'for n in('program_llvm_public_components','program_llvm_public_final_packer','multiversion_runtime_linker')}
    paths|={BOOT+n for n in(FILTER_POLICY,'native_filter_packer.hepta','selfhost.hepta','source_release_kit.hepta','source_build_packer.hepta')}
    assert len(paths)==69,len(paths)
    (out/'source').mkdir();(out/'build').mkdir();flats={};modules=[];source_files={}
    for path in sorted(paths):
        raw=(root/path).read_bytes()
        if path in build['source_files']:assert pin(raw)==build['source_files'][path],path
        target=out/'source'/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
        name=Path(path).stem
        first=run(name+'.compile1',compiler,['compile'],raw);second=run(name+'.compile2',compiler,['compile'],raw)
        assert first==second and(root/path).read_bytes()==raw,path
        if path in expected:assert pin(first)==expected[path],(path,pin(first),expected[path])
        flats[path]=first;(out/'build'/(name+'.flat')).write_bytes(first);source_files[path]=pin(raw)
        modules.append(dict(path=path,source=pin(raw),flat=pin(first),two_builds_identical=True))
        print('LLVM_PUBLIC_RELEASE_DOUBLE_COMPILE',name,len(first),flush=True)
    for path,expected_pin in build['source_files'].items():
        raw=(root/path).read_bytes();assert pin(raw)==expected_pin,path
        target=out/'source'/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw);source_files[path]=pin(raw)
    catalog_path='resources/hia_program_llvm_public_catalog.hiadat';catalog=(root/catalog_path).read_bytes()
    assert pin(catalog)==build['source_catalog']
    target=out/'source'/catalog_path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(catalog);source_files[catalog_path]=pin(catalog)
    aliases=('source_build_policy.hepta','selfhost.hepta','source_build_packer.hepta')
    kitpaths=('source_release_kit.hepta','selfhost.hepta','source_build_packer.hepta')
    sources={alias:(root/BOOT/path).read_bytes()for alias,path in zip(aliases,kitpaths,strict=True)}
    bundle=run('kit-composer-sources',compiler,['sources'],_named_source_request(sources))
    composer_raw=run('kit-composer-pack',compiler,['pack'],bundle);composer=seal('llvm-public-kit-composer',composer_raw)
    assert pin(composer_raw)==dict(bytes=796132,sha256='68f3086de87e964ba93f0d070976f672e7066a4b736cf6575f2c7fa708496ef7')
    kitpaths=(FILTER_POLICY,'selfhost.hepta','native_filter_packer.hepta')
    sources={alias:(root/BOOT/path).read_bytes()for alias,path in zip(aliases,kitpaths,strict=True)}
    frame=run('small-kit',composer,['build'],_named_source_request(sources,tag=b'HIAKOBJ1'))
    body,objects=_kit_with_objects(frame)
    for alias,path in zip(aliases,kitpaths,strict=True):assert objects[alias]==flats[BOOT+path]
    kit_pin=pin(body);assert kit_pin==dict(bytes=698613,sha256='6294787f6b3a54e049d3a937da67ccbaead07e9ab3859d0dfff7c8e57340cc05')
    small=seal('llvm-public-small-filter-kit',body);(out/'build/small-filter-kit.bin').write_bytes(body)
    wrappers={};wrapperfds={}
    for name in('program_llvm_public_components','program_llvm_public_final_packer','multiversion_runtime_linker'):
        flat=flats[BOOT+name+'.hepta'];wire=b'HIANPF01'+struct.pack('<2Q',1,len(flat))+flat
        body=run(name+'.filter',small,['build'],wire)
        wrappers[name]=pin(body);wrapperfds[name]=seal(name,body);(out/'build'/(name+'.filter')).write_bytes(body)
    parts=[flats[path]for path in leafpaths]+[catalog]
    wire=b'HIALCMP1'+struct.pack('<Q',62)+b''.join(struct.pack('<Q',len(part))for part in parts)+b''.join(parts)
    packet=run('public-components',wrapperfds['program_llvm_public_components'],[],wire)
    assert packet==component_pack.reference(parts)==(candidate/'build/packet.bin').read_bytes()
    obj=run('public-object',wrapperfds['program_llvm_public_final_packer'],[],packet)
    components=[(candidate/'build'/(name+'.component')).read_bytes()for name in public_pack.ROLES]
    assert obj==public_pack.reference_object(components)==(candidate/'build/public-llvm.o').read_bytes()
    image=run('public-shared',wrapperfds['multiversion_runtime_linker'],[],obj)
    assert pin(image)==build['products']['public-llvm.so']and image==(candidate/'hia-program-llvm-public.so').read_bytes()
    (out/'build/public-components.bin').write_bytes(packet);(out/'build/public-llvm.o').write_bytes(obj);(out/'build/hia-program-llvm-public.so').write_bytes(image)
    evidence={}
    for name,path,groups in [('public_original',base/'public-final-original187-v7/report.json',187),('actual_faults',base/'public-build-kernel-v7/report.json',3)]:
        raw=path.read_bytes();d=json.loads(raw);count=sum(c['actual_groups']for c in d['cases'])if name=='public_original'else len(d['groups'])
        assert d['passed']is True and count==groups,(name,count)
        if name=='actual_faults':assert d['public']==pin(image)
        evidence[name]=dict(path=str(path),report=pin(raw),groups=groups)
    externals={name:build['products'][name]for name in('hia-program-llvm-engine.so','hia-program-llvm-budget-values.so')}
    receipt=dict(schema='hepta.hia.program-llvm-public-native-release-build.v1',status='PASS',native_construction_passed=True,recursive_algorithm_leaves=64,distinct_algorithm_sources=61,top_level_slots=56,full_release_pass=False,production_activated=False,whole_public_llvm_qualified=False,general_custom_key_hash_equality_qualified=False,reentrant_terminal_finalizer_qualified=False,compiler=pin(compiler_raw),modules=modules,source_files=source_files,algorithm_leaf_paths=leafpaths,algorithm_leaf_positions=layout['components'],native_kit_composer=pin(composer_raw),kits=dict(small=kit_pin),wrappers=wrappers,component_packet=pin(packet),object=pin(obj),products={'hia-program-llvm-public.so':pin(image)},external_products=externals,catalog_resource=catalog_path,component_evidence=evidence,production_source_only=True,empty_PATH_native_construction=True,compile_seconds=30)
    text=json.dumps(receipt,indent=2,sort_keys=True)+'\n';(out/'build-receipt.json').write_text(text)
    destination=root/declaration.RECEIPT;assert not destination.exists();destination.write_text(text)
    recipe,compile_paths,resources=declaration.build_recipe();raw=recipe.binary()
    destination=root/declaration.RECIPE;assert not destination.exists();destination.write_bytes(raw)
    (out/'release_stage_llvm_public.hiastd').write_bytes(raw)
    report.update(passed=True,products=receipt['products'],receipt=pin(text.encode()),recipe=dict(path=declaration.RECIPE,**pin(raw),nodes=len(recipe.nodes),handles=recipe.next_handle-1,paths=compile_paths,resources=resources,published=recipe.published),hia_std_recipe_execution_pending_full_release=True)
    print('LLVM_PUBLIC_NATIVE_RELEASE_CONSTRUCTION_PASS',json.dumps(report['products']),len(raw),len(recipe.nodes),flush=True)
except BaseException as e:
    report.update(failure=repr(e),traceback=traceback.format_exc());raise
finally:
    save()
    for fd in fds:os.close(fd)
