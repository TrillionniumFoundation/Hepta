"""Prepare an opt-in author candidate; no project import or target execution."""
from pathlib import Path
import ast
import difflib
import hashlib
import importlib.util
import json

ROOT = Path(__file__).resolve().parent
helper = ROOT / 'candidate/tools/hia_cold_frame_workspace.py'
spec = importlib.util.spec_from_file_location('isolated_frame_workspace', helper)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
original = (ROOT / 'source/original-policy.py.txt').read_bytes()
candidate = module.guard_frame_workspace(original.decode()).encode()
assert module.original_source(candidate.decode()).encode() == original
(ROOT / 'candidate/candidate-policy.py.txt').write_bytes(candidate)
author_path = 'tools/generate_hia_cold_qualification_driver.py'
author = (ROOT / 'source' / author_path).read_text()
before = '                  codec_lz_dictionary=None, small_records=None):\n'
after = '                  codec_lz_dictionary=None, small_records=None, frame_workspace=False):\n'
admit_before = '    if type(digest_memo) is not bool:\n'
admit_after = "    if type(frame_workspace) is not bool:\n        raise ValueError('frame_workspace must be an explicit boolean')\n" + admit_before
tail_before = '        text = coalesce_small_records(text)\n    return text\n'
tail_after = ('        text = coalesce_small_records(text)\n'
              '    if frame_workspace:\n'
              '        from tools.hia_cold_frame_workspace import guard_frame_workspace\n'
              '        text = guard_frame_workspace(text)\n'
              '    return text\n')
for old, new in ((before, after), (admit_before, admit_after), (tail_before, tail_after)):
    assert author.count(old) == 1
new_author = author.replace(before, after, 1).replace(admit_before, admit_after, 1).replace(tail_before, tail_after, 1)
inverse = new_author.replace(after, before, 1).replace(admit_after, admit_before, 1).replace(tail_after, tail_before, 1)
assert inverse == author
(ROOT / 'candidate' / author_path).write_text(new_author)

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def functions(raw):
    text = raw.decode()
    return {n.name: ast.get_source_segment(text, n).encode() for n in ast.parse(text).body}

old_functions = functions(original)
new_functions = functions(candidate)
changed = [n for n in old_functions if old_functions[n] != new_functions[n]]
assert set(changed) == {'copying', 'frame', 'view'}
assert len(old_functions) == len(new_functions) == 73
diffs = []
for path, old, new in (('driver-policy.py.txt', original.decode(), candidate.decode()),
                       (author_path, author, new_author)):
    diffs.append(''.join(difflib.unified_diff(old.splitlines(keepends=True), new.splitlines(keepends=True),
                                          fromfile='original/' + path, tofile='candidate/' + path)))
diffs.append(''.join(difflib.unified_diff([], helper.read_text().splitlines(keepends=True),
                                      fromfile='/dev/null', tofile='candidate/tools/hia_cold_frame_workspace.py')))
(ROOT / 'SOURCE.diff').write_text(''.join(diffs))
report = {
    'scope': 'source-only opt-in candidate, no project author main, no native calls',
    'original_product_source': '1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0',
    'original_policy': pin(original), 'candidate_policy': pin(candidate),
    'original_author': pin(author.encode()), 'candidate_author': pin(new_author.encode()),
    'helper': pin(helper.read_bytes()), 'diff': pin((ROOT / 'SOURCE.diff').read_bytes()),
    'full_policy_inverse_exact': True, 'full_author_inverse_exact': True,
    'original_function_count': len(old_functions), 'unchanged_full_functions': 70,
    'changed_functions': changed, 'default_flag': False,
    'fast_path_put_calls_removed_per_entry': {'frame': 8, 'copying_nonzero': 5, 'view': 3},
    'extents': {'frame': [3080, 3144], 'copying_nonzero': [848, 888],
                'view': {'index_min': 0, 'index_max_exclusive': 128, 'start': '330000 + index * 24', 'bytes': 24}},
    'syscall_and_failure_logic': 'frame_step, transfer, call, advance, all node/journal/SHA logic remain full original bytes',
    'qualification': 'not built or executed; original full cold remains failed/open',
}
(ROOT / 'SOURCE_REVIEW.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, sort_keys=True))
