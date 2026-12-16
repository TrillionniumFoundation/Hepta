"""Mechanical source-only binding of the retained component observation."""
from pathlib import Path
import ast
import difflib
import hashlib
import json

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "current-budgeted-build-002"


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def replace(text, old, new, count=1):
    assert text.count(old) == count, (old, text.count(old), count)
    return text.replace(old, new)


def assignment(text, name, value):
    node = next(n for n in ast.parse(text).body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == name for t in n.targets))
    return replace(text, ast.get_source_segment(text, node), name + " = " + repr(value))


def funcs(text):
    return {n.name: ast.get_source_segment(text, n) for n in ast.parse(text).body
            if isinstance(n, ast.FunctionDef)}


def main():
    expected = pin((HERE / "INPUTS.json").read_bytes())
    phase_old = (PREVIOUS / "component_phase.py").read_text()
    phase = assignment(phase_old, "INPUTS_PIN", expected)
    phases = ("prepare", "frontend0", "frontend1", "frontend2", "object0", "object1", "object2", "link", "inspect")
    phase = assignment(phase, "PHASES", phases)
    phase = phase.replace("current-budgeted-word", "current-budgeted-cfg").replace("current_budgeted_word", "current_budgeted_cfg").replace("CurrentBudgetedWord", "CurrentBudgetedCfg")
    phase = replace(phase,
        'from tools.prepare_hia_current_compiler_read_projection import main as project_main',
        'from hepta.hia_current_budgeted_cfg_contract import project_current_compiler_cfg_slice')
    phase = replace(phase,
        '            if project_main(["--source", str(source_path), "--output", str(out / "projection")]) != 0:\n                raise ValueError("ordinary complete-source projection failed")',
        '            projection = project_current_compiler_cfg_slice(source_raw)\n'
        '            (out / "projection").mkdir(mode=0o700)\n'
        '            save_raw(out / "projection" / "projection.json", projection.projection_bytes)\n'
        '            save_raw(out / "projection" / "complete-original.core.json", projection.canonical_core)')
    phase = replace(phase, 'len(requests["module_requests"]) != 2', 'len(requests["module_requests"]) != 3')
    phase = replace(phase, '!= [0, 1]', '!= [0, 1, 2]')
    phase = replace(phase, '!= [["f15"], []]', '!= [["f25"], [], []]')
    phase = replace(phase, '!= ["elf", "flat"]', '!= ["elf", "flat", "flat"]')
    phase = replace(phase, '"prepare_hia_current_compiler_read_projection.main"', '"hia_current_budgeted_cfg_contract.project_current_compiler_cfg_slice"')
    phase = replace(phase, 'entry = public_entry_symbol("f15", 1)', 'entry = public_entry_symbol("f25", 3)')
    phase = replace(phase, '!= ["f15"]', '!= ["f25"]')
    phase = replace(phase, 'requests["actual_signatures"]["f15"]["params"] != ["mutbuf"]',
                    'requests["actual_signatures"]["f25"]["params"] != ["mutbuf", "mutbuf", "u64"]')
    phase = replace(phase, 'if len(objects) != 2:', 'if len(objects) != 3:')
    phase = replace(phase, 'the actual f15/f37 closure requires exactly two produced objects',
                    'the actual f25/f38/f39 closure requires exactly three produced objects')
    phase = replace(phase, 'LINK_MAGIC, len(objects), len(entry), 1)', 'LINK_MAGIC, len(objects), len(entry), 3)')
    phase = replace(phase, '"argument_count": 1,', '"argument_count": 3,')
    phase = replace(phase, 'argument_count=1)', 'argument_count=3)')
    phase = replace(phase, 'unpack_linked(payload, objects, entry, 1)', 'unpack_linked(payload, objects, entry, 3)')
    outer_old = (PREVIOUS / "observe_module_build_v2.py").read_text()
    outer = assignment(outer_old, "INPUTS_PIN", expected)
    outer = assignment(outer, "PHASES", phases)
    outer = outer.replace("observe_module_build_v2.py", "observe_module_build.py").replace("OBSERVER_FILES_V2.json", "OBSERVER_FILES.json")
    outer = replace(outer, 'Observe one fixed normal two-module build', 'Observe one fixed normal three-module CFG build')
    outer = replace(outer, 'out = HERE / "attempt002"', 'out = HERE / "attempt001"')
    outer = replace(outer, '"native_calls_requested": 5', '"native_calls_requested": 7')
    outer = replace(outer, '"native_calls": 5, "module_count": 2', '"native_calls": 7, "module_count": 3')
    outer = replace(outer, 'producer_verification = verify_producers(config)', 'producer_verification = verify_current_producers(config)')
    outer = replace(outer, 'range(2)', 'range(3)', 2)
    outer = replace(outer, 'if count != 5:', 'if count != 7:')
    outer = replace(outer, 'actual_source_to_two_frontend_inputs', 'actual_source_to_three_frontend_inputs')
    outer = replace(outer, 'complete_frontend_packets_to_two_object_inputs', 'complete_frontend_packets_to_three_object_inputs')
    outer = replace(outer, 'two_actual_objects_to_normal_linker_tuple', 'three_actual_objects_to_normal_linker_tuple')
    snippet = (HERE / "current_producer_checks.py.txt").read_text()
    outer = replace(outer, 'def main():', snippet + 'def main():')
    original_funcs, current_funcs = funcs(outer_old), funcs(outer)
    assert set(current_funcs) == set(original_funcs) | {"verify_current_producers"}
    assert [n for n in original_funcs if original_funcs[n] != current_funcs[n]] == ["main"]
    assert all(funcs(phase_old)[n] == funcs(phase)[n] for n in ("no_ambient_selection", "wire", "object_tables"))
    # Main finalization is retained in full in both files.
    for old, new in ((outer_old, outer), (phase_old, phase)):
        before = funcs(old)["main"].split('    finally:\n')[-1]
        after = funcs(new)["main"].split('    finally:\n')[-1]
        assert before == after
    outputs = {"component_phase.py": phase.encode(), "observe_module_build.py": outer.encode()}
    for name, raw in outputs.items():
        ast.parse(raw)
        with (HERE / name).open("xb") as stream: stream.write(raw)
    diff = "".join(difflib.unified_diff(phase_old.splitlines(True), phase.splitlines(True),
                                      fromfile="retained/component_phase.py", tofile="component_phase.py"))
    diff += "".join(difflib.unified_diff(outer_old.splitlines(True), outer.splitlines(True),
                                      fromfile="retained/observe_module_build_v2.py", tofile="observe_module_build.py"))
    (HERE / "SOURCE.diff").write_text(diff)
    names = ("INPUTS.json", "prepare_observer_inputs.py", "observation_io.py", "component_phase.py", "observe_module_build.py", "HOST_INTERPRETER.json")
    manifest = {"schema": "hepta.current-budgeted-observer-files.v1", "files": {n: pin((HERE / n).read_bytes()) for n in names}}
    (HERE / "OBSERVER_FILES.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")
    report = {"schema": "hepta.current-budgeted-cfg-observer-adaptation.v1", "status": "SOURCE_BOUND",
        "inputs": expected, "outer": pin(outer.encode()), "phase": pin(phase.encode()),
        "diff": pin(diff.encode()), "manifest": pin((HERE / "OBSERVER_FILES.json").read_bytes()),
        "original_outer_functions_unchanged": [n for n in original_funcs if original_funcs[n] == current_funcs[n]],
        "phase_helpers_unchanged": ["no_ambient_selection", "wire", "object_tables"],
        "main_finally_exact_in_both": True, "phases": phases, "native_calls": 7,
        "native_seconds": 30, "prepare_inspect_seconds": 60, "cleanup_seconds": [3, 3],
        "target_executed": False, "product_source_modified": False,
        "original_module_build_qualification_inherited": False, "components_run": 0}
    (HERE / "STATIC.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
