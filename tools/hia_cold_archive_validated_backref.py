"""Reuse prior token validity only for opaque AZ03 references to a sealed chunk.

This private archive transform keeps the existing two direct preads, complete
physical fingerprint, cache-boundary lookup and per-chunk deadline. A matching
cache entry is written only after that same physical AZ01/AZ02 chunk and its
journal framing were successfully validated. Admission copies and hashes the
whole journal into a fresh sealed memfd, then zeroes the complete cache. Thus
the same offset and extent in that memfd denote the same immutable bytes.

Only when journal_bytes will consume the entire chunk as uninterpreted payload
does the scanner reuse its already checked decoded size. Any header byte still
requires the complete original decoder. This is not execution-result caching,
does not admit caller-supplied cache state, and does not remove physical reads.
It relies on the existing host syscall, sealed-FD and private-workspace contract;
it is not a proof of hardware behavior or qualification of a complete cold run.
"""
import ast
from hashlib import sha256
import json

from tools.hia_cold_codec_loops import function_shape

PARENT_POLICY_SHAPE_SHA256 = "d01e4eba271e17feb6f70036a793a9027cc50913ad94f361fe8e455169d6f18d"
ORIGINAL_DECODE = "size = archive_unpack_chunk(w, get(w, 2280))"
OPAQUE_VALIDATED_DECODE = """
if get(w, 2056) >= get(w, 2256):
    size = get(w, 2256)
else:
    size = archive_unpack_chunk(w, get(w, 2280))
"""


def _shape_digest(tree):
    # Bound authoring memory by hashing one function at a time. The ordered
    # list still commits every field of every function, including all guards.
    if not isinstance(tree, ast.Module) or tree.type_ignores:
        raise ValueError("archive policy must be a complete ordinary module")
    rows = []
    names = set()
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef) or node.name in names:
            raise ValueError("archive policy requires unique complete functions")
        names.add(node.name)
        raw = json.dumps(function_shape(node), separators=(",", ":"),
                         ensure_ascii=True).encode()
        rows.append([node.name, sha256(raw).hexdigest()])
    return sha256(json.dumps(rows, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()


def specialize_archive_validated_backref(source):
    tree = ast.parse(source)
    if _shape_digest(tree) != PARENT_POLICY_SHAPE_SHA256:
        raise ValueError("complete sealed archive parent policy changed")
    # The whole policy pin includes admission/seals/hash/table-zero, the sole
    # cache insertion after successful decode+framing, all original preads,
    # fingerprint, exact physical offset/extent lookup, and journal_bytes.
    scans = [node for node in tree.body if isinstance(node, ast.FunctionDef)
             and node.name == "journal_scan"]
    if len(scans) != 1:
        raise ValueError("one original archive scanner required")
    scan = scans[0]
    branches = [node for node in scan.body if isinstance(node, ast.If)
                and ast.dump(node.test) == ast.dump(ast.parse("p == 507", mode="eval").body)]
    if len(branches) != 1:
        raise ValueError("one original physical back-reference branch required")
    branch = branches[0]
    original = ast.parse(ORIGINAL_DECODE).body[0]
    matches = [index for index, node in enumerate(branch.body)
               if ast.dump(node) == ast.dump(original)]
    if len(matches) != 1:
        raise ValueError("one original validated back-reference decode required")
    index = matches[0]
    branch.body[index:index + 1] = ast.parse(OPAQUE_VALIDATED_DECODE).body
    result = ast.unparse(ast.fix_missing_locations(tree)) + "\n"
    # Restore the one edited statement in place and recheck the complete pin;
    # two simultaneous copies of the large whole policy are unnecessary.
    branch.body[index:index + 1] = [original]
    if _shape_digest(tree) != PARENT_POLICY_SHAPE_SHA256:
        raise ValueError("opaque back-reference whole-policy inverse failed")
    return result
