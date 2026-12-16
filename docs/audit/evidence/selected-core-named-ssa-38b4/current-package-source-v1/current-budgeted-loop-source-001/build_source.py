"""Create the independent mixed-resource loop profile from retained CFG sources.

Only source bytes are copied or transformed here. The old profile and all
retained files remain unchanged; normal authoring is a separate observation.
"""
from pathlib import Path
import hashlib
import json
import shutil

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "current-budgeted-cfg-001/source"
SOURCE = HERE / "source"


def replace(text, before, after, count=1):
    assert text.count(before) == count, (before, text.count(before), count)
    return text.replace(before, after)


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def rename(text):
    return (text.replace("current_budgeted_cfg", "current_budgeted_loop")
            .replace("current-budgeted-cfg", "current-budgeted-loop")
            .replace("CurrentBudgetedCfg", "CurrentBudgetedLoop")
            .replace("current-budgeted-CFG", "current-budgeted-loop"))


def main():
    expected = json.loads((HERE.parent / "current-budgeted-cfg-emission-001/INPUTS.json").read_bytes())["source_files"]
    assert len(expected) == 123
    SOURCE.mkdir(mode=0o700)
    for name, row in expected.items():
        path = PREVIOUS / name
        raw = path.read_bytes()
        assert pin(raw) == {k: row[k] for k in ("bytes", "sha256", "git_blob")}
        target = SOURCE / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(raw)
        target.chmod(row["mode"])
    outputs = {}
    original = (PREVIOUS / "hepta/hia_current_budgeted_cfg_contract.py").read_text()
    contract = rename(original)
    a = contract.index('"""')
    b = contract.index('"""', a + 3) + 3
    contract = contract[:a] + '"""Independent source-bound f112/f39 loop and mixed-resource data contract.\n\n'
    contract += ('The full original Core is admitted before projection. Each edge preserves the\n'
                 'ordered readbuf/mutbuf origins and stages all arguments before any copy.\n'
                 'RDX limits active call depth and stack bytes, not loop iterations or fuel.\n'
                 'Symbolic origins do not establish runtime physical disjointness or ownership.\n'
                 'No compiler, module target, VM or installed entry is executed here.\n"""' + rename(original)[b:])
    contract = contract.replace('INPUT_SCHEMA = "hepta.hia.bc-json.v1"', 'INPUT_SCHEMA = "hepta.hia.bl-json.v1"')
    contract = contract.replace('hepta.hia.current-compiler-cfg-slice.v1', 'hepta.hia.current-compiler-loop-slice.v1')
    for old, new in [('HIACBC01','HIACBL01'), ('HIACCL01','HIACLL01'), ('HIACCA01','HIACLA01'), ('HCC1','HCL1'),
                     ('.hia_budget_cfg_slots_v1.','.hia_budget_loop_slots_v1.'),
                     ('.hia_budget_cfg_v1_m77_r1_e0e_p','.hia_budget_loop_v1_r6m7_r1_e0e_p')]:
        contract = contract.replace(old, new)
    contract = replace(contract, 'MAX_PROFILE_BLOCKS = 5', 'MAX_PROFILE_BLOCKS = 8')
    begin = contract.index('CURRENT_PARTITION = (')
    end = contract.index('\nOPERATIONS = ', begin)
    contract = contract[:begin] + '''CURRENT_PARTITION = (
    b'{"schema":"hepta.hia.core-module-partition.v1","scope":"dependency-closure",'
    b'"root":"f112","modules":[{"name":"compiler_compare_token","functions":["f112"]},'
    b'{"name":"compiler_u32_read","functions":["f39"]}]}'
)''' + contract[end:]
    contract = replace(contract, '"bit.and", "bit.or", "bit.xor", "compare.eq", "compare.gt",',
                       '"bit.and", "bit.or", "bit.xor", "compare.eq", "compare.gt", "compare.ne", "compare.lt",')
    contract = contract.replace('project_current_compiler_cfg_slice', 'project_current_compiler_loop_slice').replace('check_current_cfg_projection', 'check_current_loop_projection').replace('prepare_current_cfg_object_requests', 'prepare_current_loop_object_requests').replace('check_current_cfg_object_requests', 'check_current_loop_object_requests').replace('_finite_cfg_function', '_loop_function')
    contract = contract.replace('exact three-function closure', 'exact two-function closure')
    contract = replace(contract,
        '    count = 0\n    while count < len(params) and params[count] == "mutbuf":\n        count += 1\n    _require(1 <= count <= 2 and len(params) <= 16',
        '    count = 2 if params[:2] == ["readbuf", "mutbuf"] else 1 if params[:1] == ["mutbuf"] else 0\n'
        '    _require(count in (1, 2) and len(params) <= 16')
    contract = contract.replace('finite prefix-mutbuf/u64 signature', 'explicit readbuf/mutbuf or mutbuf/u64 signature')
    contract = replace(contract,
        'and all(p["type"] == "mutbuf" for p in params[:resource_count])',
        'and [p["type"] for p in params[:resource_count]] == signature["params"][:resource_count]')
    contract = replace(contract,
        'and args[0] in origins and types[args[1]] == "usize"',
        'and args[0] in origins and types[args[0]] == "mutbuf" and types[args[1]] == "usize"')
    contract = replace(contract,
        'and types[args[1]] == "usize"\n                         and out_type == ("u8" if op == "buffer.load" else "u64"),',
        'and types[args[1]] == "usize"\n'
        '                         and (op == "buffer.load" or types[args[0]] == "mutbuf")\n'
        '                         and out_type == ("u8" if op == "buffer.load" else "u64"),')
    contract = replace(contract, 'elif op in ("compare.eq", "compare.gt"):',
                       'elif op in ("compare.eq", "compare.gt", "compare.ne", "compare.lt"):')
    contract = replace(contract,
        '_require(target in indexes and indexes[target] > bi, "only forward CFG edges are supported")',
        '_require(target in indexes, "loop edge must remain in the same complete function")')
    contract = replace(contract,
        '"target_parameters": copy.deepcopy(target_params), "parallel_copy_required": True}',
        '"target_parameters": copy.deepcopy(target_params), "parallel_copy_required": True,\n'
        '                            "back_edge": indexes[target] <= bi}')
    contract = replace(contract,
        'return {"signature": signature, "resource_count": resource_count, "edges": records}',
        'return {"signature": signature, "resource_count": resource_count, "edges": records,\n'
        '            "back_edges": [row for row in records if row["back_edge"]],\n'
        '            "loop_iteration_fuel_provided": False}')
    contract = replace(contract, '["f25", "f38", "f39"]', '["f112", "f39"]')
    contract = replace(contract, 'this profile binds exactly f25/f38/f39', 'this profile binds exactly f112/f39')
    contract = replace(contract, 'signatures["f25"]["params"] == ["mutbuf", "mutbuf", "u64"]',
                       'signatures["f112"]["params"] == ["readbuf", "mutbuf", "u64"]')
    contract = replace(contract,
        'public = ["f25"] if any(f["name"] == "f25" for f in module_core["functions"]) else []',
        'public = ["f112"] if any(f["name"] == "f112" for f in module_core["functions"]) else []')
    contract = replace(contract, '"finite_cfg_relations": finite,', '"loop_relations": finite,')
    contract = replace(contract,
        '"os_entry": "trap", "edges": "forward-only; preserve ordered symbolic resource prefix; stage all arguments before copy",',
        '"os_entry": "trap", "edges": "lexically reachable blocks with same-function back edges; preserve typed ordered resource prefix; parallel copy",\n'
        '            "loop_iteration_fuel_provided": False,\n'
        '            "local_edge_budget_reinitialization": False,')
    contract = contract.replace('SOURCE_CFG_REQUESTS_UNEXECUTED','SOURCE_LOOP_REQUESTS_UNEXECUTED').replace('CFG projection','loop projection').replace('CFG requests','loop requests')
    outputs['hepta/hia_current_budgeted_loop_contract.py'] = contract
    author = rename((PREVIOUS / 'tools/hia_current_budgeted_cfg_author.py').read_text())
    author = author.replace('Separate finite-CFG profile', 'Separate mixed-resource loop profile').replace('previous word profile', 'previous word and forward-CFG profiles')
    outputs['tools/hia_current_budgeted_loop_author.py'] = author
    object_source = rename((PREVIOUS / 'tools/generate_hia_current_budgeted_cfg_object.py').read_text())
    object_source = object_source.replace('Independent forward-CFG object owner with one/two mutable parameter origins.',
        'Independent loop object owner for readbuf/mutbuf and mutable helper origins.')
    object_source = replace(object_source,
        'if op == @compare.eq@ or op == @compare.gt@:',
        'if op == @compare.eq@ or op == @compare.gt@ or op == @compare.ne@ or op == @compare.lt@:')
    object_source = replace(object_source,
        '        if op == @compare.gt@:\n            cond = 151',
        '        if op == @compare.gt@:\n            cond = 151\n'
        '        if op == @compare.ne@:\n            cond = 149\n'
        '        if op == @compare.lt@:\n            cond = 146')
    start = object_source.index('def cfg_resource_count(w:mutbuf, fb:u64) -> u64:')
    end = object_source.index("'''", start)
    object_source = object_source[:start] + '''def cfg_resource_count(w:mutbuf, fb:u64) -> u64:
    n = get(w, fb + 24)
    if n == 0:
        return 0
    first = get(w, fb + 48)
    if first == 7:
        return 1
    if first == 6 and n > 1 and get(w, fb + 56) == 7:
        return 2
    return 0

def cfg_resource_origin(w:mutbuf, v:u64) -> u64:
    t = variable(w, v)
    if t != 6 and t != 7:
        fail(w, 62)
        return 2
    fb = FBASE + get(w, 72) * FSTRIDE
    bb = BBASE + get(w, 88) * BSTRIDE
    nr = cfg_resource_count(w, fb)
    i = 0
    while i < nr:
        if get(w, bb + 32 + i * 16) == v and get(w, bb + 40 + i * 16) == get(w, fb + 48 + i * 8):
            return i
        i = i + 1
    fail(w, 62)
    return 2
''' + object_source[end:]
    object_source = replace(object_source, 'blocks > 5 or first + blocks > 1536', 'blocks > 8 or first + blocks > 1536')
    object_source = replace(object_source, 'b >= 5 or get(w, 80) >= 1536', 'b >= 8 or get(w, 80) >= 1536')
    object_source = replace(object_source, 'if t != 7:\n                return fail(w, 62)',
                           'if t != get(w, fb + 48 + i * 8):\n                return fail(w, 62)')
    object_source = replace(object_source, 'if t == 7 or module_type(t) == 0:', 'if t == 6 or t == 7 or module_type(t) == 0:')
    object_source = replace(object_source, 'if b < get(w, 96) or b >= get(w, fb + 16) or bid >= 1536:',
                           'if b >= get(w, fb + 16) or bid >= 1536:')
    object_source = replace(object_source, 'if t == 7:\n                return fail(w, 62)',
                           'if t == 6 or t == 7:\n                return fail(w, 62)')
    object_source = replace(object_source, 'if t == 7:\n                mem(o, w, 139, 0, 5, 0 - frame(w) + i * 16 + 8)',
                           'if t == 6 or t == 7:\n                mem(o, w, 139, 0, 5, 0 - frame(w) + i * 16 + 8)')
    object_source = replace(object_source, '"if t == 1 or t == 2 or t == 4 or t == 5 or t == 7:"',
                           '"if t == 1 or t == 2 or t == 4 or t == 5 or t == 6 or t == 7:"')
    object_source = replace(object_source, 'and op != @compare.eq@ and op != @compare.gt@:',
                           'and op != @compare.eq@ and op != @compare.gt@ and op != @compare.ne@ and op != @compare.lt@:')
    object_source = replace(object_source, '(at == 7 and cfg_resource_origin(w, av) >= 2)',
                           '((at == 6 or at == 7) and cfg_resource_origin(w, av) >= 2)')
    object_source = replace(object_source, '"if at != t or bt != t or t == 7 or t == 5:"',
                           '"if at != t or bt != t or t == 6 or t == 7 or t == 5:"')
    object_source = replace(object_source, '"if at != 7 or bt != 2 or t != 4 or cfg_resource_origin(w, a) >= 2:"',
                           '"if (at != 6 and at != 7) or bt != 2 or t != 4 or cfg_resource_origin(w, a) >= 2:"')
    object_source = replace(object_source,
        '    source = profile.replace_definition(source, "module_function", FUNCTION)',
        '    source = profile.replace_definition(source, "module_function", FUNCTION)\n'
        '    instruction = profile.definition(source, "module_instruction")\n'
        '    instruction = profile.replace_once(instruction, "    if t == 7:\\n", "    if t == 6 or t == 7:\\n")\n'
        '    source = profile.replace_definition(source, "module_instruction", instruction)')
    outputs['tools/generate_hia_current_budgeted_loop_object.py'] = object_source
    frontend = rename((PREVIOUS / 'tools/generate_hia_current_budgeted_cfg_frontend.py').read_text())
    frontend = replace(frontend, 'LITERALS = dict(prior.LITERALS, input_schema=INPUT_SCHEMA)',
                       'LITERALS = dict(prior.LITERALS, input_schema=INPUT_SCHEMA, readbuf="readbuf")')
    begin = frontend.index('PACKET = profile.replace_once(')
    end = frontend.index('\n\ndef source_program()', begin)
    frontend = frontend[:begin] + '''PACKET = profile.replace_once(prior.PACKET,
    "        index = 0\\n        while param != 18446744073709551615:",
    "        index = 0\\n        head = mp_type(w, param)\\n"
    "        if head == 6 and count(w, params) < 2:\\n            return 0\\n"
    "        while param != 18446744073709551615:")
PACKET = profile.replace_once(PACKET,
    "            if (index == 0 and code != 7) or (index != 0 and code != 1):\\n                return 0",
    "            if head == 6:\\n"
    "                if (index == 0 and code != 6) or (index == 1 and code != 7) or (index > 1 and code != 1):\\n"
    "                    return 0\\n"
    "            else:\\n"
    "                if (index == 0 and code != 7) or (index != 0 and code != 1):\\n"
    "                    return 0")
PACKET = profile.replace_once(PACKET,
    "    if text_is(w, node, L_mutbuf) == 1:\\n        return 7",
    "    if text_is(w, node, L_mutbuf) == 1:\\n        return 7\\n"
    "    if text_is(w, node, L_readbuf) == 1:\\n        return 6")
''' + frontend[end:]
    outputs['tools/generate_hia_current_budgeted_loop_frontend.py'] = frontend
    linker = rename((PREVIOUS / 'tools/generate_hia_current_budgeted_cfg_linker.py').read_text())
    linker = replace(linker,
        '"            if i < 2:\\n                code = 7\\n")',
        '"            if i == 0:\\n                code = 6\\n            if i == 1:\\n                code = 7\\n")')
    outputs['tools/generate_hia_current_budgeted_loop_linker.py'] = linker
    native = rename((PREVIOUS / 'hepta/hia_current_budgeted_cfg_native.py').read_text())
    native = native.replace('HIACBC01', 'HIACBL01')
    native = replace(native, 'codes = (7, 7) + (1,) * (argument_count - 2)', 'codes = (6, 7) + (1,) * (argument_count - 2)')
    native = replace(native, "'parameters': ['mutbuf', 'mutbuf']", "'parameters': ['readbuf', 'mutbuf']")
    native = native.replace('budgeted-CFG', 'budgeted loop').replace('Current budgeted-CFG', 'Current budgeted loop')
    outputs['hepta/hia_current_budgeted_loop_native.py'] = native
    request = rename((PREVIOUS / 'tools/prepare_hia_current_budgeted_cfg_requests.py').read_text())
    request = request.replace('prepare_current_cfg_object_requests', 'prepare_current_loop_object_requests')
    request = request.replace('f25/f38/f39 finite-CFG', 'f112/f39 mixed-resource loop').replace('SOURCE_CFG_REQUESTS_UNEXECUTED','SOURCE_LOOP_REQUESTS_UNEXECUTED')
    outputs['tools/prepare_hia_current_budgeted_loop_requests.py'] = request
    import ast
    for name, text in outputs.items():
        ast.parse(text)
        path = SOURCE / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('x') as stream:
            stream.write(text)
    record = {"source_base": "9315ae0627557c22330a0b757353dec43538e4a8",
              "retained_source_files": 123, "retained_source_pins": expected,
              "new_unrendered_files": [{"path": name, **pin(text.encode())} for name, text in outputs.items()],
              "project_or_native_executed": False, "old_profiles_changed": False}
    (HERE / "INITIAL_SOURCE.json").write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")
    print(json.dumps({"new_files":len(outputs),"retained_files":123,"project_or_native_executed":False}))


if __name__ == "__main__":
    main()
