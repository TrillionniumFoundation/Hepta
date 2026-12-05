"""Reuse one existing archive LZ token word for a fully covered match distance.

The exact F2 opaque validator already loads token/amount with one word and a
match distance with a second word. When at least eight bytes remained at the
token start, bits 24..39 of the first word equal that distance. Otherwise the
original second word read remains unchanged, including its original private
4 MiB workspace bound. No new input read, validation shortcut or output write
is introduced; this does not claim all historical tail reads stop at encoded
EOF. The general decoder, driver, SHA, physical reads and budgets are unchanged.
"""
import ast
import copy


BASELINE_VALIDATOR = r'''
def archive_unpack_chunk(w:mutbuf, encoded:u64) -> u64:
    if encoded < 33 or encoded > 65536:
        return 0
    magic = word_load(w, 800000)
    if magic != 3544432143323187528 and magic != 3616489737361115464:
        return 0
    size = word_load(w, 800008)
    payload = word_load(w, 800016)
    mode = word_load(w, 800024)
    if size == 0 or size > 65504 or payload != encoded - 32 or mode > 2:
        return 0
    if get(w, 2056) < size:
        return unpack_chunk(w, encoded)
    if mode < 2:
        return archive_validate_chunk_rle(w, encoded)
    if magic != 3616489737361115464:
        return 0
    pos = 800032
    end = 800000 + encoded
    out = 0
    while pos < end:
        if end - pos < 3:
            return 0
        token_word = word_load(w, pos)
        token = token_word & 255
        amount = (token_word >> 8) & 65535
        pos = pos + 3
        if amount == 0:
            return 0
        if token == 0:
            if amount > end - pos or amount > size - out:
                return 0
            pos = pos + amount
            out = out + amount
        else:
            if token != 1 or amount < 8 or end - pos < 2:
                return 0
            distance = word_load(w, pos) & 65535
            pos = pos + 2
            if distance == 0 or distance > out or amount > size - out:
                return 0
            out = out + amount
    if pos != end or out != size:
        return 0
    return size
'''

DISTANCE_READ = "distance = word_load(w, pos) & 65535"
WORD_DISTANCE_READ = r'''
if end - pos >= 5:
    distance = (token_word >> 24) & 65535
else:
    distance = word_load(w, pos) & 65535
'''


def _dump(node):
    return ast.dump(node, include_attributes=False)


def _replace_once(statements, before, after):
    wanted = [_dump(node) for node in before]
    positions = [index for index in range(len(statements) - len(before) + 1)
                 if [_dump(node) for node in statements[index:index + len(before)]] == wanted]
    if len(positions) != 1:
        raise ValueError("archive LZ word projection statement changed")
    start = positions[0]
    statements[start:start + len(before)] = copy.deepcopy(after)


def specialize_archive_lz_word(source):
    tree = ast.parse(source)
    definitions = {}
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef) or node.name in definitions:
            raise ValueError("archive LZ word projection requires unique functions")
        definitions[node.name] = node
    if not tree.body or tree.body[0].name != "advance":
        raise ValueError("archive LZ word projection requires archive entry")
    guard = ast.parse("if length(o) != 128 or length(w) != 4194304:\n    return 0").body[0]
    if not tree.body[0].body or _dump(tree.body[0].body[0]) != _dump(guard):
        raise ValueError("archive LZ word projection requires original 4 MiB workspace")
    target = definitions.get("archive_unpack_chunk")
    expected = ast.parse(BASELINE_VALIDATOR).body[0]
    if target is None or _dump(target) != _dump(expected):
        raise ValueError("complete original opaque LZ validator changed")
    new = copy.deepcopy(target)
    loops = [node for node in new.body if isinstance(node, ast.While)]
    if len(loops) != 1:
        raise ValueError("one original LZ token loop required")
    loop = loops[0]
    alternatives = [node for node in loop.body if isinstance(node, ast.If)
                    and _dump(node.test) == _dump(ast.parse("token == 0", mode="eval").body)]
    if len(alternatives) != 1:
        raise ValueError("one original LZ token branch required")
    # The unchanged pos += 3 has already consumed token and amount. Therefore
    # end-pos >= 5 means the original token word lies wholly inside this chunk.
    _replace_once(alternatives[0].orelse, ast.parse(DISTANCE_READ).body,
                  ast.parse(WORD_DISTANCE_READ).body)
    tree.body[tree.body.index(target)] = new
    return ast.unparse(ast.fix_missing_locations(tree)) + "\n"
