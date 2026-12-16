"""Freeze two independent positive compiler observations; no project/native execution."""
from pathlib import Path
import ast
import copy
import difflib
import hashlib
import json
import os
import stat
import sys

P = Path('/tmp/hia-private-header-core128-001')
ROOT = P / 'ordinary-experiment-v1'
SOURCE = ROOT / 'source'
OLD = P / 'ordinary-original'
MONO = Path('/tmp/hia-native-frame-opt-001/private-state/native-ordinary')
BUILD = P / 'native-audit-v1/attempt001'
REF = ROOT / 'references'
REF.mkdir(mode=0o700)

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()

def write(path, raw, mode=0o644):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f:
        f.write(raw)
    path.chmod(mode)

def row(path):
    return {'path': str(path), **pin(path.read_bytes()), 'mode': stat.S_IMODE(path.stat().st_mode)}

def stamp(s):
    return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]

def copied(label, path):
    b = path.read_bytes()
    dest = REF / label
    write(dest, b, 0o400)
    assert dest.read_bytes() == b
    return dest

common = {}
common['phase'] = copied('monolithic-phase.json', MONO / 'attempt001/phase/RESULT.json')
common['outer'] = copied('monolithic-outer.json', MONO / 'attempt001/RESULT.json')
common['readback'] = copied('monolithic-readback.json', MONO / 'ORIGINAL_READBACK.json')
b3 = copied('predecessor-B3.flat', MONO / 'original/inputs/compiler.flat')
candidate = copied('candidate-monolithic.flat', MONO / 'attempt001/phase/candidate-compiler.flat')
b3_review = copied('predecessor-B3-readback.json', OLD / 'reference-readback.json')
build_review = copied('module128-readback.json', P / 'native-readback-v1/READBACK.json')
case_refs = {}
for case, label in [('original', '01-reference-original'), ('candidate', '02-reference-candidate')]:
    files = dict(common)
    for key, basename in [('call_result','RESULT.json'),('call_semantics','SEMANTICS.json'),
                          ('stdin','stdin.bin'),('stdout','stdout.bin'),('stderr','stderr.bin'),
                          ('output','output.full.bin'),('workspace','workspace.full.bin')]:
        files[key] = copied(case + '-' + basename, MONO / 'attempt001/phase/calls' / label / basename)
    case_refs[case] = files

oldcfg = json.loads((OLD / 'INPUTS.json').read_bytes())
nativecfg = json.loads((P / 'native-audit-v1/INPUTS.json').read_bytes())
source_files = json.loads((ROOT / 'SOURCE_FILES.json').read_bytes())
source_commit = json.loads((ROOT / 'SOURCE_COMMIT.json').read_bytes())
for rel, expected in source_files.items():
    p = SOURCE / rel
    assert pin(p.read_bytes()) == {k:expected[k] for k in ('bytes','sha256','git_blob')}
    assert stat.S_IMODE(p.stat().st_mode) == expected['mode']
host_raw = (P / 'native-audit-v1/HOST_INTERPRETER.json').read_bytes()
host = json.loads(host_raw)
host_path = Path(host['path'])
assert host_path.resolve(strict=True) == host_path
hs = host_path.lstat()
assert stamp(hs) == host['physical']
assert pin(host_path.read_bytes()) == host['pin']
assert stamp(host_path.lstat()) == stamp(hs)
build_members = json.loads((P / 'native-custody/MANIFEST.json').read_bytes())
selected = {}
for rel in oldcfg['build']['selected_files']:
    newrel = rel.replace('projection/complete-original.core.json',
                         'projection/complete-private-header.core.json')
    p = BUILD / newrel
    selected[newrel] = {**pin(p.read_bytes()), 'mode':stat.S_IMODE(p.stat().st_mode)}
expected_image = json.loads(build_review.read_bytes())['image']
assert expected_image['git_blob'] == '1b3af582ff3ebbfb83db968aae596f0cf7d540e1'
raw_observer = (OLD / 'observe_compiler.py').read_text()
raw_phase = (OLD / 'component_phase.py').read_text()
verify_template = (ROOT / 'VERIFY_ORIGINALS.template.py').read_text().rstrip()
start = raw_observer.index('def verify_originals(config):')
end = raw_observer.index('\ndef main():', start)
old_verify = raw_observer[start:end].rstrip()
all_reviews = {}

class Changes:
    def __init__(self, text):
        self.old = text
        self.new = text
        self.rows = []
    def apply(self, before, after, count=1):
        assert self.new.count(before) == count, (before[:100],self.new.count(before),count)
        self.new = self.new.replace(before, after)
        self.rows.append({'before':before,'after':after,'count':count})
    def finish(self):
        back = self.new
        for r in reversed(self.rows):
            assert back.count(r['after']) == r['count'], (r['after'][:100],back.count(r['after']),r['count'])
            back = back.replace(r['after'],r['before'])
        assert back == self.old
        ast.parse(self.new)
        return self.new

for case in ('original','candidate'):
    out = ROOT / case
    out.mkdir(mode=0o700)
    cfg = copy.deepcopy(oldcfg)
    cfg['schema'] = 'hepta.audit.private-header.compiler-observation-inputs.v1'
    cfg['case'] = case
    cfg['source_commit'] = source_commit['commit']
    cfg['source_tree'] = source_commit['tree']
    cfg['source_files'] = source_files
    cfg['source_root'] = str(SOURCE)
    cfg['source_scope'] = 'complete 157-file component dependency closure; not a full repository qualification'
    cfg['build_root'] = str(BUILD)
    cfg['build_readback_path'] = str(build_review)
    cfg['build'] = {'capsule_path':str(P/'native-custody/ORIGINALS.zip'),
                    'capsule_pin':pin((P/'native-custody/ORIGINALS.zip').read_bytes()),
                    'member_prefix':'attempt001/', 'members':build_members['members'],
                    'public_commit':'59f5de3e7adab367edfdf5f6ad55c80089f6b4f2',
                    'independent_readback':{'path':'native-readback-v1/READBACK.json',
                       'pin':pin(build_review.read_bytes()),
                       'public_commit':'59f5de3e7adab367edfdf5f6ad55c80089f6b4f2'},
                    'selected_files':selected}
    cfg['predecessor_input'] = {'path':'examples/hia_bootstrap/selfhost.hepta',
                              **{k:source_files['examples/hia_bootstrap/selfhost.hepta'][k]
                                 for k in ('bytes','sha256','git_blob')}}
    rel = 'examples/hia_bootstrap/selfhost.hepta' if case == 'original' else 'examples/hia_bootstrap/selfhost_private_header_word.hepta'
    cfg['actual_input'] = {'path':rel, **{k:source_files[rel][k] for k in ('bytes','sha256','git_blob')}}
    cfg['reference']['predecessor_expected'] = pin(b3.read_bytes())
    reference = b3 if case == 'original' else candidate
    cfg['reference']['expected'] = pin(reference.read_bytes())
    cfg['reference']['expected_workspace'] = pin(case_refs[case]['workspace'].read_bytes())
    cfg['reference']['finite_monolithic_reference_public_commit'] = '9c51fb4c0ab87771d1fe889601721eed5dbda86d'
    cfg['reference']['predecessor_lineage_fields_apply_only_to_original_B3'] = True
    cfg['predecessor_compiler_path'] = str(b3)
    cfg['reference_path'] = str(reference)
    cfg['reference_workspace_path'] = str(case_refs[case]['workspace'])
    cfg['reference_readback_path'] = str(b3_review)
    cfg['monolithic_originals'] = {key:row(path) for key,path in case_refs[case].items()}
    cfg['host_declaration_pin'] = pin(host_raw)
    cfg['host_interpreter_path'] = str(host_path)
    cfg['expected_build_image'] = expected_image
    cfg['normal_component_production_created'] = False
    cfg['normal_compiler_selection_consumed'] = False
    cfg['observation_domain'] = 'isolated-private-header128-valid-self-source'
    cfg['recovery'] = {'fresh_complete_input_observation':True,
        'original_producer_physical_stamps_remain_historical':True,
        'existing_eight_controls_are_not_rerun':True,
        'old127_observation_repeated':False,
        'actual128_module_calls_repeated':False,
        'normal_compiler_selection_changed':False,
        'reference_workspace_fill':0,
        'current_output_fill':165, 'historical_monolithic_output_fill':0,
        'output_tail_protocols_compared_to_their_respective_full_fills':True}
    cfgraw = wire(cfg)
    cp = pin(cfgraw)
    write(out/'INPUTS.json',cfgraw)
    write(out/'HOST_INTERPRETER.json',host_raw)
    write(out/'observation_io.py',(OLD/'observation_io.py').read_bytes())
    write(out/'prepare_local_inputs.py',Path(__file__).read_bytes())
    declared = {'schema':'hepta.audit.private-header-ordinary-declared-inputs.v1','case':case,
                'inputs':cp,'source_commit':source_commit,'source_files':source_files,
                'actual_build_selected_files':selected,
                'reference_originals':cfg['monolithic_originals'],
                'new_native_calls_requested':1, 'old_product_calls_repeated':0}
    write(out/'DECLARED_INPUTS.json',wire(declared))

    oc = Changes(raw_observer)
    oc.apply('"""Observe one fixed normal compiler call; emitted machine code remains data."""',
             '"""Observe one fixed experimental compiler call; emitted machine code remains data."""')
    oldip = raw_observer.split('INPUTS_PIN = ',1)[1].split('\n',1)[0]
    oc.apply('INPUTS_PIN = '+oldip,'INPUTS_PIN = '+json.dumps(cp,sort_keys=True,separators=(',',':')))
    oldhp = raw_observer.split('HOST_INTERPRETER_PIN = ',1)[1].split('\n',1)[0]
    oc.apply('HOST_INTERPRETER_PIN = '+oldhp,'HOST_INTERPRETER_PIN = '+json.dumps(pin(host_raw),sort_keys=True,separators=(',',':')))
    oc.apply('("source_requests", "manifest", "component_image", "input", "payload", "reference")',
             '("source_requests", "manifest", "component_image", "input", "payload", "reference", "reference_workspace")')
    oc.apply(old_verify,verify_template)
    oc.apply('out = Path("/tmp/hia-current-core-compiler-observation-001")',
             'out = Path('+json.dumps(str(out/'attempt001'))+')')
    oc.apply('"schema": "hepta.current-core.compiler-semantic-observation.v1"',
             '"schema": "hepta.audit.private-header.compiler-semantic-observation.v1"')
    oc.apply('"previous_eight_data_controls_rerun": False,',
             '"previous_eight_data_controls_rerun": False,\n'
             '              "normal_component_production_created": False,\n'
             '              "normal_compiler_selection_consumed": False,')
    oc.apply('"hepta.current-core.compiler-observer-files.v1"',
             '"hepta.audit.private-header.compiler-observer-files.v1"')
    oc.apply('"hepta.current-core.compiler-observation-inputs.v1"',
             '"hepta.audit.private-header.compiler-observation-inputs.v1"')
    oc.apply('("build_readback_path", "reference_readback_path", "reference_path"))',
             '("build_readback_path", "reference_readback_path", "reference_path",\n'
             '                             "predecessor_compiler_path", "reference_workspace_path"))\n'
             '        frozen_paths.extend(Path(row["path"]) for row in config["monolithic_originals"].values())')
    oc.apply('spec["reference"] = bound(Path(config["reference_path"]))[0]',
             'spec["reference"] = bound(Path(config["reference_path"]))[0]\n'
             '                spec["reference_workspace"] = bound(Path(config["reference_workspace_path"]))[0]')
    oc.apply('finite_complete_output_equal_original_B3','finite_complete_output_equal_bound_reference',2)
    oc.apply('if (inspected["finite_complete_output_equal_bound_reference"] is not True',
             'if (inspected["finite_complete_output_equal_bound_reference"] is not True\n'
             '                or inspected["finite_complete_workspace_equal_bound_reference"] is not True')
    oc.apply('result["finite_complete_output_equal_bound_reference"] = True',
             'result["finite_complete_output_equal_bound_reference"] = True\n'
             '        result["finite_complete_workspace_equal_bound_reference"] = True')
    oc.apply('"actual_existing_two_object_build_to_normal_selection": True',
             '"actual_existing_two_object_build_to_explicit_experiment_selection": True')
    oc.apply('"complete_original_477114_byte_HIA_source_to_current_compiler": True',
             '"complete_bound_HIA_source_to_current_compiler": True')
    oc.apply('"complete_650214_byte_original_B3_comparison": True',
             '"complete_bound_reference_and_workspace_comparison": True')
    oc.apply('"FINITE_NORMAL_COMPILATION_OBSERVED"','"FINITE_EXPERIMENTAL_COMPILATION_OBSERVED"')
    observer = oc.finish()
    pc = Changes(raw_phase)
    pc.apply('"""One normal compiler semantic phase; emitted machine code remains data."""',
             '"""One experimental compiler semantic phase; emitted machine code remains data."""')
    pc.apply('INPUTS_PIN = '+oldip,'INPUTS_PIN = '+json.dumps(cp,sort_keys=True,separators=(',',':')))
    pc.apply("'hepta.current-core.compiler-semantic-phase.v1'",
             "'hepta.audit.private-header.compiler-semantic-phase.v1'")
    pc.apply('tools.prepare_hia_current_budgeted_core_compiler','tools.prepare_hia_private_header_core_experiment',1)
    pc.apply('tools/prepare_hia_current_budgeted_core_compiler.py','tools/prepare_hia_private_header_core_experiment.py',1)
    pc.apply('from hepta.hia_current_budgeted_core_compiler import','from hepta.hia_private_header_core_experiment import')
    pc.apply('if len(input_raw) != 477114:',"if len(input_raw) != config['actual_input']['bytes']:")
    pc.apply("'the original complete HIA source must be the compiler input'",
             "'the frozen complete HIA source must be the compiler input'")
    pc.apply("read_bound('reference_complete_B3', spec['reference'])",
             "read_bound('reference_complete_compiled_output', spec['reference'])")
    pc.apply("require_pin(reference_raw, config['reference']['expected'])",
             "require_pin(reference_raw, config['reference']['expected'])\n"
             "            reference_workspace = read_bound('reference_complete_workspace', spec['reference_workspace'])\n"
             "            require_pin(reference_workspace, config['reference']['expected_workspace'])")
    pc.apply("'complete normal compilation output differs from the retained B chain'",
             "'complete experimental compilation output differs from the retained finite reference'")
    pc.apply("if len(raw['workspace.bin']) != 1 << 20:\n                raise ValueError('actual workspace extent differs')",
             "if len(raw['workspace.bin']) != 1 << 20:\n                raise ValueError('actual workspace extent differs')\n"
             "            if raw['workspace.bin'] != reference_workspace:\n"
             "                raise ValueError('complete actual workspace differs from the retained finite reference')")
    pc.apply('(477114, 1 << 20, 1 << 20)',"(config['actual_input']['bytes'], 1 << 20, 1 << 20)")
    pc.apply("record['finite_complete_output_equal_original_B3'] = True",
             "record['finite_complete_output_equal_bound_reference'] = True\n"
             "            record['finite_complete_workspace_equal_bound_reference'] = True")
    phase = pc.finish()
    write(out/'observe_compiler.py',observer.encode())
    write(out/'component_phase.py',phase.encode())
    for label,old,new,changes in [('OBSERVER',raw_observer,observer,oc.rows),('PHASE',raw_phase,phase,pc.rows)]:
        write(out/(label+'.diff'),''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),
              fromfile='ordinary-original/'+('observe_compiler.py' if label=='OBSERVER' else 'component_phase.py'),
              tofile=case+'/'+('observe_compiler.py' if label=='OBSERVER' else 'component_phase.py'))).encode())
        write(out/(label+'_REPLACEMENTS.json'),wire(changes))
    observer_names = {'INPUTS.json','DECLARED_INPUTS.json','prepare_local_inputs.py','observation_io.py',
                      'component_phase.py','observe_compiler.py','HOST_INTERPRETER.json'}
    write(out/'OBSERVER_FILES.json',wire({'schema':'hepta.audit.private-header.compiler-observer-files.v1',
          'files':{name:pin((out/name).read_bytes()) for name in sorted(observer_names)}}))
    def functions(text):
        return {n.name:ast.get_source_segment(text,n) for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)}
    of,nf=functions(raw_observer),functions(observer)
    pf,npf=functions(raw_phase),functions(phase)
    assert all(of[k]==nf[k] for k in of if k not in ('main','verify_originals','run_stage'))
    assert of['run_stage'].replace(
        '("source_requests", "manifest", "component_image", "input", "payload", "reference")',
        '("source_requests", "manifest", "component_image", "input", "payload", "reference", "reference_workspace")') == nf['run_stage']
    assert pf['save_observation']==npf['save_observation']
    assert raw_phase[raw_phase.index('    finally:\n        if component is not None:'):] == phase[phase.index('    finally:\n        if component is not None:'):]
    assert raw_observer[raw_observer.index('    except BaseException as error:\n        result["first_exception"]'):]==observer[observer.index('    except BaseException as error:\n        result["first_exception"]'):]
    review={'schema':'hepta.audit.private-header-ordinary-observer-static.v1','case':case,
      'source_commit':source_commit,'inputs':cp,'observer':pin(observer.encode()),'phase':pin(phase.encode()),
      'observer_forward_inverse_exact':True,'phase_forward_inverse_exact':True,
      'original_run_stage_only_adds_complete_workspace_input_capture':True,
      'original_phase_finally_byte_exact':True,'original_outer_exception_finally_byte_exact':True,
      'original_save_observation_byte_exact':True,'limits':cfg['limits'],
      'source_files':157,'original_build_selected_files':len(selected),'monolithic_reference_files':len(cfg['monolithic_originals']),
      'actual_input':cfg['actual_input'],'reference_output':cfg['reference']['expected'],
      'reference_workspace':cfg['reference']['expected_workspace'],
      'attempt_exists':(out/'attempt001').exists(),'project_imports':0,'new_native_calls':0}
    assert not review['attempt_exists']
    write(out/'STATIC_REVIEW.json',wire(review))
    all_reviews[case]=review
write(ROOT/'OBSERVER_BINDINGS.json',wire(all_reviews))
print(json.dumps(all_reviews,sort_keys=True))

