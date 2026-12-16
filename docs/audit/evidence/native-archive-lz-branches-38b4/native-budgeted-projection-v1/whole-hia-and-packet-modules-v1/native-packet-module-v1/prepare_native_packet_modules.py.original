"""Freeze two original seven-stage carriers around actual native packet inputs.

Standard-library data preparation only.  No project import or product invocation.
"""
from pathlib import Path
import ast
import copy
import difflib
import hashlib
import importlib.util
import json
import os
import stat
import sys

D = Path('/tmp/hia-native-budgeted-projection-001')
S = D / 'source'
ROOT = D / 'native-packet-module-v1'
BASES = {
    'inline8724': Path('/tmp/hia-generic-budgeted-core-001/inline-native-v1/observation'),
    'capacity8262': Path('/tmp/hia-generic-budgeted-core-001/native-witness-v2'),
}
HEAD = '00497314c77a1858587cfc55431694d509295824'
TREE = '9341a86307164abdc8dc8cd61e1c3d1a9f987cc0'
PHASES = ('prepare', 'frontend0', 'frontend1', 'object0', 'object1', 'link', 'inspect')


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def js(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False) + '\n').encode()


def row(path, group):
    path = Path(path)
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and not path.is_symlink()
    raw = path.read_bytes()
    after = path.lstat()
    fields = lambda x: (x.st_dev, x.st_ino, x.st_mode, x.st_nlink, x.st_uid, x.st_gid,
                        x.st_size, x.st_mtime_ns, x.st_ctime_ns)
    assert fields(before) == fields(after)
    return {'path': str(path), 'group': group, 'mode': stat.S_IMODE(after.st_mode), **pin(raw)}


def save(path, raw):
    with path.open('xb') as f:
        f.write(raw)
    path.chmod(0o644)
    assert path.read_bytes() == raw
    return pin(raw)


def functions(text):
    lines = text.splitlines(True)
    return {n.name: ''.join(lines[n.lineno - 1:n.end_lineno]) for n in ast.parse(text).body
            if isinstance(n, ast.FunctionDef)}


def replace_once(text, before, after):
    assert text.count(before) == 1, (text.count(before), before[:120])
    return text.replace(before, after, 1)


def assign(text, name, value):
    node = next(n for n in ast.parse(text).body if isinstance(n, ast.Assign)
                and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id == name)
    lines = text.splitlines(True)
    return ''.join(lines[:node.lineno - 1]) + name + ' = ' + repr(value) + '\n' + ''.join(lines[node.end_lineno:])


def main():
    ROOT.mkdir(mode=0o700)
    index = json.loads((D / 'ORDINARY_SOURCE_FILES.json').read_bytes())
    assert (index['source_commit'], index['source_tree']) == (HEAD, TREE)
    source_files = {}
    for value in index['files']:
        path = value['path']
        actual = row(S / path, 'current_source')
        assert {k:actual[k] for k in ('bytes','sha256','git_blob')} == {k:value[k] for k in ('bytes','sha256','git_blob')}
        source_files[path] = {k: actual[k] for k in ('bytes','sha256','git_blob','mode')}
    assert len(source_files) == 188
    prepare = (D / 'native_module_prepare.txt').read_text()
    outer_helpers = (D / 'native_module_outer_helpers.txt').read_text()
    lineage_bytes = (D / 'native_packet_lineage.py').read_bytes()
    ast.parse(lineage_bytes)
    publication = []
    for name, base in BASES.items():
        out = ROOT / name
        out.mkdir(mode=0o700)
        retained_dir = out / 'retained'
        retained_dir.mkdir(mode=0o700)
        original = json.loads((base / 'INPUTS.json').read_bytes())
        config = copy.deepcopy(original)
        config.update({'schema':'hepta.audit.native-packet-module-inputs.v1',
                       'source_candidate':HEAD,'source_tree':TREE,'source_root':str(S),
                       'source_files':source_files,'input_kind':'linked-core',
                       'scope':'actual complete native syntax/Core identity and native packet slices; hosted body admission; data-only final ELF'})
        config['recovery'] = {'kind':'new immutable native-packet module binding',
                              'source_files':188, 'candidate_source_is_complete_repository':False,
                              'old_physical_stamps_inherited':False, 'retained_component_calls_repeated':False,
                              'syntax_or_projection_calls_repeated':False,
                              'original_module_reference_source':original['source_candidate']}
        config['retained_author_config'] = row(base / 'INPUTS.json', 'retained_author_config')
        core_rel = ('examples/hia_bootstrap/selfhost_private_header_inline.core.json' if name == 'inline8724'
                    else 'examples/hia_capacity/generic_budgeted_8262.core.json')
        config['actual_core_source'] = core_rel
        config['actual_core_source_pin'] = pin((S / core_rel).read_bytes())
        core_reference_dir = (Path('/tmp/hia-private-header-inline-core-002/source-data-attempt001/core-requests')
                              if name == 'inline8724' else
                              Path('/tmp/hia-generic-budgeted-core-001/source-data-attempt001/core-requests'))
        config['core_reference'] = {key: row(core_reference_dir / (key+'.json'), 'retained_core_reference')
                                    for key in ('projection', 'requests')}
        syntax = D / 'whole-hia-syntax-v1/attempt001'
        project = D / 'ordinary-v1/attempt001'
        syntax_call = syntax / 'phase/calls' / ('01-inline8724-core' if name == 'inline8724' else '02-capacity8262-core')
        project_call = project / 'phase' / name
        file_paths = {
            'syntax.phase':syntax/'phase/RESULT.json','syntax.outer':syntax/'RESULT.json',
            'syntax.owner':syntax/'owner.json','syntax.call':syntax_call/'RESULT.json',
            'syntax.readback':Path('/tmp/hia-root-active-38b4/whole-hia-syntax-original-peer-v1/results/READBACK.json'),
            'syntax.stdin':syntax_call/'stdin.bin','syntax.stdout':syntax_call/'stdout.bin',
            'syntax.stderr':syntax_call/'stderr.bin',
            'projection.phase':project/'phase/RESULT.json','projection.outer':project/'RESULT.json',
            'projection.owner':project/'owner.json','projection.child':project_call/'CHILD_RESULT.json',
            'projection.process':project_call/'PROCESS.json','projection.capture':project_call/'CAPTURE.json',
            'projection.input':project_call/'source.before.bin','projection.after':project_call/'source.after.bin',
            'projection.output':project_call/'output.after.bin','projection.packet':project_call/'packet.bin',
            'projection.readback':D/'ordinary-readback-v1/READBACK.json',
            'projection.module0':project_call/'module00.json','projection.module1':project_call/'module01.json',
        }
        syntax_result = json.loads((syntax_call / 'RESULT.json').read_bytes())
        project_result = json.loads((project / 'phase/RESULT.json').read_bytes())
        config['native_lineage'] = {
            'case_name':name,'files':{k:row(v,'actual_native_lineage') for k,v in file_paths.items()},
            'assembly_path':syntax_result['image_path'],
            'assembly_pin':{k:syntax_result['image_before'][k] for k in ('bytes','sha256','git_blob')},
            'projector_image_pin':project_result['producer']['products']['flat'],
            'canonical_core_source':core_rel,
            'join':'complete immutable Core bytes; original process order unchanged',
            'normal_component_production':False,
        }
        reference = base / 'attempt001'
        products = {'prepare':[], 'frontend0':['output.bin','packet-assembly.hepta'],
                    'frontend1':['output.bin','packet-assembly.hepta'],
                    'object0':['output.bin'],'object1':['output.bin'],
                    'link':['output.bin','normal-link-frame.bin'],
                    'inspect':['linked-image.elf','descriptor.bin','ENTRY.json','OBJECT_TABLES.json']}
        config['reference_build'] = {'result':row(reference/'RESULT.json','retained_module_reference'), 'phases':{}}
        for i, phase in enumerate(PHASES):
            stage = reference / (str(i).zfill(2)+'-'+phase)
            config['reference_build']['phases'][phase] = {
                'process':row(stage/'PROCESS.json','retained_module_reference'),
                'child':row(stage/'CHILD_RESULT.json','retained_module_reference'),
                'products':{filename:row(stage/filename,'retained_module_reference') for filename in products[phase]}}
        # Old author roots remain their actual paths; all bytes are separately
        # bound to the current 188-source closure rather than relabeling old pins.
        extras = [config['retained_author_config'], *config['core_reference'].values(),
                  *config['native_lineage']['files'].values(), config['reference_build']['result']]
        for relative, expected in original['source_files'].items():
            actual = row(Path(original['source_root'])/relative, 'retained_author_source')
            assert {k:actual[k] for k in ('bytes','sha256','git_blob','mode')} == expected
            assert source_files[relative] == expected
            extras.append(actual)
        for phase in config['reference_build']['phases'].values():
            extras.extend([phase['process'], phase['child'], *phase['products'].values()])
        by_path = {value['path']:value for value in config['producer_files']}
        for value in extras:
            if value['path'] in by_path:
                old = by_path[value['path']]
                assert all(old[k] == value[k] for k in ('bytes','sha256','git_blob','mode'))
            else:
                config['producer_files'].append(value)
                by_path[value['path']] = value
        config_pin = save(out/'INPUTS.json',js(config))
        interpreter = Path('/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python3.12')
        current_stat = interpreter.stat()
        host = json.loads((base/'HOST_INTERPRETER.json').read_bytes())
        assert host['pin'] == pin(interpreter.read_bytes())
        assert (current_stat.st_uid,current_stat.st_gid,stat.S_IMODE(current_stat.st_mode),current_stat.st_nlink) == (65534,65534,0o755,1)
        host['physical'] = [current_stat.st_dev,current_stat.st_ino,current_stat.st_mode,current_stat.st_nlink,
                            current_stat.st_uid,current_stat.st_gid,current_stat.st_size,
                            current_stat.st_mtime_ns,current_stat.st_ctime_ns]
        host['prior_attempt'] = 'retained ordinary whole-source module observation'
        host['prior_attempt_status'] = 'not inherited; current fixed interpreter captured independently'
        host_pin = save(out/'HOST_INTERPRETER.json',js(host))
        old_outer = (base/'observe_module_build.py').read_text()
        old_phase = (base/'component_phase.py').read_text()
        for file in ['observe_module_build.py','component_phase.py','INPUTS.json','HOST_INTERPRETER.json']:
            save(retained_dir/file,(base/file).read_bytes())
        outer = assign(assign(old_outer,'INPUTS_PIN',config_pin),'HOST_INTERPRETER_PIN',host_pin)
        outer = replace_once(outer, '"HOST_INTERPRETER.json"}', '"HOST_INTERPRETER.json", "native_packet_lineage.py"}')
        outer = replace_once(outer, 'def main():\n', outer_helpers+'def main():\n')
        old_schema = ('hepta.audit.generic-inline-compiler-build.v1' if name=='inline8724'
                      else 'hepta.audit.generic-budgeted-module-build.v1')
        # The original capacity carrier schema may differ; bind its actual value.
        main_ast = next(n for n in ast.parse(old_outer).body if isinstance(n,ast.FunctionDef) and n.name=='main')
        result_assign = next(n for n in ast.walk(main_ast) if isinstance(n,ast.Assign)
                             and any(isinstance(t,ast.Name) and t.id=='result' for t in n.targets))
        old_schema = ast.literal_eval(result_assign.value)['schema']
        outer = replace_once(outer, '"schema": "'+old_schema+'"',
                             '"schema": "hepta.audit.native-packet-module-build.v1"')
        domain = ast.literal_eval(result_assign.value)['observation_domain']
        outer = replace_once(outer, '"observation_domain": "'+domain+'"',
                             '"observation_domain": "actual-native-packet-'+name+'-hosted-whole-core-admission"')
        outer = replace_once(outer, 'author_verification = verify_generic_source_data(config)',
                             'author_verification = verify_retained_author(config)')
        outer = replace_once(outer, '        producer_verification = verify_current_producers(config)',
                             '        reference_verification = verify_reference_products(config)\n'
                             '        save_json(out / "REFERENCE_PRODUCERS.json", reference_verification)\n'
                             '        producer_verification = verify_current_producers(config)')
        outer = replace_once(outer, '        stage_paths = {}\n',
                             '        stage_paths = {}\n        reference_comparisons = {}\n')
        outer = replace_once(outer, '                raise ValueError("first failed phase: " + phase)\n',
                             '                raise ValueError("first failed phase: " + phase)\n'
                             '            reference_comparisons[phase] = compare_complete_reference_outputs(config, phase, stage)\n')
        outer = replace_once(outer, '        result["completed_native_component_calls"] = count\n',
                             '        result["completed_native_component_calls"] = count\n'
                             '        result["complete_reference_output_comparisons"] = reference_comparisons\n'
                             '        result["hosted_whole_core_body_ssa_resource_admission"] = True\n'
                             '        result["actual_native_packet_slices_to_frontends"] = True\n')
        phase = assign(old_phase,'INPUTS_PIN',config_pin)
        begin = phase.index('        if args.phase == "prepare":\n')
        end = phase.index('        else:\n            requests_raw = read_bound("source_requests",',begin)
        phase = phase[:begin] + prepare + phase[end:]
        phase = replace_once(phase,'"schema": "hepta.audit.generic-budgeted-module-phase.v1"',
                             '"schema": "hepta.audit.native-packet-module-phase.v1"')
        ast.parse(outer);ast.parse(phase)
        old_of,new_of = functions(old_outer),functions(outer)
        old_pf,new_pf = functions(old_phase),functions(phase)
        assert all(new_of[k] == v for k,v in old_of.items() if k != 'main')
        assert all(new_pf[k] == v for k,v in old_pf.items() if k != 'main')
        assert old_outer[old_outer.index('    except BaseException as error:',old_outer.index('def main():')):] == outer[outer.index('    except BaseException as error:',outer.index('def main():')):]
        assert old_phase[old_phase.index('        else:\n            requests_raw = read_bound("source_requests",'):] == phase[phase.index('        else:\n            requests_raw = read_bound("source_requests",'):]
        save(out/'observe_module_build.py',outer.encode())
        save(out/'component_phase.py',phase.encode())
        save(out/'native_packet_lineage.py',lineage_bytes)
        save(out/'observation_io.py',(base/'observation_io.py').read_bytes())
        save(out/'prepare_observer_inputs.py',Path(__file__).read_bytes())
        save(out/'OUTER.diff',''.join(difflib.unified_diff(old_outer.splitlines(True),outer.splitlines(True),fromfile='original/observe_module_build.py',tofile='bound/observe_module_build.py')).encode())
        save(out/'PHASE.diff',''.join(difflib.unified_diff(old_phase.splitlines(True),phase.splitlines(True),fromfile='original/component_phase.py',tofile='bound/component_phase.py')).encode())
        manifest_files = ['INPUTS.json','prepare_observer_inputs.py','observation_io.py',
                          'component_phase.py','observe_module_build.py','HOST_INTERPRETER.json','native_packet_lineage.py']
        save(out/'OBSERVER_FILES.json',js({'schema':'hepta.current-budgeted-observer-files.v1',
                                        'files':{p:pin((out/p).read_bytes()) for p in manifest_files}}))
        static = {'case':name,'current_source_commit':HEAD,'current_source_tree':TREE,
                  'source_files':len(source_files),'retained_author_source_files':len(original['source_files']),
                  'producer_files':len(config['producer_files']),
                  'original_outer_functions_unchanged':[k for k in old_of if k!='main'],
                  'original_phase_helpers_unchanged':[k for k in old_pf if k!='main'],
                  'original_native_and_inspect_branches_and_finally_byte_equal':True,
                  'original_outer_exception_finally_tail_byte_equal':True,
                  'original_run_stage_pin':pin(old_of['run_stage'].encode()),
                  'original_limits':config['limits'],'native_invocations':0,'project_imports':0,
                  'actual_native_packet_frontend_input':True,'hosted_whole_core_admission_retained':True,
                  'original_process_order_rewritten':False,
                  'files':{p:pin((out/p).read_bytes()) for p in manifest_files+['OBSERVER_FILES.json','OUTER.diff','PHASE.diff']}}
        save(out/'STATIC.json',js(static))
        publication.append(static)
    save(ROOT/'BINDINGS.json',js(publication))
    print(json.dumps({'status':'FROZEN_UNEXECUTED','source_files':188,'cases':[
        {'name':r['case'],'producer_files':r['producer_files'],'outer':r['files']['observe_module_build.py'],
         'phase':r['files']['component_phase.py'],'inputs':r['files']['INPUTS.json']} for r in publication]},sort_keys=True))


if __name__ == '__main__':
    main()
