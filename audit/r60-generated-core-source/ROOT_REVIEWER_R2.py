from pathlib import Path
import base64, hashlib, json, re, time, zipfile

ROOT = Path('/tmp/hia-root-recovery-a79e-r1')
ARCHIVE = Path('/tmp/hia-aef72-r2-first-generation-originals-a79e-r1/HIA_Core_1c1cc944_Cloud143_53298733090_Original.zip')
SEED = '1c1cc944b7866632a3d19a3d90a29fb22ee99a36'
CHILD = 'b2f05e9d7b03226b15c6c85ed86ac5e37a75bf0e'
TREE = '8efd0fd0c19e9783d4080e9aaf059060d8f9f315'
def pin(raw):
    return {'bytes':len(raw), 'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def read(name): return json.loads((ROOT/name).read_bytes())
def api(name): return json.loads(read(name)['api_utf8'])
def require(ok, message):
    if not ok: raise ValueError(message)
started=time.monotonic()
raw=ARCHIVE.read_bytes(); archive_pin=pin(raw)
require(archive_pin['bytes']==14746526 and archive_pin['sha256']=='057bf2cb809e2e77ef947202a3fb8b7a80477abb13192f35a3bb9e34e6a76015','original artifact identity')
manifest_raw=(ROOT/'CORE_B2F05_ORIGINALS_MANIFEST.json').read_bytes()
require(pin(manifest_raw)=={'bytes':393723,'sha256':'cae0105c1077af72eb1c4606af6f8c936f66b4060cd85ef3a493b8747cfcf53b','git_blob':'969c487c8bb8b85bfae2d352bb0304a3014736fa'},'actual Git originals manifest identity')
manifest=json.loads(manifest_raw)
inputs=read('CORE_1C_FROZEN_INPUT.json')
expected=json.loads((ARCHIVE.parent/'EXPECTED_RESULT_CONTRACT.json').read_bytes())
child=read('CORE_B2F05_CHILD_COMMIT_API.json'); tree=api('CORE_B2F05_CHILD_TREE_API.json'); before_tree=api('CORE_R2_SEED_TREE_API.json')
require(child['sha']==CHILD and child['tree']['sha']==TREE and [x['sha'] for x in child['parents']]==[SEED],'actual child commit/tree/sole parent')
require(tree['sha']==TREE and tree['truncated'] is False and before_tree['truncated'] is False,'complete actual trees')
terminal=read('CORE_B2F05_GENERATION_TERMINAL_APIS.json'); run=json.loads(terminal['run_api_utf8']); jobs=json.loads(terminal['jobs_api_utf8'])['jobs']
require(run['id']==53298733090 and run['head_sha']==SEED and run['run_attempt']==1 and run['event']=='push' and run['status']=='completed' and run['conclusion']=='success','first original generation run')
require(len(jobs)==1 and jobs[0]['id']==165059488767 and jobs[0]['status']=='completed' and jobs[0]['conclusion']=='success' and len(jobs[0]['steps'])==10 and all(s['conclusion']=='success' for s in jobs[0]['steps']),'all original job steps')
with zipfile.ZipFile(ARCHIVE) as z:
    names=z.namelist(); require(len(names)==131 and len(names)==len(set(names)) and z.testzip() is None,'complete original ZIP CRC inventory')
    records=manifest['files']; require(len(records)==manifest['original_file_count']==127 and len({r['path'] for r in records})==127,'original Git manifest domain')
    for row in records:
        b=z.read(row['path']); require(pin(b)=={k:row[k] for k in ('bytes','sha256','git_blob')},'original member identity: '+row['path'])
        pos=0
        for part in row['parts']:
            require(part['offset']==pos,'original Git part offset')
            chunk=b[pos:pos+part['bytes']]
            require(pin(chunk)=={k:part[k] for k in ('bytes','sha256','git_blob')} and pin(base64.b64encode(chunk)+b'\n')==part['encoded'],'original Git part bytes')
            pos+=len(chunk)
        require(pos==len(b),'complete original Git parts')
    require(sum(r['bytes'] for r in records)==manifest['original_bytes']==64442765,'complete original byte count')
    load=lambda name:json.loads(z.read(name))
    final=load('FINAL.json'); maintained=load('maintenance/REPORT.json'); prep=load('prepare/REPORT.json'); pub=load('git-object-publication/RESULT.json'); refresh=load('maintenance/REFRESH_REPORT.json')
    require(all(d['status']=='PASS' and not d['closure_failures'] for d in (final,maintained,prep,pub)),'original stage outcome')
    require(prep['head']==SEED and prep['tree']==before_tree['sha'] and prep['elapsed_seconds']<180 and maintained['elapsed_seconds']<1800 and final['elapsed_seconds']<2040 and pub['elapsed_seconds']<600,'original exact source and time limits')
    require(final['whole_budget_seconds']==2040 and final['cleanup_seconds']==3 and pub['metadata_budget_seconds']==600,'unchanged complete deadlines')
    require(pub['source_commit']==CHILD and pub['source_tree']==TREE and pub['seed']==SEED and pub['manifest_blob']==pin(manifest_raw)['git_blob'] and pub['refs_updated'] is False,'actual immutable publication relation')
    require(final['candidate_tree']==maintained['candidate_tree']==TREE and manifest['source_seed']==SEED and manifest['generated_source_tree']==TREE,'generated source tree relation')
    commands=maintained['commands']; require(len(commands)==22 and [c['label'] for c in commands]==expected['record_labels'],'all 22 frozen command records')
    for c in commands:
        require(type(c['returncode']) is int and c['returncode']==0 and 0<=c['elapsed_seconds']<c['budget_seconds'],'original command result/budget: '+c['label'])
        for stream in ('stdout','stderr'):
            b=z.read('maintenance/'+c['label']+'.'+stream)
            require(pin(b)=={k:c[stream][k] for k in ('bytes','sha256','git_blob')},'complete original command stream: '+c['label'])
    require(maintained['completed_stages']==143 and len(refresh['author_records'])==143 and all(type(a['returncode']) is int and a['returncode']==0 for a in refresh['author_records']),'all original authors')
    domains={}
    for key,value in inputs.items():
        if '_expected_' not in key or not key.endswith('_ids'): continue
        prefix,kind=key.split('_expected_',1); kind=kind[:-4]
        field=prefix+'_'+kind+'_natural_ids'
        if field in maintained:
            discovery_name='maintenance/'+prefix.replace('_','-')+'-'+kind+'-discovery.stdout'
            discovery_raw=z.read(discovery_name)
            discovery=json.loads(discovery_raw)
            recorded=maintained[field]
            require(pin(discovery_raw)=={k:recorded[k] for k in ('bytes','sha256','git_blob')},'complete natural discovery stream pin: '+field)
            require(discovery['ids']==value and discovery['count']==len(value),'frozen natural method domain: '+field)
            domains[field]=len(value)
    require(maintained['capacity_dag_source_group_counts']==[18,31,140] and maintained['capacity_dag_source_natural_count']==189 and maintained['migration_source_natural_count']==51,'complete added capacity and migration controls')
    full_counts={'related-full':144,'cli-source-full':28,'proof-source-full':24,'source-map-source-full':69,'json-spans-source-full':11,'migration-source-full':51,'capacity-build-source-full':18,'capacity-contract-source-full':31,'dag-replay-source-full':140}
    for label,count in full_counts.items():
        b=z.read('maintenance/'+label+'.stderr')
        found=[int(n) for n in re.findall(rb'(?m)^Ran ([0-9]+) tests? in ',b)]
        require(found==[count] and re.search(rb'(?m)^OK\s*$',b) and not re.search(rb'(?m)^(FAILED|ERROR|FAIL):|skipped=',b),'full original test output: '+label)
    for stage in ('prepare','maintenance'):
        owner=load(stage+'/owner.json'); cleanup=owner['cleanup']
        require(owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==0 and owner['timed_out'] is False and owner['exit_observed_before_deadline'] is True and owner['cleanup_seconds']==3,'original owner result: '+stage)
        require(cleanup['complete'] is True and cleanup['deadline_exceeded'] is False and cleanup['leader_reaped'] is True and cleanup['observed_echild'] is True and not cleanup['remaining_direct_children'] and not cleanup['errors'],'original owner cleanup: '+stage)
    for d in (final,maintained):
        require(all(d[k] is False for k in ('formal_qualified','native_execution_qualified','release_qualified','program_native_execution_qualified','program_native_module_tests_executed','capacity_dag_native_execution_qualified')),'discovery/source qualification boundary')
    require(z.read('git-object-publication/SOURCE_TOOLS_BEFORE.json')==z.read('git-object-publication/SOURCE_TOOLS_AFTER.json'),'publisher source/tool bookends')
    rows=load('maintenance/GENERATED_SOURCE_ROWS.json'); before=load('prepare/NORMAL_SOURCE_ROWS.json'); changes=load('maintenance/GENERATED_FILES.json')
    actual={e['path']:{'git_blob':e['sha'],'mode':e['mode'],'bytes':e['size']} for e in tree['tree'] if e['type']=='blob'}
    old={e['path']:{'git_blob':e['sha'],'mode':e['mode'],'bytes':e['size']} for e in before_tree['tree'] if e['type']=='blob'}
    require(len(actual)==len(old)==len(rows)==len(before)==7512 and set(actual)==set(old),'complete source leaf domain')
    for r in rows: require(actual[r['path']]=={k:r[k] for k in ('git_blob','mode','bytes')},'actual full generated tree leaf: '+r['path'])
    for r in before: require(old[r['path']]=={k:r[k] for k in ('git_blob','mode','bytes')},'actual full seed tree leaf: '+r['path'])
    changed=sorted(p for p in old if old[p]!=actual[p])
    require(changed==sorted(c['path'] for c in changes)==sorted(final['changed_outputs'])==sorted(pub['generated_paths']) and len(changed)==4,'exact four generated leaves')
    for c in changes:
        require(pin(c['before_utf8'].encode())==c['before'] and pin(c['after_utf8'].encode())==c['after'],'complete generated source bytes')
        require(old[c['path']]['git_blob']==c['before']['git_blob'] and actual[c['path']]['git_blob']==c['after']['git_blob'] and old[c['path']]['mode']==actual[c['path']]['mode']==c['mode'],'generated source before/after Git binding')
    require(sum(r['bytes'] for r in rows)==pub['source_bytes']==304058766,'complete current source bytes')
result={'schema':'hepta.root.original-core-generation-read-review.v1','status':'PASS_SOURCE_GENERATION_PUBLICATION_REVIEW','source_commit':CHILD,'source_tree':TREE,'seed':SEED,'archive':archive_pin,'original_files':127,'original_bytes':64442765,'git_tree_entries':len(tree['tree']),'source_files':7512,'source_bytes':304058766,'changed_generated_paths':changed,'author_stages':143,'command_records':22,'full_source_case_counts':full_counts,'source_cases_sum':sum(full_counts.values()),'frozen_natural_domains':domains,'original_prepare_seconds':prep['elapsed_seconds'],'original_maintenance_seconds':maintained['elapsed_seconds'],'original_whole_seconds':final['elapsed_seconds'],'original_publisher_seconds':pub['elapsed_seconds'],'root_elapsed_seconds':time.monotonic()-started,'new_project_tests':0,'new_native_execution':0,'new_formal_execution':0,'source_or_ref_mutations':0,'product_qualified':False}
(ROOT/'CORE_B2F05_ROOT_REVIEW.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(json.dumps(result,sort_keys=True))
