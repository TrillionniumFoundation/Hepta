from pathlib import Path
import hashlib, io, json, subprocess, tarfile, zstandard

BASE = Path('/dev/shm/hia-mcp-wire-repair-38b4')
OUT = BASE / 'publication-v1'
ROOT = BASE / 'git'
def sha(raw): return hashlib.sha256(raw).hexdigest()
def write(name, value):
    (OUT / name).write_text(json.dumps(value, sort_keys=True, indent=2) + '\n')

published = json.loads((OUT / 'SOURCE_PUBLICATION.json').read_bytes())
assert subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD']).decode().strip() == published['source_commit']
assert subprocess.check_output(['git','-C',str(ROOT),'status','--porcelain']) == b''
entries = {}
for directory in ('development-v1','development-v2-jobs-profile',
                  'service-candidate-v1-preflight-refusal','service-candidate-v2-jobs-profile'):
    for path in sorted((BASE / directory).rglob('*')):
        if path.is_file(): entries[path.relative_to(BASE).as_posix()] = path
for row in published['files']:
    path = ROOT / row['path']
    assert sha(path.read_bytes()) == row['sha256']
    entries['source/' + row['path']] = path
for name in ('SOURCE_PUBLICATION.json','ORIGINAL_SERVICE_CAPTURE.json','BUILDER_TOOL_TERMINAL.json'):
    entries['provenance/' + name] = OUT / name
for name in ('run-development-v1.py','run-development-v2-jobs-profile.py'):
    entries['drivers/' + name] = BASE / name
entries['suppliers/original-hia-mcp-service'] = BASE / 'original-service-capture/hia-mcp-service.original'
entries['suppliers/compiler.image.bin'] = Path('/dev/shm/hia-ledger-root-38b4/native-build-v1/compiler.image.bin')
manifest = {name:{'bytes':path.stat().st_size,'sha256':sha(path.read_bytes())}
            for name,path in sorted(entries.items())}
archive = OUT / 'original-receipts.tar.zst'
assert not archive.exists()
parameters = zstandard.ZstdCompressionParameters.from_level(12, window_log=27)
with archive.open('wb') as target:
    with zstandard.ZstdCompressor(compression_params=parameters).stream_writer(target, closefd=False) as compressed:
        with tarfile.open(fileobj=compressed, mode='w|', format=tarfile.PAX_FORMAT) as tar:
            for name,path in sorted(entries.items()):
                raw = path.read_bytes()
                assert sha(raw) == manifest[name]['sha256']
                info = tarfile.TarInfo(name)
                info.size = len(raw)
                info.mode = 0o400
                info.mtime = 0
                tar.addfile(info, io.BytesIO(raw))
seen = {}
with archive.open('rb') as source:
    with zstandard.ZstdDecompressor().stream_reader(source) as stream:
        with tarfile.open(fileobj=stream, mode='r|') as tar:
            for member in tar:
                assert member.isfile() and member.name in manifest and member.name not in seen
                raw = tar.extractfile(member).read()
                seen[member.name] = {'bytes':len(raw),'sha256':sha(raw)}
assert seen == manifest
capsule = {'schema':'hepta.audit.mcp-whole-wire-capsule.v1',
           'archive':{'file':archive.name,'bytes':archive.stat().st_size,'sha256':sha(archive.read_bytes())},
           'members':manifest,'member_count':len(manifest),
           'expanded_bytes':sum(x['bytes'] for x in manifest.values()),
           'every_member_read_back':True,'original_inherited_environment_included':False,
           'source_commit':published['source_commit'],'source_tree':published['source_tree']}
write('CAPSULE.json',capsule)
v1=json.loads((BASE/'development-v1/RESULT.json').read_bytes())
v2=json.loads((BASE/'development-v2-jobs-profile/RESULT.json').read_bytes())
consumer=json.loads((BASE/'development-v2-jobs-profile/consumer/qualification.json').read_bytes())
candidate=json.loads((BASE/'service-candidate-v2-jobs-profile/qualification.json').read_bytes())
assert v1['passed'] and v2['passed'] and consumer['passed'] and consumer['count']==80
assert candidate['passed'] and sum(x['unchanged'] for x in candidate['roles'].values())==23
summary={'schema':'hepta.audit.mcp-whole-wire-candidate-summary.v1',
         'source_commit':published['source_commit'],'source_tree':published['source_tree'],
         'source_parent':published['parent'],'source_files':published['files'],
         'original_protocol':{'completed':1146,'failed':4,'changed_in_this_attempt':False,
                              'cases':[1056,1107,1109,1112],
                              'bom_profile_owned_separately':'c5b689e7055b399ab6e65ffcbfc4be4409f13a24'},
         'legacy_sdk_component_attempt':{'passed':True,'observations':76,'result':manifest['development-v1/RESULT.json']},
         'original_sdk_mismatch':{'refused_before_native_product_build':True,
                                 'record':manifest['service-candidate-v1-preflight-refusal/REFUSAL.json']},
         'selected_job_control_sdk_component_attempt':{'passed':True,'observations':80,
              'source_files':v2['source_files'],'source_unchanged':v2['source_unchanged'],
              'source_map_sha256':v2['source_map_sha256'],'result':manifest['development-v2-jobs-profile/RESULT.json'],
              'qualification':manifest['development-v2-jobs-profile/consumer/qualification.json']},
         'original_service':candidate['original_service'],'candidate_service':candidate['candidate_service'],
         'unchanged_roles':candidate['unchanged_roles'],'changed_roles':candidate['changed_roles'],
         'native_packer_and_independent_delivery_checker_passed':True,
         'candidate_qualification':manifest['service-candidate-v2-jobs-profile/qualification.json'],
         'ordinary_release_qualified':False,'new_source_cold_qualified':False,
         'whole_mcp_server_qualified':False,'full_protocol_candidate_executed':False,
         'whole_http_product_built':False,'original_installation_changed':False,
         'budgets':{'component_owner_seconds':120,'cleanup_seconds':3,
                    'each_native_compile_seconds':20,'pack_checker_owner_seconds':120},
         'archive':capsule['archive'],'archive_members':len(manifest),
         'scope':'Finite native component and complete candidate construction. Published old native source authority is not relabeled; new semantic-source integration needs its own qualification.'}
write('SUMMARY.json',summary)
for source,name in ((BASE/'development-v2-jobs-profile/RESULT.json','SELECTED_COMPONENT_RESULT.json'),
                    (BASE/'development-v2-jobs-profile/consumer/qualification.json','SELECTED_COMPONENT_QUALIFICATION.json'),
                    (BASE/'service-candidate-v2-jobs-profile/qualification.json','SERVICE_CONSTRUCTION.json'),
                    (BASE/'service-candidate-v1-preflight-refusal/REFUSAL.json','ORIGINAL_PROFILE_REFUSAL.json')):
    (OUT/name).write_bytes(source.read_bytes())
print(json.dumps({'archive':capsule['archive'],'members':len(manifest),'expanded':capsule['expanded_bytes']}))
