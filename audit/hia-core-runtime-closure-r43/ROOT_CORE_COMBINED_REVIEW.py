from pathlib import Path
import ast
import binascii
import hashlib
import json

ROOT = Path('/tmp/hia-cored7-shape-builder-combined-r2/final-handoff-r2')
REVIEWED = Path('/tmp/hia-root-restored-r42/combined')

def pin(raw):
    return {'bytes':len(raw), 'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def check(raw, expected):
    assert pin(raw) == {key:expected[key] for key in ('bytes','sha256','git_blob')}

def tree(rows):
    root = {}
    for row in rows:
        parts = row['path'].split('/')
        assert all(part not in ('', '.', '..') for part in parts)
        node = root
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        assert parts[-1] not in node
        node[parts[-1]] = (row['mode'], row['git_blob'])
    def visit(node):
        entries = []
        for name, value in node.items():
            directory = isinstance(value,dict)
            mode, digest = ('40000',visit(value)) if directory else value
            entries.append((name.encode()+(b'/' if directory else b''),
                            mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(digest)))
        raw = b''.join(value for _,value in sorted(entries))
        return hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    return visit(root)

def methods(text):
    result = {}
    for cls in ast.parse(text).body:
        if isinstance(cls,ast.ClassDef):
            for item in cls.body:
                if isinstance(item,ast.FunctionDef) and item.name.startswith('test_'):
                    result[cls.name+'.'+item.name] = ast.dump(item,include_attributes=False)
    return result

def differences(a,b,path=()):
    if type(a) is not type(b):
        return [(path,a,b)]
    if isinstance(a,dict):
        assert set(a)==set(b)
        return [change for key in a for change in differences(a[key],b[key],path+(key,))]
    if isinstance(a,list):
        assert len(a)==len(b)
        return [change for index,(left,right) in enumerate(zip(a,b)) for change in differences(left,right,path+(index,))]
    return [] if a==b else [(path,a,b)]

raw=(ROOT/'FINAL_CANDIDATE.json').read_bytes()
assert len(raw)==4191162 and pin(raw)['sha256']=='7f795fc38ae1b81b9b966bbfe922c139d5b18248d156d5c3d8e419ef65af50ba'
candidate=json.loads(raw)
assert candidate['base_commit']==candidate['sole_parent_proposed']=='d7b59add8c2bed1054a95d62d74547c36740f4f4'
assert candidate['base_tree']=='a606becabded947d439e5810221b8aea11cdcfe4'
rows_raw=(ROOT/'FINAL_SOURCE_ROWS.json').read_bytes();check(rows_raw,candidate['source_rows']);rows=json.loads(rows_raw)
assert len(rows)==candidate['source_files']==7453
assert sum(row['bytes'] for row in rows)==candidate['source_bytes']==301597753
assert tree(rows)==candidate['tree']=='ceb73f92ab08f97523ef63a63a79d983428d43f3'
before_rows={row['path']:dict(row) for row in rows}
expected=json.loads((REVIEWED/'REVIEWED_LEAF_PINS.json').read_bytes())
source_paths=set()
span_count=0
preserved={}
for leaf in candidate['files']:
    check(leaf['before_utf8'].encode(),leaf['before']);check(leaf['after_utf8'].encode(),leaf['after'])
    assert leaf['mode']==before_rows[leaf['path']]['mode']=='100644'
    assert all(before_rows[leaf['path']][key]==value for key,value in leaf['after'].items())
    before_rows[leaf['path']]={'path':leaf['path'],'mode':leaf['mode'],**leaf['before']}
    current=leaf['before_utf8'].encode()
    for span in leaf['spans']:
        check(current,span['before'])
        start=span['offset'];old=span['before_utf8'].encode();new=span['after_utf8'].encode()
        assert current[start:start+len(old)]==old
        current=current[:start]+new+current[start+len(old):]
        check(current,span['after']);span_count+=1
    assert current==leaf['after_utf8'].encode()
    for span in reversed(leaf['spans']):
        start=span['offset'];old=span['before_utf8'].encode();new=span['after_utf8'].encode()
        assert current[start:start+len(new)]==new
        current=current[:start]+old+current[start+len(new):]
        check(current,span['before'])
    assert current==leaf['before_utf8'].encode()
    if not leaf['path'].startswith('docs/'):
        assert leaf['after']==expected[leaf['path']]
        source_paths.add(leaf['path'])
    if leaf['path'].startswith('tests/'):
        old=methods(leaf['before_utf8']);new=methods(leaf['after_utf8'])
        assert all(name in new and new[name]==body for name,body in old.items())
        preserved[leaf['path']]={'old':len(old),'new':len(new),'unchanged_old_ast':True}
assert len(candidate['files'])==9 and len(source_paths)==6 and span_count==40
assert len(before_rows)==7453 and sum(row['bytes'] for row in before_rows.values())==301536886
assert tree(before_rows.values())==candidate['base_tree']
leaves={leaf['path']:leaf for leaf in candidate['files']}
for name in ('HIA_LANGUAGE_REGISTRY.json','HIA_LANGUAGE_REGISTRY.md'):
    assert leaves['docs/'+name]['after']==expected['docs/'+name]
shape_support=json.loads((REVIEWED/'shape/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())
support=json.loads(leaves['docs/HIA_SELFHOST_CORE_SUPPORT.json']['after_utf8'])
changed_support=differences(shape_support,support)
assert len(changed_support)==2
assert {change[0][-1] for change in changed_support}=={'hepta/hia_optimization.py','tests/test_hia_optimization_scalar_cfg.py'}
for path,old,new in changed_support:
    assert new==expected[path[-1]]['sha256']

small_raw=(ROOT/'SMALL_ORIGINALS.json').read_bytes()
assert pin(small_raw)['sha256']=='fe54a46142707deaa3a7c540bcdaf21fe606f8e845bdd45551d6624633320242'
small=json.loads(small_raw)
originals={}
for record in small['members']:
    data=record['utf8'].encode();check(data,record)
    assert binascii.crc32(data)&0xffffffff==record['crc32']
    assert record['path'] not in originals
    originals[record['path']]=record
assert len(originals)==194
author_raw=(ROOT.parent/'author-originals/REPORT.json').read_bytes();check(author_raw,candidate['author_report'])
control_raw=(ROOT.parent/'control-originals/REPORT.json').read_bytes();check(control_raw,candidate['control_report'])
author=json.loads(author_raw);control=json.loads(control_raw)
commands=json.loads((ROOT.parent/'author-originals/AUTHOR_COMMANDS.json').read_bytes())
assert len(commands)==22 and all(row['returncode']==0 for row in commands)
assert author['status']==control['status']=='PASS' and author['closure_failures']==control['closure_failures']==[]
assert author['owner_seconds']==control['owner_seconds']==180 and author['cleanup_seconds']==control['cleanup_seconds']==3
assert author['actual_generated_changes']==['docs/HIA_LANGUAGE_REGISTRY.json','docs/HIA_LANGUAGE_REGISTRY.md','docs/HIA_SELFHOST_CORE_SUPPORT.json']
tests=control['tests'];assert tests['tests_run']==tests['expected']==19 and tests['status']=='PASS'
assert all(tests[key]==[] for key in ('failures','errors','skipped','expected_failures','unexpected_successes'))
assert tests['strict31410'] and all(value['same'] for value in control['bookends'].values())
assert candidate['original_ci_required_on_new_head'] and not candidate['full_refresh_passed'] and not candidate['full43_repeated'] and not candidate['whole_product_qualified']

review={'schema':'hepta.audit.root-core-combined-source-review.v1','status':'PASS_FOR_NEW_SOURCE_COMMIT',
 'candidate_pin':pin(raw),'base_commit':candidate['base_commit'],'base_tree':candidate['base_tree'],
 'tree':candidate['tree'],'files':7453,'bytes':301597753,'changed_files':9,'identical_other_files':7444,
 'reversible_edit_spans':40,'reviewed_source_leaves_unchanged':sorted(source_paths),
 'test_ast_preservation':preserved,'registry_same_as_reviewed_shape':True,
 'support_updates_only_two_final_optimizer_hashes':True,'small_original_files_fully_verified':194,
 'actual_author_commands':22,'actual_combined_tests':19,'owner_seconds':180,'cleanup_seconds':3,
 'author_report_pin':pin(author_raw),'control_report_pin':pin(control_raw),
 'language_registry_sha256':leaves['docs/HIA_LANGUAGE_REGISTRY.json']['after']['sha256'],
 'selfhost_support_sha256':leaves['docs/HIA_SELFHOST_CORE_SUPPORT.json']['after']['sha256'],
 'full_refresh_passed':False,'new_head_ci_required':True,'whole_product_qualified':False}
output=Path(__file__).with_suffix('.json');output.write_text(json.dumps(review,sort_keys=True,indent=2)+'\n')
print(json.dumps({'review':str(output),'pin':pin(output.read_bytes()),'status':review['status'],
 'tree':candidate['tree'],'files':7453,'changed_files':9,'small_originals':194}))
