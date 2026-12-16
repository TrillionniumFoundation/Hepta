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

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'readback-v1'
ARCHIVE_BYTES = 115759497
ARCHIVE_SHA = '39e12baed93500a36509c5823e108701db62ca28d0206bb3bf9f6c240d88939f'
HEAD = '27cf72205df9af0c740f13c1f54acc078ee2b0df'
TREE = '21d6514982d9a055a45e321b7de81a98d41835b2'
RUNNER = 'e35fab1803977b55a50be6af0a619645847cc0c0'
RUNNER_TREE = '358d88a74d4a88b56a522cb8dcbe544f1ce988e2'
SOURCE = '/home/runner/work/Hepta/Hepta/product'
EVIDENCE = '/home/runner/work/_temp/hia-authority-entry-construct-export-49670329044-1/evidence'
RUN_ID = 49670329044
JOB_ID = 152992413594
ARTIFACT_ID = 16941138882
ARCHIVE_MEMBERS = 2039
EXPANDED_BYTES = 465140358
SOURCE_COUNT = 11344
SOURCE_BYTES = 722051693
NATIVE_SOURCE_BYTES = 350760204
CAPTURED_INPUT_COUNT = 1951
OBSERVER_BLOB = 'c29614ecd7974224a924f35195175255bf5c0419'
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

# Fixed actual inputs are required before any archive read or output write.
assert all(value is not None for value in (
    ARCHIVE_BYTES, ARCHIVE_SHA, HEAD, TREE, RUNNER, RUNNER_TREE, SOURCE, EVIDENCE,
    RUN_ID, JOB_ID, ARTIFACT_ID, ARCHIVE_MEMBERS, EXPANDED_BYTES, SOURCE_COUNT,
    SOURCE_BYTES, NATIVE_SOURCE_BYTES, CAPTURED_INPUT_COUNT, OBSERVER_BLOB,
)), 'actual construct/export data inputs are UNBOUND'

OUT.mkdir(mode=0o700, exist_ok=False)
started = time.monotonic()
result = dict(schema='hepta.audit.original-construct-export-readback.v1',status='RUNNING',
    run_id=RUN_ID, job_id=JOB_ID, artifact_id=ARTIFACT_ID,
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
        assert len(infos) == ARCHIVE_MEMBERS and sum(i.file_size for i in infos) == EXPANDED_BYTES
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
        def raw(name): return z.read(name)
        def obj(name): return json.loads(raw(name))
        def member_pin(name, expected): same_pin(index[name],expected)
        outer = obj('observation/RESULT.json')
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
        assert index['observation/DRIVER.py']['git_blob']==OBSERVER_BLOB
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
        assert outer['captured_inputs_before']==outer['captured_inputs_after']
        captured=outer['captured_inputs_before']
        assert len(captured)==CAPTURED_INPUT_COUNT
        for path,row in captured.items():
            assert len(row['physical_stamp'])==8 and all(type(x) is int for x in row['physical_stamp'])
            assert row['physical_stamp'][-1]==1
            if path.startswith(SOURCE+'/'):
                same_pin(row,source_index[path[len(SOURCE)+1:]])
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
        assert build['source_count']==exported['current_source_count']==1913
        assert build['target_or_successor_compiler_used'] is False
        assert build['installed_count']==48 and len(build['installed'])==48
        assert build['native_qualification_limit_seconds']==180 and build['native_cleanup_limit_seconds']==3
        assert build['outer_observer_limit_seconds']==360 and build['returncode']==0
        assert all(build[k] is True for k in ('terminal','leader_terminal','process_group_terminal','current_source_hashes_preserved'))
        member_pin('inputs/preparation/report.json',build['preparation'])
        member_pin('inputs/preseed-locator/report.json',build['preseed'])
        member_pin('build/qualification.json',exported['build'])
        member_pin('inputs/preparation/report.json',outer['original_preparation'])
        member_pin('inputs/public/preseed-original-report.json',outer['original_preseed'])
        sources=obj('inputs/preparation/source-manifest.json')
        assert len(sources)==1913
        source_wire=raw('inputs/preparation/source-manifest.hiasxm')
        source_rows=decode_manifest(source_wire)
        assert len(source_rows)==1913 and set(source_rows)==set(sources)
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
        assert sum(source_rows[n]['bytes'] for n in source_rows)==exported['source_bytes']==NATIVE_SOURCE_BYTES
        authority=obj('export/run/source/docs/HIA_NATIVE_SOURCE_AUTHORITY.json')
        assert authority['paths']==sorted(sources) and set(authority)=={'schema','paths'}
        assert index['export/run/source/docs/HIA_NATIVE_SOURCE_AUTHORITY.json']['sha256']=='08f2fa3ea89c9e0cc62570c21c9a216d2a170a4f6493a380a1d26a55d7c16e2c'
        contract=obj('export/run/source/docs/HIA_SELFHOST_CORE_SUPPORT.json')
        contract_sources=contract['source_identity']['files']
        assert len(contract_sources)==1912
        assert contract_sources=={n:sources[n] for n in sources if n!='docs/HIA_SELFHOST_CORE_SUPPORT.json'}
        member_pin('export/run/source/docs/HIA_SELFHOST_CORE_SUPPORT.json',prep['native_contract'])
        tool_rows=decode_manifest(raw('build/toolchain/toolchain.manifest.hiasxm'))
        assert tool_rows==build['installed'] and len(tool_rows)==48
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
        assert header==(1,7,1913,48,len(source_wire),len(raw('build/toolchain/toolchain.manifest.hiasxm')),0)
        assert build_wire[64:96]==hashlib.sha256(source_wire).digest()
        assert build_wire[96:128]==hashlib.sha256(raw('build/toolchain/toolchain.manifest.hiasxm')).digest()
        member_pin('build/stdout.bin',build['stdout']);member_pin('build/stderr.bin',build['stderr'])
        assert not raw('build/stderr.bin')
        assert build['stdout_hex']==build_wire.hex()
        assert len(build['stages'])==len(plan['stages'])==7
        assert build['total_nodes']==sum(s['nodes'] for s in build['stages'])==4751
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
        assert text.count('execveat(')==build['execveat']==875
        assert build['execve']==1 and build['no_python_or_host_compiler_descendant'] is True
        assert [r['mode'] for r in exported['cases']]==[0,1]
        dirs={''}
        for name in sources:
            parts=name.split('/');dirs.update('/'.join(parts[:i]) for i in range(1,len(parts)))
        for case in exported['cases']:
            mode=case['mode'];assert case['passed'] is True and case['returncode']==0
            receipt=raw('export/receipt-'+str(mode)+'.bin')
            wanted=b'HIASXR01'+struct.pack('<3Q',mode,1913,len(dirs))+hashlib.sha256(source_wire).digest()+struct.pack('<8Q',1,1,1,1,16384,4095,256,67108864)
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
            physical_scope=f'All {CAPTURED_INPUT_COUNT} explicitly captured inputs have complete original physical stamps; all {SOURCE_COUNT} source records retain bytes/mode/Git, not an invented full physical snapshot.',
            runner_before_after_equal=True,original_calls=[dict(label=r['label'],returncode=r['returncode'],
                elapsed_ns=r['elapsed_ns'],limit_seconds=r['observer_timeout_seconds'],
                leader_terminal=r['leader_terminal'],process_group_terminal=r['process_group_terminal']) for r in outer['calls']],
            native_owner=dict(status=owner['header']['status'],deadline_expired=owner['header']['deadline_expired'],
                cleanup_expired=owner['header']['cleanup_expired'],kernel_echild=owner['header']['kernel_echild'],
                final_empty_scan=owner['header']['final_empty_scan'],leader_reaped=owner['header']['leader_reaped'],
                identities=len(owner['identities']),events=len(owner['events']),
                native_nested_ns=owner['native_nested_ns'],native_cleanup_ns=owner['native_cleanup_ns']),
            stage_count=7,stage_nodes=4751,installed_products=48,exported_sources=1913,
            exported_bytes=NATIVE_SOURCE_BYTES,export_modes=[0,1],native_contract_sources=1912,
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
finally:
    result['reader_seconds']=time.monotonic()-started
    (OUT/'RESULT.json').write_bytes(encoded(result))
    print(json.dumps(result,sort_keys=True,indent=2))
raise SystemExit(0 if result['status']=='PASS' else 1)
