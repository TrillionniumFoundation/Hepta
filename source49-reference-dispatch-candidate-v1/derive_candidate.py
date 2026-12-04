"""Create a reviewable reference-dispatch candidate; execute no product code."""
import ast
import difflib
import hashlib
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
CHANGES = []


def replace(text, before, after, label):
    assert text.count(before) == 1, label
    assert before != after
    CHANGES.append({"label": label, "before": before, "after": after})
    return text.replace(before, after, 1)


reference_relation = '''def _reference_handler_relation(original, actual, prefix, kept, native, package,
                                branch, tail, preamble_length):
    """Invert the complete reference handler to the actual admitted operation.

    Only immutable instruction-field reads and static opcode selection differ.
    The selected semantic statements, native/package path and every output
    validation statement are retained as complete ASTs, with no scalar fold.
    """
    restored = copy.deepcopy(actual)
    selected = restored.body[preamble_length + len(kept)]
    if (not isinstance(selected, ast.If)
            or len(selected.orelse) != 1
            or not isinstance(selected.orelse[0], ast.If)):
        raise ValueError("reference handler dispatch structure changed")
    selected_package = selected.orelse[0]
    if (_ast_bytes(restored.body[preamble_length:preamble_length + len(kept)])
            != _ast_bytes(kept)
            or ast.dump(selected.test, include_attributes=False)
                != ast.dump(native.test, include_attributes=False)
            or _ast_bytes(selected.body) != _ast_bytes(native.body)
            or ast.dump(selected_package.test, include_attributes=False)
                != ast.dump(package.test, include_attributes=False)
            or _ast_bytes(selected_package.body) != _ast_bytes(package.body)
            or _ast_bytes(selected_package.orelse) != _ast_bytes(branch)
            or _ast_bytes(restored.body[preamble_length + len(kept) + 1:])
                != _ast_bytes(tail)):
        raise ValueError("reference handler changed an original semantic statement")
    selected_package.orelse = copy.deepcopy(package.orelse)
    # The removed reads address immutable fields of this exact instruction.
    # Reinsert only these five original assignment targets; retained reads,
    # result initialization and native/package selection come from actual.
    replaced = {"(op, attrs)", "names", "outputs", "typ", "scalar_op"}
    pending = iter(restored.body[preamble_length:preamble_length + len(kept)])
    restored_prefix = []
    for node in prefix:
        if isinstance(node, ast.Assign) and ast.unparse(node.targets[0]) in replaced:
            restored_prefix.append(copy.deepcopy(node))
        else:
            restored_prefix.append(next(pending))
    if next(pending, None) is not None:
        raise ValueError("reference handler retained an extra prefix statement")
    # The constructor added only the known metadata parameter and explicit
    # fixed-method guard defaults. These are never implicit call arguments.
    if (len(restored.args.args) != len(original.args.args) + 5
            or len(restored.args.defaults) != len(original.args.defaults) + 5
            or restored.args.args[1].arg != "prepared"
            or any(not isinstance(value, ast.Constant) or value.value is not None
                   for value in restored.args.defaults[-5:])
            or any(arg.annotation is not None or arg.type_comment is not None
                   for arg in restored.args.args[-5:])
            or [arg.arg for arg in restored.args.args[-5:]] != [
                "_expected_operation", "_expected_code", "_expected_bound_type",
                "_expected_loads", "_expected_stores"]):
        raise ValueError("reference handler signature changed")
    restored.name = original.name
    restored.args.args[1].arg = original.args.args[1].arg
    del restored.args.args[-5:]
    del restored.args.defaults[-5:]
    restored.body = restored_prefix + [selected] + copy.deepcopy(
        restored.body[preamble_length + len(kept) + 1:])
    if _ast_bytes([restored]) != _ast_bytes([original]):
        raise ValueError("reference handler does not invert to the complete original operation")
    return {
        "mode": "original-operation-reference.v1",
        "whole_original_operation_sha256": sha256(_ast_bytes([original])).hexdigest(),
        "whole_reference_handler_sha256": sha256(_ast_bytes([actual])).hexdigest(),
        "original_prefix_sha256": sha256(_ast_bytes(prefix)).hexdigest(),
        "original_native_body_sha256": sha256(_ast_bytes(native.body)).hexdigest(),
        "original_package_body_sha256": sha256(_ast_bytes(package.body)).hexdigest(),
        "original_selected_body_sha256": sha256(_ast_bytes(branch)).hexdigest(),
        "original_result_tail_sha256": sha256(_ast_bytes(tail)).hexdigest(),
        "scalar_specializations": False,
    }


'''

reference_loop = '''class _ReferenceInstructions(ast.NodeTransformer):
    """Only select immutable operation metadata; keep live ticks and fallback.

    Records bind each compiled function's complete code/default identities.
    A changed reference function falls back to the current original operation;
    it never executes the changed derived body as a trusted reference.
    """
    def __init__(self, records):
        self.records = records
        self.loops = self.calls = 0

    def visit_For(self, node):
        if isinstance(node.target, ast.Name) and node.target.id == "ins":
            if ast.unparse(node.iter) != "block['ops']":
                raise ValueError("the reference instruction loop changed")
            self.loops += 1
            node.target = ast.parse(
                "_ref_handler, _ref_code, _ref_defaults, _ref_keywords, ins",
                mode="eval").body
            node.target.ctx = ast.Store()
            for item in node.target.elts:
                item.ctx = ast.Store()
            node.iter = ast.parse(self.records, mode="eval").body
        return self.generic_visit(node)

    def visit_Expr(self, node):
        if (isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Attribute)
                and isinstance(node.value.func.value, ast.Name)
                and node.value.func.value.id == "self"
                and node.value.func.attr == "operation"):
            if ast.unparse(node.value) != "self.operation(ins, env, depth)":
                raise ValueError("the reference operation call changed")
            self.calls += 1
            return ast.parse(
                "if (_ref_handler.__code__ is _ref_code\\n"
                "        and _ref_handler.__defaults__ is _ref_defaults\\n"
                "        and _ref_handler.__kwdefaults__ is _ref_keywords):\\n"
                "    _ref_handler(self, ins, env, depth)\\n"
                "else:\\n"
                "    self.operation(ins[0], env, depth)\\n"
            ).body[0]
        return self.generic_visit(node)

    def restore(self, function):
        """Undo only the two recorded edits, refusing any changed guard/call."""
        expected = _ReferenceInstructions(self.records).visit_Expr(
            ast.parse("self.operation(ins, env, depth)").body[0])
        expected_ast = ast.dump(expected, include_attributes=False)
        expected_records = ast.dump(ast.parse(self.records, mode="eval").body,
                                    include_attributes=False)
        expected_target = ast.parse(
            "_ref_handler, _ref_code, _ref_defaults, _ref_keywords, ins",
            mode="eval").body
        expected_target.ctx = ast.Store()
        for item in expected_target.elts:
            item.ctx = ast.Store()
        expected_target = ast.dump(expected_target, include_attributes=False)
        class Restore(ast.NodeTransformer):
            loops = calls = 0
            def visit_For(inner, node):
                if ast.dump(node.target, include_attributes=False) == expected_target:
                    if ast.dump(node.iter, include_attributes=False) != expected_records:
                        raise ValueError("reference instruction metadata source changed")
                    inner.loops += 1
                    node.target = ast.Name(id="ins", ctx=ast.Store())
                    node.iter = ast.parse("block['ops']", mode="eval").body
                return inner.generic_visit(node)
            def visit_If(inner, node):
                if ast.dump(node, include_attributes=False) == expected_ast:
                    inner.calls += 1
                    return ast.parse("self.operation(ins, env, depth)").body[0]
                return inner.generic_visit(node)
        inverse = Restore()
        restored = inverse.visit(copy.deepcopy(function))
        if (inverse.loops, inverse.calls) != (1, 1):
            raise ValueError("reference invocation has no unique complete inverse")
        return restored


'''


dispatch_path = 'hepta/hia_program_runtime_dispatch.py'
old = (BASE/'before'/dispatch_path).read_text()
current = old
start = len(CHANGES)
current = replace(current, 'def _handler(parts, ordinal, branch, opcode=None):\n',
                  reference_relation + 'def _handler(parts, ordinal, branch, opcode=None, *, reference=False):\n',
                  'reference whole-body inverse and keyword')
current = replace(current, '    tree, native, package, prefix, tail, unused, fallback = parts\n',
                  '    if reference and opcode is not None:\n'
                  '        raise ValueError("reference handlers cannot specialize scalar expressions")\n'
                  '    tree, native, package, prefix, tail, unused, fallback = parts\n',
                  'reject reference scalar specialization')
current = replace(current, '        "if (type(current) is not _expected_bound_type\\n"\n',
                  '        + ("if (0 .__class__.__class__(current) is not _expected_bound_type\\n"\n'
                  '           if reference else "if (type(current) is not _expected_bound_type\\n")\n'
                  '        +\n',
                  'reference guard uses actual builtin type')
current = replace(current, '    local = {}\n    module = ast.fix_missing_locations(ast.Module(body=[function], type_ignores=[]))\n',
                  '    if reference:\n'
                  '        relation["reference"] = _reference_handler_relation(\n'
                  '            tree, function, prefix, kept, native, package, branch, tail, len(preamble))\n'
                  '    local = {}\n'
                  '    module = ast.fix_missing_locations(ast.Module(body=[function], type_ignores=[]))\n',
                  'check reference complete AST before compilation')
current = replace(current, 'class _Invocation(ast.NodeTransformer):\n',
                  reference_loop + 'class _Invocation(ast.NodeTransformer):\n',
                  'guarded reference instruction loop author')
current = replace(current, 'def _invocation():\n    transform = _Invocation()\n    function = transform.visit(ast.parse(_TREES["invoke"]).body[0])\n    if (transform.blocks, transform.loops, transform.calls) != (1, 1, 1):\n        raise ValueError("the fixed invocation relation changed")\n',
                  'def _invocation(*, reference=False):\n'
                  '    original = ast.parse(_TREES["invoke"]).body[0]\n'
                  '    if reference:\n'
                  '        transform = _ReferenceInstructions("self._dispatch_functions[fn[\'name\']][1][block[\'id\']]")\n'
                  '        function = transform.visit(copy.deepcopy(original))\n'
                  '        if ((transform.loops, transform.calls) != (1, 1)\n'
                  '                or _ast_bytes([transform.restore(function)]) != _ast_bytes([original])):\n'
                  '            raise ValueError("reference invocation changed original statements")\n'
                  '        assignments = [node for node in function.body if isinstance(node, ast.Assign)\n'
                  '                       and ast.unparse(node.targets[0]) == "blocks"]\n'
                  '        if len(assignments) != 1 or not isinstance(assignments[0].value, ast.DictComp):\n'
                  '            raise ValueError("reference invocation block metadata changed")\n'
                  '        assignments[0].value = ast.parse(\n'
                  '            "self._dispatch_functions[fn[\'name\']][0]", mode="eval").body\n'
                  '    else:\n'
                  '        transform = _Invocation()\n'
                  '        function = transform.visit(original)\n'
                  '        if (transform.blocks, transform.loops, transform.calls) != (1, 1, 1):\n'
                  '            raise ValueError("the fixed invocation relation changed")\n',
                  'ordinary or reference invocation preserving defaults')
current = replace(current,
                  '                 "function_objects", "relations", "instruction_count", "_invoke")\n',
                  '                 "function_objects", "relations", "instruction_count", "_invoke", "reference")\n',
                  'record explicit reference metadata policy')
current = replace(current, '    def __init__(self, program):\n        document = program.as_dict()\n',
                  '    def __init__(self, program, *, reference=False):\n'
                  '        if reference is not True and reference is not False:\n'
                  '            raise ValueError("reference mode must be an actual boolean")\n'
                  '        document = program.as_dict()\n',
                  'explicit reference constructor option')
current = replace(current, '                    comparison = op if ordinal == comparison_branch or op in _STATIC_ARITHMETIC else None\n',
                  '                    comparison = (op if not reference and (\n'
                  '                        ordinal == comparison_branch or op in _STATIC_ARITHMETIC) else None)\n',
                  'disable all reference comparison and arithmetic folds')
current = replace(current, '                        handlers[handler_key], relation = _handler(parts, ordinal, body, comparison)\n',
                  '                        handlers[handler_key], relation = _handler(\n'
                  '                            parts, ordinal, body, comparison, reference=reference)\n',
                  'bind reference mode at original handler author')
current = replace(current, '                    prepared.append((handlers[handler_key], metadata))\n',
                  '                    handler = handlers[handler_key]\n'
                  '                    prepared.append((handler, handler.__code__, handler.__defaults__,\n'
                  '                                     handler.__kwdefaults__, metadata) if reference else\n'
                  '                                    (handler, metadata))\n',
                  'bind complete reference handler code and defaults')
current = replace(current, '            _invoke=_invocation(),\n',
                  '            _invoke=_invocation(reference=reference), reference=reference,\n',
                  'reference invocation identity')
current = replace(current, 'def prepare_runtime_dispatch(program):\n',
                  'def prepare_runtime_dispatch(program, *, reference=False):\n',
                  'explicit public reference plan option')
current = replace(current, '    dispatch = RuntimeDispatch(program)\n',
                  '    dispatch = RuntimeDispatch(program, reference=reference)\n',
                  'pass reference policy only at explicit preparation')
ast.parse(current)
(BASE/'after'/dispatch_path).write_text(current)
dispatch_changes=CHANGES[start:]

independent_path = 'tests/hia_independent_vm.py'
old_independent=(BASE/'before'/independent_path).read_text()
new=old_independent
start=len(CHANGES)
new=replace(new, 'def _block_invocation(dispatch):\n    """Derive only the immutable block lookup from the admitted original body."""\n',
            'def _block_invocation(dispatch, *, reference=False):\n'
            '    """Derive immutable metadata lookup; retain every original semantic body."""\n',
            'independent explicit reference loop option')
new=replace(new, '    restored = copy.deepcopy(derived)\n    restored_lookup = next(node for node in restored.body\n',
            '    if reference:\n'
            '        transform = dispatch._ReferenceInstructions(\n'
            '            "_entry.operations.functions[fn[\'name\']][1][block[\'id\']]")\n'
            '        derived = transform.visit(derived)\n'
            '        if (transform.loops, transform.calls) != (1, 1):\n'
            '            raise ValueError("independent reference instruction relation changed")\n'
            '        restored = transform.restore(derived)\n'
            '    else:\n'
            '        restored = copy.deepcopy(derived)\n'
            '    restored_lookup = next(node for node in restored.body\n',
            'complete independent invocation inverse before compilation')
new=replace(new, "                 'blocks', 'function_objects', 'invoke', 'dispatch', 'omitted')\n",
            "                 'blocks', 'function_objects', 'invoke', 'dispatch', 'omitted', 'operations')\n",
            'retain one immutable original-operation plan')
new=replace(new, '        document = program.as_dict()\n        values = {\'program\': program, \'canonical\': program._canonical,\n',
            '        document = program.as_dict()\n'
            '        operations = dispatch.prepare_runtime_dispatch(program, reference=True)\n'
            '        values = {\'program\': program, \'canonical\': program._canonical,\n',
            'prepare reference operation metadata once')
new=replace(new, "                  'invoke': _block_invocation(dispatch)}\n",
            "                  'operations': operations,\n"
            "                  'invoke': _block_invocation(dispatch, reference=operations is not None)}\n",
            'original block-only fallback if reference preparation is unavailable')
ast.parse(new)
(BASE/'after'/independent_path).write_text(new)
independent_changes=CHANGES[start:]

records=[]
for path, before, after, changes in (
        (dispatch_path,old,current,dispatch_changes),
        (independent_path,old_independent,new,independent_changes)):
    restored=after
    for change in reversed(changes):
        assert restored.count(change['after']) == 1, change['label']
        restored=restored.replace(change['after'],change['before'],1)
    assert restored==before
    def pin(text):
        raw=text.encode()
        return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
                'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
    records.append({'path':path,'before':pin(before),'after':pin(after),
                    'complete_inverse_equal':True,'changes':changes})
    diff=''.join(difflib.unified_diff(before.splitlines(keepends=True),after.splitlines(keepends=True),
                                   fromfile='before/'+path,tofile='after/'+path))
    (BASE/'evidence'/(path.replace('/','__')+'.diff')).write_text(diff)
report={'schema':'hepta.current.reference-dispatch.source-candidate.v1',
        'source_execution':False,'native_execution':False,'original49_qualified':False,
        'original72_qualified':False,'files':records}
(BASE/'evidence/source-inverse.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
print(json.dumps([{'path':r['path'],'before':r['before'],'after':r['after'],
                   'inverse':r['complete_inverse_equal']} for r in records],indent=2))
