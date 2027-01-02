import base64
import hashlib
import json
import pathlib
import re
import stat
import time
import zipfile

ROOT = pathlib.Path('/tmp/hia-proof-cloud143-originals-a79e-r1')
ARCHIVE = ROOT / 'Hepta_Proof_Cloud143_0f4a_First_Original.zip'
OUT = pathlib.Path('/tmp/hia-root-proof194-review-a79e-r1/REVIEW_R3.json')
START = time.monotonic()

def require(ok, label):
    if not ok:
        raise RuntimeError(label)

def pin(raw, kind='blob'):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_' + kind: hashlib.sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def check(raw, expected, label):
    actual = pin(raw)
    require(all(actual[k] == expected[k] for k in ('bytes', 'sha256', 'git_blob')), label)
    return actual

def identity(path):
    s = path.lstat()
    return tuple(getattr(s, k) for k in ('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns'))

def tree(rows):
    root = {}
    for row in rows:
        node = root
        parts = row['path'].split('/')
        require(all(p and p not in ('.','..') for p in parts), 'ordinary source path')
        for p in parts[:-1]:
            node = node.setdefault(p, {})
        require(parts[-1] not in node, 'duplicate source path')
        node[parts[-1]] = row
    def rec(node):
        entries = []
        for name, child in node.items():
            leaf = 'git_blob' in child
            mode, oid = (child['mode'], child['git_blob']) if leaf else ('40000', rec(child))
            require(mode in ('100644','100755','40000'), 'ordinary source mode')
            entries.append(((name + ('' if leaf else '/')).encode(), mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(oid)))
        raw = b''.join(data for _, data in sorted(entries))
        return pin(raw, 'tree')['git_tree']
    return rec(root)

original_identity = identity(ARCHIVE)
archive = ARCHIVE.read_bytes()
require(len(archive) == 14366608 and hashlib.sha256(archive).hexdigest() == '53c951627a0cb67d90941475394215535d8cec3a64b012da2db6de0d73496654', 'whole provider ZIP')
manifest_raw = (ROOT / 'MANIFEST.json').read_bytes()
check(manifest_raw, {'bytes':252544,'sha256':'9822c295131c514a5e65fc276e2b31e64d6e04bcf482b07baf9fe9ddec8d1529','git_blob':'785983a57e9b943e9b5e25af0c9357c2f2ad2126'}, 'actual Git manifest')
manifest = json.loads(manifest_raw)
with zipfile.ZipFile(ARCHIVE) as z:
    infos = z.infolist()
    require(len(infos) == 103 and len({i.filename for i in infos}) == 103, 'complete provider members')
    data = {}
    full_index = []
    for info in infos:
        p = pathlib.PurePosixPath(info.filename)
        require(not p.is_absolute() and '..' not in p.parts and not info.is_dir(), 'ordinary member')
        require(not stat.S_ISLNK(info.external_attr >> 16), 'member alias')
        raw = z.read(info)
        data[info.filename] = raw
        full_index.append({'path':info.filename, **pin(raw), 'crc32':info.CRC, 'mode':info.external_attr >> 16})
require(sum(len(v) for v in data.values()) == 86957745, 'expanded provider bytes')
require(len(manifest['files']) == 99 and sum(f['bytes'] for f in manifest['files']) == 61373809, 'manifest counts')
parts_checked = 0
for f in manifest['files']:
    raw = data[f['path']]
    check(raw, f, 'original ' + f['path'])
    position = 0
    for part in f['parts']:
        require(part['offset'] == position, 'contiguous part offsets')
        chunk = raw[position:position + part['bytes']]
        check(chunk, part, 'complete decoded part')
        encoded = base64.b64encode(chunk) + b'\n'
        check(encoded, part['encoded'], 'exact published part representation')
        position += part['bytes']
        parts_checked += 1
    require(position == len(raw), 'whole original coverage')
require(set(data) - {f['path'] for f in manifest['files']} == {
    'git-object-publication/FULL_GENERATED_GIT_TREE_READBACK.json',
    'git-object-publication/RESULT.json',
    'git-object-publication/SOURCE_TOOLS_AFTER.json',
    'git-object-publication/SOURCE_TOOLS_BEFORE.json'}, 'exact four publisher additions')

def obj(name):
    return json.loads(data[name])

for stage in ('prepare','maintenance'):
    for group in ('INPUTS','MAPPINGS'):
        require(obj(stage+'/'+group+'_BEFORE.json') == obj(stage+'/'+group+'_AFTER.json'), 'full admitted tool identity bookends')
    for group in ('python_base','python_prefix'):
        require(obj(stage+'/'+group+'_BEFORE.json') == obj(stage+'/'+group+'_AFTER.json'), 'complete Python bookends')
    owner = obj(stage+'/owner.json')
    require(owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==0 and not owner['timed_out'], 'original owner completion')
    require(owner['cleanup_seconds']==3 and owner['qualification_seconds']==(180 if stage=='prepare' else 1800), 'original owner budgets')
    require(owner['exit_observed_before_deadline'] and owner['cleanup']['complete'] and owner['cleanup']['observed_echild'] and not owner['cleanup']['errors'] and not owner['cleanup']['remaining_direct_children'], 'owner cleanup')
    require(not owner['event_overflow'] and not owner['interrupted_signals'], 'owner signals')
require(obj('prepare/source_BEFORE.json') == obj('prepare/source_AFTER.json'), 'prepare source equality')
require(obj('maintenance/CONTROLS_SOURCE_BEFORE.json') == obj('maintenance/SOURCE_DELIVERY_AFTER.json'), 'complete source controls bookends')
publication_before = obj('git-object-publication/SOURCE_TOOLS_BEFORE.json')
publication_after = obj('git-object-publication/SOURCE_TOOLS_AFTER.json')
require(publication_before == publication_after, 'publisher whole source/Python bookends')
for group in ('source','python_base','python_prefix'):
    require(publication_after[group] == obj('maintenance/'+group+'_AFTER.json'), 'publisher binds actual source owner output')
canonical = (json.dumps(publication_after,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
check(canonical, manifest['publication_bookends']['after'], 'publisher canonical full bookend pin')
require(manifest['publication_bookends']['before'] == manifest['publication_bookends']['after'], 'publisher complete before/after pins')

normal = obj('prepare/NORMAL_SOURCE_ROWS.json')
generated = obj('maintenance/GENERATED_SOURCE_ROWS.json')
require(len(normal)==len(generated)==7505, 'complete source rows')
require(tree(normal)=='682da39247f7b3438bfbf1940492560404cb94bb', 'actual seed tree')
require(tree(generated)=='0fc4217cd1628ab19d1ef7e1ea1e5ae3b7e4265d', 'actual generated tree')
old, new = {r['path']:r for r in normal}, {r['path']:r for r in generated}
require(set(old)==set(new), 'no added/omitted generated source')
changed = [p for p in old if old[p] != new[p]]
require(changed==['docs/HIA_SELFHOST_CORE_SUPPORT.json'], 'single actual derived output')
generated_files = obj('maintenance/GENERATED_FILES.json')
require(len(generated_files)==1, 'single full changed file')
f=generated_files[0]
require(f['path']==changed[0] and f['mode']=='100644', 'generated file identity')
for side, rows in (('before',old),('after',new)):
    raw=f[side+'_utf8'].encode()
    check(raw,f[side],'generated original '+side)
    require(all(rows[f['path']][k]==pin(raw)[k] for k in ('bytes','sha256','git_blob')), 'generated row '+side)
remote=obj('git-object-publication/FULL_GENERATED_GIT_TREE_READBACK.json')
require(not remote['truncated'] and remote['sha']=='0fc4217cd1628ab19d1ef7e1ea1e5ae3b7e4265d', 'whole remote tree readback')
remote_rows={r['path']:r for r in remote['tree'] if r['type']=='blob'}
require(set(remote_rows)==set(new), 'whole remote leaf inventory')
for p,r in new.items():
    rr=remote_rows[p]
    require(rr['sha']==r['git_blob'] and rr['mode']==r['mode'] and rr['size']==r['bytes'], 'whole remote leaf '+p)

counts = []
for prefix,n,source_key in (('related',144,'ids'),('cli-source',28,None),('proof-source',24,None)):
    discovery=obj('maintenance/'+prefix+'-discovery.stdout')
    stderr=data['maintenance/'+prefix+'-full.stderr'].decode()
    starts=list(re.finditer(r'^test_\w+ \(([^)]+)\) \.\.\. ',stderr,re.M))
    executed=[match.group(1) for match in starts]
    for i, match in enumerate(starts):
        end=starts[i+1].start() if i+1<len(starts) else stderr.index('\n----------------------------------------------------------------------',match.end())
        record=stderr[match.end():end].rstrip()
        require(record=='ok' or record.endswith('\nok'), 'completed natural record '+match.group(1))
    require(discovery['count']==n and len(set(discovery['ids']))==n and executed==discovery['ids'], 'full natural sequence '+prefix)
    require(re.search(r'\nRan '+str(n)+r' tests in [0-9.]+s\n\nOK\n$',stderr) is not None, 'clean whole gate '+prefix)
    counts.append({'gate':prefix,'natural_count':n,'ids':discovery['ids']})
require(counts[2]['ids']==manifest['related_controls']['proof_source']['ids'], 'manifest proof ids')
report=obj('maintenance/REPORT.json')
require(report['status']=='PASS' and report['completed_stages']==143 and report['full_refresh_passed'] and report['proof_source_controls_passed'], 'actual full source generation')
require(all(c['returncode']==0 for c in report['commands']) and len(report['commands'])==8, 'all eight original gate commands')
final=obj('FINAL.json')
require(final['ready'] and final['status']=='PASS' and not final['closure_failures'] and final['whole_budget_seconds']==2040 and final['elapsed_seconds']<2040, 'final source owner closure')
require(not final['native_execution_qualified'] and not final['formal_qualified'] and not final['release_qualified'], 'source-only scope')
publisher=obj('git-object-publication/RESULT.json')
require(publisher['status']=='PASS' and not publisher['closure_failures'] and not publisher['refs_updated'], 'publisher no refs closure')
require(publisher['source_commit']=='194cceecd43263e59dbcc6ab018eaf705c5d2db9' and publisher['source_tree']==remote['sha'], 'actual source publication')
require(publisher['metadata_budget_seconds']==600 and publisher['elapsed_seconds']<600, 'publisher original metadata budget')
require(all(c['status'] in (200,201) and c['method'] in ('GET','POST') and not c['path'].startswith('git/refs') for c in publisher['calls']), 'publisher exact object-only operations')
require(identity(ARCHIVE)==original_identity, 'provider archive physical identity unchanged')
result={'schema':'hepta.root-proof194-complete-original-review.v1','status':'PASS',
        'source_commit':publisher['source_commit'],'source_tree':remote['sha'],
        'seed':'0f4a3b2521c76c0a42bd041db79da5e35d9bdc36',
        'archive':pin(archive),'zip_members':103,'expanded_bytes':86957745,
        'manifest_originals':99,'manifest_original_bytes':61373809,'encoded_parts_verified':parts_checked,
        'source_files':7505,'source_bytes':sum(r['bytes'] for r in generated),'changed_outputs':changed,
        'complete_source_and_python_bookends':True,'complete_remote_tree_readback':True,
        'actual_natural_gates':counts,'actual_original_generation_stages':143,
        'source_elapsed_seconds':final['elapsed_seconds'],'source_whole_budget_seconds':2040,
        'publisher_elapsed_seconds':publisher['elapsed_seconds'],'publisher_budget_seconds':600,
        'source_maintenance_only':True,'project_or_native_execution_by_this_reader':False,
        'metadata_elapsed_seconds':time.monotonic()-START,'full_member_index':full_index}
raw=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
with OUT.open('xb') as stream:
    stream.write(raw)
print(json.dumps({'status':result['status'],'members':103,'originals':99,'parts':parts_checked,'source_files':7505,'actual_proof_tests':24,'report':pin(raw),'metadata_seconds':result['metadata_elapsed_seconds']},sort_keys=True))
