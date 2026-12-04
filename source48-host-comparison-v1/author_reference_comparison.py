"""Author only isolated hosted-reference source; never execute native payloads."""
from pathlib import Path
import ast
import difflib
import hashlib
import json
import shutil

BASE = Path(__file__).resolve().parent
BEFORE = BASE / 'source-before'
AFTER = BASE / 'source-host-after'
assert not AFTER.exists()
shutil.copytree(BEFORE, AFTER)

runtime_path = 'hepta/hia_program_runtime.py'
before = (BEFORE / runtime_path).read_text()
old = '''        elif op.startswith("compare."):
            a, b = args
            result = [{"compare.eq": a == b, "compare.ne": a != b,
                       "compare.lt": a < b, "compare.le": a <= b,
                       "compare.gt": a > b, "compare.ge": a >= b}[op]]
'''
new = '''        elif op.startswith("compare."):
            a, b = args
            # Exact built-in integers have no comparison callbacks. Other
            # values and opcode objects retain all six original comparisons.
            if (().__class__.__class__(op) is "".__class__
                    and ().__class__.__class__(a) is (0).__class__
                    and ().__class__.__class__(b) is (0).__class__):
                if op == "compare.eq":
                    result = [a == b]
                elif op == "compare.ne":
                    result = [a != b]
                elif op == "compare.lt":
                    result = [a < b]
                elif op == "compare.le":
                    result = [a <= b]
                elif op == "compare.gt":
                    result = [a > b]
                elif op == "compare.ge":
                    result = [a >= b]
                else:
                    result = [{"compare.eq": a == b, "compare.ne": a != b,
                               "compare.lt": a < b, "compare.le": a <= b,
                               "compare.gt": a > b, "compare.ge": a >= b}[op]]
            else:
                result = [{"compare.eq": a == b, "compare.ne": a != b,
                           "compare.lt": a < b, "compare.le": a <= b,
                           "compare.gt": a > b, "compare.ge": a >= b}[op]]
'''
assert before.count(old) == 1
after = before.replace(old, new)
assert after.replace(new, old) == before
(AFTER / runtime_path).write_text(after)
new_sha = hashlib.sha256(after.encode()).hexdigest()
old_sha = hashlib.sha256(before.encode()).hexdigest()
assert old_sha == '639eb998926598a5af1268098667c419591c3b5da983f008d30e6f9c01f226ca'
start = before[:before.index(old)].count('\n')
stop = start + len(new.splitlines())

history_path = 'hepta/hia_reference_runtime_sources.py'
history = (BEFORE / history_path).read_text()
marker = 'PACKAGE_SCALAR_SHA256 = CURRENT_OPCODE_MEMBERSHIP_SHA256\n'
assert history.count(marker) == 1
history = history.replace(marker,
    'CURRENT_COMPARISON_SHA256 = ' + repr(new_sha) + '\n'
    'PACKAGE_SCALAR_SHA256 = CURRENT_COMPARISON_SHA256\n')
history = history.replace('CURRENT_PREPARED_RUNTIME_SHA256, CURRENT_OPCODE_MEMBERSHIP_SHA256))',
                          'CURRENT_PREPARED_RUNTIME_SHA256, CURRENT_OPCODE_MEMBERSHIP_SHA256, CURRENT_COMPARISON_SHA256))')
history = history.replace('    OPCODE_MEMBERSHIP_SHA256, CURRENT_PREPARED_RUNTIME_SHA256, CURRENT_OPCODE_MEMBERSHIP_SHA256,\n',
                          '    OPCODE_MEMBERSHIP_SHA256, CURRENT_PREPARED_RUNTIME_SHA256, CURRENT_OPCODE_MEMBERSHIP_SHA256, CURRENT_COMPARISON_SHA256,\n')
marker = '_PACKAGE_PREDECESSORS = {\n'
assert history.count(marker) == 1
inverse = '_CURRENT_COMPARISON_INVERSE = ' + repr(((start, stop, old.encode()),)) + '\n\n'
history = history.replace(marker, inverse + marker +
                          '    CURRENT_COMPARISON_SHA256: (CURRENT_OPCODE_MEMBERSHIP_SHA256, _CURRENT_COMPARISON_INVERSE),\n')
(AFTER / history_path).write_text(history)

dispatch_path = 'hepta/hia_program_runtime_dispatch.py'
dispatch = (BEFORE / dispatch_path).read_text()
assert dispatch.count(old_sha) == 1
dispatch = dispatch.replace(old_sha, new_sha)
old_head = '''    if (len(branch) != 2 or ast.unparse(branch[0]) != "a, b = args"
            or not isinstance(branch[1], ast.Assign)
            or ast.unparse(branch[1].targets[0]) != "result"):
        raise ValueError("the fixed comparison body changed")
    value = branch[1].value
'''
new_head = '''    if len(branch) != 2 or ast.unparse(branch[0]) != "a, b = args":
        raise ValueError("the fixed comparison body changed")
    assignment = branch[1]
    if isinstance(assignment, ast.If):
        expected = ast.parse(
            "().__class__.__class__(op) is ''.__class__ and "
            "().__class__.__class__(a) is (0).__class__ and "
            "().__class__.__class__(b) is (0).__class__", mode="eval").body
        if (ast.dump(assignment.test, include_attributes=False)
                != ast.dump(expected, include_attributes=False)
                or len(assignment.body) != 1 or len(assignment.orelse) != 1):
            raise ValueError("the exact-integer comparison guard changed")
        selected = assignment.body[0]
        for name, symbol in (("eq", "=="), ("ne", "!="), ("lt", "<"),
                             ("le", "<="), ("gt", ">"), ("ge", ">=")):
            expected_test = ast.parse("op == 'compare." + name + "'", mode="eval").body
            expected_body = ast.parse("result = [a " + symbol + " b]").body
            if (not isinstance(selected, ast.If)
                    or ast.dump(selected.test, include_attributes=False)
                       != ast.dump(expected_test, include_attributes=False)
                    or _ast_bytes(selected.body) != _ast_bytes(expected_body)
                    or len(selected.orelse) != 1):
                raise ValueError("the exact-integer comparison selection changed")
            selected = selected.orelse[0]
        if _ast_bytes([selected]) != _ast_bytes(assignment.orelse):
            raise ValueError("the unknown-comparison fallback changed")
        assignment = assignment.orelse[0]
    if (not isinstance(assignment, ast.Assign)
            or ast.unparse(assignment.targets[0]) != "result"):
        raise ValueError("the fixed comparison assignment changed")
    value = assignment.value
'''
assert dispatch.count(old_head) == 1
dispatch = dispatch.replace(old_head, new_head)
assert dispatch.count('    selected = copy.deepcopy(branch[1])\n') == 1
dispatch = dispatch.replace('    selected = copy.deepcopy(branch[1])\n',
                            '    selected = copy.deepcopy(assignment)\n')
(AFTER / dispatch_path).write_text(dispatch)

paths = [runtime_path, history_path, dispatch_path]
rows = []
for name in paths:
    first, second = (BEFORE / name).read_bytes(), (AFTER / name).read_bytes()
    ast.parse(second)
    def pin(raw):
        return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
                'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}
    rows.append({'path': name, 'before': pin(first), 'after': pin(second)})
diff = ''.join(''.join(difflib.unified_diff((BEFORE / name).read_text().splitlines(True),
                                          (AFTER / name).read_text().splitlines(True),
                                          fromfile='a/' + name, tofile='b/' + name)) for name in paths)
(BASE / 'reference-comparison-change.patch').write_text(diff)
(BASE / 'reference-comparison-author-report.json').write_text(json.dumps({
    'scope': 'isolated hosted-reference integer comparison; no native source or product ref changed',
    'base_commit': '9bc700ad066756e89f02071f6796804fd7fb21d9',
    'paths': rows, 'complete_runtime_inverse': True,
    'new_history_inverse': {'start': start, 'stop': stop, 'replacement_utf8': old},
    'old_history_chains_retained': True,
    'independent_vm_helper_remains_exact_original': True,
}, indent=2) + '\n')
print(json.dumps(rows, indent=2))
