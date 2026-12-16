"""Complete original normal1920 pure-data reader. No project imports or product execution."""
from pathlib import Path, PurePosixPath
import ast,binascii,copy,gzip,hashlib,json,os,stat,struct,time,traceback,zipfile

def pin(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
            "git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}

def require(ok, message):
    if not ok: raise ValueError(message)

def physical(path):
    q=path.lstat()
    require(stat.S_ISREG(q.st_mode) and not path.is_symlink() and q.st_nlink==1,str(path))
    return {k:getattr(q,k) for k in ("st_dev","st_ino","st_mode","st_size","st_nlink","st_uid","st_gid","st_mtime_ns","st_ctime_ns")}

def read(path):
    before=physical(path); raw=path.read_bytes()
    require(physical(path)==before,"physical input changed "+str(path))
    return raw, {"path":str(path),"pin":pin(raw),"physical":before}

def check_pin(raw, expected):
    actual=pin(raw)
    require(all(actual[k]==expected[k] for k in ("bytes","sha256")), "bytes/SHA mismatch")
    if "git_blob" in expected: require(actual["git_blob"]==expected["git_blob"],"Git blob mismatch")
    return actual

def merkle(rows):
    root={}
    for row in rows:
        parts=PurePosixPath(row["path"]).parts
        require(parts and all(x not in ("", ".", "..") for x in parts), "bad source path")
        at=root
        for part in parts[:-1]:
            if part not in at: at[part]={}
            require(isinstance(at[part],dict),"tree conflict")
            at=at[part]
        require(parts[-1] not in at,"duplicate source path")
        at[parts[-1]]=(row["mode"],row["git_blob"])
    def hash_tree(node):
        body=bytearray()
        for name,value in sorted(node.items(),key=lambda x:(x[0]+("/" if isinstance(x[1],dict) else "")).encode()):
            mode,sha=("40000",hash_tree(value)) if isinstance(value,dict) else value
            body.extend(mode.encode()+b" "+name.encode()+b"\0"+bytes.fromhex(sha))
        return hashlib.sha1(b"tree "+str(len(body)).encode()+b"\0"+body).hexdigest()
    return hash_tree(root)

def assignment(text,name):
    tree=ast.parse(text)
    vals=[ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
    require(len(vals)==1,"one assignment "+name)
    return vals[0]

HERE=Path(__file__).resolve().parent
INPUT=HERE/'actual001'
OUT=HERE/'actual-readback001'
SOURCE=Path('/tmp/hia-unified-native-core-pipeline-001/source')
PUBLIC=SOURCE.parent/'registration/PUBLIC_TREE.json'
HEAD='5cb6a81861295e3a7072ead12993a7e5093e3cf5'
BEFORE_TREE='83b1084186303481405f5182adc04f62ae8af76c'
AFTER_TREE='2548f88baa4a609d333e9064b20424155d6d8912'
RUNNER='c1142aac2b7f72bb8736d21419e142d138b9fcf5'
RUNNER_TREE='dc3780bf068f1bce92cebbd38c9b0b44b4598c73'
ZIP_PIN={'bytes':22895965,'sha256':'87c34a589bf113638e005cfc505e5dc00e46b454088ab44dfa89176b64001ff4','git_blob':'7299124c4eb3ef8a9fbe4bffcbb0a49b2df662b1'}
OBSERVER_PIN={'bytes':49202,'sha256':'9293e6517f498084f80aeb4a075fcb3ee47dd3cfd417c5fbf4a35ceddcff8380','git_blob':'68ce0b3f864a915d20d81f3f32e862d958b96afc'}
EXPECTED_CHANGED=('docs/HIA_ARTIFACT_PAGE_MANIFEST_CURRENT_RECORDS.json','docs/HIA_SELFHOST_CORE_SUPPORT.json','docs/HIA_WORKER_MANIFEST_DEFAULT_RECORDS.json','examples/hia_bootstrap/artifact_page_manifest_current_tables.hiastd','examples/hia_bootstrap/cold_build_recipe.hiadat','examples/hia_bootstrap/cold_build_sources.hiadat','examples/hia_bootstrap/cold_report_admit.hepta','examples/hia_bootstrap/cold_source_bootstrap_recipe.hiadat','examples/hia_bootstrap/source_artifact_page_manifest_current.hepta','examples/hia_bootstrap/source_release_cold_admit.hepta','examples/hia_bootstrap/source_worker_install_identity.hepta','examples/hia_bootstrap/source_worker_manifest_default.hepta','examples/hia_bootstrap/worker_install_identity_paths.hiastd','examples/hia_bootstrap/worker_manifest_default_tables.hiastd')
LABELS=('release-source-dependencies','release-stage-recipes','worker-native-authority','source-qualification-phases','native-contract-producer','worker-native-authority-check','source_release_cold_admit-check','cold_report_admit-check','release-stage-recipes-check','source-qualification-phases-check','release-contract-check')
LIMITS={'original_native_preseed_invocation_seconds':30,'original_module_seconds':120,'original_contract_producer_seconds':30,'outer_preseed_seconds':600,'outer_preparation_seconds':600,'term_wait_seconds':3,'kill_wait_seconds':3}
PROFILES={'ndu_construction_profile':'current-base-ndu-v1','source_phase_recipe_profile':'current-source-length-frame-v1','qualification_factory_profile':'current-word-factory-v1','reference_vm_profile':'current-guarded-word-v1','core_component_profile':'current-budgeted-core-components-v1','core_pipeline_profile':'current-core-native-pipeline-v1','private_header_profile':'private-header-core-native-pipeline-v1','native_budgeted_profile':'native-budgeted-core-native-pipeline-v1'}
SAME_BYTES={'docs/HIA_ARTIFACT_PAGE_MANIFEST_RECORDS.json','examples/hia_bootstrap/cold_plans/base.json','examples/hia_bootstrap/cold_plans/reference-names.json'}
EXTRAS={'examples/hia_bootstrap/cold_build_plans/build-plan.json','examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json'}
EXTRA_OUTPUTS=EXTRAS|{'examples/hia_bootstrap/cold_plans/reference-core.json','examples/hia_bootstrap/cold_plans/reference-exports.json','examples/hia_bootstrap/cold_plans/original-exports.json','examples/hia_bootstrap/cold_plans/modified-exports.json','examples/hia_bootstrap/cold_report_admit.hepta'}

def write_json(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    raw=(json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
    with path.open('xb') as stream:stream.write(raw)
    return pin(raw)

def main():
    require(not OUT.exists(),'unique readback output exists')
    OUT.mkdir(mode=0o700)
    started=time.monotonic_ns();frozen=[];members=[];files={}
    result={'schema':'hepta.audit.normal1920-complete-original-readback.v1','status':'FAIL','project_imports':0,'native_calls':0,'product_calls_repeated':0,'historical_physical_identity_reused':False,'whole_cold_qualified':False,'whole_native_delivery_qualified':False}
    def data(path):
        raw,row=read(path);frozen.append(row);return raw
    try:
        archive=data(INPUT/'ORIGINALS.zip');check_pin(archive,ZIP_PIN)
        run=json.loads(data(INPUT/'RUN.json'));jobs=json.loads(data(INPUT/'JOBS.json'))['jobs'];artifacts=json.loads(data(INPUT/'ARTIFACTS.json'))['artifacts'];log=data(INPUT/'JOB_LOG.txt').decode()
        require(run['id']==49892022618 and run['run_attempt']==1 and run['status']=='completed' and run['conclusion']=='success' and run['head_sha']==RUNNER,'official actual run identity/terminal')
        require(len(jobs)==1 and jobs[0]['id']==153755302592 and jobs[0]['run_id']==run['id'] and jobs[0]['status']=='completed' and jobs[0]['conclusion']=='success','official actual job identity/terminal')
        require(len(jobs[0]['steps'])==11 and all(s['status']=='completed' and s['conclusion']=='success' for s in jobs[0]['steps']),'all eleven actual job steps')
        require(len(artifacts)==1 and artifacts[0]['id']==17045563544 and artifacts[0]['size_in_bytes']==len(archive) and artifacts[0]['digest']=='sha256:'+ZIP_PIN['sha256'] and artifacts[0]['workflow_run']['id']==run['id'] and artifacts[0]['workflow_run']['head_sha']==RUNNER,'official actual artifact metadata')
        with zipfile.ZipFile(INPUT/'ORIGINALS.zip') as z:
            infos=z.infolist();require(len(infos)==107 and len({i.filename for i in infos})==107,'complete ZIP inventory')
            for info in infos:
                require(not info.is_dir() and not info.filename.startswith('/') and all(x not in ('','.','..') for x in info.filename.split('/')),'ZIP path')
                mode=info.external_attr>>16;require(stat.S_ISREG(mode) and stat.S_IMODE(mode) in (0o600,0o644),'ZIP mode')
                raw=z.read(info);require(len(raw)==info.file_size and binascii.crc32(raw)&0xffffffff==info.CRC,'ZIP CRC/length')
                files[info.filename]=raw;members.append({'path':info.filename,**pin(raw),'archive_mode':mode,'compressed_bytes':info.compress_size,'crc32':info.CRC})
        require(sum(map(len,files.values()))==28640782,'complete expanded bytes')
        observer=data(HERE/'bound/observe_native_prepare.py');check_pin(observer,OBSERVER_PIN)
        require(files['DRIVER.py']==files['runner/observe_native_prepare.py']==observer,'actual entire observer')
        require(assignment(observer,'HEAD')==HEAD and assignment(observer,'TREE')==BEFORE_TREE and assignment(observer,'SOURCE_COUNT')==11481 and assignment(observer,'SOURCE_BYTES')==728074578 and assignment(observer,'EXPECTED_CALL_LABELS')==LABELS,'actual source/normal labels binding')
        outer=json.loads(files['RESULT.json']);prep=json.loads(files['preparation/report.json'])
        require(outer['status']=='PASS' and outer['source_head']==HEAD and outer['before_source_tree']==BEFORE_TREE and outer['prepared_tree']==AFTER_TREE and outer['postflight_errors']==[] and outer['limits']==LIMITS and outer['wall_seconds']<600,'original normal terminal/source/budget')
        true_fields=('all_captured_inputs_attempted','all_changes_within_original_native_prepare_outputs','authority_unchanged','head_index_unchanged','inner_preparation_passed','native_contract_generated','native_preparation_attempted','preseed_readback_not_a_new_qualification','preseed_unchanged','prior_preseed_execution_reused','retained_preseed_original_pass_verified','runner_unchanged','source_modified')
        false_fields=('fresh_preseed_attempted','fresh_preseed_passed','old_physical_identity_reused','prior_qualification_transferred','source_control_tests_reexecuted','whole_cold_qualified','whole_native_delivery_qualified')
        require(all(outer[k] is True for k in true_fields) and all(outer[k] is False for k in false_fields),'original exact scope')
        require(all(outer[k]==prep[k]==v for k,v in PROFILES.items()),'explicit exact profiles')
        require(len(outer['calls'])==1 and outer['normal_preparation_calls']==11 and outer['native_source_count']==1920,'one outer/eleven normal calls')
        call=outer['calls'][0]
        require(call['returncode']==0 and call['timed_out'] is False and all(call[k] is True for k in ('leader_reaped','process_group_absent','echild')) and call['waitpid'] is None and call['wall_seconds']<600,'original 600+3+3 owner')
        require(call['argv'][1:4]==['-B','-m','tools.hia_native_budgeted_core_pipeline_native_prepare'] and call['argv'][call['argv'].index('--base')+1]==HEAD,'actual normal module invocation')
        for n in ('stdout','stderr'):check_pin(files[n],call[n])
        require(files['stderr']==b'','outer empty stderr')
        marker=b'    begin, timed = time.monotonic(), False\n';require(observer.count(marker)==1,'one original owner')
        check_pin(observer[observer.index(marker):observer.index(marker)+1347],outer['original_preparation_owner'])
        require(outer['original_preparation_owner']==assignment(observer,'PREPARATION_OWNER_PIN'),'owner source binding')
        terminal={k:outer[k] for k in ('status','source_head','before_source_tree','prepared_tree','native_source_count','normal_preparation_calls','wall_seconds','whole_cold_qualified')}
        require(json.dumps(terminal,sort_keys=True) in log,'complete official log terminal JSON content')
        source_rows=[];physical_maps=[]
        for label,field in (('SOURCE_BEFORE','source_before'),('SOURCE_AFTER','source_after')):
            raw=gzip.decompress(files[label+'.json.gz']);check_pin(raw,outer[field]);rows=json.loads(raw)
            require(len(rows)==11481 and [r['path'] for r in rows]==sorted({r['path'] for r in rows}) and all(set(r)=={'path','mode','git_blob','bytes','sha256'} for r in rows),'complete source map domain')
            require(outer[field]['files']==11481 and outer[field]['source_bytes']==sum(r['bytes'] for r in rows) and outer[field]['errors']==outer[field]['unknown']==[],'complete source map record')
            pr=outer[field]['physical_source'];packed=files[label+'_PHYSICAL.json.gz'];check_pin(packed,pr['compressed']);raw=gzip.decompress(packed);check_pin(raw,pr);ph=json.loads(raw)
            require(pr['files']==len(ph)==11481 and pr['fields']==['dev','ino','bytes','mtime_ns','ctime_ns','mode','nlink'] and set(ph)=={r['path'] for r in rows},'complete physical source map')
            for row in rows:
                stamp=ph[row['path']]
                require(len(stamp)==7 and all(isinstance(v,int) for v in stamp) and stamp[2]==row['bytes'] and stamp[5]==int(row['mode'],8) and stamp[6]==1,'actual regular physical source fields')
            source_rows.append(rows);physical_maps.append(ph)
        before,after=source_rows
        require(merkle(before)==BEFORE_TREE and merkle(after)==AFTER_TREE and sum(r['bytes'] for r in before)==728074578 and sum(r['bytes'] for r in after)==728075146,'both independent complete Git Merkle roots')
        bm,am=({r['path']:r for r in rows} for rows in source_rows)
        public=json.loads(data(PUBLIC));public_rows=[{'path':r['path'],'mode':r['mode'],'git_blob':r['sha'],'bytes':r['size']} for r in public['tree'] if r['type']=='blob']
        require(public['sha']==BEFORE_TREE and public['truncated'] is False and merkle(public_rows)==BEFORE_TREE and len(public_rows)==11481,'actual public source tree')
        require({r['path']:r for r in public_rows}=={r['path']:{k:r[k] for k in ('path','mode','git_blob','bytes')} for r in before},'every original public source leaf')
        changes=[{'path':a['path'],'before':b,'after':a} for b,a in zip(before,after) if a!=b]
        require(tuple(r['path'] for r in changes)==EXPECTED_CHANGED and changes==outer['changed_sources'] and len(changes)==outer['changed_source_bytes_preserved']==14,'complete exact fourteen generated changes')
        require({n for n in files if n.startswith('generated/')}=={'generated/'+n for n in EXPECTED_CHANGED},'complete generated artifact domain')
        for change in changes:
            check_pin(files['generated/'+change['path']],change['after']);require(change['before']['mode']==change['after']['mode'],'normal output mode unchanged')
        authority_raw=data(SOURCE/'docs/HIA_NATIVE_SOURCE_AUTHORITY.json');check_pin(authority_raw,bm['docs/HIA_NATIVE_SOURCE_AUTHORITY.json']);check_pin(authority_raw,outer['authority_before'])
        require(bm['docs/HIA_NATIVE_SOURCE_AUTHORITY.json']==am['docs/HIA_NATIVE_SOURCE_AUTHORITY.json'],'actual authority unchanged')
        authority=json.loads(authority_raw);names=authority['paths']
        require(set(authority)=={'schema','paths'} and len(names)==1920 and names==sorted(set(names)) and set(EXPECTED_CHANGED)<=set(names)|EXTRA_OUTPUTS,'actual complete native authority')
        allowed=set(names)|EXTRA_OUTPUTS
        require(not SAME_BYTES&allowed and outer['same_bytes_writer_domain']['paths']==sorted(SAME_BYTES) and outer['same_bytes_writer_domain']['allowed_changed_stat_fields']==['mtime_ns','ctime_ns'] and outer['same_bytes_writer_domain']['whole_current_bytes_required_unchanged'] is True and outer['same_bytes_writer_domain']['previous_1918_outer_failure_reclassified'] is False,'exact metadata-only writer domain')
        for name,expected in outer['same_bytes_writer_domain']['authors'].items():
            require({k:bm[name][k] for k in ('bytes','sha256')}==expected and bm[name]==am[name],'actual metadata writer source identity')
        physical_changes=[]
        for name in sorted(physical_maps[0]):
            b,a=physical_maps[0][name],physical_maps[1][name]
            if a!=b:
                same=name in SAME_BYTES and all(a[i]==b[i] for i in (0,1,2,5,6))
                require(name in allowed or same,'physical change outside original normal writer domain')
                physical_changes.append({'path':name,'before':b,'after':a,'declared_output_domain':name in allowed,'declared_same_bytes_write_domain':name in SAME_BYTES,'same_bytes_metadata_change_admitted':same})
        require(physical_changes==outer['source_after']['physical_source']['changes'] and outer['source_before']['physical_source']['changes']==[],'every physical change independently recomputed')
        require(len(physical_changes)==84 and all(bm[n]==am[n] for n in SAME_BYTES),'actual eighty-four normal rewrites and metadata-only bytes')
        require(outer['state_before']['status']=='' and all(outer['state_before'][k]==outer['state_after'][k] for k in ('head','head_tree','index')) and outer['state_before']['head']==HEAD and outer['state_before']['head_tree']==BEFORE_TREE,'actual source Git state')
        require(outer['state_after']['status']==''.join(' M '+n+'\n' for n in EXPECTED_CHANGED),'exact Git status changed set')
        runner=json.loads(files['RUNNER_BEFORE.json'])
        require(runner==json.loads(files['RUNNER_AFTER.json'])==outer['runner_before']==outer['runner_after'] and runner['head']==RUNNER and runner['tree']==RUNNER_TREE,'entire unchanged runner snapshots')
        runner_rows=[]
        for name,expected in runner['files'].items():
            check_pin(files['runner/'+name],expected);runner_rows.append({'path':name,'mode':expected['git_mode'],'git_blob':expected['git_blob']})
        require(len(runner_rows)==2 and merkle(runner_rows)==RUNNER_TREE,'independent actual two-file runner tree')
        original_archive=data(HERE/'originals/ORIGINALS.zip');require(files['originals/ORIGINAL.zip']==original_archive,'retained entire original ZIP unchanged')
        oldmanifest_raw=data(HERE/'originals/ARTIFACT_MANIFEST.json');require(oldmanifest_raw==files['originals/ARTIFACT_MANIFEST.json'],'retained full original manifest')
        oldmanifest=json.loads(oldmanifest_raw);check_pin(original_archive,oldmanifest['artifact'])
        require(b''.join(files['originals/ORIGINAL.zip.part%02d'%i] for i in range(4))==original_archive,'all four retained complete ZIP parts')
        oldmember={r['path']:r for r in oldmanifest['members']};require(len(oldmember)==333 and sum(r['bytes'] for r in oldmember.values())==47911927,'retained original inventory')
        previous_raw=data(HERE/'readback002/READBACK.json');require(pin(previous_raw)['git_blob']=='728645fff1874fdb8b4cfb34215ae617fb6fe42f','prior full old-data readback identity')
        previous=json.loads(previous_raw);require(previous['status']=='PASS' and previous['current_21_source_bytes_identical'] is True and previous['new_same_head_fresh_preseed_qualified'] is False,'prior complete retained input scope')
        for r in previous['preseed_source_inputs']:
            require(all(bm[r['path']][k]==am[r['path']][k]==r[k] for k in ('mode','bytes','sha256','git_blob')),'all twenty-one immutable actual source inputs')
        preseed_raw=data(HERE/'originals/PRESEED_REPORT.json');preseed=json.loads(preseed_raw);check_pin(preseed_raw,outer['retained_preseed'])
        require(outer['retained_preseed']['original_source_head']=='352d4edc034859c31fc18eb33c47b36e7d79ee65' and outer['retained_preseed']['invocations']==61 and outer['retained_preseed']['initial_roots']==7 and outer['retained_preseed']['inventory_products']==6 and outer['retained_preseed']['sources']==16,'retained preseed true original scope')
        restored=json.loads(files['RETAINED_RESTORED_BEFORE.json']);require(set(restored)==set(oldmember),'complete new restored physical inventory')
        captured_before,captured_after=outer['captured_inputs_before'],outer['captured_inputs_after'];require(set(captured_before)==set(captured_after) and len(captured_before)==361,'complete361 captured inputs')
        restored_root=outer['retained_artifact']['restored_root'];output_root=str(PurePosixPath(outer['preparation_report']['path']).parent.parent)
        categories={'source':0,'restored_original':0,'original_transport':0}
        for name,b in captured_before.items():
            a=captured_after[name];require(b['pin']==a['pin'] and b['physical_identity_required']==a['physical_identity_required'],'captured input content preserved')
            if b['physical_identity_required']:require(b['stamp']==a['stamp'],'captured required physical identity')
            for record in (b,a):
                stamp=record['stamp'];require(len(stamp)==7 and stamp[2]==record['pin']['bytes'] and stat.S_ISREG(stamp[5]) and stamp[6]==1,'captured regular physical record')
            if name.startswith(outer['source']+'/'):
                relative=name[len(outer['source'])+1:]
                require(b['pin']=={k:bm[relative][k] for k in ('bytes','sha256')}=={k:am[relative][k] for k in ('bytes','sha256')},'source captured full map pin')
                require(b['stamp']==physical_maps[0][relative] and a['stamp']==physical_maps[1][relative],'source captured complete physical map relation');categories['source']+=1
            elif name.startswith(restored_root+'/'):
                relative=name[len(restored_root)+1:];require(b==restored[relative] and b['pin']=={k:oldmember[relative][k] for k in ('bytes','sha256')},'new restored original member content/physical');categories['restored_original']+=1
            elif name.startswith(output_root+'/originals/'):
                relative=name[len(output_root)+1:];check_pin(files[relative],b['pin']);categories['original_transport']+=1
            else:raise ValueError('unbound captured input '+name)
        require(categories=={'source':22,'restored_original':333,'original_transport':6},'complete capture partition')
        require(prep['passed'] is True and prep['base_commit']==HEAD and prep['source']==outer['source'] and prep['source_count']==1920 and prep['phase_count']==60 and prep['qualification_nodes']==479890 and prep['plan_regeneration_twice_exact'] is True and prep['development_authoring'] is True,'actual eleven normal preparation result')
        require(all(prep[k] is False for k in ('whole_cold_qualified','whole_native_delivery_qualified','target_or_successor_compiler_used')),'inner qualification scope')
        check_pin(files['preparation/report.json'],outer['preparation_report']);require(tuple(c['label'] for c in prep['calls'])==LABELS,'actual eleven call order')
        normal_calls=[]
        for c in prep['calls']:
            label=c['label'];prefix='preparation/'+label;seconds=30 if label=='native-contract-producer' else 120;own=c['process_ownership']
            require(c['returncode']==0 and c['wall_elapsed_ns']<seconds*1_000_000_000 and own['preparation_completed'] is True and own['timed_out'] is False,'original call success/deadline')
            for n in ('stdout','stderr'):check_pin(files[prefix+'.'+n],c[n])
            require(files[prefix+'.stderr']==files[prefix+'.owner.json.stdout.log']==files[prefix+'.owner.json.stderr.log']==b'','original call/owner empty error streams')
            owner_raw=files[prefix+'.owner.json'];owner=json.loads(owner_raw)
            added={'preparation_completed','terminated_descendants','receipt_sha256','work_started_ns','supervisor_returncode','work_deadline_ns'}
            require(set(own)-set(owner)==added and not set(owner)-set(own) and {k:own[k] for k in owner}==owner,'complete original raw owner fields')
            require(own['receipt_sha256']==hashlib.sha256(owner_raw).hexdigest() and own['supervisor_returncode']==0 and own['terminated_descendants']==0 and own['work_deadline_ns']-own['work_started_ns']==seconds*1_000_000_000,'raw owner receipt/deadline binding')
            require(owner['qualification_seconds']==seconds and owner['cleanup_seconds']==3 and owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==0 and owner['event_overflow'] is False and owner['historical_descendant_inventory_complete'] is False and owner['exit_observed_before_deadline'] is True and owner['subreaper_enabled'] is True,'exact original owner scope')
            cleanup=owner['cleanup'];require(cleanup['attempted'] is True and cleanup['complete'] is True and cleanup['deadline_exceeded'] is False and cleanup['observed_echild'] is True and cleanup['leader_reaped'] is True and cleanup['remaining_direct_children']==cleanup['errors']==[],'actual bounded cleanup')
            request_raw=files[prefix+'.owner.json.request.json'];request=json.loads(request_raw)
            require(hashlib.sha256(request_raw).hexdigest()==owner['request_sha256'] and request['implementation_sha256']==owner['implementation_sha256'] and request['qualification_seconds']==seconds and request['cleanup_seconds']==3 and request['deadline_ns']-request['started_ns']==seconds*1_000_000_000,'actual request implementation/deadline binding')
            require(request['cwd']==outer['source'] and request['receipt_path']==output_root+'/'+prefix+'.owner.json' and request['stdout_path']==output_root+'/'+prefix+'.stdout' and request['stderr_path']==output_root+'/'+prefix+'.stderr','actual request stream/source paths')
            if label!='native-contract-producer':require(request['command']==c['argv'],'actual normal module command')
            else:
                require(c['argv']==[prep['native_producer']['path']],'actual original native producer command')
                sealed=ast.parse(request['command'][-1]);bindings=[]
                for n in sealed.body:
                    if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Tuple) and [t.id for t in n.targets[0].elts]==['path','expected_size','expected_sha','command','environment']:bindings.append(ast.literal_eval(n.value))
                require(bindings==[(output_root+'/preparation/native-contract-producer.input',len(files['preparation/native-contract-producer.input']),hashlib.sha256(files['preparation/native-contract-producer.input']).hexdigest(),c['argv'],{'PATH':''})],'complete sealed producer input relation')
            normal_calls.append({'label':label,'returncode':c['returncode'],'wall_elapsed_ns':c['wall_elapsed_ns'],'qualification_seconds':seconds,'cleanup_seconds':3,'receipt':pin(owner_raw),'request':pin(request_raw),'stdout':pin(files[prefix+'.stdout']),'stderr':pin(files[prefix+'.stderr']),'direct_child_echild':True,'historical_descendant_inventory_complete':False})
        require(prep['native_producer']==preseed['products']['hia-source-contract'],'actual immutable native producer')
        producer_relative=prep['native_producer']['path'][len(restored_root)+1:]
        require({k:oldmember[producer_relative][k] for k in ('bytes','sha256')}=={k:prep['native_producer'][k] for k in ('bytes','sha256')},'actual producer original full artifact pin')
        sm=json.loads(files['preparation/source-manifest.json']);require(sm=={n:am[n]['sha256'] for n in names} and prep['source_bytes']==sum(am[n]['bytes'] for n in names)==352547472,'all1920 actual native source digests/lengths')
        wire=b'HIASXM01'+struct.pack('<3Q',len(names),1,0)+b''.join(struct.pack('<2Q',len(n.encode('ascii')),am[n]['bytes'])+bytes.fromhex(am[n]['sha256'])+n.encode('ascii') for n in names)
        require(wire==files['preparation/source-manifest.hiasxm'],'independent complete HIASXM wire');check_pin(wire,prep['source_manifest'])
        pbefore=json.loads(files['preparation/before-source-pins.json']);pafter=json.loads(files['preparation/after-source-pins.json'])
        require(set(pbefore)==set(pafter)==set(names)|EXTRAS and len(pbefore)==1922,'full normal source pin domain')
        require(pbefore=={n:{k:bm[n][k] for k in ('bytes','sha256')} for n in pbefore} and pafter=={n:{k:am[n][k] for k in ('bytes','sha256')} for n in pafter},'every normal before/after source pin')
        require(prep['changed_sources']==[n for n in names if pbefore[n]!=pafter[n]] and prep['changed_development_artifacts']==sorted(n for n in EXTRAS if pbefore[n]!=pafter[n]),'inner complete source/development changes')
        require(sorted(set(EXPECTED_CHANGED)-set(prep['changed_sources']))==['examples/hia_bootstrap/cold_report_admit.hepta'],'explicit outer-only original gate output')
        contract_raw=files['generated/docs/HIA_SELFHOST_CORE_SUPPORT.json'];check_pin(contract_raw,outer['native_contract']);check_pin(contract_raw,prep['native_contract'])
        require(contract_raw==files['preparation/native-contract-producer.stdout'],'complete actual native contract stdout')
        contract=json.loads(contract_raw);contract_name='docs/HIA_SELFHOST_CORE_SUPPORT.json'
        require(contract['source_identity']['files']=={n:am[n]['sha256'] for n in names if n!=contract_name} and len(contract['source_identity']['files'])==1919,'all1919 actual nonself contract input digests')
        cwire=files['preparation/contract-producer-input.hiascg'];require(cwire==files['preparation/native-contract-producer.input'] and cwire[:8]==b'HIASCG01','complete sealed contract input')
        mn,dn,reserved=struct.unpack('<3Q',cwire[8:32]);require(reserved==0 and len(cwire)==32+mn+dn,'producer full packet extent')
        metadata_raw=cwire[32:32+mn];check_pin(metadata_raw,prep['metadata']);check_pin(metadata_raw,am['docs/HIA_NATIVE_SELFHOST_METADATA.json'])
        metadata=json.loads(metadata_raw);expected_contract=copy.deepcopy(metadata);require(expected_contract['source_identity']['files']=={},'original metadata empty file map')
        expected_contract['source_identity']['files']={n:am[n]['sha256'] for n in names if n!=contract_name}
        require(expected_contract==contract,'whole contract JSON exact actual metadata/current input relation')
        producer_sources={n:am[n]['sha256'] for n in names};producer_sources[contract_name]=bm[contract_name]['sha256']
        inventory=b'HIASPI01'+struct.pack('<Q',len(names))+b''.join(struct.pack('<Q',len(n.encode('ascii')))+bytes.fromhex(producer_sources[n])+n.encode('ascii') for n in names)
        require(cwire[32+mn:]==inventory,'complete actual HIASPI inventory and explicit previous-self slot')
        cold=metadata['native_cold_qualification'];require(cold['qualification_wall_limit_seconds']==180 and cold['cleanup_wall_limit_seconds']==3 and len(cold['phase_plan_catalog'])==60 and sum(r['node_count'] for r in cold['phase_plan_catalog'])==479890,'original full cold limits/catalog; not executed')
        for row in frozen:
            _,actual=read(Path(row['path']));require(actual==row,'reader fixed input changed')
        for name,raw in files.items():
            target=OUT/'members'/name;target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            with target.open('xb') as stream:stream.write(raw)
            target.chmod(0o600);require(target.read_bytes()==raw,'extracted data copy differs')
        result.update(status='PASS',original_run_id=49892022618,original_job_id=153755302592,original_artifact_id=17045563544,
            archive=ZIP_PIN,members=107,expanded_bytes=28640782,source_head=HEAD,source_files=11481,source_before_bytes=728074578,
            source_after_bytes=728075146,before_tree=BEFORE_TREE,actual_prepared_tree=AFTER_TREE,original_runner=RUNNER,
            original_runner_tree=RUNNER_TREE,source_changes=changes,normal_preparation_calls=normal_calls,actual_outer_call=call,
            outer_wall_seconds=outer['wall_seconds'],original_limits=LIMITS,full_source_physical_rewrites=len(physical_changes),
            same_bytes_metadata_only_paths=sorted(SAME_BYTES),full_captured_inputs=361,captured_input_categories=categories,
            native_source_count=1920,native_source_bytes=352547472,native_contract_inputs=1919,actual_native_contract=pin(contract_raw),
            actual_preparation_report=pin(files['preparation/report.json']),original_preseed_reused_as_immutable_input=True,
            original_preseed_source_head='352d4edc034859c31fc18eb33c47b36e7d79ee65',retained_preseed_input_sources=21,
            fresh_preseed_executed=False,same_head_fresh_preseed_qualified=False,original_normal_preparation_passed=True,
            source_may_be_frozen_from_actual_generated_bytes=True,normal_package_generated=False,
            contract_source_digest_coverage='all1919 nonself entries; complete original source map and actual generated bytes',
            readback_scope='107 complete original ZIP members plus full source Git/physical maps; unchanged source bytes represented by original observer records independently matched to public Git leaves')
        write_json(OUT/'GENERATED.json',changes);write_json(OUT/'PREPARED_SOURCE_MAP.json',after);write_json(OUT/'SOURCE_BEFORE_MAP.json',before);write_json(OUT/'NORMAL_CALLS.json',normal_calls)
    except BaseException:
        result['error']=traceback.format_exc()
    finally:
        result['elapsed_ns']=time.monotonic_ns()-started
        write_json(OUT/'FILES.json',{'frozen_inputs':frozen,'original_members':members})
        write_json(OUT/'READBACK.json',result)
        print(json.dumps({k:result[k] for k in ('status','elapsed_ns','members','expanded_bytes','native_source_count','native_contract_inputs','error') if k in result},sort_keys=True))
    raise SystemExit(0 if result['status']=='PASS' else 1)

if __name__=='__main__':main()

