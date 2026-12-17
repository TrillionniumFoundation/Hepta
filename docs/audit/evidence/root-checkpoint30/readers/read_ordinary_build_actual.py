"""Read the completed ten-call ordinary build; never execute its products."""
from pathlib import Path
from hashlib import sha256, sha1
import dataclasses, importlib.util, json, runpy, sys, time, types
W=Path('/workspace/scratch/38b49c2e4241')
M=W/'platform-core-module-extension-001'
B=M/'ordinary-build001'
O=Path('/dev/shm/hia-core-ordinary-build-38b4-v1-run001')
R=O/'records'
H=runpy.run_path('/tmp/hia-root-recovery-38b4-001/read_package1920_source_child_root.py',run_name='root_data_only')
read=H['read']
def need(value,message):
    if not value: raise ValueError(message)
def doc(path): return json.loads(read(Path(path)))
def digest(raw): return sha256(raw).hexdigest()
def canonical(value): return json.loads(json.dumps(value))
def main():
    started=time.monotonic_ns()
    plan=doc(B/'PLAN.json')
    need(digest(read(B/'PLAN.json'))=='9b7db7b86e0a34f80dd5e51b23c348798201ea7a8af278a4a7159c77a08391cf','exact reviewed plan')
    profile=doc(B/'source/tools/hia_core_private_build_profile.json')
    need(profile==plan['profile'],'profile equals reviewed input')
    result=doc(R/'RESULT.json'); compact=doc(O/'BUILD_RESULT.json')
    need({k:v for k,v in result.items() if k!='cases'}==compact,'result compact equality')
    need(result['passed'] and result['no_retries'] and result['all_complete_inputs_stable'],'build status')
    need(result['native_calls_expected']==result['native_calls_started']==result['native_calls_passed']==10,'exact native count')
    need(result['selfhost_flat_equals_seed'] and result['all_products_match_profile'],'build products')
    need(not result['source_body_to_ISA_refinement_proved'] and not result['whole_tree_release_qualified'],'scope')
    inputs=doc(R/'INPUTS.private.json')
    for path,row in inputs.items():
        raw=read(Path(path)); need(len(raw)==row['bytes'] and digest(raw)==row['sha256'],'captured input full bytes')
        need(list(H['SEEN'][path][1])==row['physical'],'captured nine-field identity')
    for row in plan['inputs']:
        read(Path(row['local'])); need(all(H['SEEN'][row['local']][0][k]==row[k] for k in ('bytes','sha256','git_blob')),'frozen plan source')
    for path in sorted(O.rglob('*')):
        if path.is_file(): read(path)
    owner_source_hash=digest(read(B/'source/tools/hia_selfhost_process_owner.py'))
    case_summary=[]
    for number,row in enumerate(result['cases'],1):
        directory=R/f"{number:02d}-{row['label']}"
        need(row==doc(directory/'RESULT.json') and row['number']==number,'case identity/order')
        request_raw=read(directory/'request.json'); request=json.loads(request_raw)
        need(digest(request_raw)==row['request_sha256'],'request bytes')
        owner_raw=read(directory/'owner.json'); owner=json.loads(owner_raw)
        need(row['owner']=={**owner,'supervisor_returncode':0,'receipt_sha256':digest(owner_raw)},'original owner receipt')
        owner_request_raw=read(directory/'owner.json.request.json'); owner_request=json.loads(owner_request_raw)
        need(digest(owner_request_raw)==owner['request_sha256'],'owner request identity')
        need(owner['implementation_sha256']==owner_request['implementation_sha256']==owner_source_hash,'owner source')
        need(owner['qualification_seconds']==owner_request['qualification_seconds']==20 and owner['cleanup_seconds']==owner_request['cleanup_seconds']==3,'original owner bounds')
        need(owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==0 and not owner['timed_out'] and not owner['event_overflow'] and not owner['interrupted_signals'],'owner success')
        cleanup=owner['cleanup']
        need(cleanup['complete'] and cleanup['leader_reaped'] and cleanup['observed_echild'] and not cleanup['deadline_exceeded'] and not cleanup['remaining_direct_children'] and not cleanup['errors'] and cleanup['elapsed_ns']<=3000000000,'complete cleanup')
        exits=[event for event in owner['events'] if event['kind']=='qualification_exit_observed']
        need(len(exits)==1 and exits[0]['si_status']==0 and exits[0]['monotonic_ns']<owner_request['deadline_ns'],'actual terminal before deadline')
        child=doc(directory/'stdout.log')
        need(read(directory/'stderr.log')==read(directory/'owner.json.stderr.log')==read(directory/'owner.json.stdout.log')==b'','no child or owner errors')
        need(child['status']=='returned' and child['profile']==row['profile']==request['profile'],'child profile')
        need(child['native_elapsed_ns']==row['native_elapsed_ns'] and child['native_elapsed_ns']<20000000000,'duration')
        for key in ('source_unchanged','image_unchanged','input_files_unchanged','zero_length_sentinels_unchanged'): need(child[key] is True,key)
        need(child['forbidden_project_modules_loaded']==[],'forbidden import')
        need(child['limits']=={'cpu_seconds':10,'address_bytes':268435456,'stack_bytes':8388608,'core_dumpable':False,'file_bytes':16777216},'child original limits')
        need(child['budget']==request['budget']==3221225728,'one initial budget')
        for key in ('source','image'): need(digest(read(Path(request[key])))==request[key+'_sha256']==child[key+'_sha256'],'whole input or image')
        output=read(directory/'output.bin'); workspace=read(directory/'workspace.bin'); artifact=read(Path(row['artifact']))
        need(len(output)==child['output_bytes']==request['capacity'] and len(workspace)==child['workspace_bytes']==request['workspace_bytes'],'full retained buffers')
        need(digest(output)==child['output_sha256'] and digest(workspace)==child['workspace_sha256'],'buffer hashes')
        need(len(artifact)==row['result_bytes']==child['result_u64'] and digest(artifact)==row['result_sha256'] and output[:len(artifact)]==artifact,'whole returned product')
        need(output[len(artifact):]==bytes([165])*(len(output)-len(artifact)),'unchanged full output tail')
        need({'bytes':len(artifact),'sha256':digest(artifact)}==profile['products'][row['label']],'prior observed full product identity')
        if request['profile'].startswith('private-'):
            need(child['private_result_word1']==0 and child['result_convention']=='RSI slot0; RAX unspecified','private ABI')
        case_summary.append({'number':number,'label':row['label'],'bytes':len(artifact),'sha256':digest(artifact),'native_elapsed_ns':child['native_elapsed_ns'],'owner_complete':True})
    namespace=types.ModuleType('_root_ordinary_bundle_data'); namespace.__path__=[]; sys.modules[namespace.__name__]=namespace
    modules=[]
    for name in ('hia_core_private_module_packet','hia_core_private_elf','hia_core_private_image'):
        path=B/'source/hepta'/(name+'.py')
        spec=importlib.util.spec_from_loader(namespace.__name__+'.'+name,loader=None); module=importlib.util.module_from_spec(spec); module.__file__=str(path)
        sys.modules[spec.name]=module; exec(compile(read(path),str(path),'exec'),module.__dict__); modules.append(module)
    packet,elf,image=modules
    objects=[('core-library-object','core_library','objects/core-library.o'),('core-entry-object','core_entry','objects/core-entry.o'),('producer-own-object','core_module_object','objects/module-producer.o'),('linker-own-object','core_module_linker','objects/module-linker.o')]
    for label,name,relative in objects:
        raw=read(R/'artifacts'/(label+'.bin')); source=read(R/(name+'.packet'))
        decoded=elf.decode_private_object(raw,source,expected_sha256=digest(raw),expected_packet_sha256=digest(source))
        need(canonical(dataclasses.asdict(decoded))==doc(R/(label+'.object-data.json')),'independent object structure')
        need(raw==read(O/'bundle'/relative),'bundle whole object equals actual')
    manifest=doc(O/'bundle/manifest.json')
    need(manifest['schema']=='hepta.hia.current-core-private-build-bundle.v1' and manifest['native_calls']==10,'manifest profile')
    need(manifest['profile']==profile['profile'] and manifest['profile_sha256']==digest(read(B/'source/tools/hia_core_private_build_profile.json')),'manifest full source profile')
    need(manifest['source_inputs']==profile['inputs'] and manifest['seed']==profile['seed'],'manifest complete input identities')
    need(manifest['builder']=={'bytes':19400,'sha256':'b666ccdfcb561445dc39b08ffb4da10672e5a6b144000e20270875cbabbe2356'},'manifest builder identity')
    need(manifest['requires_private_owner_adapter'] and manifest['os_entry']=='UD2','private entry restriction')
    for key in ('whole_tree_release_qualified','source_body_to_ISA_refinement_proved','arbitrary_pointer_ownership_proved','other_architectures_qualified'): need(manifest[key] is False,'manifest scope')
    expected_files={str(path.relative_to(O/'bundle')) for path in (O/'bundle').rglob('*') if path.is_file()}
    need(expected_files==set(manifest['files'])|{'manifest.json'} and len(manifest['files'])==17,'exact portable files')
    for relative,row in manifest['files'].items():
        need(not Path(relative).is_absolute() and '..' not in Path(relative).parts,'relative bundle path')
        raw=read(O/'bundle'/relative); need(len(raw)==row['bytes'] and digest(raw)==row['sha256'],'full portable file')
        if row['role'] in profile['products']: need({k:row[k] for k in ('bytes','sha256')}==profile['products'][row['role']],'manifest product pin')
    images=[(7,'core-private-image',('core_library','core_entry')),(8,'producer-private-image',('core_module_object',)),(9,'linker-private-image',('core_module_linker',))]
    for number,label,names in images:
        raw=read(R/'artifacts'/(label+'.bin')); wire=read(R/f'{number:02d}-{label}'/'input.bin')
        sources=tuple(read(R/(name+'.packet')) for name in names)
        decoded=image.decode_private_image(raw,wire,sources,expected_sha256=digest(raw),expected_link_sha256=digest(wire))
        need(canonical(dataclasses.asdict(decoded))==doc(R/(label+'.image-data.json')),'independent complete final image')
        entry=manifest['entries'][label]
        need(read(O/'bundle'/entry['image'])==raw and read(O/'bundle'/entry['link_input'])==wire,'portable link/image full equality')
        need(tuple(read(O/'bundle'/path) for path in entry['source_packets'])==sources,'portable complete source packets')
        need(entry['private_symbol']==decoded.entry_signature.private_symbol() and entry['entry_offset']==decoded.entry_offset and entry['entry_size']==decoded.entry_size and entry['initial_live_budget']==decoded.initial_live_budget==3221225728,'manifest actual entry')
    need(doc(R/'10-private-core-self-roundtrip/IMMEDIATE_PRIVATE_DATA_CHECK.json')==doc(R/'core-private-image.image-data.json'),'fresh private pre-execution check')
    baseline=read(Path(plan['seed']))
    need(baseline==read(R/'artifacts/private-core-self-roundtrip.bin')==read(O/'bundle/bootstrap/selfhost.flat'),'whole current Core fixed point')
    before=dict(H['SEEN'])
    for path,(pin,physical) in tuple(before.items()):
        read(Path(path)); need(H['SEEN'][path]==(pin,physical),'full root postflight')
    report={'schema':'hia.ordinary-private-core-root-actual.v1','status':'PASS_INDEPENDENT_ORDINARY_BUILD_READBACK','native_calls_read':10,'native_calls_reexecuted':0,'full_input_files':len(H['SEEN']),'full_input_bytes':sum(row[0]['bytes'] for row in H['SEEN'].values()),'captured_inputs_checked':len(inputs),'all_full_bytes_and_nine_field_identities_stable':True,'native_objects_independently_decoded':4,'native_images_independently_decoded':3,'portable_files':len(manifest['files'])+1,'portable_bytes':sum(len(read(O/'bundle'/relative)) for relative in expected_files),'whole_private_relationships_rechecked':True,'actual_complete_current_core_fixed_point_bytes':len(baseline),'actual_complete_current_core_fixed_point_sha256':digest(baseline),'cases':case_summary,'whole_tree_release_qualified':False,'source_to_ISA_semantics_proved':False,'elapsed_ns':time.monotonic_ns()-started}
    (B/'ROOT_ACTUAL_REVIEW.json').write_text(json.dumps(report,indent=2)+'\n')
    (B/'ROOT_ACTUAL_REVIEW_INPUTS.private.json').write_text(json.dumps(H['SEEN'],indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='cases'}))
if __name__=='__main__': main()

