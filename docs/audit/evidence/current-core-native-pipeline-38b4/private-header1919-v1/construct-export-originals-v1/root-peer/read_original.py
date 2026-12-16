"""Read and cross-check one original archive; never execute product code."""
from pathlib import Path, PurePosixPath
import gzip
import hashlib
import json
import stat
import struct
import time
import traceback
import zipfile

ROOT = Path('/tmp/runtime-private-header-construct1919-result-49852873575')
OUT = Path('/tmp/hia-root-active-38b4/construct1919-peer-v1/results')
ARCHIVE_BYTES = 111495575
ARCHIVE_SHA = '4a30feab898b3b38bd45d228c84d85fc8ebd0c3c7331c533ce96219f2a29eb8a'
ARCHIVE_MEMBERS = 2051
ARCHIVE_EXPANDED_BYTES = 466899580
ARTIFACT_ID = 17027807379
CAPTURE_COUNT = 1956
TRACE_EXECVEAT_COUNT = 925
RUN_ID = 49852873575
JOB_ID = 153616697758
ATTEMPT = 1
SOURCE_COUNT = 11465
SOURCE_BYTES = 727659582
NATIVE_SOURCE_COUNT = 1919
INSTALLED_COUNT = 53
PLAN_NODES = 5049
EXPORTED_SOURCE_BYTES = 352285107
HEAD = '352d4edc034859c31fc18eb33c47b36e7d79ee65'
TREE = '6af70ab8737fd0326fb34ca4b0a5728c84902939'
RUNNER = '75677f3e5d15143928b7c5696de6fe2a05869e1d'
RUNNER_TREE = '694826de6072ea5bf8303e9ea250117fee45ab40'
SOURCE = '/home/runner/work/Hepta/Hepta/product'
EVIDENCE = '/home/runner/work/_temp/hia-private-header1919-construct-export-49852873575-1/evidence'
HEADER_NAMES = ('magic status owner_pid request_parent_pid started_ns deadline_ns timeout_seconds '
    'cleanup_budget_ns leader_pid leader_returncode deadline_expired leader_terminal_observed '
    'final_empty_scan kernel_echild source_state_error signal_number event_count event_overflow '
    'identity_count cleanup_started_ns cleanup_deadline_ns cleanup_expired leader_reaped '
    'report_time_ns final_owned_count max_owned_scan max_identities_and_events '
    'max_proc_stat_bytes format_version reserved29 reserved30 reserved31').split()

def pin(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
        git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2)+'\n').encode()

def same_pin(actual, expected):
    for key in ('bytes', 'sha256', 'git_blob'):
        if key in expected:
            assert actual[key] == expected[key], (key, actual, expected)

def tree_sha(rows):
    root = {}
    for row in rows:
        at = root
        pieces = row['path'].split('/')
        for piece in pieces[:-1]:
            at = at.setdefault(piece, {})
            assert isinstance(at, dict)
        assert pieces[-1] not in at
        at[pieces[-1]] = (row['mode'], row['git_blob'])
    def visit(node):
        entries = []
        for name, value in node.items():
            if isinstance(value, dict):
                mode, digest, key = '40000', visit(value), name.encode()+b'/'
            else:
                mode, digest = value
                key = name.encode()
            entries.append((key, mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(digest)))
        raw = b''.join(value for _, value in sorted(entries))
        return hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    return visit(root)

def decode_manifest(raw):
    assert raw[:8] == b'HIASXM01'
    count, version, reserved = struct.unpack_from('<3Q', raw, 8)
    assert (version, reserved) == (1, 0)
    at, rows = 32, {}
    for _ in range(count):
        assert at+48 <= len(raw)
        length, extent = struct.unpack_from('<2Q', raw, at)
        digest = raw[at+16:at+48]
        assert at+48+length <= len(raw)
        name = raw[at+48:at+48+length].decode('ascii')
        path = PurePosixPath(name)
        assert not path.is_absolute() and str(path) == name and '..' not in path.parts
        assert name not in rows
        rows[name] = dict(bytes=extent, sha256=digest.hex())
        at += 48+length
    assert at == len(raw) and list(rows) == sorted(rows)
    reconstructed = b'HIASXM01'+struct.pack('<3Q', count, 1, 0)
    for name, row in rows.items():
        name_bytes = name.encode('ascii')
        reconstructed += struct.pack('<2Q', len(name_bytes), row['bytes'])
        reconstructed += bytes.fromhex(row['sha256'])+name_bytes
    assert reconstructed == raw
    return rows

def decode_owner(raw):
    assert len(raw) >= 256 and raw[:8] == b'HIACOR01'
    w = struct.unpack_from('<32Q', raw)
    assert len(raw) == 256+w[16]*40+w[18]*48
    assert w[6:8] == (180, 3000000000) and w[8] >= 2
    assert w[1] == w[9] == 0 and w[11:14] == (1, 1, 1)
    assert w[10] == w[14] == w[15] == w[17] == 0
    assert w[21] == 0 and w[22] == 1 and w[24] == 0
    assert w[16] <= 16384 and w[18] <= 4096
    assert w[25:32] == (4096, 16384, 65536, 1, 0, 0, 0)
    assert w[5] == w[4]+180000000000
    assert w[4] <= w[19] <= w[5] and w[20] == w[19]+3000000000
    assert w[19] <= w[23] <= w[20]
    identities = []
    at = 256
    for _ in range(w[18]):
        values = struct.unpack_from('<6Q', raw, at)
        identities.append(dict(zip(('pid','starttime_ticks','pgrp','session','parent_pid','flags'), values)))
        at += 48
    assert len({(r['pid'],r['starttime_ticks']) for r in identities}) == len(identities)
    assert all(r['flags'] & 2 for r in identities)
    events = []
    for _ in range(w[16]):
        values = struct.unpack_from('<5Q', raw, at)
        events.append(dict(zip(('kind','monotonic_ns','pid','a','b'), values)))
        at += 40
    assert at == len(raw)
    header = dict(zip(HEADER_NAMES,w)); header['magic']='HIACOR01'
    return dict(header=header, identities=identities, events=events,
        native_nested_ns=w[19]-w[4], native_cleanup_ns=w[23]-w[19],
        scope='Original receipt decode only; no live host inspection or new execution.')

assert all(value is not None for value in (ARCHIVE_BYTES, ARCHIVE_SHA,
    ARCHIVE_MEMBERS, ARCHIVE_EXPANDED_BYTES, ARTIFACT_ID, CAPTURE_COUNT,
    TRACE_EXECVEAT_COUNT)), 'actual original artifact binding is pending; no readback executed'
OUT.mkdir(mode=0o700, exist_ok=False)
started = time.monotonic()
result = dict(schema='hepta.audit.original-construct-export-readback.v1',status='RUNNING',
    run_id=RUN_ID, job_id=JOB_ID, attempt=ATTEMPT, artifact_id=ARTIFACT_ID,
    source_head=HEAD, source_tree=TREE, runner_head=RUNNER, runner_tree=RUNNER_TREE,
    business_execution=False, source_tests_executed=False, product_code_imported=False,
    whole_cold_qualified=False, whole_native_delivery_qualified=False,
    ordinary_supplier_qualified=False, canonical_publication_qualified=False)
rows = []
try:
    archive = ROOT/'original.zip'
    raw_size = archive.stat().st_size
    sha = hashlib.sha256()
    blob = hashlib.sha1(b'blob '+str(raw_size).encode()+b'\0')
    with archive.open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024), b''):
            sha.update(chunk); blob.update(chunk)
    assert raw_size == ARCHIVE_BYTES and sha.hexdigest() == ARCHIVE_SHA
    result['archive'] = dict(bytes=raw_size,sha256=sha.hexdigest(),git_blob=blob.hexdigest())
    with zipfile.ZipFile(archive) as z:
        infos = z.infolist()
        assert len(infos) == ARCHIVE_MEMBERS and sum(i.file_size for i in infos) == ARCHIVE_EXPANDED_BYTES
        assert len({i.filename for i in infos}) == len(infos)
        for info in infos:
            name = info.filename
            path = PurePosixPath(name)
            assert str(path) == name and not path.is_absolute() and '..' not in path.parts
            assert '\\' not in name and '\x00' not in name and not info.is_dir()
            mode = info.external_attr >> 16
            assert stat.S_ISREG(mode) and not info.flag_bits & 1
            sha = hashlib.sha256(); blob = hashlib.sha1(b'blob '+str(info.file_size).encode()+b'\0')
            size = 0
            with z.open(info) as stream:
                for chunk in iter(lambda:stream.read(1024*1024),b''):
                    size += len(chunk); sha.update(chunk); blob.update(chunk)
            assert size == info.file_size
            row = dict(path=name,bytes=size,sha256=sha.hexdigest(),git_blob=blob.hexdigest(),
                mode=stat.S_IMODE(mode),archive_mode=mode,crc32=info.CRC,compressed_bytes=info.compress_size)
            rows.append(row)
            selected = (name.startswith('observation/') or
                name.startswith('inputs/preparation/') or
                name in ('inputs/public/preseed-original-report.json','inputs/preseed-locator/report.json') or
                name.startswith('build/') and (name.endswith(('.json','.receipt','.hiasxm','.trace')) or
                    name in ('build/stdout.bin','build/stderr.bin')) or
                name.startswith('export/') and not name.startswith('export/run/'))
            if selected:
                target=OUT/'members'/path
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(z.read(info))
        index = {r['path']:r for r in rows}
        complete_inventory=dict(schema='hepta.audit.original-archive-members.v1',
            run_id=RUN_ID, job_id=JOB_ID, attempt=ATTEMPT, artifact_id=ARTIFACT_ID,
            archive=result['archive'],member_count=len(rows),
            expanded_bytes=sum(r['bytes'] for r in rows),members=rows)
        (OUT/'MANIFEST.json').write_bytes(encoded(complete_inventory))
        result.update(every_zip_member_crc_and_full_sha_git_checked=True,
            member_count=len(rows),expanded_bytes=sum(r['bytes'] for r in rows))
        def raw(name): return z.read(name)
        def obj(name): return json.loads(raw(name))
        def member_pin(name, expected): same_pin(index[name],expected)
        outer = obj('observation/RESULT.json')
        result['original_outer_status']=outer.get('status')
        result['original_outer_error']=outer.get('error')
        result['original_calls_observed']=outer.get('calls',[])
        build = obj('build/qualification.json')
        exported = obj('export/qualification.json')
        prep = obj('inputs/preparation/report.json')
        assert outer['status']=='PASS' and outer['source_head']==HEAD and outer['source_tree']==TREE
        assert outer['source']==SOURCE
        for key in ('source_unchanged','source_state_unchanged','runner_unchanged','all_captured_inputs_attempted',
                    'fresh_checkout_all_blobs_modes_and_bytes_match'):
            assert outer[key] is True,key
        for key in ('whole_cold_qualified','whole_native_delivery_qualified','prior_qualification_transferred',
                    'preparation_reexecuted','preseed_reexecuted','source_modified'):
            assert outer[key] is False,key
        assert outer['changed_sources']==[] and outer['postflight_errors']==[]
        assert outer['state_before']==outer['state_after']
        assert outer['state_before']['head']==HEAD and outer['state_before']['tree']==TREE
        assert outer['state_before']['status']==''
        assert outer['runner_before']==outer['runner_after']
        runner=outer['runner_before']
        assert runner['head']==RUNNER and runner['tree']==RUNNER_TREE and len(runner['files'])==2
        assert tree_sha([dict(r,mode=oct(stat.S_IFREG|r['mode'])[2:]) for r in runner['files']])==RUNNER_TREE
        member_pin('observation/DRIVER.py',outer['driver'])
        assert index['observation/DRIVER.py']['git_blob']=='567ba123d0462361a67eef999f3a8f386d44dd4d'
        source_maps=[]
        for when in ('BEFORE','AFTER'):
            data=gzip.decompress(raw('observation/SOURCE_'+when+'.json.gz'))
            spec=outer['source_'+when.lower()]
            same_pin(pin(data),spec)
            source_maps.append(json.loads(data))
            assert spec['files']==SOURCE_COUNT and spec['source_bytes']==SOURCE_BYTES
            assert spec['errors']==[] and spec['unknown']==[]
        before,after=source_maps
        assert before==after and len(before)==SOURCE_COUNT
        assert [r['path'] for r in before]==sorted({r['path'] for r in before})
        assert sum(r['bytes'] for r in before)==SOURCE_BYTES
        for row in before:
            assert row['matches_git'] is True and row['git_blob']==row['expected_git_blob']
            assert row['mode'] in ('100644','100755')
            assert row['actual_mode']==int(row['mode'],8)&0o7777
        assert tree_sha(before)==TREE
        source_index={r['path']:r for r in before}
        physical_maps=[]
        for when in ('BEFORE','AFTER'):
            declaration=outer['source_'+when.lower()]['physical_source']
            assert set(declaration)=={'path','files','bytes','sha256','compressed','fields'}
            assert declaration['path']=='SOURCE_'+when+'_PHYSICAL.json.gz'
            assert declaration['fields']==['dev','ino','bytes','mtime_ns','ctime_ns','mode','uid','nlink']
            packed=raw('observation/'+declaration['path'])
            assert set(declaration['compressed'])=={'bytes','sha256'}
            same_pin(pin(packed),declaration['compressed'])
            data=gzip.decompress(packed)
            same_pin(pin(data),declaration)
            physical=json.loads(data)
            assert encoded(physical)==data
            assert declaration['files']==SOURCE_COUNT and set(physical)==set(source_index)
            for name,stamp in physical.items():
                assert type(stamp) is list and len(stamp)==8 and all(type(v) is int for v in stamp)
                assert stamp[2]==source_index[name]['bytes'] and stamp[-1]==1
                assert stat.S_ISREG(stamp[5]) and stat.S_IMODE(stamp[5])==source_index[name]['actual_mode']
            physical_maps.append(physical)
        assert physical_maps[0]==physical_maps[1]
        result['whole_source_physical_before_after_equal']=True
        result['whole_source_physical_count']=SOURCE_COUNT
        assert outer['captured_inputs_before']==outer['captured_inputs_after']
        captured=outer['captured_inputs_before']
        assert len(captured)==CAPTURE_COUNT
        for path,row in captured.items():
            assert len(row['physical_stamp'])==8 and all(type(x) is int for x in row['physical_stamp'])
            assert set(row)=={'bytes','sha256','git_blob','mode','physical_stamp'}
            assert row['physical_stamp'][-1]==1
            assert row['physical_stamp'][2]==row['bytes']
            assert stat.S_ISREG(row['physical_stamp'][5])
            assert stat.S_IMODE(row['physical_stamp'][5])==row['mode']
            if path.startswith(SOURCE+'/'):
                relative=path[len(SOURCE)+1:]
                same_pin(row,source_index[relative])
                assert row['physical_stamp']==physical_maps[0][relative]
            elif path.startswith(EVIDENCE+'/'):
                member_pin(path[len(EVIDENCE)+1:],row)
            elif path==SOURCE.rsplit('/',1)[0]+'/audit/observe_native_construct_export.py':
                member_pin('observation/DRIVER.py',row)
            else:
                raise AssertionError(('unaccounted captured path',path))
        assert len(outer['calls'])==2
        for row,label,limit in zip(outer['calls'],('construct','export'),(480,180)):
            assert row['label']==label and row['returncode']==0
            assert row['observer_timeout_seconds']==limit and not row.get('observer_timeout',False)
            assert all(row[k] is True for k in ('terminal','leader_terminal','process_group_terminal','observed_entry_process_terminal'))
            assert row['observer_deadline_ns']-row['observer_started_ns']==limit*1000000000
            for stream in ('stdout','stderr'):
                member_pin('observation/'+label+'.'+stream,row[stream])
            member_pin(label.replace('construct','build')+'/qualification.json',row['original_qualification'])
            resource=row['read_only_resource_observation']
            assert resource['complete'] and resource['error'] is None
            member_pin('observation/'+label+'.resources.jsonl',resource)
        for inner in (build,exported):
            assert inner['passed'] is True and inner['source_head']==HEAD and inner['source']==SOURCE
            assert inner['whole_cold_qualified'] is False and inner['whole_native_delivery_qualified'] is False
        assert build['source_count']==exported['current_source_count']==NATIVE_SOURCE_COUNT
        assert build['target_or_successor_compiler_used'] is False
        assert build['installed_count']==INSTALLED_COUNT and len(build['installed'])==INSTALLED_COUNT
        assert build['native_qualification_limit_seconds']==180 and build['native_cleanup_limit_seconds']==3
        assert build['outer_observer_limit_seconds']==360 and build['returncode']==0
        assert all(build[k] is True for k in ('terminal','leader_terminal','process_group_terminal','current_source_hashes_preserved'))
        member_pin('inputs/preparation/report.json',build['preparation'])
        member_pin('inputs/preseed-locator/report.json',build['preseed'])
        member_pin('build/qualification.json',exported['build'])
        member_pin('inputs/preparation/report.json',outer['original_preparation'])
        member_pin('inputs/public/preseed-original-report.json',outer['original_preseed'])
        assert prep['passed'] is True and prep['base_commit']==HEAD and prep['source']==SOURCE
        assert prep['changed_sources']==[] and prep['changed_development_artifacts']==[]
        assert prep['source_count']==NATIVE_SOURCE_COUNT and prep['phase_count']==60
        assert prep['private_header_profile']=='private-header-core-native-pipeline-v1'
        assert prep['core_pipeline_profile']=='current-core-native-pipeline-v1'
        assert prep['core_component_profile']=='current-budgeted-core-components-v1'
        assert prep['reference_vm_profile']=='current-guarded-word-v1'
        assert prep['ndu_construction_profile']=='current-base-ndu-v1'
        assert prep['qualification_factory_profile']=='current-word-factory-v1'
        assert prep['source_phase_recipe_profile']=='current-source-length-frame-v1'
        assert prep['plan_regeneration_twice_exact'] is True
        assert len(prep['calls'])==11 and all(c['returncode']==0 for c in prep['calls'])
        original_seed_raw=raw('inputs/public/preseed-original-report.json')
        original_seed=json.loads(original_seed_raw)
        assert encoded(original_seed)==original_seed_raw and original_seed['passed'] is True
        assert original_seed['source']==SOURCE and len(original_seed['invocations'])==61
        assert all(c['returncode']==0 for c in original_seed['invocations'])
        assert original_seed['current_root_derivations']['hia-cold-process-owner']['helper_source_head']==HEAD
        same_pin(pin(original_seed_raw),{'bytes':67557,
            'sha256':'4a275ac6fdcacaf82e516741b897c329871b276eeecf02d4869688662647794a',
            'git_blob':'ce8e81a07a9d1f0406f0addc3f20b584cb965e48'})
        same_pin(index['inputs/preparation/report.json'],{'bytes':40204,
            'sha256':'b910668455c7b2ec802364e9abfcdf83b816cb28dd2800bdcfaf81b5d597cea5',
            'git_blob':'87913e3a4474650b22a2265d3e31fb4b7648d025'})
        same_pin(index['inputs/public/normal/actions-original.zip'],{'bytes':9719587,
            'sha256':'deda38b41346a0eb7c5e73d3ac8a0954dbba267612a8aa3f46139cffb02e5dbb',
            'git_blob':'d07e538e7b7241fce2a5911678af10631e4f760f'})
        projected=obj('inputs/preseed-locator/report.json')
        restored=json.loads(encoded(projected))
        projection=outer['preseed_locator_projection']
        assert projection['classification']=='INPUT_LOCATIONS_ONLY_NOT_A_NEW_PRESEED_RESULT'
        assert projection['full_raw_inverse_exact'] is True
        assert projection['all_non_path_values_unchanged'] is True
        changes=projection['changes']
        expected_paths=[['products',n,'path'] for n in sorted(original_seed['products']) if n!='hia-source-contract']
        expected_paths += [['initial_roots',i,'path'] for i in range(7)]
        assert len(changes)==12 and [c['field'] for c in changes]==expected_paths
        for change in changes:
            target=restored
            for key in change['field'][:-1]: target=target[key]
            assert target[change['field'][-1]]==change['after']
            assert change['after'].startswith(EVIDENCE+'/inputs/')
            target[change['field'][-1]]=change['before']
        assert encoded(restored)==original_seed_raw
        same_pin(pin(original_seed_raw),projection['original'])
        same_pin(pin(raw('inputs/preseed-locator/report.json')),projection['derived'])
        checked=outer['fresh_preseed_original_checked']
        assert checked['run_id']==49846639333 and checked['job_id']==153594356112
        assert checked['native_calls']==61 and checked['current_sources']==16
        assert checked['rerun'] is False
        sources=obj('inputs/preparation/source-manifest.json')
        assert len(sources)==NATIVE_SOURCE_COUNT
        source_wire=raw('inputs/preparation/source-manifest.hiasxm')
        source_rows=decode_manifest(source_wire)
        assert len(source_rows)==NATIVE_SOURCE_COUNT and set(source_rows)==set(sources)
        assert raw('build/toolchain/source.manifest.hiasxm')==source_wire
        same_pin(pin(source_wire),prep['source_manifest'])
        same_pin(pin(source_wire),build['source_manifest'])
        same_pin(pin(source_wire),exported['manifest'])
        export_paths={n[len('export/run/source/'):] for n in index if n.startswith('export/run/source/')}
        assert export_paths==set(sources)
        for name,digest in sources.items():
            item=index['export/run/source/'+name]
            assert item['sha256']==digest==source_index[name]['sha256']
            assert item['git_blob']==source_index[name]['git_blob'] and item['bytes']==source_index[name]['bytes']
            same_pin(item,source_rows[name]);assert item['mode']==0o400
        assert sum(source_rows[n]['bytes'] for n in source_rows)==exported['source_bytes']==EXPORTED_SOURCE_BYTES
        authority=obj('export/run/source/docs/HIA_NATIVE_SOURCE_AUTHORITY.json')
        assert authority['paths']==sorted(sources) and set(authority)=={'schema','paths'}
        assert index['export/run/source/docs/HIA_NATIVE_SOURCE_AUTHORITY.json']['sha256']=='8f6c00e4c2db454dce8c5a1ecc8a1d536cdfa6689e589b97c09e53f511dd9c35'
        contract=obj('export/run/source/docs/HIA_SELFHOST_CORE_SUPPORT.json')
        contract_sources=contract['source_identity']['files']
        assert len(contract_sources)==NATIVE_SOURCE_COUNT-1
        assert contract_sources=={n:sources[n] for n in sources if n!='docs/HIA_SELFHOST_CORE_SUPPORT.json'}
        member_pin('export/run/source/docs/HIA_SELFHOST_CORE_SUPPORT.json',prep['native_contract'])
        tool_rows=decode_manifest(raw('build/toolchain/toolchain.manifest.hiasxm'))
        assert tool_rows==build['installed'] and len(tool_rows)==INSTALLED_COUNT
        plan_raw=(ROOT/'original-sources/build-plan.json').read_bytes()
        same_pin(pin(plan_raw),source_index['examples/hia_bootstrap/cold_build_plans/build-plan.json'])
        plan=json.loads(plan_raw)
        installed={r['path']:r for r in plan['publications'] if r['flags']==1}
        assert set(installed)==set(tool_rows)
        for name,expected in tool_rows.items():
            member_pin('build/toolchain/'+name,expected)
            assert index['build/toolchain/'+name]['mode']==installed[name]['mode']
        assert raw('build/stdout.bin')==raw('build/toolchain/build.receipt')
        build_wire=raw('build/stdout.bin');assert len(build_wire)==128 and build_wire[:8]==b'HIATBOK1'
        header=struct.unpack_from('<7Q',build_wire,8)
        assert header==(1,7,NATIVE_SOURCE_COUNT,INSTALLED_COUNT,len(source_wire),len(raw('build/toolchain/toolchain.manifest.hiasxm')),0)
        assert build_wire[64:96]==hashlib.sha256(source_wire).digest()
        assert build_wire[96:128]==hashlib.sha256(raw('build/toolchain/toolchain.manifest.hiasxm')).digest()
        member_pin('build/stdout.bin',build['stdout']);member_pin('build/stderr.bin',build['stderr'])
        assert not raw('build/stderr.bin')
        assert build['stdout_hex']==build_wire.hex()
        assert len(build['stages'])==len(plan['stages'])==7
        assert build['total_nodes']==sum(s['nodes'] for s in build['stages'])==PLAN_NODES
        for stage,expected in zip(build['stages'],plan['stages']):
            for key in ('id','name','nodes','plan_sha256'): assert stage[key]==expected[key]
            prefix='build/toolchain/build-evidence/s'+str(stage['id'])+'/'
            receipt=raw(prefix+'driver.receipt');journal=index[prefix+'evidence.hiaqj']
            member_pin(prefix+'driver.receipt',stage['receipt']);same_pin(journal,stage['journal'])
            assert len(receipt)==64 and receipt[:8]==b'HIAQOK01'
            assert struct.unpack_from('<3Q',receipt,8)==(stage['nodes'],expected['plan_bytes'],journal['bytes'])
            assert receipt[32:]==bytes.fromhex(journal['sha256'])
        for seed in build['bootstrap']:
            member_pin('build/bootstrap/'+seed['name'],seed)
            assert raw('build/bootstrap/'+seed['name'])==raw('inputs/bootstrap/'+seed['name'])
        assert len(build['bootstrap'])==7
        for name,info in build['packers'].items():
            member_pin('build/'+name,info['entry']);member_pin('build/'+name+'.packet',info['packet'])
            member_pin('build/toolchain/'+name,info['entry'])
        owner_raw=raw('build/toolchain/process-owner.receipt');member_pin('build/toolchain/process-owner.receipt',build['owner_receipt'])
        owner=decode_owner(owner_raw)
        assert owner['native_nested_ns']==build['native_nested_ns']
        assert owner['native_cleanup_ns']==build['native_cleanup_ns']
        same_pin((lambda p:pin(p.read_bytes()))(ROOT/'original-sources/owner-author.py'),source_index['tools/generate_hia_cold_replay_owner.py'])
        (OUT/'OWNER_DECODE.json').write_bytes(encoded(owner))
        trace=raw('build/execution.trace');member_pin('build/execution.trace',build['execution_trace'])
        text=trace.decode();execs=[line for line in text.splitlines() if ' execve(' in line]
        assert len(execs)==1 and EVIDENCE+'/build/hia-cold-build' in execs[0]
        assert all('execveat(' not in line or 'AT_EMPTY_PATH' in line or '<unfinished ...>' in line for line in text.splitlines())
        assert text.count('execveat(')==build['execveat']==TRACE_EXECVEAT_COUNT
        assert build['execve']==1 and build['no_python_or_host_compiler_descendant'] is True
        assert [r['mode'] for r in exported['cases']]==[0,1]
        dirs={''}
        for name in sources:
            parts=name.split('/');dirs.update('/'.join(parts[:i]) for i in range(1,len(parts)))
        for case in exported['cases']:
            mode=case['mode'];assert case['passed'] is True and case['returncode']==0
            receipt=raw('export/receipt-'+str(mode)+'.bin')
            wanted=b'HIASXR01'+struct.pack('<3Q',mode,NATIVE_SOURCE_COUNT,len(dirs))+hashlib.sha256(source_wire).digest()+struct.pack('<8Q',1,1,1,1,16384,4095,256,67108864)
            assert receipt==wanted and receipt.hex()==case['stdout_hex']
            member_pin('export/receipt-'+str(mode)+'.bin',case['stdout'])
            member_pin('export/stderr-'+str(mode)+'.bin',case['stderr'])
            assert not raw('export/stderr-'+str(mode)+'.bin')
        for key in ('all_exported_files_exact','no_legacy_language_files','no_compiled_images','construction_input_sources_unchanged'):
            assert exported[key] is True
        manifest=dict(schema='hepta.audit.original-archive-members.v1',run_id=RUN_ID,
            artifact_id=ARTIFACT_ID,archive=result['archive'],member_count=len(rows),
            expanded_bytes=sum(r['bytes'] for r in rows),members=rows)
        (OUT/'MANIFEST.json').write_bytes(encoded(manifest))
        result.update(status='PASS',original_outer_status=outer['status'],
            original_outer_seconds=outer['wall_seconds'],source_files=len(before),source_bytes=SOURCE_BYTES,
            source_bytes_modes_and_git_tree_before_after_equal=True,
            captured_physical_input_count=len(captured),captured_physical_before_after_equal=True,
            physical_scope='All tracked source records and separately captured inputs retain original complete physical snapshots; both full source maps and both physical maps are compared. No current-host physical identity is inferred.',
            runner_before_after_equal=True,original_calls=[dict(label=r['label'],returncode=r['returncode'],
                elapsed_ns=r['elapsed_ns'],limit_seconds=r['observer_timeout_seconds'],
                leader_terminal=r['leader_terminal'],process_group_terminal=r['process_group_terminal']) for r in outer['calls']],
            native_owner=dict(status=owner['header']['status'],deadline_expired=owner['header']['deadline_expired'],
                cleanup_expired=owner['header']['cleanup_expired'],kernel_echild=owner['header']['kernel_echild'],
                final_empty_scan=owner['header']['final_empty_scan'],leader_reaped=owner['header']['leader_reaped'],
                identities=len(owner['identities']),events=len(owner['events']),
                native_nested_ns=owner['native_nested_ns'],native_cleanup_ns=owner['native_cleanup_ns']),
            stage_count=7,stage_nodes=PLAN_NODES,installed_products=INSTALLED_COUNT,exported_sources=NATIVE_SOURCE_COUNT,
            exported_bytes=EXPORTED_SOURCE_BYTES,export_modes=[0,1],native_contract_sources=NATIVE_SOURCE_COUNT-1,
            member_count=len(rows),expanded_bytes=sum(r['bytes'] for r in rows),
            every_zip_member_crc_and_full_sha_git_checked=True,
            source_manifest_binary_and_json_and_all_exported_bytes_equal=True,
            authority_and_native_contract_full_source_map_equal=True,
            independent_owner_decode_author=source_index['tools/generate_hia_cold_replay_owner.py'],
            originals={n:{k:index[n][k] for k in ('bytes','sha256','git_blob')} for n in (
                'observation/RESULT.json','build/qualification.json','export/qualification.json',
                'inputs/preparation/report.json','inputs/public/preseed-original-report.json',
                'build/toolchain/process-owner.receipt','build/execution.trace',
                'observation/SOURCE_BEFORE.json.gz','observation/SOURCE_AFTER.json.gz')})
except BaseException:
    result['status']='FAIL';result['error']=traceback.format_exc()
    result['original_failure_preserved']=result.get('original_outer_status')=='FAIL'
finally:
    result['reader_seconds']=time.monotonic()-started
    (OUT/'RESULT.json').write_bytes(encoded(result))
    print(json.dumps(result,sort_keys=True,indent=2))
raise SystemExit(0 if result['status']=='PASS' else 1)
