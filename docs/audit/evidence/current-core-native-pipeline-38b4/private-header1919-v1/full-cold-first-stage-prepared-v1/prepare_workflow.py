"""Text-only binding of the retained ordinary full-cold workflow."""
from pathlib import Path
import hashlib
import json
import difflib

ROOT = Path(__file__).resolve().parent
before = (ROOT / 'RETAINED_WORKFLOW.yml').read_text()
assert len(before.encode()) == 3403
assert hashlib.sha1(b'blob 3403\0' + before.encode()).hexdigest() == '7d19c10d5c5b99461491a5e8ce424b7fbe35055a'
edits = [
    ('hia-final-common-full-cold-post-', 'hia-private-header1919-full-cold-only-', 4),
    ('Actual same-source full native cold and post chain', 'Actual same-source full native cold compiler only', 1),
    ('audit/hia-current-base-final-full-cold-post-38b4-v1', 'audit/hia-private-header1919-full-cold-only-38b4-v1', 1),
    ('group: hia-current-base-final-full-cold-post-38b4-v1', 'group: hia-private-header1919-full-cold-only-38b4-v1', 1),
    ('original-cold-post-release-install:', 'original-full-cold-compiler-only:', 1),
    ('1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0', '352d4edc034859c31fc18eb33c47b36e7d79ee65', 1),
    ('Restore original supplier bytes and run the unchanged full cold and post chain once',
     'Restore original supplier bytes and run the existing full-cold-only entry once', 1),
    ('Retain all actual cold archives, journals, post products and release/install/rebuild originals',
     'Retain all actual cold archives, journals, owner receipts and unchanged supplier originals', 1),
]
after = before
for old, new, count in edits:
    assert after.count(old) == count, (old, after.count(old), count)
    after = after.replace(old, new)
inverse = after
for old, new, count in reversed(edits):
    assert inverse.count(new) == count, (new, inverse.count(new), count)
    inverse = inverse.replace(new, old)
assert inverse == before
target = ROOT / 'observer/.github/workflows/hia-final-common-full-cold-post.yml'
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(after)
(ROOT / 'WORKFLOW_EDITS.json').write_text(json.dumps(edits, indent=2) + '\n')
(ROOT / 'WORKFLOW.diff').write_text(''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
    fromfile='retained/workflow.yml', tofile='candidate/workflow.yml')))
raw = after.encode()
print(json.dumps(dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
    git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),
    source_inverse_exact=True, job_minutes=120, observer_step_minutes=100,
    workflow_executed=False), sort_keys=True))
