"""Freeze the original ordinary syntax carrier on two complete valid HIA texts."""
from pathlib import Path
import ast
import difflib
import hashlib
import json

D = Path('/tmp/hia-native-budgeted-projection-001')
H = D / 'whole-hia-syntax-v1'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def row(path):
    return {'path': str(path), 'mode': path.stat().st_mode & 0o777, **pin(path.read_bytes())}


def functions(text):
    lines = text.splitlines(keepends=True)
    return {node.name: ''.join(lines[node.lineno-1:node.end_lineno])
            for node in ast.parse(text).body if isinstance(node, ast.FunctionDef)}


def main():
    H.mkdir(mode=0o700)
    old = (D / 'normal-build-v1/phase.py').read_text()
    phase = old.replace('Build one explicit complete-Core projector through normal retained components.',
                        'Compile two complete valid HIA texts through the actual retained assembly CLI.')
    phase = phase.replace('!=(3,30,180,3)', '!=(2,30,180,3)')
    phase = phase.replace('hepta.native-budgeted-projector.normal-build-phase.v1',
                          'hepta.whole-hia.native-syntax-phase.v1')
    phase = phase.replace('"generated_projector_executed":False',
                          '"emitted_core_executed":False,"seed_cli_profile_assumed_from_host":False')
    start = phase.index('        normal=json.loads(raw["normal_source_result"])')
    end = phase.index('    except BaseException as exc:', start)
    replacement = '''        if config["case_order"] != ["inline8724", "capacity8262"]:
            raise ValueError("the closed complete-source scope differs")
        result["products"] = {}
        for index, name in enumerate(config["case_order"]):
            case = config["cases"][name]
            hia = raw["source:" + case["source_path"]]
            expected = raw["source:" + case["core_path"]]
            document = json.loads(expected)
            operations = sum(len(block["ops"]) for function in document["functions"] for block in function["blocks"])
            if (document["schema"] != "hepta.hia.program.v9"
                    or len(document["functions"]) != case["functions"]
                    or operations != case["ordinary_operations"]):
                raise ValueError("the complete fixed Core reference differs")
            core = native_call("%02d-%s-core" % (index + 1, name), inputs["assembly"],
                               ["--agent-compact"], hia, output, result)
            save_raw(output / (name + ".core.json"), core)
            if core != expected:
                raise ValueError("complete native syntax output differs from the actual full reference: " + name)
            result["products"][name] = {"hia": pin(hia), "core": pin(core),
                "functions": len(document["functions"]), "ordinary_operations": operations,
                "full_core_bytes_equal_reference": True}
        if len(result["calls"]) != 2:
            raise ValueError("closed syntax call count differs")
        result["actual_complete_hia_text_to_core"] = True
        result["whole_hia_closure_claimed"] = False
        result["hosted_whole_core_admission_retained"] = True
        result["status"] = "WHOLE_HIA_NATIVE_SYNTAX_PASS"
'''
    phase = phase[:start] + replacement + phase[end:]
    phase = phase.replace('NATIVE_BUDGETED_PROJECTOR_BUILD_PASS', 'WHOLE_HIA_NATIVE_SYNTAX_PASS')
    ast.parse(phase)
    (H / 'phase.py').write_text(phase)
    for name in ('observation_io.py', 'process_owner.py', 'phase_entry.py'):
        (H / name).write_bytes((D / 'normal-build-v1' / name).read_bytes())
    original = json.loads((D / 'normal-build-v1/INPUTS.json').read_bytes())
    index = json.loads((D / 'ORDINARY_SOURCE_FILES.json').read_bytes())
    inputs = dict(original['inputs'])
    for item in index['files']:
        inputs['source:' + item['path']] = row(D / 'source' / item['path'])
    inputs['source_index'] = row(D / 'ORDINARY_SOURCE_FILES.json')
    cases = {'inline8724': {'source_path': 'examples/hia_bootstrap/selfhost_private_header_inline.hepta',
        'core_path': 'examples/hia_bootstrap/selfhost_private_header_inline.core.json',
        'functions': 128, 'ordinary_operations': 8724},
        'capacity8262': {'source_path': 'examples/hia_capacity/generic_budgeted_8262.hepta',
        'core_path': 'examples/hia_capacity/generic_budgeted_8262.core.json',
        'functions': 65, 'ordinary_operations': 8262}}
    config = {'schema': 'hepta.whole-hia.native-syntax.inputs.v1',
        'source_head': index['source_commit'], 'source_tree': index['source_tree'],
        'source_root': str(D / 'source'), 'inputs': inputs,
        'sources': {name: pin((H / name).read_bytes()) for name in
                    ('phase.py', 'phase_entry.py', 'process_owner.py', 'observation_io.py')},
        'case_order': ['inline8724', 'capacity8262'], 'cases': cases,
        'native_calls': 2, 'per_call_seconds': 30, 'qualification_seconds': 180, 'cleanup_seconds': 3}
    raw = (json.dumps(config, sort_keys=True, indent=2) + '\n').encode()
    (H / 'INPUTS.json').write_bytes(raw)
    base = (D / 'normal-build-v1/observe.py').read_text()
    observer = base.replace('Own one normal compiler-component build with the unchanged 180+3 owner.',
                            'Own two complete-HIA syntax calls with the unchanged 180+3 owner.')
    oldpin = next(line for line in observer.splitlines() if line.startswith('INPUT_PIN='))
    observer = observer.replace(oldpin, 'INPUT_PIN=' + repr(pin(raw)))
    observer = observer.replace('hepta.native-budgeted-projector.normal-build-observation.v1',
                                'hepta.whole-hia.native-syntax-observation.v1')
    observer = observer.replace('"generated_projector_executed":False',
                                '"emitted_core_executed":False,"seed_cli_profile_assumed_from_host":False')
    observer = observer.replace('NATIVE_BUDGETED_PROJECTOR_BUILD_PASS', 'WHOLE_HIA_NATIVE_SYNTAX_PASS')
    observer = observer.replace('len(phase["calls"])!=3', 'len(phase["calls"])!=2')
    ast.parse(observer)
    (H / 'observe.py').write_text(observer)
    for name, before, after in [('PHASE.diff', old, phase), ('OBSERVER.diff', base, observer)]:
        (H / name).write_text(''.join(difflib.unified_diff(before.splitlines(keepends=True),
            after.splitlines(keepends=True), fromfile='normal3/' + name, tofile='whole-hia-syntax/' + name)))
    retained = ['group_present', 'send_group', 'native_call', 'finish_call']
    a, b = functions(old), functions(phase)
    assert all(a[name] == b[name] for name in retained)
    static = {'schema': 'hepta.whole-hia.native-syntax.static.v1', 'source_commit': index['source_commit'],
        'retained_full_functions': {name: pin(b[name].encode()) for name in retained},
        'normal3_native_calls_repeated': 0, 'native_calls_executed': 0, 'inputs': len(inputs),
        'native_calls_planned': 2, 'budgets': [30, 3, 3, 180, 3],
        'fixed_case_hia_bytes': {name: inputs['source:' + item['source_path']]['bytes'] for name, item in cases.items()},
        'files': {path.name: pin(path.read_bytes()) for path in H.iterdir() if path.is_file()}}
    (H / 'STATIC.json').write_text(json.dumps(static, sort_keys=True, indent=2) + '\n')
    print(json.dumps({'inputs': len(inputs), 'fixed_case_hia_bytes': static['fixed_case_hia_bytes'],
                     'files': static['files'], 'native_calls_executed': 0}, sort_keys=True))


if __name__ == '__main__':
    main()
