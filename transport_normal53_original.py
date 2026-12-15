"""Unbound original 61/11 artifact data transport; no product execution or refs."""
import base64
import contextlib
import os
import sys
import urllib.parse
import urllib.request

INPUTS_PIN = {'bytes': 1262, 'sha256': '2db15a3be0611eb5b114a8d8d9b7975b614d0b036ed3bd0a9d83b4f5232ff34f', 'git_blob': 'd7e4b95b637a4dd59c33313eae3eac75a61a8fe4'}
REPOSITORY = 'TrillionniumFoundation/Hepta'
PART_MAX_BYTES = 6 << 20
GIT_BLOB_MAX_BYTES = 32 << 20
READER_TEMPLATE_PIN = {
    'bytes': 18671,
    'sha256': 'd46a79149ae530ea0f009029d09987e19cc36d69e3e67a7bff67902653048c3e',
    'git_blob': '5774699d65c4599bb428e6195e5029bdd229ff24',
}
DATA_TOKEN = None

# BEGIN PINNED ORIGINAL READER
"""Read original fresh-preseed/normal artifact bytes; execute no product."""
from pathlib import Path, PurePosixPath
import argparse, ast, binascii, gzip, hashlib, io, json, stat, struct, traceback, zipfile

RUN = None
JOB = None
HEAD = None
TREE = None
RUNNER = None
RUNNER_TREE = None
OBSERVER_SHA = None
OBSERVER_BLOB = None
OBSERVER_BYTES = None
COUNT, TOTAL = None, None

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

def read_original_main():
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

# END PINNED ORIGINAL READER


def require(condition, message):
    if not condition:
        raise ValueError(message)


def blob(raw):
    return pin(raw)['git_blob']


def unique_pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, 'duplicate JSON key')
        result[key] = value
    return result


def document(raw):
    return json.loads(raw, object_pairs_hook=unique_pairs)


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode('utf-8')


def safe_name(name):
    require(type(name) is str and bool(name) and '\\' not in name, 'invalid relative file name')
    path = PurePosixPath(name)
    require(not path.is_absolute() and path.as_posix() == name and
            all(part not in ('', '.', '..') for part in name.split('/')), 'unsafe relative file name')
    return name


def stamp(value):
    return (value.st_dev, value.st_ino, value.st_mode, value.st_nlink,
            value.st_size, value.st_mtime_ns, value.st_ctime_ns)


def ordinary(path):
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1, 'not a private ordinary file')
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), 'rb') as stream:
        require(stamp(os.fstat(stream.fileno())) == stamp(before), 'file identity changed before read')
        raw = stream.read(before.st_size + 1)
        require(stamp(os.fstat(stream.fileno())) == stamp(before), 'file identity changed during read')
    require(len(raw) == before.st_size and stamp(path.lstat()) == stamp(before), 'file changed after read')
    return raw, {'stat': list(stamp(before)), **pin(raw)}


def save_raw(root, name, raw):
    target = root / safe_name(name)
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with target.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    target.chmod(0o400)
    reread, identity = ordinary(target)
    require(reread == raw, 'local original readback differs')
    return identity


def error_row(stage, exc):
    # No remote exception text: it can contain a temporary signed download URL.
    return {'stage': stage, 'exception_type': type(exc).__name__}


def sha(value, count):
    return type(value) is str and len(value) == count and all(c in '0123456789abcdef' for c in value)


def validate_inputs(value, source_raw):
    require(type(value) is dict and set(value) == {
        'schema', 'repository', 'original', 'artifact', 'reader_template', 'transport'}, 'input schema differs')
    require(value['schema'] == 'hepta.audit.normal53-original-transport-inputs.v1' and
            value['repository'] == REPOSITORY, 'fixed repository or schema differs')
    require(value['reader_template'] == READER_TEMPLATE_PIN, 'original reader pin differs')
    require(value['transport'] == {'part_max_bytes': PART_MAX_BYTES,
            'blob_max_bytes': GIT_BLOB_MAX_BYTES, 'archive_minimum_parts': 2}, 'transport policy differs')
    original = value['original']
    require(type(original) is dict and set(original) == {
        'run_id', 'job_id', 'run_attempt', 'runner_head', 'runner_tree', 'source', 'observer'},
        'original binding fields differ')
    require(all(type(original[k]) is int and original[k] > 0 for k in ('run_id', 'job_id')) and
            type(original['run_attempt']) is int and original['run_attempt'] == 1, 'original identity unbound')
    require(sha(original['runner_head'], 40) and sha(original['runner_tree'], 40), 'runner identity unbound')
    source = original['source']
    require(type(source) is dict and set(source) == {'head', 'tree', 'files', 'bytes'} and
            sha(source['head'], 40) and sha(source['tree'], 40) and
            all(type(source[k]) is int and source[k] > 0 for k in ('files', 'bytes')), 'source identity unbound')
    observer = original['observer']
    require(type(observer) is dict and set(observer) == {'bytes', 'sha256', 'git_blob'} and
            type(observer['bytes']) is int and observer['bytes'] > 0 and
            sha(observer['sha256'], 64) and sha(observer['git_blob'], 40), 'observer identity unbound')
    artifact = value['artifact']
    require(type(artifact) is dict and set(artifact) == {'id', 'name', 'bytes', 'sha256', 'git_blob'} and
            type(artifact['id']) is int and artifact['id'] > 0 and type(artifact['name']) is str and
            bool(artifact['name']) and type(artifact['bytes']) is int and artifact['bytes'] >= 22 and
            sha(artifact['sha256'], 64) and (artifact['git_blob'] is None or sha(artifact['git_blob'], 40)),
            'artifact identity unbound')
    begin = b'# BEGIN PINNED ORIGINAL READER\n'
    end = b'# END PINNED ORIGINAL READER\n'
    require(source_raw.count(begin) == source_raw.count(end) == 1, 'reader delimiters differ')
    embedded = source_raw.split(begin, 1)[1].split(end, 1)[0]
    require(embedded.count(b'def read_original_main():') == 1, 'original reader entry differs')
    restored = embedded.replace(b'def read_original_main():', b'def main():', 1)
    restored += b"if __name__ == '__main__':\n    main()\n"
    require(pin(restored) == READER_TEMPLATE_PIN, 'embedded original reader inverse differs')
    require(sys.flags.isolated == 1 and sys.flags.no_site == 1 and sys.flags.dont_write_bytecode == 1 and
            sys.flags.optimize == 0, 'use the fixed isolated nonoptimized Python entry')


def api_json(path):
    require(type(path) is str and path.startswith('/') and not path.startswith('//') and
            '#' not in path, 'invalid fixed API path')
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, request, fp, code, msg, headers, newurl):
            raise ValueError('metadata redirect refused')
    headers = {'User-Agent': 'Hepta-fixed-original-data-reader', 'Accept': 'application/vnd.github+json',
               'X-GitHub-Api-Version': '2022-11-28', 'Authorization': 'Bearer ' + DATA_TOKEN}
    request = urllib.request.Request('https://api.github.com/repos/' + REPOSITORY + path, headers=headers)
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=60) as response:
            raw = response.read((2 << 20) + 1)
        require(len(raw) <= 2 << 20, 'metadata response exceeds bound')
        return raw, document(raw)
    except Exception:
        raise ValueError('fixed original metadata fetch failed') from None
    finally:
        request.remove_header('Authorization')
        headers.clear()


def fetch_original(binding, capture):
    original, artifact = binding['original'], binding['artifact']
    prefix = '/actions/runs/' + str(original['run_id']) + '/attempts/1'
    raw, run = api_json(prefix)
    capture('metadata/run.json', raw)
    require(run['id'] == original['run_id'] and run['run_attempt'] == 1 and
            run['head_sha'] == original['runner_head'] and run['status'] == 'completed' and
            run['repository']['full_name'] == REPOSITORY, 'original run identity or terminal differs')
    raw, jobs = api_json(prefix + '/jobs?per_page=100')
    capture('metadata/jobs.json', raw)
    require(jobs['total_count'] == len(jobs['jobs']) <= 100, 'original attempt jobs are incomplete')
    matches = [row for row in jobs['jobs'] if row['id'] == original['job_id']]
    require(len(matches) == 1, 'bound job absent from original attempt')
    job = matches[0]
    require(job['run_id'] == original['run_id'] and job['head_sha'] == original['runner_head'] and
            job['status'] == 'completed', 'original job identity or terminal differs')
    raw, metadata = api_json('/actions/artifacts/' + str(artifact['id']))
    capture('metadata/artifact.json', raw)
    require(metadata['id'] == artifact['id'] and metadata['name'] == artifact['name'] and
            metadata['size_in_bytes'] == artifact['bytes'] and metadata['expired'] is False and
            metadata['workflow_run']['id'] == original['run_id'] and
            metadata['workflow_run']['head_sha'] == original['runner_head'], 'artifact metadata differs')
    if metadata.get('digest') is not None:
        require(metadata['digest'] == 'sha256:' + artifact['sha256'], 'artifact advertised digest differs')
    for role, head, tree in (
            ('source', original['source']['head'], original['source']['tree']),
            ('runner', original['runner_head'], original['runner_tree'])):
        raw, commit = api_json('/git/commits/' + head)
        capture('metadata/' + role + '-commit.json', raw)
        require(commit['sha'] == head and commit['tree']['sha'] == tree, 'bound commit tree differs')
    class ArtifactRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, request, fp, code, msg, headers, newurl):
            parsed = urllib.parse.urlsplit(newurl)
            require(parsed.scheme == 'https' and parsed.hostname and
                    parsed.username is None and parsed.password is None, 'artifact redirect is not HTTPS')
            redirected = super().redirect_request(request, fp, code, msg, headers, newurl)
            if redirected is not None:
                redirected.remove_header('Authorization')
            return redirected
    headers = {'User-Agent': 'Hepta-fixed-original-data-reader', 'Accept': 'application/vnd.github+json',
               'Authorization': 'Bearer ' + DATA_TOKEN}
    request = urllib.request.Request('https://api.github.com/repos/' + REPOSITORY +
        '/actions/artifacts/' + str(artifact['id']) + '/zip', headers=headers)
    try:
        with urllib.request.build_opener(ArtifactRedirect()).open(request, timeout=60) as response:
            raw = response.read(artifact['bytes'] + 1)
    except Exception:
        raise ValueError('fixed original artifact download failed') from None
    finally:
        request.remove_header('Authorization')
        headers.clear()
    capture('original/actions-original.zip', raw)
    actual = pin(raw)
    require(all(actual[key] == artifact[key] for key in ('bytes', 'sha256')) and
            (artifact['git_blob'] is None or actual['git_blob'] == artifact['git_blob']),
            'complete original artifact identity differs')
    return raw, {'run_conclusion': run['conclusion'], 'job_conclusion': job['conclusion'],
                 'run_id': original['run_id'], 'job_id': original['job_id'], 'run_attempt': 1}


def invoke_original_reader(binding, archive_path, output, capture):
    global RUN, JOB, HEAD, TREE, RUNNER, RUNNER_TREE, OBSERVER_SHA, OBSERVER_BLOB, OBSERVER_BYTES, COUNT, TOTAL
    original, artifact = binding['original'], binding['artifact']
    RUN, JOB = original['run_id'], original['job_id']
    HEAD, TREE = original['source']['head'], original['source']['tree']
    COUNT, TOTAL = original['source']['files'], original['source']['bytes']
    RUNNER, RUNNER_TREE = original['runner_head'], original['runner_tree']
    OBSERVER_SHA, OBSERVER_BLOB, OBSERVER_BYTES = (
        original['observer']['sha256'], original['observer']['git_blob'], original['observer']['bytes'])
    previous = sys.argv
    stdout = io.StringIO()
    call = {'called': True, 'returned': False, 'reader_status': None, 'exception_type': None}
    try:
        sys.argv = ['read_normal53_original.py', '--archive', str(archive_path),
            '--artifact-id', str(artifact['id']), '--bytes', str(artifact['bytes']),
            '--sha256', artifact['sha256'], '--output', str(output)]
        with contextlib.redirect_stdout(stdout):
            read_original_main()
        call['returned'] = True
    except BaseException as exc:
        call['exception_type'] = type(exc).__name__
        capture('reader-exception.txt', traceback.format_exc().encode('utf-8'))
    finally:
        sys.argv = previous
        capture('reader-stdout.txt', stdout.getvalue().encode('utf-8'))
    try:
        raw, identity = ordinary(output / 'READBACK.json')
        result = document(raw)
        call.update(reader_status=result['status'], result=identity,
            prepared_source_freeze_permitted=result.get('prepared_source_freeze_permitted', False))
        require(result['run_id'] == RUN and result['job_id'] == JOB and result['source_head'] == HEAD and
                result['source_tree'] == TREE and result['runner_head'] == RUNNER, 'reader report identity differs')
    except Exception as exc:
        call['result_read_error'] = error_row('original-reader-result', exc)
    return call


def publish_complete(name, raw, force_parts=False):
    row = {'path': safe_name(name), **pin(raw), 'complete_public_readback': False}
    if (not force_parts and len(raw) <= GIT_BLOB_MAX_BYTES) or len(raw) < 2:
        try:
            row['public'] = publish_blob(raw)
            row['complete_public_readback'] = True
        except Exception as exc:
            row['error'] = error_row('publish-file', exc)
        if force_parts:
            row['received_short_body_not_zip'] = True
            row['legacy_construct_exactly_two_parts_compatible'] = False
        return row
    width = min(PART_MAX_BYTES, (len(raw) + 1) // 2) if force_parts else PART_MAX_BYTES
    require(width > 0, 'cannot split empty input')
    row['parts'] = []
    for index, offset in enumerate(range(0, len(raw), width)):
        part = raw[offset:offset + width]
        item = {'index': index, 'offset': offset,
                'suggested_repository_path': name + '.part%04d.bin' % index, **pin(part)}
        try:
            item['public'] = publish_blob(part)
            item['complete_public_readback'] = True
        except Exception as exc:
            item['complete_public_readback'] = False
            item['error'] = error_row('publish-part', exc)
        row['parts'].append(item)
    row['complete_public_readback'] = all(x['complete_public_readback'] for x in row['parts'])
    row['ordered_parts_cover_all_bytes'] = sum(x['bytes'] for x in row['parts']) == len(raw)
    if force_parts:
        row['legacy_construct_exactly_two_parts_compatible'] = len(row['parts']) == 2
        row['legacy_construct_not_modified'] = True
    return row


def inventory(root):
    files, errors = [], []
    def onerror(exc):
        errors.append(error_row('inventory-walk', exc))
    for directory, dirs, names in os.walk(root, followlinks=False, onerror=onerror):
        accepted = []
        for name in sorted(dirs):
            path = Path(directory) / name
            try:
                require(stat.S_ISDIR(path.lstat().st_mode), 'nonordinary directory')
                accepted.append(name)
            except Exception as exc:
                errors.append({'path': path.relative_to(root).as_posix(), **error_row('inventory-directory', exc)})
        dirs[:] = accepted
        for name in sorted(names):
            path = Path(directory) / name
            relative = path.relative_to(root).as_posix()
            try:
                safe_name(relative)
                require(stat.S_ISREG(path.lstat().st_mode), 'nonordinary inventory file')
                files.append(relative)
            except Exception as exc:
                errors.append({'path': relative, **error_row('inventory-file', exc)})
    return sorted(files), errors


def publish_blob(raw):
    """Fixed raw-data transport. Never create commits, refs, subprocesses or native execution."""
    require(isinstance(DATA_TOKEN, str) and bool(DATA_TOKEN), "fixed-data token unavailable")
    require(0 <= len(raw) <= 32 << 20, "fixed-data blob exceeds transport bound")
    expected = blob(raw)
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, request, fp, code, msg, headers, newurl):
            raise ValueError("Git blob API redirect refused")
    opener = urllib.request.build_opener(NoRedirect())
    headers = {"User-Agent": "Hepta-fixed-data-transport", "Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28", "Authorization": "Bearer " + DATA_TOKEN}
    request = urllib.request.Request(
        "https://api.github.com/repos/TrillionniumFoundation/Hepta/git/blobs",
        data=json.dumps({"content": base64.b64encode(raw).decode("ascii"), "encoding": "base64"}).encode(),
        headers={**headers, "Content-Type": "application/json"}, method="POST")
    try:
        with opener.open(request, timeout=60) as response:
            response_raw = response.read(65537)
        require(len(response_raw) <= 65536 and document(response_raw)["sha"] == expected,
                "Git blob response identity differs")
        read_request = urllib.request.Request(
            "https://api.github.com/repos/TrillionniumFoundation/Hepta/git/blobs/" + expected,
            headers=headers)
        with opener.open(read_request, timeout=60) as response:
            read_raw = response.read((len(raw) * 2) + (1 << 20) + 1)
        require(len(read_raw) <= (len(raw) * 2) + (1 << 20), "Git blob readback exceeds bound")
        value = document(read_raw)
        require(value["sha"] == expected and value["size"] == len(raw) and value["encoding"] == "base64",
                "Git blob readback metadata differs")
        encoded = "".join(value["content"].split())
        actual = base64.b64decode(encoded, validate=True)
        require(base64.b64encode(actual).decode("ascii") == encoded and actual == raw,
                "Git blob full raw data readback differs")
    except Exception:
        raise ValueError("fixed Git blob transport or complete readback failed") from None
    finally:
        request.remove_header("Authorization")
        headers.clear()
    return {**pin(raw), "git_blob": expected, "complete_git_readback": True}


def transport_main():
    global DATA_TOKEN
    require(INPUTS_PIN is not None, 'UNBOUND: no original artifact transport is authorized')
    require(type(INPUTS_PIN) is dict and set(INPUTS_PIN) == {'bytes', 'sha256', 'git_blob'}, 'input pin malformed')
    here = Path(__file__).resolve().parent
    input_raw, input_identity = ordinary(here / 'INPUTS.json')
    require(pin(input_raw) == INPUTS_PIN, 'complete INPUTS pin differs')
    source_raw, source_identity = ordinary(Path(__file__).resolve())
    binding = document(input_raw)
    validate_inputs(binding, source_raw)
    output_name = os.environ.get('HIA_PRESEED_DATA_OUT')
    require(type(output_name) is str and bool(output_name), 'private output directory missing')
    output = Path(output_name)
    require(output.is_absolute() and output == output.resolve() and not output.is_relative_to(here),
            'private output must be canonical and outside the reader directory')
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    DATA_TOKEN = os.environ.pop('HIA_DATA_TOKEN', None)
    require(type(DATA_TOKEN) is str and bool(DATA_TOKEN), 'fixed data token unavailable')
    captured, local_errors, files = {}, [], []
    report = {'schema': 'hepta.audit.normal53-original-transport.v1', 'status': 'READING',
        'binding': binding, 'inputs': input_identity, 'reader': source_identity,
        'native_executed': False, 'source_tests_reexecuted': False, 'project_imported': False,
        'subprocesses_started': False, 'commits_created': False, 'refs_changed': False,
        'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
        'artifact': None, 'original_terminal': None, 'original_reader': {'called': False}, 'files': files,
        'local_errors': local_errors, 'processing_error': None}
    def capture(name, raw):
        safe_name(name)
        require(name not in captured, 'duplicate captured output')
        captured[name] = raw
        try:
            save_raw(output, name, raw)
        except Exception as exc:
            local_errors.append({'path': name, **error_row('local-save', exc)})
    try:
        capture('inputs/INPUTS.json', input_raw)
        capture('inputs/transport_normal53_original.py', source_raw)
        raw, metadata = fetch_original(binding, capture)
        report['original_terminal'] = metadata
        report['artifact'] = publish_complete('original/actions-original.zip', raw, force_parts=True)
        report['artifact']['bound_original_identity_verified'] = True
        capture('ARTIFACT_PARTS.json', encoded({
            'schema': 'hepta.audit.normal53-original-artifact-parts.v1',
            'run_id': binding['original']['run_id'], 'job_id': binding['original']['job_id'],
            'run_attempt': 1, 'artifact_id': binding['artifact']['id'],
            'part_max_bytes': PART_MAX_BYTES, 'artifact': report['artifact'],
            'commits_created': False, 'refs_changed': False}))
        archive_path = output / 'original/actions-original.zip'
        local_raw, identity = ordinary(archive_path)
        require(local_raw == raw, 'local artifact differs before reader')
        del local_raw
        report['local_artifact'] = identity
        report['original_reader'] = invoke_original_reader(binding, archive_path, output / 'reader-output', capture)
    except BaseException as exc:
        report['processing_error'] = error_row('fixed-original-data-readback', exc)
    finally:
        try:
            if report['artifact'] is None and 'original/actions-original.zip' in captured:
                received = captured['original/actions-original.zip']
                report['artifact'] = publish_complete('original/actions-original.zip', received, force_parts=True)
                expected, actual = binding['artifact'], pin(received)
                verified = all(actual[key] == expected[key] for key in ('bytes', 'sha256')) and \
                    (expected['git_blob'] is None or actual['git_blob'] == expected['git_blob'])
                report['artifact']['bound_original_identity_verified'] = verified
                report['artifact']['received_bytes_may_be_incomplete'] = not verified
                if 'ARTIFACT_PARTS.json' not in captured:
                    capture('ARTIFACT_PARTS.json', encoded({
                        'schema': 'hepta.audit.normal53-original-artifact-parts.v1',
                        'run_id': binding['original']['run_id'], 'job_id': binding['original']['job_id'],
                        'run_attempt': 1, 'artifact_id': binding['artifact']['id'],
                        'part_max_bytes': PART_MAX_BYTES, 'artifact': report['artifact'],
                        'commits_created': False, 'refs_changed': False}))
            try:
                after_inputs, after_inputs_identity = ordinary(here / 'INPUTS.json')
                after_source, after_source_identity = ordinary(Path(__file__).resolve())
                require(after_inputs == input_raw and after_source == source_raw and
                        after_inputs_identity == input_identity and after_source_identity == source_identity,
                        'transport source or binding changed')
                report['transport_source_and_inputs_unchanged'] = True
            except Exception as exc:
                report['transport_source_and_inputs_unchanged'] = False
                local_errors.append(error_row('transport-source-postflight', exc))
            names, errors = inventory(output)
            expected_members = {}
            pinned_archive = None
            if report['artifact'] is not None and report['artifact']['bound_original_identity_verified']:
                try:
                    pinned_archive = zipfile.ZipFile(io.BytesIO(captured['original/actions-original.zip']))
                    infos = pinned_archive.infolist()
                    require(len({item.filename for item in infos}) == len(infos), 'duplicate original ZIP member')
                    for item in infos:
                        safe_name(item.filename)
                        require(not item.is_dir(), 'unexpected ZIP directory')
                        expected_members['reader-output/members/' + item.filename] = item.filename
                    missing = sorted(set(expected_members) - set(names))
                    require(not missing, 'reader-output original members missing')
                except Exception as exc:
                    errors.append(error_row('original-member-inventory', exc))
            report['inventory_errors'] = errors
            # Memory copies preserve already received metadata even if the local write failed.
            for name in sorted(set(names) | set(captured)):
                if name == 'original/actions-original.zip':
                    continue
                try:
                    if name in captured:
                        raw = captured[name]
                        local = None
                        try:
                            local_raw, local = ordinary(output / name)
                            require(local_raw == raw, 'local captured bytes changed')
                        except Exception as exc:
                            local_errors.append({'path': name, **error_row('captured-local-readback', exc)})
                    else:
                        raw, local = ordinary(output / name)
                    if name == 'reader-output/READBACK.json':
                        require(local == report['original_reader'].get('result'), 'reader result bytes or physical identity changed')
                    if name.startswith('reader-output/members/'):
                        require(name in expected_members and pinned_archive is not None, 'unexpected extracted original')
                        require(pinned_archive.read(expected_members[name]) == raw, 'published member differs from pinned ZIP')
                    row = publish_complete(name, raw)
                    row['local'] = local
                    if name in expected_members:
                        row['complete_original_zip_member_equality'] = True
                    files.append(row)
                except BaseException as exc:
                    files.append({'path': name, 'complete_public_readback': False, **error_row('read-or-publish', exc)})
            if pinned_archive is not None:
                pinned_archive.close()
            report['expected_original_members'] = len(expected_members)
            public_complete = bool(report['artifact'] and report['artifact']['complete_public_readback'] and \
                report['artifact']['bound_original_identity_verified']) and \
                bool(files) and all(row['complete_public_readback'] for row in files) and not errors
            reader_status = report['original_reader'].get('reader_status')
            original_success = bool(report['original_terminal']) and all(
                report['original_terminal'][key] == 'success' for key in ('run_conclusion', 'job_conclusion'))
            report['original_run_and_job_success'] = original_success
            report['complete_received_data_public_readback'] = public_complete
            report['prepared_source_freeze_permitted'] = public_complete and \
                report['processing_error'] is None and report['original_reader'].get('returned') is True and \
                reader_status == 'READBACK_PASS' and original_success and not local_errors
            if report['prepared_source_freeze_permitted']:
                report['status'] = 'READBACK_AND_TRANSPORT_PASS'
            elif public_complete and reader_status in ('READBACK_PASS', 'READBACK_PASS_ORIGINAL_FAILED') and \
                    report['original_reader'].get('returned') is True and report['processing_error'] is None and not local_errors:
                report['status'] = 'TRANSPORT_PASS_ORIGINAL_FAILED'
                report['original_failure_scope'] = 'observer' if reader_status == 'READBACK_PASS_ORIGINAL_FAILED' else 'workflow-or-job-terminal'
            else:
                report['status'] = 'INCOMPLETE_OR_REFUSED_ORIGINALS_PRESERVED'
            # A report-file save failure must not discard the in-memory report or prevent publication.
            report_raw = encoded(report)
            try:
                save_raw(output, 'TRANSPORT_RESULT.json', report_raw)
            except Exception as exc:
                report['report_local_save_error'] = error_row('result-local-save', exc)
                report_raw = encoded(report)
            final_public = publish_complete('TRANSPORT_RESULT.json', report_raw)
            receipt = {'schema': 'hepta.audit.normal53-original-transport-receipt.v1',
                'status': report['status'], 'result': final_public, 'output': str(output),
                'prepared_source_freeze_permitted': report['prepared_source_freeze_permitted'],
                'native_executed': False, 'refs_changed': False}
            try:
                save_raw(output, 'PUBLIC_RECEIPT.json', encoded(receipt))
            except Exception as exc:
                receipt['receipt_local_save_error'] = error_row('receipt-local-save', exc)
            print(json.dumps(receipt, sort_keys=True, indent=2))
        finally:
            DATA_TOKEN = None
    return 0 if report['status'] in ('READBACK_AND_TRANSPORT_PASS', 'TRANSPORT_PASS_ORIGINAL_FAILED') and \
        final_public['complete_public_readback'] else 1


if __name__ == '__main__':
    raise SystemExit(transport_main())
