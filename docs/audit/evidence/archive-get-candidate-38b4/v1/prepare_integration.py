"""Prepare a source-only candidate; no renderer, assembler or product run."""
from pathlib import Path
from hashlib import sha1, sha256
import ast, difflib, json

ROOT = Path(__file__).resolve().parent


def one(text, before, after):
    if text.count(before) != 1:
        raise ValueError('the complete original source anchor changed')
    return text.replace(before, after, 1)


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


changes = {
    'tools/generate_hia_cold_master_archive.py': [
        ('from tools.hia_cold_archive_lz_branches import specialize_archive_lz_branches\n',
         'from tools.hia_cold_archive_lz_branches import specialize_archive_lz_branches\nfrom tools.hia_cold_archive_get import inline_archive_get\n'),
        ('def source():\n',
         'def source(*, inline_get=True):\n if type(inline_get) is not bool:\n  raise ValueError("archive get selection requires an explicit Boolean")\n'),
        (' return specialize_archive_lz_branches(specialize_archive_lz_word(specialize_archive_payload(specialize(accelerate(text,bulk=True,word=True)))))\n',
         ' text=specialize_archive_lz_branches(specialize_archive_lz_word(specialize_archive_payload(specialize(accelerate(text,bulk=True,word=True)))))\n return inline_archive_get(text) if inline_get else text\n'),
    ],
    'tests/test_hia_cold_codec_loops.py': [
        ('"""Observe the codec before its three later, independently checked stages.',
         '"""Observe the codec before its four later, independently checked stages.'),
        ('The payload, token-word and LZ-branch stages require the specialized\n',
         'The payload, token-word, LZ-branch and get-inlining stages require the specialized\n'),
        ("                patch.object(author, 'specialize_archive_lz_branches', lambda source: source):",
         "                patch.object(author, 'specialize_archive_lz_branches', lambda source: source), \\\n                patch.object(author, 'inline_archive_get', lambda source: source):"),
        ("                 'specialize_archive_lz_branches')",
         "                 'specialize_archive_lz_branches', 'inline_archive_get')"),
        ('# The real final validator must still refuse a source from which its',
         '# The real LZ-branch validator must still refuse a source from which its'),
    ],
}

records = []
diffs = []
for path, replacements in changes.items():
    raw = (ROOT / 'baseline' / path).read_bytes()
    text = raw.decode()
    candidate = text
    for before, after in replacements:
        candidate = one(candidate, before, after)
    inverse = candidate
    for before, after in reversed(replacements):
        inverse = one(inverse, after, before)
    if inverse.encode() != raw:
        raise ValueError('the complete integration inverse differs')
    ast.parse(candidate)
    if path.startswith('tests/'):
        old = ast.parse(text)
        new = ast.parse(candidate)
        old_class = next(n for n in old.body if isinstance(n, ast.ClassDef) and n.name == 'ColdCodecLoopScopeTests')
        new_class = next(n for n in new.body if isinstance(n, ast.ClassDef) and n.name == old_class.name)
        if ast.dump(old_class) != ast.dump(new_class):
            raise ValueError('original three control methods changed')
    target = ROOT / 'integration' / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(candidate.encode())
    records.append({'path': path, 'original': pin(raw), 'candidate': pin(candidate.encode()), 'complete_inverse': True})
    diffs.extend(difflib.unified_diff(text.splitlines(True), candidate.splitlines(True), fromfile='a/' + path, tofile='b/' + path))

helper = (ROOT / 'hia_cold_archive_get.py').read_bytes()
target = ROOT / 'integration/tools/hia_cold_archive_get.py'
target.write_bytes(helper)
records.append({'path': 'tools/hia_cold_archive_get.py', 'candidate': pin(helper), 'new': True})
(ROOT / 'INTEGRATION.diff').write_text(''.join(diffs))
report = {'schema': 'hepta.archive-get-unactivated-integration.v1',
          'source': '1c4823c96d1223ced35020124fc4467e92bdf9c5',
          'files': records, 'original_three_codec_methods_AST_unchanged': True,
          'product_modified': False, 'normal_author_executed': False,
          'HIA_regenerated': False, 'native_or_VM_or_assembler_executed': False,
          'whole_delivery_qualified': False}
(ROOT / 'INTEGRATION.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
print(json.dumps(report, sort_keys=True))
