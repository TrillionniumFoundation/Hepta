from pathlib import Path
import ast
import difflib
import hashlib
import json

BASE = Path('/tmp/hia-native-budgeted-projection-001')
OLD = Path('/tmp/hia-generic-budgeted-core-001')
DEST = BASE / 'packet-module-readback-v1'
DEST.mkdir(mode=0o700)

EXTRA = r"""
def check_actual_native_packet_lineage(source, prepared):
    helper = raw(BUILD / 'native_packet_lineage.py')
    assert pin(helper)['git_blob'] == '882dcec09453af9f9f3a7720beeb52e4fd969a23'
    namespace = {'__name__': '__retained_pure_data_lineage__'}
    # This reuses the original audited pure-data predicate. It does not claim
    # an independent implementation of the lineage validator or semantic proof.
    exec(compile(helper, str(BUILD / 'native_packet_lineage.py'), 'exec'), namespace)
    originals = {label: fixed(Path(row['path']), row)
                 for label, row in CONFIG['native_lineage']['files'].items()}
    for label, row in CONFIG['native_lineage']['files'].items():
        assert stat.S_IMODE(Path(row['path']).lstat().st_mode) == row['mode']
    lineage, modules = namespace['validate_native_lineage'](
        CONFIG, originals, raw(source / CONFIG['actual_program_source']),
        raw(source / CONFIG['actual_partition']), raw(source / CONFIG['actual_core_source']))
    assert lineage == prepared['native_lineage'] == doc(OUT / '00-prepare/NATIVE_LINEAGE.json')
    assert prepared['hosted_whole_core_body_ssa_resource_admission'] is True
    assert prepared['host_reference_used_as_frontend_input'] is False
    assert prepared['input_kind'] == CONFIG['input_kind'] == 'linked-core'
    assert prepared['complete_hia_pin'] == CONFIG['actual_program_source_pin']
    assert raw(OUT / '00-prepare/complete.core.json') == originals['syntax.stdout']
    assert raw(OUT / '00-prepare/native.packet.bin') == originals['projection.packet']
    for i, module in enumerate(modules):
        path = OUT / '00-prepare' / ('module' + str(i) + '.json')
        assert raw(path) == module
        front = OUT / (str(i+1).zfill(2) + '-frontend' + str(i))
        specification, child = doc(front / 'SPEC.json'), doc(front / 'CHILD_RESULT.json')
        assert specification['input']['path'] == str(path)
        assert fixed(Path(specification['input']['path']), specification['input']) == module
        assert child['input_pin'] == pin(module)
        assert prepared['modules'][i]['input_pin'] == pin(module)
        assert prepared['modules'][i]['input_is_actual_native_packet_slice'] is True
    return {'original_lineage_predicate_reused': True,
            'additional_project_imports': 0, 'additional_native_calls': 0,
            'complete_original_files': len(originals), 'lineage': lineage}


def read_all_original_files():
    files = {}
    for path in sorted(OUT.rglob('*')):
        before = path.lstat()
        assert not stat.S_ISLNK(before.st_mode), str(path)
        if stat.S_ISDIR(before.st_mode):
            continue
        assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1, str(path)
        stamp = physical(path)
        data = raw(path)
        assert physical(path) == stamp, str(path)
        files[path.relative_to(OUT).as_posix()] = {
            **pin(data), 'mode': stat.S_IMODE(before.st_mode), 'physical': stamp}
    declared = doc(OUT / 'OUTPUT_MANIFEST.json')['files']
    assert set(files) == set(declared) | {'OUTPUT_MANIFEST.json', 'RESULT.json'}
    for name, row in declared.items():
        assert {k: files[name][k] for k in ('bytes','sha256','git_blob','mode','physical')} == {
            k: row[k] for k in ('bytes','sha256','git_blob','mode','physical')}
    return files


def complete_reference_data_comparison(result):
    rows = {}
    for phase, expected in CONFIG['reference_build']['phases'].items():
        for name, binding in expected.items():
            # The old product metadata remain fixed data; their prior physical
            # identities are not assigned to this newly executed ordinary build.
            phase_index = ['prepare','frontend0','frontend1','object0','object1','link','inspect'].index(phase)
            actual_path = OUT / (str(phase_index).zfill(2) + '-' + phase) / name
            reference = fixed(Path(binding['path']), binding)
            actual = raw(actual_path)
            assert actual == reference
            assert stat.S_IMODE(actual_path.lstat().st_mode) == binding['mode']
            reported = result['complete_reference_output_comparisons'][phase][name]
            assert reported['complete_bytes_equal'] is True
            assert reported['actual'] == reported['reference'] == pin(actual)
            rows[phase + '/' + name] = pin(actual)
    assert len(rows) == 12
    return rows

"""

rows=[]
for case, old_name, config_pin, domain in [
 ('inline8724','inline-native-readback-v1','ef3ac889d373ba1300d1b797564d6fdcb6cffd61','actual-native-packet-inline8724-hosted-whole-core-admission'),
 ('capacity8262','native-readback-v1','40a0100455b2cb37c0bf39db9f80990d78287c6c','actual-native-packet-capacity8262-hosted-whole-core-admission')]:
    out=DEST/case;out.mkdir(mode=0o700)
    old=(OLD/old_name/'read_originals.py').read_text()
    edits=[]
    def replace(before,after,count=1):
        nonlocal_holder=None
        global dummy
        assert current[0].count(before)==count,(case,before,current[0].count(before))
        current[0]=current[0].replace(before,after)
        edits.append({'before':before,'after':after,'count':count})
    current=[old]
    old_build='BUILD = BASE / "inline-native-v1" / "observation"' if case=='inline8724' else 'BUILD = BASE / "native-witness-v2"'
    replace(old_build,'BUILD = Path('+repr(str(BASE/'native-packet-module-v2'/case))+')')
    replace("OUT/'00-prepare/projection/complete.core.json'","OUT/'00-prepare/complete.core.json'")
    old_schema='hepta.audit.generic-inline-compiler-build.v1' if case=='inline8724' else 'hepta.audit.generic-budgeted-capacity-build.v1'
    replace('assert result["schema"] == '+repr(old_schema).replace("'",'"'),'assert result["schema"] == "hepta.audit.native-packet-module-build.v1"')
    old_domain='explicit-whole-program-8724-operation-inline-compiler' if case=='inline8724' else 'explicit-whole-program-8262-operation-witness'
    replace('assert result["observation_domain"] == "'+old_domain+'"','assert result["observation_domain"] == "'+domain+'"')
    replace('assert prepared["complete_input_pin"] == CONFIG["actual_program_source_pin"]','assert prepared["complete_input_pin"] == CONFIG["actual_core_source_pin"]')
    replace('OUT / "00-prepare/projection/projection.json"','OUT / "00-prepare/projection.json"')
    replace('CONFIG["source_data"]["projection"]','CONFIG["core_reference"]["projection"]',2)
    replace('CONFIG["source_data"]["requests"]','CONFIG["core_reference"]["requests"]',2)
    replace('    emission = doc(EMISSION / "RESULT.json")','    assert pin(raw(BUILD / "INPUTS.json"))["git_blob"] == "'+config_pin+'"\n    emission = doc(EMISSION / "RESULT.json")')
    replace('    (HERE/"SOURCE_RELATION.json").write_text(', '    lineage_result = check_actual_native_packet_lineage(source, prepared)\n    reference_result = complete_reference_data_comparison(result)\n    all_files = read_all_original_files()\n    (HERE/"ACTUAL_FILES.json").write_text(json.dumps(all_files,sort_keys=True,indent=2)+"\\n")\n    (HERE/"SOURCE_RELATION.json").write_text(')
    replace('    (HERE / "READBACK.json").write_text(', '    summary.update(actual_native_lineage=lineage_result, complete_reference_files=reference_result,\n                   actual_all_original_files=len(all_files), actual_all_original_bytes=sum(r["bytes"] for r in all_files.values()),\n                   hosted_whole_core_body_ssa_resource_admission=True, actual_packet_slices_to_frontends=True)\n    (HERE / "READBACK.json").write_text(')
    replace('\ndef main():','\n'+EXTRA+'\ndef main():')
    new=current[0]
    inverse=new
    for e in reversed(edits):
        assert inverse.count(e['after'])==e['count'],e['after']
        inverse=inverse.replace(e['after'],e['before'])
    assert inverse==old
    ast.parse(new)
    (out/'retained_reader.py').write_text(old)
    (out/'read_originals.py').write_text(new)
    (out/'SOURCE.diff').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='retained-reader',tofile='actual-native-packet-reader')))
    (out/'EDITS.json').write_text(json.dumps(edits,indent=2,sort_keys=True)+'\n')
    old_fns={n.name:ast.get_source_segment(old,n) for n in ast.parse(old).body if isinstance(n,ast.FunctionDef)}
    new_fns={n.name:ast.get_source_segment(new,n) for n in ast.parse(new).body if isinstance(n,ast.FunctionDef)}
    result={'case':case,'original_functions':len(old_fns),'unchanged_functions':[n for n in old_fns if old_fns[n]==new_fns[n]],'changed_functions':[n for n in old_fns if old_fns[n]!=new_fns[n]],'added_functions':[n for n in new_fns if n not in old_fns],'complete_inverse_equal':True,'reader_bytes':len(new.encode()),'reader_git_blob':hashlib.sha1(b'blob '+str(len(new.encode())).encode()+b'\0'+new.encode()).hexdigest(),'project_imports':0,'native_calls':0}
    (out/'SOURCE_REVIEW.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');rows.append(result)
print(json.dumps(rows,sort_keys=True))
