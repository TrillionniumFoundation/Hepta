"""Private source transform for the fixed 4 MiB archive opaque LZ validator.

The general decoder, journal scanner, physical reads, hash, CRC and back-reference
checks are unchanged. The actual prior validator is admitted as a whole AST.
Every original token rejection remains: amount==0 moves only into the literal
branch because the match branch already rejects all amounts below eight.
The already loaded token word contains the two distance bytes at bits24..39,
including a five-byte encoded tail; both reads in the original implementation
are inside the fixed 4 MiB workspace. No new input read or output write occurs.
This is a source transformation, not a native or whole-cold qualification.
"""
import ast
import copy

BASELINE_VALIDATOR = "\ndef archive_unpack_chunk(w:mutbuf, encoded:u64) -> u64:\n    if encoded < 33 or encoded > 65536:\n        return 0\n    magic = word_load(w, 800000)\n    if magic != 3544432143323187528 and magic != 3616489737361115464:\n        return 0\n    size = word_load(w, 800008)\n    payload = word_load(w, 800016)\n    mode = word_load(w, 800024)\n    if size == 0 or size > 65504 or payload != encoded - 32 or mode > 2:\n        return 0\n    if get(w, 2056) < size:\n        return unpack_chunk(w, encoded)\n    if mode < 2:\n        return archive_validate_chunk_rle(w, encoded)\n    if magic != 3616489737361115464:\n        return 0\n    pos = 800032\n    end = 800000 + encoded\n    out = 0\n    while pos < end:\n        if end - pos < 3:\n            return 0\n        token_word = word_load(w, pos)\n        token = token_word & 255\n        amount = (token_word >> 8) & 65535\n        pos = pos + 3\n        if amount == 0:\n            return 0\n        if token == 0:\n            if amount > end - pos or amount > size - out:\n                return 0\n            pos = pos + amount\n            out = out + amount\n        else:\n            if token != 1 or amount < 8 or end - pos < 2:\n                return 0\n            if end - pos >= 5:\n                distance = (token_word >> 24) & 65535\n            else:\n                distance = word_load(w, pos) & 65535\n            pos = pos + 2\n            if distance == 0 or distance > out or amount > size - out:\n                return 0\n            out = out + amount\n    if pos != end or out != size:\n        return 0\n    return size\n"
ZERO_AMOUNT = "if amount == 0:\n    return 0"
GUARDED_DISTANCE = "if end - pos >= 5:\n    distance = (token_word >> 24) & 65535\nelse:\n    distance = word_load(w, pos) & 65535"
REUSED_DISTANCE = "distance = (token_word >> 24) & 65535"

def _dump(node):
    return ast.dump(node, include_attributes=False)

def _replace_once(statements, before, after):
    expected = [_dump(node) for node in before]
    positions = [i for i in range(len(statements) - len(before) + 1)
                 if [_dump(node) for node in statements[i:i+len(before)]] == expected]
    if len(positions) != 1:
        raise ValueError("archive LZ branch statement changed")
    at = positions[0]
    statements[at:at+len(before)] = copy.deepcopy(after)

def _optimized_validator():
    node = ast.parse(BASELINE_VALIDATOR).body[0]
    loops = [item for item in node.body if isinstance(item, ast.While)]
    if len(loops) != 1:
        raise ValueError("one exact original token loop required")
    loop = loops[0]
    choices = [item for item in loop.body if isinstance(item, ast.If)
               and _dump(item.test) == _dump(ast.parse("token == 0", mode="eval").body)]
    if len(choices) != 1:
        raise ValueError("one exact original token choice required")
    choice = choices[0]
    _replace_once(loop.body, ast.parse(ZERO_AMOUNT).body, [])
    choice.body[:0] = ast.parse(ZERO_AMOUNT).body
    _replace_once(choice.orelse, ast.parse(GUARDED_DISTANCE).body,
                  ast.parse(REUSED_DISTANCE).body)
    return ast.fix_missing_locations(node)

def specialize_archive_lz_branches(source):
    tree = ast.parse(source)
    definitions = {}
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef) or node.name in definitions:
            raise ValueError("archive branch transform requires unique functions")
        definitions[node.name] = node
    if not tree.body or tree.body[0].name != "advance":
        raise ValueError("archive branch transform requires original entry")
    guard = ast.parse("if length(o) != 128 or length(w) != 4194304:\n    return 0").body[0]
    if not tree.body[0].body or _dump(tree.body[0].body[0]) != _dump(guard):
        raise ValueError("archive branch transform requires original 4 MiB guard")
    current = definitions.get("archive_unpack_chunk")
    expected = ast.parse(BASELINE_VALIDATOR).body[0]
    if current is None or _dump(current) != _dump(expected):
        raise ValueError("complete original opaque validator changed")
    tree.body[tree.body.index(current)] = _optimized_validator()
    return ast.unparse(ast.fix_missing_locations(tree)) + "\n"

def restore_archive_lz_branches(source):
    tree = ast.parse(source)
    found = [node for node in tree.body if isinstance(node, ast.FunctionDef)
             and node.name == "archive_unpack_chunk"]
    if len(found) != 1 or _dump(found[0]) != _dump(_optimized_validator()):
        raise ValueError("complete selected validator changed")
    tree.body[tree.body.index(found[0])] = ast.parse(BASELINE_VALIDATOR).body[0]
    return ast.unparse(ast.fix_missing_locations(tree)) + "\n"
