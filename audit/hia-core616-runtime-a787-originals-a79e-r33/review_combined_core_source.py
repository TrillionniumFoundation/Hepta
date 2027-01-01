"""Reconstruct the complete candidate Git tree from retained tracked bytes."""
import base64,hashlib,json
from pathlib import Path
B=Path(__file__).resolve().parent
S=Path('/tmp/hia-core-b931-root-r32')
def oid(kind,raw):return hashlib.sha1(kind.encode()+b' '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def pin(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=oid('blob',raw),mode='100644')
def git_tree(rows):
    root={};trees={}
    for r in rows:
        node=root;parts=r['path'].split('/')
        for name in parts[:-1]:node=node.setdefault(name,{})
        assert parts[-1] not in node
        node[parts[-1]]=(r['mode'],r['git_blob'])
    def build(node,path):
        entries=[]
        for name,value in node.items():
            if isinstance(value,dict):mode,sha='40000',build(value,path+'/'+name if path else name)
            else:mode,sha=value
            entries.append((name.encode()+ (b'/' if mode=='40000' else b''),mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(sha)))
        raw=b''.join(data for _,data in sorted(entries));sha=oid('tree',raw);trees[path]=(sha,raw);return sha
    return build(root,''),trees

original=json.loads(Path('/tmp/hia-root-recovered-a79e-r31/release-selected-originals/qualification__source-before.json').read_bytes())['sources']['hepta']
rows={r['path']:dict(r) for r in original['files']}
assert len(rows)==7452 and git_tree(rows.values())[0]=='a12e52ce85da0ad483b8fc8b68351335323bb7b7'
arm_paths={'hepta/hia_arm64_scalar.py','tests/test_hia_arm64_scalar.py','docs/HIA_SELFHOST_CORE_SUPPORT.json'}
for path,row in rows.items():
    raw=(S/path).read_bytes()
    actual=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=oid('blob',raw))
    if path not in arm_paths:assert all(actual[k]==row[k] for k in actual),path
    else:row.update(actual)
assert git_tree(rows.values())[0]=='1c3c8294dea7a5acf04d3578216a815feafe7137'
delta=json.loads((B/'combined-core-eight-leaf-delta.json').read_bytes())
candidate=json.loads(Path('/tmp/hia-core-cost-r34/declarations-r3/CANDIDATE.json').read_bytes())
overlay={f['path']:f['after'].encode() for f in candidate['files']}
overlay['docs/HIA_SELFHOST_CORE_SUPPORT.json']=(B/'combined-core-support.after.json').read_bytes()
assert set(overlay)==set(delta['delta']) and len(overlay)==8
for path,raw in overlay.items():
    change=delta['delta'][path]
    assert all(rows[path][k]==v for k,v in change['before'].items()),path
    assert pin(raw)==change['after'],path
    rows[path].update(change['after'])
head,trees=git_tree(rows.values())
assert head==delta['tree']=='dbfe82ff7ffb87d2704f807741636a75695217ee'
assert sum(r['bytes'] for r in rows.values())==301427941
actual_trees=json.loads((B/'combined-core-four-trees.json').read_bytes())
assert set(actual_trees)=={'','docs','hepta','tests'}
for path,row in actual_trees.items():
    raw=base64.b64decode(row['base64'],validate=True)
    assert len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256']
    assert oid('tree',raw)==row['oid']==trees[path][0] and raw==trees[path][1]

def changes(a,b,path=()):
    if isinstance(a,dict):
        assert isinstance(b,dict) and set(a)==set(b)
        return sum((changes(a[k],b[k],path+(k,)) for k in a),[])
    if isinstance(a,list):
        assert isinstance(b,list) and len(a)==len(b)
        return sum((changes(x,y,path+(i,)) for i,(x,y) in enumerate(zip(a,b))),[])
    return [] if a==b else [dict(path=list(path),before=a,after=b)]

support_delta=changes(json.loads((S/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()),json.loads(overlay['docs/HIA_SELFHOST_CORE_SUPPORT.json']))
assert len(support_delta)==7
assert {x['after'] for x in support_delta}=={f['after_pin']['sha256'] for f in candidate['files']}
assert {x['before'] for x in support_delta}=={f['before_pin']['sha256'] for f in candidate['files']}
report=json.loads((B/'combined-core-REPORT.original.json').read_bytes())
assert report['status']=='PASS' and report['closure']==[] and report['parent']==delta['parent']
assert report['candidate']['tree']==head and report['candidate']['files']==7452 and report['candidate']['bytes']==301427941
assert report['budgets']==dict(arm_gate=60,cleanup=3,declaration_gate=180,ordinary_commands=60,owners=[180,180,180],whole=570)
assert report['elapsed_seconds']<570 and not report['product_qualification'] and not report['native_arm_qualification']
assert [x['phase'] for x in report['owners']]==['prepare','generate','controls']
for owner in report['owners']:
    r=owner['receipt'];c=r['cleanup']
    assert r['returncode']==r['supervisor_returncode']==0 and not r['timed_out'] and r['exit_observed_before_deadline']
    assert r['qualification_seconds']==180 and r['cleanup_seconds']==3
    assert c['leader_reaped'] and c['observed_echild'] and c['complete'] and not c['deadline_exceeded']
    assert c['errors']==[] and c['remaining_direct_children']==[]
publication=dict(repository_full_name='TrillionniumFoundation/Hepta',parent_sha=delta['parent'],base_tree_sha=delta['parent_tree'],expected_tree=head,
    branch='codex/hia-arm-import-combined-a79e-r1',tree_elements=[dict(path=p,mode=v['after']['mode'],type='blob',sha=v['after']['git_blob']) for p,v in sorted(delta['delta'].items())])
(B/'combined-core-publication-plan.json').write_text(json.dumps(publication,indent=2)+'\n')
review=dict(schema='hepta.audit.root-combined-core-source-review.v1',parent=delta['parent'],parent_tree=delta['parent_tree'],tree=head,
    tracked_files=7452,tracked_bytes=301427941,tree_count=len(trees),changed_leaves=8,all_actual_base_tracked_bytes_checked=True,
    all_four_returned_raw_trees_reconstructed=True,exact_support_changes=support_delta,original_owner_receipts_passed=3,
    budgets=report['budgets'],elapsed_seconds=report['elapsed_seconds'],performance_experiment=False,whole_product_qualified=False)
p=B/'combined-core-source-root-review.json';p.write_text(json.dumps(review,indent=2)+'\n')
print(json.dumps(dict(tree=head,tracked_files=7452,tracked_bytes=301427941,changed_leaves=8,support_changes=len(support_delta),review=pin(p.read_bytes()))))
