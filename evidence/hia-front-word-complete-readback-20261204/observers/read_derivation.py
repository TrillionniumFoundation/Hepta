"""Read the exact completed derivation artifacts without running their code."""
from pathlib import Path
import hashlib
import importlib.util
import io
import json
import os
import stat
import struct
import subprocess
import tarfile
import time
import zipfile

ROOT = Path('/tmp/front-word-85-delivery-readback-20261204-b1359-v1')
SOURCE = Path('/home/hia-front-word-recovery-20261204-b1359-v2/author-source')
OUT = ROOT / 'complete-readback-v1'
PARENT = '85a66ead02ef996a2988be86e8522a2afe434549'
TREE = '1bf17dacfd25c56bc6f08ee8aa68d4ccb970ca2b'
EXPECTED = {
    'delivery.zip': (508639, 'f47530c4c8d5b013bfac4f46c5ac5f8b667cff3a48fd8b04c85256e45c90a151'),
    'derivation-evidence.zip': (61864614, '53299883f31c6ac072a6931aa6777dca47379d9111a46a9a7f3d7114f0d70d18'),
}

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def git(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()

def physical(path):
    s = path.stat(follow_symlinks=False)
    return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]

def output(name, value):
    raw = (json.dumps(value, sort_keys=True, separators=(',', ':'))+'\n').encode()
    (OUT / name).write_bytes(raw)
    return pin(raw)

def duplicates(pairs):
    value = {}
    for key, item in pairs:
        assert key not in value
        value[key] = item
    return value

def parse(raw):
    return json.loads(raw, object_pairs_hook=duplicates)

OUT.mkdir(mode=0o700)
start = time.monotonic_ns()
before = {}
inventories = {}
for name, (size, digest) in EXPECTED.items():
    path = ROOT / name
    before[name] = physical(path)
    raw = path.read_bytes()
    assert pin(raw) == {'bytes': size, 'sha256': digest}
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        rows = archive.infolist()
        assert len(rows) == len({i.filename for i in rows})
        inventory = {}
        for item in rows:
            assert not item.filename.startswith('/')
            assert all(p not in ('', '.', '..') for p in item.filename.rstrip('/').split('/'))
            assert not stat.S_ISLNK(item.external_attr >> 16)
            data = archive.read(item)
            assert len(data) == item.file_size
            inventory[item.filename] = {**pin(data), 'git_blob': git(data),
                'mode': item.external_attr >> 16, 'crc32': item.CRC,
                'compressed_bytes': item.compress_size}
        inventories[name] = inventory
    output(name+'.inventory.json', inventory)
    assert physical(path) == before[name]
    print(json.dumps({'archive': name, 'members': len(inventory),
                      'member_bytes': sum(i['bytes'] for i in inventory.values()),
                      'complete_crc_sha256_git_read': True}), flush=True)

with zipfile.ZipFile(ROOT/'delivery.zip') as delivery, zipfile.ZipFile(ROOT/'derivation-evidence.zip') as evidence:
    manifest_raw = delivery.read('delivery-manifest.json')
    manifest = parse(manifest_raw)
    assert evidence.read('delivery-manifest.json') == manifest_raw
    assert manifest['passed'] is True and manifest['source_derivation_only'] is True
    assert manifest['source'] == {'head': PARENT, 'tree': TREE, 'tracked_status': ''}
    assert manifest['github_run_id'] == '47331203609' and manifest['github_run_attempt'] == '1'
    assert manifest['whole_native_delivery_qualified'] is False
    assert manifest['whole_cold_qualified'] is False and manifest['historical_qualification_reused'] is False
    tar_raw = delivery.read('delivery.tar')
    assert pin(tar_raw) == manifest['archive']
    assert len(manifest['files']) == 13
    original_tree = {}
    for entry in subprocess.check_output(['git', '-C', str(SOURCE), 'ls-files', '--stage', '-z']).split(b'\0'):
        if not entry: continue
        info, path = entry.split(b'\t'); mode, blob, stage = info.split()
        assert stage == b'0'
        original_tree[path.decode()] = {'mode': mode.decode(), 'git_blob': blob.decode()}
    products = {}
    with tarfile.open(fileobj=io.BytesIO(tar_raw), mode='r:') as archive:
        members = archive.getmembers()
        assert len(members) == 13 and [i.name for i in members] == sorted(manifest['files'])
        for member in members:
            assert member.isfile() and member.name in manifest['files'] and not member.linkname
            expected = manifest['files'][member.name]
            data = archive.extractfile(member).read()
            actual = {**pin(data), 'mode': member.mode, 'git_mode': '100755' if member.mode & 0o111 else '100644', 'git_blob': git(data)}
            assert actual == expected and member.size == actual['bytes']
            target = OUT / 'delivery-inputs' / member.name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as f: f.write(data)
            os.chmod(target, 0o755 if actual['git_mode']=='100755' else 0o644)
            assert target.read_bytes() == data
            old = original_tree[member.name]
            same = old == {'mode': actual['git_mode'], 'git_blob': actual['git_blob']}
            if same:
                assert (SOURCE/member.name).read_bytes() == data
            products[member.name] = {**actual, 'parent': old, 'unchanged_from_parent': same}
    output('DELIVERY-INPUTS.json', products)
    (OUT/'delivery-manifest.json').write_bytes(manifest_raw)
    reports = {}
    for name, expected in manifest['reports'].items():
        data = evidence.read(name)
        assert pin(data) == expected
        reports[name] = parse(data)
    assert len(reports) == 6
    preseeds = reports['preseed/report.json']
    assert preseeds['passed'] is True and len(preseeds['sources']) == 14 and len(preseeds['invocations']) == 53
    prep = reports['preparation/report.json']
    assert prep['passed'] is True and prep['source_count'] == 1910 and prep['phase_count'] == 60 and prep['qualification_nodes'] == 479882
    assert prep['changed_sources'] == prep['changed_development_artifacts'] == []
    assert prep['plan_regeneration_twice_exact'] is True and prep['frontend_vm_profile'] == 'inline-read-guarded-word-c2-v1'
    assert evidence.read('source-input/source-manifest.hiasxm') == evidence.read('preparation/source-manifest.hiasxm')
    assert pin(evidence.read('preparation/source-manifest.hiasxm')) == {'bytes':191446, 'sha256':'35dd5c52480c9e652dc807e53fd40f0d253776e235102a8ea753004b20235ed6'}
    construct = reports['build/qualification.json']
    assert construct['passed'] is True and construct['returncode'] == 0 and construct['source_head'] == PARENT and construct['source_count'] == 1910
    assert construct['native_qualification_limit_seconds'] == 180 and construct['native_cleanup_limit_seconds'] == 3
    assert len(construct['stages']) == 7 and construct['installed_count'] == len(construct['installed']) == 51
    for name, expected in construct['installed'].items():
        assert pin(evidence.read('build/toolchain/'+name)) == expected
    author = reports['authoring/report.json']
    assert author['passed'] is True and author['native_executed'] is False
    assert reports['frontend/qualification.json']['passed'] is True
    source_identity = parse(evidence.read('source-identity.json'))
    assert source_identity == manifest['source']
    outcome = parse(delivery.read('ci-outcomes.json'))
    assert delivery.read('ci-outcomes.json') == evidence.read('ci-outcomes.json')
    output('ORIGINAL-REPORTS.json', reports)

    inspector_path = Path('/workspace/scratch/b1359c98bba6/front-word-c2-artifact-reader/source/evidence/front-word-85-original-readback/inspect_original.py')
    spec = importlib.util.spec_from_file_location('only_pure_archive_reader', inspector_path)
    inspector = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(inspector)
    unused_sources, reader, owner, analyze, controls = inspector.readers()
    owner_raw = evidence.read('build/toolchain/process-owner.receipt')
    owner_result = owner(owner_raw)
    assert owner_result['returncode'] == 0 and owner_result['timed_out'] is False and owner_result['echild'] is True and owner_result['remaining'] == 0
    assert owner_result['work_ns'] == construct['native_nested_ns'] <= 180000000000
    assert owner_result['cleanup_ns'] == construct['native_cleanup_ns'] <= 3000000000
    output('ORIGINAL-CONSTRUCTION-OWNER.json', owner_result)
    stage_results = []
    for stage in construct['stages']:
        prefix='build/toolchain/build-evidence/s'+str(stage['id'])+'/'
        raw=evidence.read(prefix+'evidence.hiaqj')
        assert pin(raw)==stage['journal']
        observed=analyze(raw)
        assert observed['diagnostic_complete'] is True and observed['complete_records']==stage['nodes']
        runs=observed.pop('runs')
        output('s'+str(stage['id'])+'-RUNS.json',runs)
        stage_results.append({'id':stage['id'], 'expected':stage, 'actual':observed})
        print(json.dumps({'stage':stage['id'],'records':observed['complete_records'],'complete':True}),flush=True)
    output('ORIGINAL-SEVEN-STAGES.json',stage_results)

after={name:physical(ROOT/name) for name in EXPECTED}
assert after==before
catalog=(SOURCE/'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes()
result={'schema':'hepta.hia.actual-source-delivery-readback.v1','passed':True,
    'source':{'head':PARENT,'tree':TREE}, 'source_count':1910,
    'source_authority':pin((SOURCE/'docs/HIA_NATIVE_SOURCE_AUTHORITY.json').read_bytes()),
    'native_catalog':{**pin(catalog),'git_blob':git(catalog)},
    'input_archives':{k:{'bytes':v[0],'sha256':v[1]} for k,v in EXPECTED.items()},
    'delivery_files':products,'delivery_count':len(products),
    'delivery_bytes':sum(v['bytes'] for v in products.values()),
    'changed_delivery_paths':[k for k,v in products.items() if not v['unchanged_from_parent']],
    'evidence_members':len(inventories['derivation-evidence.zip']),
    'evidence_member_bytes':sum(v['bytes'] for v in inventories['derivation-evidence.zip'].values()),
    'six_reports_full_bytes_verified':True,'seven_journals_completely_decoded':True,
    'construction_work_ns':owner_result['work_ns'],'construction_cleanup_ns':owner_result['cleanup_ns'],
    'complete_installed_product_count':51, 'physical_inputs_unchanged':True,
    'readback_elapsed_ns':time.monotonic_ns()-start,
    'native_images_executed':0,'whole_distribution_qualified':False,
    'historical_qualification_reused':False,'source_derivation_only':True}
output('RESULT.json',result)
print(json.dumps({k:v for k,v in result.items() if k!='delivery_files'},sort_keys=True),flush=True)
