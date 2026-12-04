"""Read existing F28 CI receipts and source identities as data only."""
from pathlib import Path
import hashlib
import json
import runpy
import struct
import time

ROOT = Path(__file__).resolve().parent
HEAD = '0054e4851ddaffe4cb8caa10de25a886d4f8bcb7'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

started = time.monotonic_ns()
reference = ROOT / 'reference'
decoder_raw = (reference / 'decode_original_owner.py').read_bytes()
official_raw = (reference / 'generate_hia_cold_replay_owner.py').read_bytes()
assert pin(official_raw)['git_blob'] == '37283df71cac4ed842bd8545f56c7ee159452094'
source_inventory = json.loads((ROOT.parent / 'f28-original-ci/full-leaf-inventory.json').read_bytes())
before = {r[0]: r[1:] for r in source_inventory['before']}
after = {r[0]: r[1:] for r in source_inventory['after']}
assert after['tools/generate_hia_cold_replay_owner.py'][1] == pin(official_raw)['git_blob']
changed = {name for name in before if before[name] != after[name]}
assert changed == {'hepta/hia_program_runtime.py', 'hepta/hia_program_runtime_dispatch.py',
                   'hepta/hia_reference_runtime_sources.py', 'tests/test_hia_program_runtime_opcode_membership.py'}
decoder = runpy.run_path(str(reference / 'decode_original_owner.py'))
assert decoder['OWNER_SOURCE'] == pin(official_raw)['git_blob']
selected = ROOT / 'ranges/selected'
inner = selected / 'verified-native-cold.native-cold'
observer_dir = selected / 'verified-native-cold.native-cold.observer'
selection = json.loads((ROOT / 'ranges/selected-read.json').read_bytes())
assert selection['artifact_executed'] is False
assert len(selection['selected']) == 14
for row in selection['selected']:
    raw = (selected / row['path']).read_bytes()
    assert pin(raw) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob')}
    assert row['full_crc_verified'] is True

cold = decoder['decode_owner']((inner / 'cold/process-owner.receipt').read_bytes())
toolchain = decoder['decode_owner']((inner / 'toolchain/process-owner.receipt').read_bytes())
assert toolchain['status'] == 0 and not toolchain['timed_out'] and toolchain['leader_exit'] == 0
assert cold['status'] == 2 and cold['timed_out'] and cold['leader_exit'] == 124
assert toolchain['nested_elapsed_ns'] == 66261306511
assert cold['nested_elapsed_ns'] == 180002674811
observer_raw = (observer_dir / 'build.json').read_bytes()
observer = json.loads(observer_raw)
assert observer['source_head'] == HEAD and observer['passed'] is False
assert len(observer['calls']) == 1
call = observer['calls'][0]
assert call['label'] == 'native-owner' and call['terminal'] is True
assert call['timeout_seconds'] == 756 and call['elapsed_ns'] < 756000000000
assert call['returncode'] == 74
for name in ('stdout', 'stderr'):
    raw = (observer_dir / ('native-owner.' + name)).read_bytes()
    assert not raw and call[name] == {k: pin(raw)[k] for k in ('bytes', 'sha256')}
frontend_raw = (reference / 'frontend-manifest.json').read_bytes()
assert pin(frontend_raw)['git_blob'] == after['native/frontend/linux-x86_64/manifest.json'][1]
assert {k: pin(frontend_raw)[k] for k in ('bytes', 'sha256')} == {
    k: observer['frontend_manifest'][k] for k in ('bytes', 'sha256')}
source_raw = (inner / 'toolchain/source.manifest.hiasxm').read_bytes()
tools_raw = (inner / 'toolchain/toolchain.manifest.hiasxm').read_bytes()
sources = decoder['source_manifest'](source_raw)
tools = decoder['source_manifest'](tools_raw)
assert len(sources) == 1897 and len(tools) == 47
assert not changed.intersection(sources)
assert source_raw == (reference / 'd27-source-manifest.hiasxm').read_bytes()
for name in sources:
    assert before[name] == after[name]
build_raw = (inner / 'toolchain/build.receipt').read_bytes()
assert len(build_raw) == 128 and build_raw[:8] == b'HIATBOK1'
assert struct.unpack_from('<7Q', build_raw, 8) == (1, 7, 1897, 47, len(source_raw), len(tools_raw), 0)
assert build_raw[64:96] == hashlib.sha256(source_raw).digest()
assert build_raw[96:] == hashlib.sha256(tools_raw).digest()
assert (inner / '00-bootstrap.stdout').read_bytes() == build_raw
assert not (inner / '00-bootstrap.stderr').read_bytes()
envelopes = {}
for name in ('00-bootstrap', '01-cold'):
    raw = (inner / (name + '.receipt')).read_bytes()
    assert len(raw) == 128 and raw[:8] == b'HIASBR01'
    envelopes[name] = {'raw': pin(raw), 'all16_words': list(struct.unpack('<16Q', raw))}
assert envelopes['00-bootstrap']['all16_words'][1] == 0
jobs = json.loads((ROOT / 'api/jobs.json').read_bytes())['jobs']
assert len(jobs) == 1
job = jobs[0]
assert job['id'] == 145223745317 and job['head_sha'] == HEAD
assert job['status'] == 'completed' and job['conclusion'] == 'failure'
steps = {s['number']: s for s in job['steps']}
assert steps[7]['conclusion'] == 'failure'
assert steps[8]['conclusion'] == steps[9]['conclusion'] == 'skipped'
artifacts = json.loads((ROOT / 'api/artifacts.json').read_bytes())['artifacts']
assert len(artifacts) == 1 and artifacts[0]['id'] == 15869508459
assert artifacts[0]['size_in_bytes'] == 320900095
central = json.loads((ROOT / 'ranges/central-inventory.json').read_bytes())
assert len(central) == len({r['path'] for r in central}) == 2115
archive_rows = [r for r in central if '/cold/qualification/' in r['path'] and r['path'].endswith('.hiaqar')]
report = {
    'schema': 'hepta.f28.original-verified-first-failure-readback.v1',
    'status': 'ORIGINAL_COLD_180_TIMEOUT_PRESERVED',
    'source_head': HEAD, 'source_tree': '1dfd5d3dd4fab01b1c6a47dff0f50b6d30c5b065',
    'run_id': 47385247015, 'job_id': job['id'], 'original_job_conclusion': job['conclusion'],
    'original_steps': job['steps'], 'whole_job_log': pin((ROOT / 'job.log').read_bytes()),
    'artifact': {k: artifacts[0][k] for k in ('id', 'name', 'size_in_bytes', 'digest')},
    'selected_full_crc_sha_git': selection, 'full_zip_container_independently_sha_verified': False,
    'full_artifact_all_member_crc_verified': False, 'central_member_count': len(central),
    'central_decoded_bytes': sum(r['bytes'] for r in central),
    'toolchain_owner': toolchain, 'cold_owner': cold, 'observer': observer,
    'observer_raw': pin(observer_raw), 'original_envelopes': envelopes,
    'official_owner_source': pin(official_raw), 'independent_decoder': pin(decoder_raw),
    'source_manifest': pin(source_raw), 'source_count': len(sources),
    'source_bytes': sum(r['bytes'] for r in sources.values()),
    'source_manifest_full_bytes_match_D27_current_capture': True,
    'all_manifest_paths_unchanged_in_F28_four_path_diff': True,
    'all_1897_artifact_physical_source_files_independently_read': False,
    'toolchain_manifest': pin(tools_raw), 'toolchain_count': len(tools),
    'full_seven_root_build_receipt': pin(build_raw),
    'frontend_manifest_full_bytes_match_exact_F28_blob_and_original_observer': True,
    'archive_central_inventory_only': archive_rows,
    'archive_count_from_central_only': len(archive_rows),
    'archive_contents_complete_qualification_claimed': False,
    'first_failure': 'The original inner cold owner exhausted its unchanged 180-second work budget after successful toolchain construction; the coordinator then returned 74 before the original 756-second outer deadline.',
    'not_the_prior_F27_root_driver_image_equality_failure': True,
    'source49_or_source72_result_inferred': False,
    'new_native_execution': False, 'product_or_budget_modified': False,
    'elapsed_ns': time.monotonic_ns() - started,
}
target = ROOT / 'first-failure-readback.json'
with target.open('x') as stream:
    stream.write(json.dumps(report, indent=2, sort_keys=True) + '\n')
print(json.dumps({'status': report['status'], 'elapsed_ns': report['elapsed_ns'],
                  'cold_work_ns': cold['nested_elapsed_ns'], 'cold_cleanup_ns': cold['cleanup_elapsed_ns'],
                  'toolchain_work_ns': toolchain['nested_elapsed_ns'], 'toolchain_cleanup_ns': toolchain['cleanup_elapsed_ns'],
                  'outer_elapsed_ns': call['elapsed_ns'], 'archive_central_only_count': len(archive_rows),
                  'full_selected_members': len(selection['selected'])}, sort_keys=True))
