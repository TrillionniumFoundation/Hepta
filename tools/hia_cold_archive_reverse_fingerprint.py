"""Reuse a validated fingerprint within one immutable sealed-journal episode.

This archive-only rewrite reduces repeated FNV scans; it does not claim that
every original hashing operation is unchanged. The complete journal SHA, sealed
private copy, per-chunk deadline, two direct reference preads, all header checks,
first decode, original forward-cache admission and final archive checks remain.
A reverse index occupies only previously unused bytes of the existing 512 KiB
table. It is cleared with that table at p24. The extra word at 2368 records the
same actual private memfd after its original seal/extent/SHA admission.

The fast path requires the same lifecycle marker, actual fd, physical offset,
extent and mutually consistent reverse and original forward entries. A miss
runs the complete old fingerprint computation and its original rejection.
Private workspace and sealed-fd immutability are existing host assumptions,
not a hardware proof, a serialized capability or a cold qualification.
"""
import ast
from hashlib import sha1

from tools.hia_cold_archive_validated_backref import (
    ORIGINAL_DECODE, OPAQUE_VALIDATED_DECODE, PARENT_POLICY_SHAPE_SHA256,
    _shape_digest,
)

PARENT_AUTHOR_GIT = "0c5b5e3f3da1130d899061bd3070be40bdf36930"
ADDED_IMPORT = "from tools.hia_cold_archive_reverse_fingerprint import specialize_archive_reverse_fingerprint\n"
OLD_RETURN = " return specialize_archive_validated_backref(specialize_archive_lz_word(specialize_archive_payload(specialize(accelerate(text,bulk=True,word=True)))))"
NEW_RETURN = " return specialize_archive_reverse_fingerprint(specialize_archive_validated_backref(specialize_archive_lz_word(specialize_archive_payload(specialize(accelerate(text,bulk=True,word=True))))))"
OLD_LOOKUP = """fingerprint = chunk_fingerprint(w, 800000, get(w, 2280))
slot = chunk_cache_slot(fingerprint)
"""
NEW_LOOKUP = """slot = archive_validated_fingerprint_slot(w, get(w, 2272), get(w, 2280))
if slot != 0:
    fingerprint = get(w, slot)
else:
    fingerprint = chunk_fingerprint(w, 800000, get(w, 2280))
    slot = chunk_cache_slot(fingerprint)
"""
OLD_STORE = """def chunk_cache_store(w:mutbuf, fingerprint:u64, offset:u64, amount:u64) -> u64:
    slot = chunk_cache_slot(fingerprint)
    put(w, slot, fingerprint)
    put(w, slot + 8, offset + 1)
    put(w, slot + 16, amount)
    return 0
"""
NEW_STORE = """def chunk_cache_store(w:mutbuf, fingerprint:u64, offset:u64, amount:u64) -> u64:
    slot = chunk_cache_slot(fingerprint)
    put(w, slot, fingerprint)
    put(w, slot + 8, offset + 1)
    put(w, slot + 16, amount)
    put(w, slot + 24, get(w, 2008))
    reverse = 3342336 + ((offset ^ (offset >> 13)) & 8191) * 64 + 32
    put(w, reverse, offset + 1)
    put(w, reverse + 8, fingerprint)
    put(w, reverse + 16, amount)
    put(w, reverse + 24, get(w, 2008))
    return 0
"""
LOOKUP_HELPER = """def archive_validated_fingerprint_slot(w:mutbuf, offset:u64, amount:u64) -> u64:
    descriptor = get(w, 2368)
    if descriptor < 3 or descriptor != get(w, 2008):
        return 0
    if amount < 64 or amount > 65536 or offset > get(w, 10024) or amount > get(w, 10024) - offset:
        return 0
    reverse = 3342336 + ((offset ^ (offset >> 13)) & 8191) * 64 + 32
    if get(w, reverse) != offset + 1 or get(w, reverse + 16) != amount or get(w, reverse + 24) != descriptor:
        return 0
    fingerprint = get(w, reverse + 8)
    slot = chunk_cache_slot(fingerprint)
    if get(w, slot) != fingerprint or get(w, slot + 8) != offset + 1 or get(w, slot + 16) != amount or get(w, slot + 24) != descriptor:
        return 0
    return slot
"""


def _same(a, b):
    return ast.dump(a) == ast.dump(b)


def _function(tree, name):
    found = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name]
    if len(found) != 1:
        raise ValueError("one exact archive function required: " + name)
    return found[0]


def _branch(function, expression):
    target = ast.parse(expression, mode="eval").body
    found = [n for n in function.body if isinstance(n, ast.If) and _same(n.test, target)]
    if len(found) != 1:
        raise ValueError("one exact original branch required: " + expression)
    return found[0]


def _parent(tree):
    # Restore the one previous A4 rewrite temporarily. The original full-policy
    # digest covers every admission/seal/read/decoder/cache/deadline function.
    branch = _branch(_function(tree, "journal_scan"), "p == 507")
    expected = ast.parse(OPAQUE_VALIDATED_DECODE).body[0]
    found = [i for i, n in enumerate(branch.body) if _same(n, expected)]
    if len(found) != 1:
        raise ValueError("complete A4 validated decoder relation required")
    index = found[0]
    retained = branch.body[index]
    branch.body[index] = ast.parse(ORIGINAL_DECODE).body[0]
    try:
        if _shape_digest(tree) != PARENT_POLICY_SHAPE_SHA256:
            raise ValueError("complete sealed archive parent policy changed")
    finally:
        branch.body[index] = retained


def validated_component_author(raw):
    """Exact two-hunk inverse for historical A4 controls; no new qualification."""
    oid = sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    if oid == PARENT_AUTHOR_GIT:
        return raw
    added, old, new = ADDED_IMPORT.encode(), OLD_RETURN.encode(), NEW_RETURN.encode()
    if raw.count(added) != 1 or raw.count(new) != 1:
        raise ValueError("exact A5 normal-author composition required")
    restored = raw.replace(added, b"", 1).replace(new, old, 1)
    oid = sha1(b"blob " + str(len(restored)).encode() + b"\0" + restored).hexdigest()
    if oid != PARENT_AUTHOR_GIT:
        raise ValueError("complete A4 author byte inverse failed")
    return restored


def specialize_archive_reverse_fingerprint(source):
    tree = ast.parse(source)
    _parent(tree)
    admission = _branch(_function(tree, "admission"), "p == 24")
    clear = ast.parse("fill_range(w, 3342336, 524288, 0)").body[0]
    indexes = [i for i, n in enumerate(admission.body) if _same(n, clear)]
    if len(indexes) != 1:
        raise ValueError("one complete original lifecycle cache clear required")
    clear_index = indexes[0]
    marker = ast.parse("put(w, 2368, get(w, 2008))").body[0]
    admission.body.insert(clear_index + 1, marker)
    scanner = _branch(_function(tree, "journal_scan"), "p == 507")
    old_lookup = ast.parse(OLD_LOOKUP).body
    if not all(_same(a, b) for a, b in zip(scanner.body[:2], old_lookup)) or len(scanner.body) < 2:
        raise ValueError("original full fingerprint lookup required")
    new_lookup = ast.parse(NEW_LOOKUP).body
    scanner.body[:2] = new_lookup
    cached = _function(tree, "chunk_cache_store")
    old_store = ast.parse(OLD_STORE).body[0]
    new_store = ast.parse(NEW_STORE).body[0]
    if not _same(cached, old_store):
        raise ValueError("original validated forward-cache store required")
    cache_index = tree.body.index(cached)
    tree.body[cache_index] = new_store
    helper = ast.parse(LOOKUP_HELPER).body[0]
    if any(isinstance(n, ast.FunctionDef) and n.name == helper.name for n in tree.body):
        raise ValueError("reverse index helper already present")
    tree.body.append(helper)
    result = ast.unparse(ast.fix_missing_locations(tree)) + "\n"
    # Invert all edits in place and revalidate the complete original policy.
    tree.body.pop()
    tree.body[cache_index] = cached
    scanner.body[:len(new_lookup)] = old_lookup
    del admission.body[clear_index + 1]
    _parent(tree)
    return result
