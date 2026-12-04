"""Use an existing native word read inside the complete original byte range.

The two helpers are pure reads. Their entire original bytewise bodies remain
outside the checked eight-byte range, including their original trap order.
No writer, admission, target emitter, control-entry mark or workspace layout
changes. The current cold backends still compile through the original v1 root.
"""
import ast
import copy
from hashlib import sha256


PARENTS = {
    "endian-shift": "360a84ec2f887ddb5f3860910c85c15e99c80cca3c9e2d7ce3c8b2b5ce767381",
    "bulk-word": "90b7bd001c4d7cbd6bff89f70728d7bcd8afc38f316a3c750896c33c31839a27",
}


def guarded_word_read_program(source, *, profile):
    if profile not in PARENTS or sha256(source.encode()).hexdigest() != PARENTS[profile]:
        raise ValueError("cold word-read parent source differs")
    original = ast.parse(source)
    current = copy.deepcopy(original)
    functions = {node.name: node for node in current.body}
    for name, view in (("word", "s"), ("get", "w")):
        function = functions[name]
        expected = ast.parse(f"""value = 0
i = 0
while i < 8:
    value = value | byte({view}, at+i) << i*8
    i = i+1
return value
""").body
        if [ast.dump(node) for node in function.body] != [ast.dump(node) for node in expected]:
            raise ValueError("original pure byte-read helper differs: " + name)
        function.body[:0] = ast.parse(f"""if at <= length({view}) and length({view}) - at >= 8:
    return word_load({view}, at)
""").body
    inverse = copy.deepcopy(current)
    for node in inverse.body:
        if node.name in ("word", "get"):
            node.body.pop(0)
    if ast.dump(inverse) != ast.dump(original):
        raise ValueError("word-read transformation changed an original body")
    return ast.unparse(ast.fix_missing_locations(current)) + "\n"
