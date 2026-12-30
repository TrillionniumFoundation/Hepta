"""Provenance for the checked HIA source delta, outside the product path."""
import runpy
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent


def adapt(source, once):
    # Delay duplicate mutbuf checking only for call argument lists. Keep
    # the other operation, edge, arity and owner checks in their old phase.
    source = once(source, '''    n = args(s, w, 0)
    account_nodes(w, 5 + n)''', '''    call_mode = 0
    if op == 358:
        call_mode = 2
    n = args(s, w, call_mode)
    account_nodes(w, 5 + n)''')
    source = once(source, '''((t >= 7 and t <= 9) or (is_edge == 1 and t == 6))''',
                  '''((t >= 8 and t <= 9) or (t == 7 and is_edge != 2) or (is_edge == 1 and t == 6))''')
    # Wait until the name has been parsed to check the formal argument
    # types. Discovery pass zero cannot consume signatures. The remaining
    # passes have the declaration table, including forward callees.
    source = once(source, '            loan_call(w, n)\n', '')
    source = once(source, '''            if x >= 192:
                fail(w, 23)
            else:
                if byte(w, 432) == 0:''', '''            if x >= 192:
                return fail(w, 23)
            else:
                if byte(w, 432) == 0:
                    if x >= get(w, 1024):
                        return fail(w, 23)
                    loan_call(w, n, 4096 + x * 320)''')
    source = once(source, '''def loan_call(w:mutbuf, n:u64) -> u64:
    if byte(w, 264) == 0:''', '''def loan_call(w:mutbuf, n:u64, callee:u64) -> u64:
    if n > 16 or n != get(w, callee + 24):
        return fail(w, 24)
    if byte(w, 264) == 0:''')
    source = once(source, '''                    if variable(w, v) >= 7 or variable(w, other) >= 7:
                        return fail(w, 62)''', '''                    if get(w, callee + 48 + i * 8) != 6 or get(w, callee + 48 + j * 8) != 6:
                        return fail(w, 62)
                    if variable(w, v) > 7 or variable(w, other) > 7:
                        return fail(w, 62)''')
    return once(source, '''                    if typ != get(w, fb + 48 + i * 8):
                        fail(w, 25)''', '''                    if typ != get(w, fb + 48 + i * 8):
                        if typ != 7 or get(w, fb + 48 + i * 8) != 6:
                            return fail(w, 25)''')



def outputs(source):
    import re
    # For non-entry CFG edges the packed descriptor ends at 232,
    # below the successor fields at 288. No added slot can be a loan.
    assert source.count('(t != 1 and t != 5)')==2
    source=source.replace('count >= 18 or signature', 'count >= 25 or signature')
    source=source.replace('n >= 18 or is_edge', 'n >= 25 or is_edge')
    source=source.replace('(t != 1 and t != 5)', '(integer_type(t) != 1 and t != 5)')
    # Move the operation result list and the return-use list out of
    # low scratch. They cannot grow in place past three and four words.
    for old,new in [(296,3001408),(304,3001416),(312,3001424),(320,3001432),
                    (328,3001440),(336,3001448),(400,3001536)]:
        pattern = r'((?:get|put)\(w, )'+str(old)+r'(?=\)|,| \+)'
        source,n = re.subn(pattern,lambda m:m[1]+str(new),source)
        assert n>0
    # The function record is 320 bytes. Results fit at [192,232).
    # Put origins after the entry declaration, at [272,312).
    assert source.count('base + 216 + ')==3
    source=source.replace('base + 216 + ','base + 272 + ')
    assert source.count('if count >= 3:')==2
    source=source.replace('if count >= 3:','if count >= 5:')
    # A result occupies 16 bytes. Calls with more than four results
    # use the end of the free gap after the argument area. Keep smaller
    # calls byte-identical. Space below the first SSA slot is 576 bytes.
    assert source.count('0 - frame(w) + 512')==3
    return source.replace('0 - frame(w) + 512','0 - frame(w) + choose(get(w, 288) > 4, 480, 512)')


def generate(root):
    sys.path.insert(0, str(root))
    from tools import generate_hia_selfhost as g
    from tools.hia_selfhost_cli import _bytes
    wide = runpy.run_path(str(root/'experiments/hia_wide_direct/generate.py'))
    emitter = runpy.run_path(str(root/'experiments/hia_partition_next/backend.py'))['emit']
    edge = runpy.run_path(str(HERE.parent/'hia_a64_x86_replay/compiler.py'))
    borrowed = runpy.run_path(str(HERE.parent/'hia_native_byte_exports/generate.py'))
    once = borrowed['once']
    base = wide['widen'](wide['entry'](g.source_program(), _bytes))
    original = once(emitter(g,base),b' selfhost\n',b' selfhost_exec\n')
    assert original == (root/'experiments/hia_wide_direct/wide.hepta').read_bytes()
    source = wide['bounded'](edge['extend'](base))
    # HBE1 and HBR1 are mutually exclusive. Let the frame parser choose
    # which input cursor to advance before reading any source bytes.
    cursor = """        if get(w, 1032) == 1:
            state_put32(w, 0, 4)
"""
    source = once(source, cursor, "")
    source = borrowed['capture'](borrowed['frame'](source))
    source = once(source, """        else:
            next_token(s, w)
        expect(s, w, 300)""", """        else:
            if get(w, 1032) == 1:
                state_put32(w, 0, 4)
            next_token(s, w)
        expect(s, w, 300)""")
    return once(emitter(g,outputs(adapt(source,once))),b' selfhost\n',b' selfhost_exec\n')


if __name__ == '__main__':
    sys.stdout.buffer.write(generate(Path(sys.argv[1]).resolve(strict=True)))
