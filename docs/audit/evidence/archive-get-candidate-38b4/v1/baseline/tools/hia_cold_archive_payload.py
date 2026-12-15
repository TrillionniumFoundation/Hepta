"""Validate opaque journal chunks without materializing their unused payload.

This authoring transform is private to the stopped-phase archive. It keeps the
general decoder and driver unchanged. ``journal_bytes`` reads only record
headers; when its existing remaining-payload counter covers an entire decoded
chunk, none of that chunk's decoded bytes can be observed. The two added
functions retain every original compressed-input and decoded-extent check, but
omit writes to that unobserved output. The original journal parser still runs.

The proof applies to the pinned functions and the original 4 MiB workspace.
Encoded bytes occupy 800000..865536, decoded bytes 940000..1005504. The original
guards bound every eliminated copy/fill/word store inside those disjoint views.
No descriptor, scratch region, budget, deadline, hash or back-reference check
is added or removed. Invalid chunks still terminate the archive before their
decoded buffer can be used. This is a source transformation, not a hardware or
whole-program correctness proof.
"""
import ast
import copy
from hashlib import sha256
import json

from tools.hia_cold_codec_loops import function_shape


ORIGINAL_FUNCTIONS = {
    "journal_scan": "a2079620ff7fc7a749f2ffc0df60e85eb594b705c0235096c274302d636e6c0e",
    "journal_bytes": "a7686a31aca28a0f24c17fbcc1dacfb01e9c60f84e47569a141a8bb1ba93620e",
    "unpack_chunk_rle": "4e4bc20a025705a93994de5129d7ea7f0910e33f5ce66d046594484b1b0ca46e",
    "unpack_chunk": "529ee4f42646aae883c66ead394a918532057147911aa98084a37c899d9ff293",
}


def _once(text, before, after):
    if text.count(before) != 1:
        raise ValueError("archive payload projection statement changed")
    return text.replace(before, after, 1)


def _rle_validator(original):
    text = ast.unparse(original)
    text = _once(text, "def unpack_chunk_rle(", "def archive_validate_chunk_rle(")
    text = _once(text, "        copyw(w, 940000, 800032, size)\n", "")
    text = _once(text, "            copyw(w, 940000 + out, pos, amount)\n", "")
    before = """            byte_value = value & 255
            if value == byte_value * 72340172838076673:
                fill_range(w, 940000 + out, amount * 8, byte_value)
                out = out + amount * 8
            else:
                i = 0
                while i < amount:
                    put(w, 940000 + out, value)
                    out = out + 8
                    i = i + 1"""
    # The preceding amount <= (size-out)>>3 guard bounds the multiplication;
    # both original branches advance by exactly amount*8 and have no other
    # state effects outside the output view. Keep the full input word read.
    text = _once(text, before, "            out = out + amount * 8")
    return ast.parse(text).body[0]


def _archive_decoder(original):
    text = ast.unparse(original)
    text = _once(text, "def unpack_chunk(", "def archive_unpack_chunk(")
    # This is after all original common header checks, including the decoded
    # size and physical payload extent. An untrusted size never grants a skip.
    text = _once(text, "    if mode < 2:\n",
                 "    if get(w, 2056) < size:\n"
                 "        return unpack_chunk(w, encoded)\n"
                 "    if mode < 2:\n")
    text = _once(text, "return unpack_chunk_rle(w, encoded)",
                 "return archive_validate_chunk_rle(w, encoded)")
    text = _once(text, "            move_within(w, 940000 + out, pos, amount)\n", "")
    text = _once(text,
                 "            copy_forward(w, 940000 + out, 940000 + out - distance, amount, distance)\n",
                 "")
    return ast.parse(text).body[0]


def specialize_archive_payload(source):
    tree = ast.parse(source)
    definitions = {}
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef) or node.name in definitions:
            raise ValueError("archive payload transform requires unique functions")
        definitions[node.name] = node
    if not tree.body or tree.body[0].name != "advance":
        raise ValueError("archive payload transform requires archive entry")
    entry = tree.body[0]
    guard = ast.parse("if length(o) != 128 or length(w) != 4194304:\n    return 0").body[0]
    if not entry.body or ast.dump(entry.body[0]) != ast.dump(guard):
        raise ValueError("archive payload transform requires original 4 MiB guard")
    if {"archive_validate_chunk_rle", "archive_unpack_chunk"} & definitions.keys():
        raise ValueError("archive payload transform cannot be applied twice")
    for name, expected in ORIGINAL_FUNCTIONS.items():
        if name not in definitions:
            raise ValueError("archive payload transform missing function: " + name)
        digest = sha256(json.dumps(function_shape(definitions[name]), separators=(",", ":"),
                                  ensure_ascii=True).encode()).hexdigest()
        if digest != expected:
            raise ValueError("archive payload projection function changed: " + name)

    scan = copy.deepcopy(definitions["journal_scan"])
    changed = 0
    for node in ast.walk(scan):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "unpack_chunk":
            if ast.unparse(node) not in ("unpack_chunk(w, encoded)", "unpack_chunk(w, get(w, 2280))"):
                raise ValueError("archive payload decoder call changed")
            node.func.id = "archive_unpack_chunk"
            changed += 1
    if changed != 2:
        raise ValueError("archive payload transform requires both original decoder calls")
    tree.body[tree.body.index(definitions["journal_scan"])] = scan
    tree.body.extend((_rle_validator(definitions["unpack_chunk_rle"]),
                      _archive_decoder(definitions["unpack_chunk"])))
    return ast.unparse(ast.fix_missing_locations(tree)) + "\n"
