import ast
import base64
import hashlib
import io
import json
import pathlib
import re
import stat
import time
import zipfile

START=time.monotonic()
ROOT=pathlib.Path('/tmp/hia-root-runtime-ffcb-review-a79e-r1')
ARCHIVE=pathlib.Path('/tmp/hia-runtime-ffcb-core43-generation-originals-a79e-r1/HIA_Runtime_ffcb_Core43_Generation_53269189291_Original.zip')
# Reuse only four already-reviewed pure metadata definitions; do not import or
# execute any top-level code from that reader or any project source module.
source=pathlib.Path('/tmp/hia-root-proof194-review-a79e-r1/REVIEW_R3.py').read_bytes()
nodes=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name in {'require','pin','identity','tree'}]
assert len(nodes)==4
exec(compile(ast.Module(body=nodes,type_ignores=[]),'<root pure byte/tree metadata>','exec'),globals())

def check(raw, expected, label):
    p=pin(raw)
    require(all(p[k]==expected[k] for k in ('bytes','sha256') if k in expected),label)
    if 'git_blob' in expected:
        require(p['git_blob']==expected['git_blob'],label+' git blob')
    return p

physical_before=identity(ARCHIVE)
raw_archive=ARCHIVE.read_bytes()
require(len(raw_archive)==8745566 and hashlib.sha256(raw_archive).hexdigest()=='aab087b64026e19577dc6ff0f915aae8b54ca1936c250412f200aa8c66d67f8b','actual original provider archive')
members={}
index=[]
with zipfile.ZipFile(io.BytesIO(raw_archive)) as z:
    infos=z.infolist()
    require(len(infos)==125 and len({i.filename for i in infos})==125,'complete provider member inventory')
    for i in infos:
        p=pathlib.PurePosixPath(i.filename)
        require(not p.is_absolute() and '..' not in p.parts and not i.is_dir() and not stat.S_ISLNK(i.external_attr>>16),'ordinary provider member')
        raw=z.read(i)
        members[i.filename]=raw
        index.append({'path':i.filename,**pin(raw),'crc32':i.CRC,'mode':i.external_attr>>16})

def obj(name):
    return json.loads(members[name])

prefix='source-pair-generation/'
report=obj(prefix+'REPORT.json')
require(report['status']=='PASS_PROSPECTIVE_PUBLIC_SOURCE_GENERATION' and report['error'] is None and report['closure']==[],'original source report')
require(report['input_runtime']=='ffcb70b875efc203fd1bbcb6e7b18950c98583c7' and report['base_runtime']=='4875b2c97140f4762d3c02b24c19e52dfd374ef3','actual Runtime lineage')
require(report['core_commit']=='43f93b153cf2342e11b0e041eac1078a9b9d2107' and report['core_tree']=='54ff8596c8e6d1920bb710c76d644c3f48133bd4','selected exact Core')
require(report['whole_seconds']==570 and report['owner_seconds']==180 and report['cleanup_seconds']==3 and report['elapsed_seconds']<570,'original budgets')
for key in ('native_or_mcp_qualified','ordinary_source19_qualified','retained_23_author_gate_executed','complete_201_17_installation_executed'):
    require(report[key] is False,'source scope '+key)
require(report['final_tuple'] is None,'no final release tuple')
require(len(report['owners'])==3,'three original owners')
for i,outer in enumerate(report['owners'],1):
    require(outer['index']==i and outer['returncode']==0 and outer['error'] is None and not outer['interrupted'] and not outer['group_remaining'] and outer['observed_echild'] and outer['leader_reaped'],'outer owner closure')
    owner=outer['owner']
    check(members[prefix+owner['receipt']],owner['receipt_pin'],'owner original receipt')
    check(members[prefix+owner['request']],owner['request_pin'],'owner original request')
    check(members[prefix+outer['script']],outer['run'],'owner original script')
    body=obj(prefix+owner['receipt'])
    require(body['schema']=='hepta.runtime.release-formal-step-owner.v1' and body['status']=='OWNED_FORMAL_STEP_COMPLETED' and body['owner_error'] is None and body['receipt_authorizes_execution'] is False and body['returncode']==0 and not body['timed_out'] and body['exit_observed_before_deadline'],'inner owner completion')
    c=body['cleanup']
    require(c['complete'] and c['leader_reaped'] and c['observed_echild'] and not c['errors'] and not c['remaining_direct_children'] and not c['deadline_exceeded'],'owner complete cleanup')
    require(not body['event_overflow'] and not body['interrupted_signals'],'original owner signal/event closure')

before=obj(prefix+'RUNTIME_BEFORE.json')
generated=obj(prefix+'RUNTIME_GENERATED.json')
after=obj(prefix+'RUNTIME_AFTER.json')
core_before=obj(prefix+'CORE_BEFORE.json')
core_after=obj(prefix+'CORE_AFTER.json')
require(generated==after,'complete post-control Runtime native9/source bookends')
require(core_before==core_after,'complete original Core native9/source bookends')
require(len(before)==len(after)==12533 and set(before)==set(after) and len(core_before)==7505,'whole source memberships')
def rows(snapshot,actual):
    return [{'path':p,'mode':r['mode'],'bytes':r['bytes'],'sha256':r['sha256'],'git_blob':r['actual_git_blob'] if actual else r['git_blob']} for p,r in sorted(snapshot.items())]
for snapshot in (before,core_before):
    require(all(v['git_blob']==v['actual_git_blob'] for v in snapshot.values()),'original tracked bytes')
require(tree(rows(before,False))=='bd327425c37117b5d82499d33693509d0002e745','exact actual Runtime seed tree')
require(tree(rows(core_before,False))=='54ff8596c8e6d1920bb710c76d644c3f48133bd4','exact actual Core tree')
require(sum(r['bytes'] for r in core_before.values())==303620946,'complete Core source bytes')
generated_rows=rows(after,True)
new_tree=tree(generated_rows)
require(new_tree=='4bb55b6fd915395247ab14ab4fb01ada6c7f32cf' and sum(r['bytes'] for r in generated_rows)==496997881,'complete generated Runtime tree')
publication=obj(prefix+'PUBLICATION.json')
check(members[prefix+'RUNTIME_BEFORE.json'],publication['before_rows'],'publication before full rows')
check(members[prefix+'RUNTIME_AFTER.json'],publication['after_rows'],'publication after full rows')
check(members[prefix+'PUBLICATION_PAYLOAD.zip'],report['publication_payload'],'whole source publication ZIP')
require(publication['generation_parent']==report['input_runtime'] and publication['runtime_base']==report['base_runtime'] and publication['source_generation_only'] and publication['final_tuple'] is None,'publication exact lineage/scope')
require(len(publication['files'])==21 and len({f['path'] for f in publication['files']})==21,'complete output membership')
output_names={f['path'] for f in publication['files']}
physical_changes={p for p in before if before[p]!=after[p]}
content_changes={p for p in before if (before[p]['actual_git_blob'],before[p]['mode'])!=(after[p]['actual_git_blob'],after[p]['mode'])}
require(physical_changes==output_names and len(content_changes)==20 and content_changes<=output_names<=set(report['allowed_output_paths']),'physical/content output boundaries')
with zipfile.ZipFile(io.BytesIO(members[prefix+'PUBLICATION_PAYLOAD.zip'])) as z:
    require(set(z.namelist())=={'PUBLICATION.json'}|{'payload/'+p for p in output_names},'whole publication members')
    require(z.read('PUBLICATION.json')==members[prefix+'PUBLICATION.json'],'publication manifest exact bytes')
    for f in publication['files']:
        raw=z.read('payload/'+f['path'])
        check(raw,f['after'],'complete generated output '+f['path'])
        for side, snap in (('before',before),('after',after)):
            row=snap[f['path']]
            require(row['mode']==f['mode'] and row['actual_git_blob']==f[side]['git_blob'] and row['bytes']==f[side]['bytes'] and row['sha256']==f[side]['sha256'],'publication full row '+side)

commands=[]
for name,raw in members.items():
    if not (name.startswith(prefix+'commands/') and name.endswith('/COMMAND.json')):
        continue
    command=json.loads(raw)
    require(command['returncode']==0 and not command['timed_out'],'original command closure')
    parent=name.rsplit('/',1)[0]+'/'
    check(members[parent+'stdout'],command['stdout'],'whole original stdout')
    check(members[parent+'stderr'],command['stderr'],'whole original stderr')
    commands.append({'name':parent[len(prefix+'commands/'):-1],'argv':command['argv'],'elapsed_seconds':command['elapsed_seconds'],'maximum_seconds':command['maximum_seconds']})
require(len(commands)==27,'all original source commands')
expected={'source-pair-controls':8,'catalog-controls':29,'module-registry-controls':28,'explicit-product-controls':53,'formal-pair-controls':1,'current-registration-controls':20,'reviewed-source-refusal-controls':18,'arm-source-qualification-controls':105,'arm-exporter-controls':117,'source-import-controls':141}
natural=[]
for label,count in expected.items():
    text=members[prefix+'commands/'+label+'/stderr'].decode()
    ids=re.findall(r'test_\w+ \(([^)]+)\) \.\.\. ',text)
    inner=[]
    if label=='reviewed-source-refusal-controls':
        inner=[s for s in ids if s.startswith('unchanged_registry_v1_controls.CurrentServiceSourceControls.')]
        ids=[s for s in ids if s.startswith('__main__.CurrentServiceSourceControls.')]
        require(len(inner)==len(set(inner))==16 and re.search(r'\nRan 16 tests in [0-9.]+s\n\nOK\nok\n',text),'actual nested predecessor controls')
    require(len(ids)==len(set(ids))==count,'natural outer method identities '+label)
    require(re.search(r'\nRan '+str(count)+r' tests? in [0-9.]+s\n\nOK\n$',text),'clean whole outer gate '+label)
    natural.append({'label':label,'outer_count':count,'outer_ids':ids,'inner_ids':inner})
require(sum(x['outer_count'] for x in natural)==520,'complete outer source-control count')
env=members['environment-controls.log'].decode()
require(len(re.findall(r'^test_\w+ \(([^)]+)\) \.\.\. ok$',env,re.M))==21 and re.search(r'\nRan 21 tests in [0-9.]+s\n\nOK\n$',env),'actual environment controls')
ancestry=members['ancestry-controls.log'].decode()
require(re.fullmatch(r'\.{19}\n-+\nRan 19 tests in [0-9.]+s\n\nOK\n',ancestry),'actual complete nonverbose ancestry controls')

profile=obj('checkout-profile.json')
post=obj('checkout-profile.log')
require(profile['status']=='PASS_METADATA_OBJECT_INPUTS' and profile['head']==report['input_runtime'] and profile['source_parent']==report['base_runtime'] and profile['core']==report['core_commit'],'exact acquisition identity')
require(profile['metadata_seconds']==60 and profile['elapsed_seconds']<60 and profile['provider_job_minutes']==15 and profile['whole_seconds']==570 and profile['owner_seconds']==180 and profile['cleanup_seconds']==3,'unchanged acquisition/owner budgets')
for key in ('complete_git_history_claimed','git_objects_written','network_fetches_by_reader','refs_written','shallow_written','product_qualified','source_generation_passed'):
    require(profile[key] is False,'read-only acquisition scope '+key)
check(members['checkout-profile.json'],post['report'],'post-publication complete profile pin')
require(post['publication_bookends_verified'] and post['head']==profile['head'] and post['status']==profile['status'],'post-publication final closure')
require(len(profile['commands'])==50 and len(post['post_publication_git_commands'])==3,'complete helper command trace')
for c in profile['commands']+post['post_publication_git_commands']:
    require(c['returncode']==0 and c['argv'][:3]==['git','--no-replace-objects','-C'],'actual Git read command')
    require(c['argv'][4] in {'config','rev-parse','for-each-ref','cat-file','ls-tree','merge-base'},'read-only Git command family')
for command in profile['commands']:
    if command['argv'][4]=='merge-base':
        require(command['argv'][5:]==['--is-ancestor',report['base_runtime'],report['input_runtime']],'original exact read-only ancestry command')
for outer in report['owners']:
    implementation=obj(prefix+outer['owner']['receipt'])['implementation']
    expected=before['scripts/hia_release_formal_owner.py']
    require(implementation['path'].endswith('/runtime/scripts/hia_release_formal_owner.py') and implementation['bytes']==expected['bytes'] and implementation['sha256']==expected['sha256'],'original owner actual source identity')
for name,p in profile['metadata_sources'].items():
    require(p['native9']==before[name]['native9'],'same checked acquisition source identity')
    require(p['git_blob']==before[name]['actual_git_blob'] and p['sha256']==before[name]['sha256'] and p['bytes']==before[name]['bytes'],'same complete acquisition source pin')
raw_commits={}
for row in profile['raw_commits']:
    raw=base64.b64decode(row['base64'],validate=True)
    got=pin(raw,'commit')
    require(got['git_commit']==row['oid']==row['git_commit'] and got['bytes']==row['bytes'] and got['sha256']==row['sha256'],'actual raw Git commit')
    raw_commits[row['oid']]=raw
require(len(raw_commits)==8 and len(profile['prefix_commits'])==5 and len(profile['historical_commits'])==3 and len(profile['historical_files'])==5,'complete actual acquisition domain')
expected_prefix=[report['input_runtime'],report['base_runtime'],'bcb9aa7b5aacc21d4a14269ec0b72527fb33fa09','f45f143ea017cc436d45888057a849bf53693c0d','aa7c519d3c6e2b74710ce871e026a0b2047abda1']
require([r['oid'] for r in profile['prefix_commits']]==expected_prefix,'exact actual source prefix')
for i,oid in enumerate(expected_prefix):
    parents=re.findall(rb'^parent ([0-9a-f]{40})$',raw_commits[oid].split(b'\n\n',1)[0],re.M)
    require([p.decode() for p in parents]==[expected_prefix[i+1] if i+1<5 else '1a4042f96738e68e81dc5660375148b85f10771d'],'actual predecessor edge')
shallow=base64.b64decode(profile['shallow']['base64'],validate=True)
check(shallow,profile['shallow'],'complete original shallow bytes')
require(shallow.decode().splitlines()==profile['shallow']['actual_order'] and set(profile['shallow']['actual_order'])=={'aa7c519d3c6e2b74710ce871e026a0b2047abda1','db57d18fba2ea3b3cee3cc5a97ab5467a6d32d2f','cfc3efb85d459b3f10464d5a12ea23b17c3f4140','aee6d010728ff90bca162b042bac357a3e1e6d80'},'actual unmodified shallow boundaries')
require(identity(ARCHIVE)==physical_before,'original archive identity preserved')
result={'schema':'hepta.root-runtime-ffcb-complete-original-review.v1','status':'PASS',
        'archive':pin(raw_archive),'zip_members':125,'expanded_bytes':sum(len(v) for v in members.values()),
        'source_seed':report['input_runtime'],'source_seed_tree':'bd327425c37117b5d82499d33693509d0002e745',
        'candidate_tree':new_tree,'source_files':12533,'source_bytes':496997881,'selected_core':report['core_commit'],
        'core_tree':report['core_tree'],'core_files':7505,'core_bytes':303620946,
        'complete_source_native9_bookends_equal':True,'physical_outputs':21,'content_changed_paths':sorted(content_changes),
        'publication':publication,'original_command_count':27,'original_commands':commands,
        'outer_source_controls':520,'inner_predecessor_controls':16,'source_gate_natural_records':natural,
        'environment_controls':21,'ancestry_nonverbose_passed_count':19,'ancestry_individual_ids_claimed':False,
        'helper_read_commands':53,'helper_metadata_seconds':profile['elapsed_seconds'],'owner_elapsed_seconds':[r['elapsed_seconds'] for r in report['owners']],
        'whole_seconds':report['elapsed_seconds'],'whole_budget_seconds':570,'original_archive_identity_unchanged':True,
        'project_execution_by_reader':False,'metadata_elapsed_seconds':time.monotonic()-START,'source_generation_only':True,'full_member_index':index}
raw=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
with (ROOT/'REVIEW_R3.json').open('xb') as f:f.write(raw)
with (ROOT/'PUBLICATION.json').open('xb') as f:f.write(members[prefix+'PUBLICATION.json'])
with (ROOT/'GENERATED_SOURCE_ROWS.json').open('xb') as f:f.write((json.dumps(generated_rows,sort_keys=True,indent=2)+'\n').encode())
print(json.dumps({'status':'PASS','tree':new_tree,'files':12533,'source_bytes':496997881,'outer_controls':520,'inner_controls':16,'metadata_seconds':result['metadata_elapsed_seconds'],'report':pin(raw)},sort_keys=True))
