"""Prepare only data bindings for the retained complete construct/export reader."""
from pathlib import Path
import ast
import difflib
import hashlib
import json

ROOT = Path(__file__).resolve().parent

def pin(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
        git_blob=hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest())

def functions(text):
    return {node.name: ast.get_source_segment(text, node) for node in ast.walk(ast.parse(text))
            if isinstance(node, ast.FunctionDef)}

def main():
    old = (ROOT / 'read_original_baseline.py').read_bytes()
    assert pin(old)['git_blob'] == 'cc5f11f12cbdde29a685093218ebfbb889b14ca5'
    source = old.decode()
    constants = {node.targets[0].id:node for node in ast.parse(source).body
                 if isinstance(node, ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0], ast.Name)}
    old_fields = ('ARCHIVE_BYTES','ARCHIVE_SHA','HEAD','TREE','RUNNER','RUNNER_TREE','SOURCE','EVIDENCE')
    new_fields = ('RUN_ID','JOB_ID','ARTIFACT_ID','ARCHIVE_MEMBERS','EXPANDED_BYTES',
                  'SOURCE_COUNT','SOURCE_BYTES','NATIVE_SOURCE_BYTES','OBSERVER_BLOB')
    changes = [(ast.get_source_segment(source, constants[name])+'\n', name+' = None\n', 1) for name in old_fields]
    additions = ''.join(name+' = None\n' for name in new_fields)
    changes.append(('HEADER_NAMES = ', additions+'HEADER_NAMES = ', 1))
    changes += [
        ('run_id=49538392332','run_id=RUN_ID',2),
        ('job_id=152520728057','job_id=JOB_ID',1),
        ('artifact_id=16882430687','artifact_id=ARTIFACT_ID',2),
        ('len(infos) == 2036','len(infos) == ARCHIVE_MEMBERS',1),
        ('sum(i.file_size for i in infos) == 465199024','sum(i.file_size for i in infos) == EXPANDED_BYTES',1),
        ("=='9093b3e7390e32f0729b89a249e2f2c643915516'",'==OBSERVER_BLOB',1),
        ('==11247','==SOURCE_COUNT',2),
        ('==704642940','==SOURCE_BYTES',2),
        ('source_bytes=704642940','source_bytes=SOURCE_BYTES',1),
        ('==350591078','==NATIVE_SOURCE_BYTES',1),
        ('exported_bytes=350591078','exported_bytes=NATIVE_SOURCE_BYTES',1),
        ("physical_scope='All 1948 explicitly captured inputs have complete original physical stamps; all 11247 source records retain bytes/mode/Git, not an invented full physical snapshot.'",
         "physical_scope=f'All 1948 explicitly captured inputs have complete original physical stamps; all {SOURCE_COUNT} source records retain bytes/mode/Git, not an invented full physical snapshot.'",1),
    ]
    guard = ('# Fixed actual inputs are required before any archive read or output write.\n'
             'assert all(value is not None for value in (\n'
             '    ARCHIVE_BYTES, ARCHIVE_SHA, HEAD, TREE, RUNNER, RUNNER_TREE, SOURCE, EVIDENCE,\n'
             '    RUN_ID, JOB_ID, ARTIFACT_ID, ARCHIVE_MEMBERS, EXPANDED_BYTES, SOURCE_COUNT,\n'
             '    SOURCE_BYTES, NATIVE_SOURCE_BYTES, OBSERVER_BLOB,\n'
             ")), 'actual construct/export data inputs are UNBOUND'\n\n")
    changes.append(('OUT.mkdir(mode=0o700, exist_ok=False)\n',guard+'OUT.mkdir(mode=0o700, exist_ok=False)\n',1))
    current = source
    for before, after, count in changes:
        assert current.count(before)==count, (before,current.count(before),count)
        current=current.replace(before,after)
    inverse=current
    for before, after, count in reversed(changes):
        assert inverse.count(after)==count, (after,inverse.count(after),count)
        inverse=inverse.replace(after,before)
    assert inverse==source
    assert functions(current)==functions(source)
    bound_names={node.targets[0].id:ast.literal_eval(node.value) for node in ast.parse(current).body
                 if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name)
                 and isinstance(node.value,ast.Constant)}
    assert all(bound_names[name] is None for name in old_fields+new_fields)
    for text in ('assert len(captured)==1948', "assert text.count('execveat(')==build['execveat']==875",
                 "assert build['total_nodes']==sum(s['nodes'] for s in build['stages'])==4751",
                 "assert build['installed_count']==48 and len(build['installed'])==48"):
        assert source.count(text)==current.count(text)==1
    review=dict(schema='hia.actual-construct-export-data-unbound-review.v1',
        status='STATIC_UNBOUND_NOT_EXECUTED', original=pin(old), updated=pin(current.encode()),
        complete_inverse=True, whole_functions_unchanged=len(functions(source)),
        unbound_fields=list(old_fields+new_fields), data_reader_executed=False,
        product_imported=False, native_executed=False, vm_executed=False,
        original_180_second_owner_decode_unchanged=True,
        original_native_limits_and_semantic_counts_unchanged=True,
        original_captured_count=1948,original_execveat_count=875,
        source_byte_mode_tree_maps_and_all_zip_members_checked_by_original_reader=True,
        manifest_projection_required='Original raw rows use archive_mode. Cold consumer uses zip_mode; project the same integer and preserve every original byte, pin, CRC and compression size.',
        extra_fixed_data_inputs=['original-sources/build-plan.json','original-sources/owner-author.py'],
        transport_wrapper_not_created=True, native_qualification_granted=False)
    outputs={
        'read_original_unbound.py':current.encode(),
        'CHANGES.json':(json.dumps(changes,indent=2)+'\n').encode(),
        'STATIC_REVIEW.json':(json.dumps(review,sort_keys=True,indent=2)+'\n').encode(),
        'SOURCE.diff':''.join(difflib.unified_diff(source.splitlines(True),current.splitlines(True),
            fromfile='original/read_original.py',tofile='unbound/read_original.py')).encode(),
    }
    out=ROOT/'after';out.mkdir(mode=0o700)
    for name,raw in outputs.items():
        with (out/name).open('xb') as stream:stream.write(raw)
    print(json.dumps({name:pin(raw) for name,raw in outputs.items()},sort_keys=True,indent=2))

if __name__=='__main__':main()
