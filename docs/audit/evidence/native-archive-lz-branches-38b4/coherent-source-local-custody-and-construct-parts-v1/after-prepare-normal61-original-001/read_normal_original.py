"""Read original fresh-preseed/normal artifact bytes; execute no product."""
from pathlib import Path, PurePosixPath
import argparse, ast, binascii, gzip, hashlib, io, json, stat, struct, traceback, zipfile

RUN = 49664052864
JOB = 152970173406
HEAD = '27cf72205df9af0c740f13c1f54acc078ee2b0df'
TREE = '21d6514982d9a055a45e321b7de81a98d41835b2'
RUNNER = '2bb46e57de27a865df47e6c839f31cb52b2d06f1'
RUNNER_TREE = '078101e958f8e5e9eb6bd20a5e948e6c0b438f42'
OBSERVER_SHA = 'ace6a496e07a0fc474c8a94b6fb2765a2f0dbcd6e5a070204458e035acf7182f'
OBSERVER_BLOB = 'f665e5917a66792980fd34953da0cb08631f77ba'
OBSERVER_BYTES = 52497
COUNT, TOTAL = 11344, 722051693

def pin(raw):
    return {'bytes':len(raw), 'sha256':hashlib.sha256(raw).hexdigest(),
        'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def check(raw, expected):
    actual=pin(raw)
    assert all(actual[k]==expected[k] for k in ('bytes','sha256'))
    assert 'git_blob' not in expected or actual['git_blob']==expected['git_blob']
    return actual

def dump(path, value):
    path.write_text(json.dumps(value,sort_keys=True,indent=2)+'\n')

def tree_identity(rows):
    root={}
    for row in rows:
        parts=row['path'].split('/')
        assert row['mode'] in ('100644','100755') and all(p not in ('','.','..') for p in parts)
        node=root
        for part in parts[:-1]:
            node=node.setdefault(part,{})
            assert isinstance(node,dict)
        assert parts[-1] not in node
        node[parts[-1]]=(row['mode'],row['git_blob'])
    def encode(node):
        items=[]
        for name,value in node.items():
            if isinstance(value,dict):
                items.append((name.encode()+b'/',b'40000 '+name.encode()+b'\0'+bytes.fromhex(encode(value))))
            else:
                mode,digest=value
                items.append((name.encode(),mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(digest)))
        body=b''.join(raw for _,raw in sorted(items))
        return hashlib.sha1(b'tree '+str(len(body)).encode()+b'\0'+body).hexdigest()
    return encode(root)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',type=Path,required=True)
    parser.add_argument('--artifact-id',type=int,required=True)
    parser.add_argument('--bytes',type=int,required=True)
    parser.add_argument('--sha256',required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    assert not args.output.exists()
    args.output.mkdir(mode=0o700)
    output=args.output
    result={'schema':'hepta.audit.fresh-preseed-normal-original-readback.v1',
        'status':'READING','run_id':RUN,'job_id':JOB,'run_attempt':1,
        'source_head':HEAD,'source_tree':TREE,'runner_head':RUNNER,
        'native_executed':False,'source_tests_reexecuted':False,
        'whole_cold_qualified':False,'whole_native_delivery_qualified':False,
        'scope':'Complete original artifact byte readback; no product or source code imports.'}
    try:
        raw=args.archive.read_bytes()
        artifact_pin=check(raw,{'bytes':args.bytes,'sha256':args.sha256})
        result['artifact']=artifact_pin
        members,rows={},[]
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            infos=archive.infolist()
            assert 1<=len(infos)<=20000 and len({i.filename for i in infos})==len(infos)
            assert sum(i.file_size for i in infos)<=1024*1024*1024
            for info in infos:
                name=info.filename; path=PurePosixPath(name)
                assert not info.is_dir() and not path.is_absolute() and path.as_posix()==name
                assert all(p not in ('','.','..') for p in name.split('/')) and '\\' not in name
                assert not info.flag_bits&1 and stat.S_IFMT(info.external_attr>>16) in (0,stat.S_IFREG)
                body=archive.read(info)
                assert len(body)==info.file_size and binascii.crc32(body)&0xffffffff==info.CRC
                members[name]=body
                rows.append({'path':name,**pin(body),'crc32':info.CRC,
                    'zip_external_attr':info.external_attr,'compressed_bytes':info.compress_size})
                target=output/'members'/path
                target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
                with target.open('xb') as stream:stream.write(body)
                target.chmod(0o400)
            assert archive.testzip() is None
        rows.sort(key=lambda row:row['path'])
        result.update(all_zip_members_complete=True,member_count=len(rows),
            expanded_bytes=sum(row['bytes'] for row in rows))
        check(members['DRIVER.py'],{'bytes':OBSERVER_BYTES,'sha256':OBSERVER_SHA,'git_blob':OBSERVER_BLOB})
        assert members['DRIVER.py']==members['runner/observe_native_prepare.py']
        outer=json.loads(members['RESULT.json'])
        result.update(original_outer=pin(members['RESULT.json']),original_outer_status=outer['status'],
            original_outer_error=outer.get('error'),original_postflight_errors=outer.get('postflight_errors'))
        assert outer['schema']=='hepta.audit.fresh-preseed-normal-preparation-actions.v1'
        assert outer['source_head']==HEAD and outer['before_source_tree']==TREE
        assert outer['environment']['run_id']==str(RUN) and outer['environment']['run_attempt']=='1'
        assert outer['environment']['trigger_head']==RUNNER
        assert outer['runner_before']['head']==RUNNER and outer['runner_before']['tree']==RUNNER_TREE
        for name,row in outer['runner_before']['files'].items():check(members['runner/'+name],row)
        manifest={'schema':'hepta.audit.fresh-preseed-normal-artifact-manifest.v1',
            'run_id':RUN,'job_id':JOB,'run_attempt':1,'artifact_id':args.artifact_id,
            'runner_head':RUNNER,'runner_tree':RUNNER_TREE,'source_head':HEAD,'source_tree':TREE,
            'original_source_path':outer['source'],'artifact':artifact_pin,
            'member_count':len(rows),'expanded_bytes':sum(row['bytes'] for row in rows),'members':rows}
        dump(output/'ARTIFACT_MANIFEST.json',manifest)
        if outer['status']!='PASS':
            assert outer['status']=='FAIL'
            result.update(status='READBACK_PASS_ORIGINAL_FAILED',prepared_source_freeze_permitted=False)
            return
        validate_success(members,outer,output,result)
    except BaseException:
        result.update(status='READBACK_FAIL',error=traceback.format_exc())
        raise
    finally:
        dump(output/'READBACK.json',result)
        print(json.dumps(result,sort_keys=True,indent=2))

def validate_success(members,outer,output,result):
    assert not outer['postflight_errors']
    assert all(outer[key] is True for key in ('fresh_preseed_attempted','fresh_preseed_passed',
        'native_preparation_attempted','inner_preparation_passed','preseed_source_unchanged',
        'preseed_unchanged','head_index_unchanged','authority_unchanged','runner_unchanged',
        'native_contract_generated','source_control_actual_map_matches',
        'all_changes_within_original_native_prepare_outputs','all_captured_inputs_attempted'))
    assert all(outer[key] is False for key in ('whole_cold_qualified','whole_native_delivery_qualified',
        'prior_qualification_transferred','prior_preseed_execution_reused','source_control_tests_reexecuted'))
    assert outer['limits']==dict(original_native_preseed_invocation_seconds=30,original_module_seconds=120,
        original_contract_producer_seconds=30,outer_preseed_seconds=600,outer_preparation_seconds=600,
        term_wait_seconds=3,kill_wait_seconds=3)
    assert len(outer['calls'])==2
    for call,prefix in zip(outer['calls'],('preseed-owner/','')):
        assert call['returncode']==0 and call['timed_out'] is False
        assert call['leader_reaped'] and call['process_group_absent'] and call['echild'] and call['waitpid'] is None
        for suffix in ('stdout','stderr'):check(members[prefix+suffix],call[suffix])
    assert outer['runner_before']==outer['runner_after']
    assert members['RUNNER_BEFORE.json']==members['RUNNER_AFTER.json']
    assert json.loads(members['RUNNER_BEFORE.json'])==outer['runner_before']
    captured_before, captured_after = outer['captured_inputs_before'], outer['captured_inputs_after']
    assert type(captured_before) is dict and type(captured_after) is dict
    assert set(captured_before) == set(captured_after)
    for name, expected_capture in captured_before.items():
        actual_capture = captured_after[name]
        assert set(expected_capture) == set(actual_capture) == {'pin', 'stamp', 'physical_identity_required'}
        required = expected_capture['physical_identity_required']
        assert type(required) is bool and actual_capture['physical_identity_required'] is required
        assert set(expected_capture['pin']) == set(actual_capture['pin']) == {'bytes', 'sha256'}
        assert expected_capture['pin'] == actual_capture['pin']
        if required:
            assert expected_capture['stamp'] == actual_capture['stamp'], name
    maps={}
    for label,key in (('SOURCE_BEFORE','source_before'),('PRESEED_SOURCE_AFTER','preseed_source_after'),('SOURCE_AFTER','source_after')):
        body=gzip.decompress(members[label+'.json.gz']); check(body,outer[key])
        assert outer[key]['files']==COUNT and not outer[key]['errors'] and not outer[key]['unknown']
        maps[label]=json.loads(body)
    before,after=maps['SOURCE_BEFORE'],maps['SOURCE_AFTER']
    assert before==maps['PRESEED_SOURCE_AFTER'] and len(before)==len(after)==COUNT
    assert sum(row['bytes'] for row in before)==TOTAL
    assert tree_identity(before)==TREE and tree_identity(after)==outer['prepared_tree']
    assert [row['path'] for row in before]==[row['path'] for row in after]
    physical=[]
    for label,key in (('PRESEED_PHYSICAL_BEFORE','preseed_source_physical_before'),('PRESEED_PHYSICAL_AFTER','preseed_source_physical_after')):
        body=gzip.decompress(members[label+'.json.gz']);check(body,outer[key]);physical.append(body)
        assert set(json.loads(body))==set(row['path'] for row in before)
    assert physical[0]==physical[1]
    assert all(outer['state_before'][key]==outer['state_after'][key] for key in ('head','head_tree','index'))
    assert outer['state_before']['head']==HEAD and outer['state_before']['head_tree']==TREE and outer['state_before']['status']==''
    changes=[{'path':a['path'],'before':b,'after':a} for b,a in zip(before,after) if a!=b]
    assert changes==outer['changed_sources'] and len(changes)==outer['changed_source_bytes_preserved']
    assert set(name.removeprefix('generated/') for name in members if name.startswith('generated/'))==set(row['path'] for row in changes)
    for row in changes:check(members['generated/'+row['path']],row['after'])
    constants={}
    names={'EXPECTED_SEED_CALLS','EXPECTED_SEED_SOURCES','EXPECTED_PRODUCTS','ROOT_ROWS','EXPECTED_CALL_LABELS','BOUND_INPUTS','ROOT_RECEIPT_PIN'}
    for node in ast.parse(members['DRIVER.py']).body:
        if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in names:
            constants[node.targets[0].id]=ast.literal_eval(node.value)
    assert set(constants)==names
    for name,key in (('source53','source_control'),('original-roots','root_transport')):
        check(members['inputs/'+name+'.zip'],constants['BOUND_INPUTS'][key])
    check(members['inputs/original-roots/original-roots.json'],constants['ROOT_RECEIPT_PIN'])
    receipt=json.loads(members['inputs/original-roots/original-roots.json'])
    projected=json.loads(members['inputs/root-transport-locators.json'])
    assert len(projected['bootstrap'])==len(receipt['bootstrap'])==7
    for row,prior in zip(projected['bootstrap'],receipt['bootstrap']):
        check(members['inputs/original-roots/'+row['name']],row);row['path']=prior['path']
    assert projected==receipt
    source53_commit=members['inputs/source53/SOURCE_BEFORE.commit']
    assert hashlib.sha1(b'commit '+str(len(source53_commit)).encode()+b'\0'+source53_commit).hexdigest()==HEAD
    assert source53_commit==members['inputs/source53/SOURCE_AFTER.commit']
    seed_raw=members['fresh-preseed/report.json'];seed=json.loads(seed_raw)
    check(seed_raw,outer['fresh_preseed'])
    assert seed['passed'] and seed['current_source_pins_preserved'] and seed['source']==outer['source']
    assert seed['sources']==constants['EXPECTED_SEED_SOURCES']
    assert tuple(row['label'] for row in seed['invocations'])==constants['EXPECTED_SEED_CALLS']
    assert tuple(sorted(seed['products']))==constants['EXPECTED_PRODUCTS']
    assert all(seed[key] is False for key in ('whole_cold_qualified','whole_native_delivery_qualified',
        'target_or_successor_compiler_used','historical_qualification_reused'))
    assert [{k:row[k] for k in ('name','bytes','sha256')} for row in seed['historical_bootstrap_inputs']]==constants['ROOT_ROWS']
    seed_root=PurePosixPath(outer['fresh_preseed']['path']).parent
    def seed_member(locator):
        path=PurePosixPath(locator);assert path.is_absolute() and '..' not in path.parts
        return 'fresh-preseed/'+path.relative_to(seed_root).as_posix()
    for number,call in enumerate(seed['invocations']):
        assert call['returncode']==0 and call['stderr']=={'bytes':0,'sha256':hashlib.sha256(b'').hexdigest()}
        stem='fresh-preseed/calls/%03d-%s'%(number,call['label'])
        for suffix,key in (('.stdin.bin','input'),('.stdout.bin','stdout'),('.stderr.bin','stderr')):
            check(members[stem+suffix],call[key])
        check(members[seed_member(call['executable'])],call['executable_pin'])
    for row in seed['historical_bootstrap_inputs']+seed['initial_roots']:
        check(members[seed_member(row['path'])],row)
    for name,row in seed['products'].items():
        assert seed_member(row['path'])=='fresh-preseed/products/'+name
        check(members[seed_member(row['path'])],row)
    assert seed['current_root_derivations']==outer['fresh_preseed']['current_root_derivations']
    for name in ('hia-cold-qualification-driver','hia-cold-process-owner'):
        row=next(row for row in seed['initial_roots'] if row['name']==name)
        assert seed['current_root_derivations'][name]['product']=={key:row[key] for key in ('bytes','sha256')}
    validate_preparation(members,outer,constants,seed,after)
    prepared={'parent':HEAD,'tree':outer['prepared_tree'],'files':COUNT,
        'source_bytes':sum(row['bytes'] for row in after),'changed_sources':changes,
        'complete_source_map':after,'normal_run':RUN,'normal_job':JOB}
    dump(output/'PREPARED_SOURCE.json',prepared)
    result.update(status='READBACK_PASS',prepared_source_freeze_permitted=True,
        original_preseed_calls=61,original_preparation_calls=11,
        all_original_streams_products_roots_checked=True,before_tree=TREE,
        after_tree=outer['prepared_tree'],changed_files=len(changes),
        source_files=COUNT,source_bytes_after=prepared['source_bytes'],
        current_roots=[{'name':row['name'],**pin(members[seed_member(row['path'])]),
            'original_path':row['path']} for row in seed['initial_roots']],
        source_root_physical_before_after_exact=True)

def validate_preparation(members,outer,constants,seed,after):
    preparation=json.loads(members['preparation/report.json'])
    check(members['preparation/report.json'],outer['preparation_report'])
    assert preparation['passed'] and preparation['base_commit']==HEAD and preparation['source']==outer['source']
    assert preparation['ndu_construction_profile']=='current-composition-ndu-v1'
    assert preparation['source_phase_recipe_profile']=='current-source-length-frame-v1'
    assert preparation['qualification_factory_profile']=='current-word-factory-v1'
    assert preparation['source_count']==1913 and preparation['phase_count']==60
    assert preparation['plan_regeneration_twice_exact'] and preparation['native_producer']==seed['products']['hia-source-contract']
    assert tuple(row['label'] for row in preparation['calls'])==constants['EXPECTED_CALL_LABELS']
    assert len(preparation['calls'])==11
    for call in preparation['calls']:
        owner=call['process_ownership']
        assert call['returncode']==0 and owner['preparation_completed'] and not owner['timed_out']
        assert owner['cleanup']['complete'] and owner['cleanup']['observed_echild']
        assert owner['qualification_seconds']==(30 if call['label']=='native-contract-producer' else 120)
        for suffix in ('stdout','stderr'):
            check(members['preparation/'+call['label']+'.'+suffix],call[suffix])
        if 'input' in call:
            check(members['preparation/'+call['label']+'.input'],call['input'])
        receipt_raw=members['preparation/'+call['label']+'.owner.json']
        assert hashlib.sha256(receipt_raw).hexdigest()==owner['receipt_sha256']
        receipt=json.loads(receipt_raw)
        assert all(owner[key]==value for key,value in receipt.items()
                   if key not in ('supervisor_returncode','preparation_completed','receipt_sha256','terminated_descendants'))
        request=members['preparation/'+call['label']+'.owner.json.request.json']
        assert hashlib.sha256(request).hexdigest()==owner['request_sha256']
    assert all(preparation[key] is False for key in ('whole_cold_qualified','whole_native_delivery_qualified','target_or_successor_compiler_used'))
    native_map=json.loads(members['preparation/source-manifest.json'])
    authority=json.loads(members['inputs/source53/HIA_NATIVE_SOURCE_AUTHORITY.json'])
    assert len(native_map)==1913 and set(native_map)==set(authority['paths'])
    source_after={row['path']:row for row in after}
    for name,digest in native_map.items():
        assert type(digest) is str and len(digest)==64 and source_after[name]['sha256']==digest
    binary=b'HIASXM01'+struct.pack('<3Q',1913,1,0)+b''.join(
        struct.pack('<2Q',len(name.encode('ascii')),source_after[name]['bytes'])+
        bytes.fromhex(digest)+name.encode('ascii') for name,digest in sorted(native_map.items()))
    assert binary==members['preparation/source-manifest.hiasxm']
    check(binary,preparation['source_manifest'])
    after_pins=json.loads(members['preparation/after-source-pins.json'])
    extras={'examples/hia_bootstrap/cold_build_plans/build-plan.json',
            'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json'}
    assert len(after_pins)==1915 and set(after_pins)==set(native_map)|extras
    for name,row in after_pins.items():
        assert {key:source_after[name][key] for key in ('bytes','sha256')}==row
    contract=source_after['docs/HIA_SELFHOST_CORE_SUPPORT.json']
    assert {key:contract[key] for key in ('bytes','sha256')}=={key:preparation['native_contract'][key] for key in ('bytes','sha256')}

if __name__ == '__main__':
    main()
