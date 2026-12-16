from pathlib import Path
from hashlib import sha1, sha256
import json

HERE=Path(__file__).resolve().parent
SOURCE=Path('/workspace/scratch/38b49c2e4241/root-vm-current-profile-001/source')
CORE=Path('/tmp/hia-current-core-integration-1900-001')

def obj(kind,raw):
    return sha1(kind.encode()+b' '+str(len(raw)).encode()+b'\0'+raw).hexdigest()

def merkle(rows):
    root={}
    for name,row in rows.items():
        parts=name.split('/'); node=root
        assert all(part and part not in ('.','..') for part in parts)
        for part in parts[:-1]: node=node.setdefault(part,{})
        assert parts[-1] not in node
        node[parts[-1]]=(row['mode'],row['sha'])
    def tree(node):
        items=[]
        for name,value in node.items():
            directory=isinstance(value,dict)
            mode,digest=('40000',tree(value)) if directory else value
            items.append(((name+('/' if directory else '')).encode(),mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(digest)))
        return obj('tree',b''.join(raw for _,raw in sorted(items)))
    return tree(root)

def main():
    context=json.loads((HERE/'INPUTS.json').read_bytes())
    observed=json.loads(Path('/tmp/root-current-base-normal11-38b4-attempt004/SOURCE_AFTER.json').read_bytes())
    assert not observed['errors']
    rows={str(Path(path).relative_to(SOURCE)):{'sha':row['git_blob'],'size':row['bytes'],'mode':'100755' if row['physical']['st_mode']&0o111 else '100644'} for path,row in observed['files'].items()}
    assert len(rows)==11353 and sum(r['size'] for r in rows.values())==722521819
    assert merkle(rows)=='d505ded60ec6f80c10c2bd14a02e9a897db3c640'
    original={k:dict(v) for k,v in rows.items()}
    core=json.loads((CORE/'STATIC_REBASE.json').read_bytes())
    additions=json.loads((CORE/'SOURCE_ADDITIONS.json').read_bytes())
    assert len(additions)==57 and len(core['modified_existing'])==4
    for name,change in core['modified_existing'].items():
        assert rows[name]['sha']==change['before']['git_blob'] and rows[name]['size']==change['before']['bytes']
        raw=(CORE/'candidate'/name).read_bytes()
        assert len(raw)==change['after']['bytes'] and obj('blob',raw)==change['after']['git_blob']
        rows[name].update(sha=change['after']['git_blob'],size=len(raw))
    for row in additions:
        assert row['path'] not in rows
        rows[row['path']]={'sha':row['git_blob'],'size':row['bytes'],'mode':row['mode']}
    assert len(rows)==11410 and sum(r['size'] for r in rows.values())==725490184
    assert merkle(rows)==context['core_tree']
    core_rows={k:dict(v) for k,v in rows.items()}
    changes=[]
    for row in context['files']:
        name=row['path']; raw=(HERE/'main'/name).read_bytes()
        assert len(raw)==row['size'] and obj('blob',raw)==row['sha'] and row['mode']=='100644'
        if row['before'] is None:
            assert name not in rows and row['base'] is None
        else:
            assert rows[name]['sha']==row['before']==row['base']
            assert rows[name]['mode']==row['mode']
        changes.append({'path':name,'before':core_rows.get(name),'after':{'sha':row['sha'],'size':len(raw),'mode':row['mode']}})
        rows[name]={'sha':row['sha'],'size':len(raw),'mode':row['mode']}
    assert len(rows)==11417
    assert {n for n,r in rows.items() if core_rows.get(n)!=r}=={r['path'] for r in context['files']}
    authority=json.loads((SOURCE/'docs/HIA_NATIVE_SOURCE_AUTHORITY.json').read_bytes())['paths']
    assert all(rows[n]==original[n] for n in authority)
    generated=json.loads(Path('/tmp/root-current-base-normal11-38b4-originals004/GENERATED_OUTPUTS.json').read_bytes())
    assert all(rows[r['path']]==original[r['path']] for r in generated)
    assert rows['hepta/hia_agent_contract_profile.py']==original['hepta/hia_agent_contract_profile.py']
    result={'schema':'hepta.main-proof-current-core-three-way-merge.v1','status':'EXACT_THREE_WAY_DATA_MERGE_READY','native_source':context['native_source'],'first_parent':context['core_source'],'second_parent':context['main'],'merge_base':context['merge_base'],'before_tree':context['core_tree'],'tree':merkle(rows),'files':len(rows),'bytes':sum(r['size'] for r in rows.values()),'changes':changes,'six_existing_paths_equal_main_merge_base':True,'seven_new_paths_previously_absent':True,'all_1914_native_authority_records_unchanged':True,'all_14_actual_normal_outputs_unchanged':True,'current_12_tool_profile_unchanged':True,'all_other_core_candidate_paths_unchanged':True,'product_source_materialized':False,'normal_package_regenerated':False,'source_tests_executed':False,'formal_tests_executed':False,'prior_qualification_transferred':False,'project_imports':0,'native_calls':0}
    (HERE/'MERGE_REVIEW.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    (HERE/'MERGE_INVENTORY.json').write_text(json.dumps(rows,sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps({k:result[k] for k in ('status','tree','files','bytes')},sort_keys=True))

if __name__=='__main__': main()
