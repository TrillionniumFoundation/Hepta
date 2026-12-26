"""Author a native large-module compiler in the existing one MiB workspace."""
import ast
import re
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "examples/hia_bootstrap/selfhost_large.hepta"
if __package__ in {None, ""}:
    sys.path.insert(0,str(ROOT))

from tools import generate_hia_five_result as wide
from tools import generate_hia_selfhost as base
from hepta.hia_agent_assembly import render_assembly


# Only these twelve complete, aligned, private words. Counts include reads
# inside the right-hand side of a write. An edit requires reviewing again
# which header writes are disjoint from the selected fields.
HEADER_FIELDS = {
    0: (5, 10), 8: (47, 6), 24: (7, 2), 40: (37, 1), 56: (43, 2),
    80: (5, 3), 88: (10, 1), 96: (5, 4), 112: (3, 3), 120: (3, 2),
    224: (4, 3), 248: (2, 4),
}


def direct_header(text):
    """Select full-word HIA accesses for this compiler's private state only."""
    # compile requires one MiB and clears the first 256 bytes before each
    # phase. These slots are private. The adjacent byte flags are at 32,
    # 48, 64, 72 and 232. Numeric payload 16 stays full-width. Table records
    # do not overlap this header. The low write keeps the upper half zero,
    # including when the input arithmetic wraps. See HiaPrivateWord.lean.
    if text.count("        fill_range(w, 0, 256, 0)") != 1 or "if n < 1048576:" not in text:
        raise ValueError("large header initialization")
    for offset, (loads, stores) in HEADER_FIELDS.items():
        if offset % 8 or not 0 <= offset <= 248 or offset in (16, 32, 48, 64, 72, 232):
            raise ValueError("large header field")
        old = f"state_get32(w, {offset})"
        if text.count(old) != loads:
            raise ValueError(("large header load", offset))
        text = text.replace(old, f"load_word(w, {offset})")
        text, count = re.subn(
            rf"state_put32\(w, {offset}, (.*)\)$",
            lambda match: f"store_word(w, {offset}, ({match[1]}) & 4294967295)",
            text, flags=re.MULTILINE)
        if count != stores or f"state_put32(w, {offset}," in text:
            raise ValueError(("large header store", offset))
    return text


def source_program():
    """Keep the ordinary and wide ABIs untouched. Check every private table move."""
    bases = (4096,65536,415744,448512,449536,833536,870400,871936,874368)
    sizes = (192*320,2432*144,2048*16,1024,16000*24,192*192,192*8,2432)
    if (any(a+n != b for a,n,b in zip(bases[:-1],sizes,bases[1:],strict=True))
            or bases[-1]>base.CAPBASE or 192+10240+2*2432+192+2>16000):
        raise ValueError("large-module table layout")
    layout = {45056:65536,536576:415744,569344:448512,570368:449536,
              858368:833536,874752:870400,924928:871936}
    # 192x320, 2432x144, 2048x16, 1024, 16000x24, 192x192, 192x8, 2432
    offsets = {32:32,64:48,96:64,128:80,160:96,192:112,288:128,296:136}
    s = wide.source_program()

    def patch(old,new,count=1):
        nonlocal s
        if s.count(old)!=count:
            raise ValueError((old,s.count(old)))
        s=s.replace(old,new)
    patch('count >= 32 or (count >= 16 and (signature == 1 or state_get32(w, 96) == get(w, base + 264)))',
          'count >= 16')
    patch('n >= 32 or (n >= 16 and is_edge != 1)','n >= 16')
    patch('while i < 32:', 'while i < 16:',2)
    patch('f >= 128:', 'f >= 192:',2)
    patch('x >= 128:', 'x >= 192:')
    patch('while target < 128:', 'while target < 192:')
    patch(' * 128 + x, 1)',' * 192 + x, 1)')
    patch(' * 128 + target)', ' * 192 + target)')
    patch('>= 1536:', '>= 2432:',2)
    patch('>= 8192:', '>= 10240:')
    patch('>= 12000:', '>= 16000:')
    patch('858368, 17408,', '858368, 38400,')
    patch('924928, 1536,', '924928, 2432,')

    def slot(m):
        row,disp=m.groups()
        text=row.replace(' * 320',' * 144')
        if disp is None:
            return text
        return text+' + '+str(offsets.get(int(disp),int(disp)))
    s=re.sub(r'\b(bb|45056 \+ (?:state_get32\(w, 88\)|bid|target|\(start \+ i\)) \* 320)(?: \+ ([0-9]+))?',slot,s)
    if any('45056' in x and ' * 144' not in x for x in s.splitlines()):
        raise ValueError('slot')
    for (key,alt),expected in zip(layout.items(),(16,12,22,9,3,5,6),strict=True):
        s,n=re.subn(rf'\b{key}\b',str(alt),s)
        if n!=expected:
            raise ValueError("table reference count for "+str(key))
    # Explicit profile. Only the buffer wrapper can initialize the
    # stack budget; explicit foreign entry modes are ineligible.
    patch("        read_exports(s, w)\n        if byte(w, 232) == 1:\n            elf_begin(o, w)",
          "        read_exports(s, w)\n        if byte(w, 232) == 1 or get(w, 640) != 0:\n            return 4294967295")
    patch("    if f == 0 and get(w, 640) == 0:",
          "    if get(w, fb + 184) != 1 or scalar_type(rt) != 1:\n        return fail(w, 24)\n    if f == 0 and get(w, 640) == 0:")
    # A non-tail call always receives its own stack frame. No external
    # borrowed result or secondary entry can cross this private boundary.
    patch("""                    if x == byte(w, 72):
                        put(w, 256, v + 1)
                    else:
                        if byte(w, 48) == 0:
                            store(w, 833536 + byte(w, 72) * 192 + x, 1)""",
          """                    if byte(w, 48) == 0:
                        store(w, 833536 + byte(w, 72) * 192 + x, 1)""")
    lo=s.index("                if x == byte(w, 72):\n                    # All arguments")
    hi=s.index("            owner_call_consume(w, n)",lo)
    s=s[:lo]+"""                mem(o, w, 141, 7, 5, 0 - frame(w))
                mem(o, w, 141, 6, 5, 0 - frame(w) + 512)
                mem(o, w, 139, 2, 5, 18446744073709551600)
                emit(o, w, 232)
                relocation(o, w, 1, x)
"""+s[hi:]
    lo=s.index("def check_calls(")
    hi=s.index("def wrapper(",lo)
    s=s[:lo]+"""def check_calls(w:mutbuf) -> u64:
    n = byte(w, 64)
    f = 0
    target = 0
    while f < n:
        target = n
        while target < 192:
            if byte(w, 833536 + f * 192 + target) != 0:
                return fail(w, 55)
            target = target + 1
        f = f + 1
    return 0

"""+s[hi:]
    # SysV rdx is saved as the second buffer before it becomes the private
    # remaining budget. Charge 16 bytes for CALL plus saved rbp. A failed
    # subtraction traps before reserving space or touching arg/result slots.
    patch("""    emit(o, w, 232)
    relocation(o, w, 1, 0)
    mem(o, w, 139, 0, 5, 18446744073709551608)""",
          """    emit(o, w, 186)
    emit4(o, w, 4194304)
    emit(o, w, 232)
    relocation(o, w, 1, 0)
    mem(o, w, 139, 0, 5, 18446744073709551608)""")
    patch("    remain = frame(w)\n    amount = 0",
          """    remain = frame(w)
    emit_bytes(o, w, 0xea81, 2)
    emit4(o, w, remain + 16)
    emit_bytes(o, w, 0x0b0f0273, 4)
    amount = 0""")
    patch("    mem(o, w, 137, 6, 5, 18446744073709551608)\n    i = 0",
          """    mem(o, w, 137, 2, 5, 18446744073709551600)
    mem(o, w, 137, 6, 5, 18446744073709551608)
    i = 0""")
    return direct_header(s)

def document():
    nodes = ast.parse(source_program()).body
    names = base._source_function_names(nodes)
    signatures = {n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total = base.total_scalar_functions(nodes)
    functions = []
    for n in nodes:
        b = base.Builder(n,names,signatures,total)
        b.statements(n.body)
        functions.append({"name":names[n.name],"params":[b.param(v) for v in b.params],
                          "returns":[b.returns],"effects":["read","write","trap"],
                          "entry":"b0","blocks":b.blocks})
    doc = {"schema":base.AUTHORING_SCHEMA,"module":"selfhost_large","functions":functions}
    return base.fold_authoring_constants(base.compact_authoring_cfg(doc))

if __name__=="__main__":
    PATH.write_text(render_assembly(document()),encoding="utf-8")
    print(PATH.name, PATH.stat().st_size)
