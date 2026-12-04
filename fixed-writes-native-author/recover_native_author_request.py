"""Recreate the unexecuted request by exact pins after workspace loss."""
from pathlib import Path
import ast
import base64
import difflib
import gzip
import hashlib
import json
import re

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'native-authoring-v1'
HEAD='3e09c2e943706e049a8bfdc65a85aaa705ce9e6b'
TREE='a1e9a0546f6a5a4c5932a4d1535f991f50087266'
REMOTE='/home/qian-qi/HeptaRuntimeTasks/hia-f26-cold-fixed-writes-a0c846c577cc-v1'
REFERENCE='/home/qian-qi/HeptaRuntimeTasks/hia-f26-core-package-a0c846c577cc-v1/frozen-source'
POLICY='examples/hia_bootstrap/cold_qualification_driver.hepta'
CONTRACT='docs/HIA_SELFHOST_CORE_SUPPORT.json'
OVERLAYS=['tools/generate_hia_cold_qualification_driver.py',
          'tools/hia_cold_fixed_write_groups.py','tools/hia_selfhost_contract.py',
          'tests/test_hia_cold_codec_loops.py']
PRESERVED=sorted([
    'examples/hia_bootstrap/core_edit/adapter_templates_b.hepta',
    'examples/hia_bootstrap/core_edit/publication_policy.hepta',
    'examples/hia_bootstrap/core_edit/publication_program.hepta',
    'examples/hia_bootstrap/nominal_constructor_publication_adapters.hepta',
    'tests/test_hia_core_publication_policy.py',
    'tests/test_hia_core_publication_runtime.py',
    'tools/hia_core_edit_publish_program.S',
    'examples/hia_bootstrap/cold_build_plans/00-semantic-roots.hiacases',
    'tools/generate_hia_cold_toolchain_build.py',
    'tests/test_hia_cold_construction_front.py',
    'examples/hia_bootstrap/source_core_application.hepta',
    'tools/hia_core_static_policy.py',
    'tests/test_hia_core_static_policy.py',
    'tools/generate_hia_core_edit_templates.py',
    'examples/hia_bootstrap/cold_qualification_driver_packer.hepta',
])


def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}


def dumped(value):
    return (json.dumps(value,indent=2,sort_keys=True)+'\n').encode()


def tree_hash(entries):
    records=[]
    for e in entries:
        name=e['path'].encode()
        mode='40000' if e['type']=='tree' else e['mode']
        order=name+(b'/' if e['type']=='tree' else b'')
        records.append((order,mode.encode()+b' '+name+b'\0'+bytes.fromhex(e['sha'])))
    raw=b''.join(value for _,value in sorted(records))
    return hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()


def contract_changes(a,b,path=()):
    assert type(a) is type(b)
    if isinstance(a,dict):
        assert a.keys()==b.keys()
        return [p for key in a for p in contract_changes(a[key],b[key],path+(key,))]
    if isinstance(a,list):
        assert len(a)==len(b)
        return [p for i,(x,y) in enumerate(zip(a,b)) for p in contract_changes(x,y,path+(str(i),))]
    return [] if a==b else [list(path)]


def main():
    before_policy=(ROOT/'before'/POLICY).read_bytes()
    after_policy=(ROOT/'candidate'/POLICY).read_bytes()
    old_contract=(ROOT/'baseline-contract.json').read_bytes()
    old_digest=pin(before_policy)['sha256'].encode()
    assert old_contract.count(old_digest)==1
    new_contract=old_contract.replace(old_digest,pin(after_policy)['sha256'].encode())
    assert contract_changes(json.loads(old_contract),json.loads(new_contract))==[['source_identity','files',POLICY]]
    def row(name,old,new):
        return {'path':name,'mode':'100644','before':None if old is None else pin(old),
                'candidate':pin(new),'encoding':'utf-8','content':new.decode()}
    overlays=[]
    for name in OVERLAYS:
        p=ROOT/'before'/name
        overlays.append(row(name,p.read_bytes() if p.exists() else None,(ROOT/'candidate'/name).read_bytes()))
    policy=row(POLICY,before_policy,after_policy);policy['write_to_source_permitted']=False
    contract=row(CONTRACT,old_contract,new_contract);contract['write_to_source_permitted']=False
    changed=overlays+[policy,contract]
    trees=json.loads((OUT/'reference-trees.json').read_bytes())
    original={k:[dict(e) for e in v['tree']] for k,v in trees.items()}
    for name,v in trees.items():
        assert not v.get('truncated') and tree_hash(v['tree'])==v['sha']
    assert trees['root']['sha']==TREE
    for change in changed:
        parent,leaf=change['path'].rsplit('/',1)
        entries=trees[parent]['tree']
        matches=[e for e in entries if e['path']==leaf]
        old=change['before']
        assert len(matches)==(0 if old is None else 1)
        if old is not None:
            e=matches[0]
            assert e['sha']==old['git_blob'] and e['size']==old['bytes'] and e['mode']=='100644'
            e['sha']=change['candidate']['git_blob'];e['size']=change['candidate']['bytes']
        else:
            entries.append({'path':leaf,'mode':'100644','type':'blob',
                            'sha':change['candidate']['git_blob'],'size':change['candidate']['bytes']})
    for name in ('examples/hia_bootstrap','docs','tools','tests','examples'):
        digest=tree_hash(trees[name]['tree'])
        parent,leaf=name.rsplit('/',1) if '/' in name else ('root',name)
        entry=next(e for e in trees[parent]['tree'] if e['path']==leaf)
        assert entry['type']=='tree'
        entry['sha']=digest
    after_tree=tree_hash(trees['root']['tree'])
    assert after_tree=='93cca34fa8a0d309a9c3866f1e7e03968eedfdcf'
    after_bytes=563875787+sum(r['candidate']['bytes']-(r['before']['bytes'] if r['before'] else 0) for r in changed)
    assert after_bytes==563933929
    payload={'schema':'hepta.f26-cold-fixed-write-source-authoring.payload.v1',
             'base_commit':HEAD,'base_tree':TREE,'before_files':8602,'before_bytes':563875787,
             'after_files':8603,'after_bytes':after_bytes,'after_tree':after_tree,
             'overlays':overlays,'expected_policy_comparison_only':policy,
             'expected_contract_comparison_only':contract,'contract_changed_leaves':[POLICY],
             'preserved_f26_paths':PRESERVED}
    raw=dumped(payload)
    assert pin(raw)=={'bytes':1261973,'git_blob':'a90eba1e7075925e4d2de43a62d9f3e05343ba7e',
                     'sha256':'ec774002f5136ed9dcd8df315d73f5e48877830b4a0b8d7597d45cece428b4ef'},pin(raw)
    compressed=gzip.compress(raw,compresslevel=9,mtime=0)
    assert pin(compressed)=={'bytes':288733,'git_blob':'eac63239978006879d1de836838fc80720b13645',
                            'sha256':'7ceeeafa886de3a00c48369c414ed7b6aa13feb96bee4f0a46e3dec02a1b138b'},pin(compressed)
    carrier=dumped({'schema':'hepta.f26-cold-fixed-write-source-authoring.data-carrier.v1',
                   'compression':'gzip','payload':pin(raw),'compressed':pin(compressed),
                   'base64':base64.b64encode(compressed).decode()})
    assert pin(carrier)=={'bytes':385467,'git_blob':'1ea2c7db1dcee45e505a812bdbe4f3dcc500c2c3',
                         'sha256':'98cb170d7c10c6597937c5347de95e44d747fd315fdaab961044099c6f50e936'},pin(carrier)
    base=(ROOT/'baseline-native-author.py').read_text()
    assert pin(base.encode())['git_blob']=='d22b48e90a080203f30fc8c5f4d93c5d8dbbb6e4'
    text=base;edits=[]
    def edit(old,new,count=1):
        nonlocal text
        assert text.count(old)==count,(old,text.count(old),count)
        edits.append({'before':old,'after':new,'count':count})
        text=text.replace(old,new)
    def constant(name,value):
        old=re.search(r'^'+name+r' = .+$',text,re.M).group()
        literal='{'+', '.join(repr(v) for v in sorted(value))+'}' if isinstance(value,set) else repr(value)
        edit(old,name+' = '+literal)
    edit('Author exact current Core record digests from F25; no qualification is inherited.',
         'Author current-only fixed writes from exact F26; no cold qualification is inherited.')
    constant('HEAD',HEAD);constant('TREE',TREE)
    edit("REFERENCE_SOURCE = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f25-core-package-a0c846c577cc-v1/frozen-source')",
         'REFERENCE_SOURCE = Path('+repr(REFERENCE)+')')
    edit("TASK_ROOT = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f26-static-core-policy-a0c846c577cc-v1')",
         'TASK_ROOT = Path('+repr(REMOTE)+')')
    constant('POLICY',POLICY)
    constant('NEW_PATHS',{'tools/hia_cold_fixed_write_groups.py'})
    constant('OVERLAY_PATHS',set(OVERLAYS))
    constant('PAYLOAD_PIN',pin(raw));constant('COMPRESSED_PIN',pin(compressed))
    constant('CARRIER_PIN',pin(carrier));constant('EXPECTED_CONTRACT_PIN',pin(new_contract))
    edit('hepta.f26-source-authoring.data-carrier.v1','hepta.f26-cold-fixed-write-source-authoring.data-carrier.v1')
    edit('hepta.f26-static-core-policy-source-authoring.payload.v1','hepta.f26-cold-fixed-write-source-authoring.payload.v1')
    edit('payload["before_files"] == 8600 and payload["before_bytes"] == 563857282',
         'payload["before_files"] == 8602 and payload["before_bytes"] == 563875787')
    edit('payload["after_files"] == 8602','payload["after_files"] == 8603')
    edit('len(rows) == 8600 and sum(row["bytes"] for row in rows) == 563857282',
         'len(rows) == 8602 and sum(row["bytes"] for row in rows) == 563875787')
    edit('len(before) == 8600 and sum(r["bytes"] for r in before) == 563857282',
         'len(before) == 8602 and sum(r["bytes"] for r in before) == 563875787')
    edit('len(after) == 8602','len(after) == 8603')
    edit('"direct_reference_author_git_blob": "dff464bea3d66955b933e84541322ab252c9d770"',
         '"direct_reference_author_git_blob": "d22b48e90a080203f30fc8c5f4d93c5d8dbbb6e4"')
    prelude=[
        'from pathlib import Path;import json,os',
        '_root=Path('+repr(REMOTE+'/source')+')',
        '_packer=_root/"examples/hia_bootstrap/cold_qualification_driver_packer.hepta"',
        '_old_packer=_packer.read_bytes()',
        'from tools.generate_hia_cold_qualification_driver import main as _write_original_documents',
        '_write_original_documents()',
        'assert _packer.read_bytes()==_old_packer',
        'from tools.hia_selfhost_contract import file_digests',
        'from tests.hia_hosted_contract_source_fixture import _names',
        '_files=file_digests(_root)',
        '_copy_names=_names(_root,{"source_identity":{"files":_files}})',
        'assert {"tools/hia_cold_fixed_write_groups.py"}<=set(_files)&_copy_names',
        '_export={"schema":"hepta.f26.fixed-write.actual-hosted-source-export.v1","source_identity":{"files":_files},"fixture_copy_names":sorted(_copy_names),"hosted_contract_generated":False,"native_executed":False,"ordinary_generator_main_used":True,"original_mechanical_adapter_tools_used":True,"packer_source_complete_bytes_unchanged":True}',
        '_raw=(json.dumps(_export,indent=2,sort_keys=True)+chr(10)).encode()',
        '_path=Path('+repr(REMOTE+'/source-authoring-v1/evidence/hosted-source-export.json')+')',
        '_stream=_path.open("xb");_stream.write(_raw);_stream.flush();os.fsync(_stream.fileno());_stream.close()',
    ]
    start=text.index('            if label == "static-core-policy-source-controls":\n')
    stop=text.index('            code = (',start)
    block=('            if label == "cold-fixed-write-source-controls":\n'
           '                assert name == "unittest" and list(arguments) == ["tests.test_hia_cold_codec_loops", "tests.test_hia_cold_driver_frame", "-v"]\n'
           '                assert seconds == 60\n'
           '                prelude = '+repr(';'+';'.join(prelude))+'\n')
    edit(text[start:stop],block)
    edit('module("static-core-policy-source-controls", "unittest", ["tests.test_hia_core_static_policy", "-v"])',
         'module("cold-fixed-write-source-controls", "unittest", ["tests.test_hia_cold_codec_loops", "tests.test_hia_cold_driver_frame", "-v"])')
    edit('policy_generated_from_current_complete_literal_records','driver_generated_by_original_current_document_author')
    edit('assert exported["schema"] == "hepta.f26.actual-hosted-source-export.v1"',
         'assert exported["schema"] == "hepta.f26.fixed-write.actual-hosted-source-export.v1"')
    edit('new_helper_and_original12_controls_in_hosted_copy_set','new_helper_and_all_original_hosted_sources_bound')
    anchor='        assert preseed["passed"] and preseed["target_or_successor_compiler_used"] is False\n'
    extra='''        assert len(preseed["sources"]) == 14 and len(preseed["invocations"]) == 53
        derivations = preseed["current_root_derivations"]
        assert set(derivations) == {"hia-cold-qualification-driver"}
        driver_derivation = derivations["hia-cold-qualification-driver"]
        assert driver_derivation["source_path"] == POLICY
        assert driver_derivation["source"] == {k: pin(actual_policy_raw)[k] for k in ("bytes", "sha256")}
        assert driver_derivation["independent_complete_byte_comparison"] is True
        assert driver_derivation["whole_cold_qualification_claimed"] is False
        historical_roots = preseed["historical_bootstrap_inputs"]
        current_roots = preseed["initial_roots"]
        assert [r["name"] for r in historical_roots] == list(ROOT_NAMES)
        assert [r["name"] for r in current_roots] == list(ROOT_NAMES)
        for old_root, current_root, published_root in zip(historical_roots, current_roots, roots):
            old_raw = physical(Path(old_root["path"]))[0]
            assert old_raw == physical(Path(published_root["path"]))[0]
            current_raw = physical(Path(current_root["path"]))[0]
            assert {k: pin(current_raw)[k] for k in ("bytes", "sha256")} == {k: current_root[k] for k in ("bytes", "sha256")}
            if old_root["name"] != "hia-cold-qualification-driver":
                assert current_raw == old_raw
            else:
                assert current_raw != old_raw
                assert driver_derivation["product"] == {k: pin(current_raw)[k] for k in ("bytes", "sha256")}
        selected_labels = {
            "cold_qualification_driver-core", "cold_qualification_driver-project",
            "cold_qualification_driver-flat-cold-bulk-word", "current-qualification-driver",
            "cold_qualification_driver_packer-core", "cold_qualification_driver_packer-project",
            "cold_qualification_driver_packer-flat-v1", "cold_qualification_driver_packer-v1-filter",
        }
        size_chain = []
        for number, call in enumerate(preseed["invocations"]):
            if call["label"] not in selected_labels:
                continue
            row = {"number": number, **call, "raw_files": {}}
            for extension, field in (("stdin", "input"), ("stdout", "stdout"), ("stderr", "stderr")):
                path = output / "preseed/calls" / ("%03d-" % number + call["label"] + "." + extension + ".bin")
                raw = physical(path)[0]
                assert {k: pin(raw)[k] for k in ("bytes", "sha256")} == call[field]
                row["raw_files"][extension] = {"path": str(path), **pin(raw)}
            size_chain.append(row)
        assert {row["label"] for row in size_chain} == selected_labels
        report["actual_native_driver_encoding_projection_codegen_packing"] = size_chain
        report["original_native_size_predicates_unmodified"] = True
        report["complete_native_current_driver_derivation"] = driver_derivation
        report["all_six_unchanged_current_roots_full_bytes_equal"] = True
'''
    edit(anchor,anchor+extra)
    edit('preserved_f25_paths','preserved_f26_paths',2)
    edit('f25_nominal_and_history_source_pins_preserved','f26_nominal_and_history_source_pins_preserved')
    edit('hepta.static-core-policy.actual-native-source-authoring.v1','hepta.cold-fixed-write.actual-native-source-authoring.v1')
    edit('hepta.static-core-policy.complete-authoring-before-after.v1','hepta.cold-fixed-write.complete-authoring-before-after.v1')
    edit('hepta.f26-source-authoring.complete-evidence-inventory.v1','hepta.f26-fixed-write-source-authoring.complete-evidence-inventory.v1')
    edit('STATIC_CORE_SOURCE_AUTHORING_STAGE','COLD_FIXED_WRITE_SOURCE_AUTHORING_STAGE')
    edit('STATIC_CORE_NATIVE_SOURCE_AUTHORING_PASS','COLD_FIXED_WRITE_NATIVE_SOURCE_AUTHORING_PASS')
    assert len(edits)==33,len(edits)
    inverse=text
    for e in reversed(edits):
        assert inverse.count(e['after'])==e['count'],e
        inverse=inverse.replace(e['after'],e['before'])
    assert inverse==base
    ast.parse(text)
    trust=('pin','save','physical','unique_object','reject_constant','data_json','write_exact','leaves','complete_tree','comparison_bytes')
    old_tree=ast.parse(base);new_tree=ast.parse(text)
    for name in trust:
        old=next(n for n in old_tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
        new=next(n for n in new_tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
        assert ast.get_source_segment(base,old)==ast.get_source_segment(text,new)
    actual=pin(text.encode())
    expected={'bytes':38263,'git_blob':'6188c68d56242fb6968346fa7b68e5ef9afb0fea',
              'sha256':'6201e9f47fe2357f48aa8b7d935b5de258fd49445a80097a5f57ae83c8fab3e0'}
    for name,value in [('payload.json',raw),('payload.json.gz',compressed),('payload-carrier.json',carrier),
                       ('native_source_author.py',text.encode()),('expected-contract-comparison-only.json',new_contract),
                       ('inverse-edits.json',dumped(edits))]:
        (OUT/name).write_bytes(value)
    (OUT/'native-author.patch').write_text(''.join(difflib.unified_diff(base.splitlines(keepends=True),text.splitlines(keepends=True),
                                      fromfile='actual-f26-native-author.py',tofile='fixed-write-native-author.py')))
    result={'schema':'hepta.fixed-write.unexecuted-author-exact-recovery.v1',
            'base_author':pin(base.encode()),'payload':pin(raw),'compressed':pin(compressed),
            'carrier':pin(carrier),'recovered_author':actual,'required_prior_author':expected,
            'prior_author_exactly_recovered':actual==expected,'edits':len(edits),
            'whole_inverse_equal':True,'ten_trust_functions_full_bytes_equal':True,
            'native_executed':False,'new_source_worktree_created':False,
            'after_tree':after_tree,'after_files':8603,'after_bytes':after_bytes,
            'expected_contract':pin(new_contract),'original_tree_merkle_nodes_verified':len(original)}
    (OUT/'exact-recovery-report.json').write_bytes(dumped(result))
    print(json.dumps(result,sort_keys=True))
    assert actual==expected,(actual,expected)


if __name__=='__main__':
    main()
