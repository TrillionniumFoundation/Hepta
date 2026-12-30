"""Optional source provenance for a tiny AArch64 iOS Simulator object writer."""
import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

BODY = r'''
def simulator(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 24 or load_word(s, 0) != MAGIC:
        return 0xffffffff
    namesize = load_word(s, 8)
    code = load_word(s, 16)
    if namesize == 0 or namesize > 63 or code < 4 or code > 4096:
        return 0xffffffff
    if (code & 3) != 0 or length(s) != 24 + namesize + code:
        return 0xffffffff
    i = 0
    while i < namesize:
        c = byte(s, 24 + i)
        if (c < 65 or c > 90) and (c < 97 or c > 122):
            if i == 0 or ((c < 48 or c > 57) and c != 95):
                return 0xffffffff
        i = i + 1
    symbols = (320 + code + 7) & 0xfffffffffffffff8
    strings = symbols + 16
    end = strings + namesize + 3
    if length(o) < end:
        return 0xffffffff
    fill_range(o, 0, end, 0)
    store_word(o, 0, 0x0100000cfeedfacf)
    store_word(o, 8, 1 << 32)
    store_word(o, 16, 4 | (280 << 32))
    store_word(o, 32, 25 | (152 << 32))
    store_word(o, 64, code)
    store_word(o, 72, 320)
    store_word(o, 80, code)
    store_word(o, 88, 7 | (7 << 32))
    store_word(o, 96, 1)
    store_word(o, 104, 0x747865745f5f)
    store_word(o, 120, 0x545845545f5f)
    store_word(o, 144, code)
    store_word(o, 152, 320 | (4 << 32))
    store_word(o, 160, symbols)
    store_word(o, 168, 0x80000400)
    store_word(o, 184, 50 | (24 << 32))
    # LC_BUILD_VERSION with PLATFORM_IOSSIMULATOR = 7, deployment 16.0.
    store_word(o, 192, 7 | (16 << 48))
    store_word(o, 208, 2 | (24 << 32))
    store_word(o, 216, symbols | (1 << 32))
    store_word(o, 224, strings | ((namesize + 3) << 32))
    store_word(o, 232, 11 | (80 << 32))
    store_word(o, 248, 1 << 32)
    store_word(o, 256, 1)
    store_word(o, symbols, 1 | (15 << 32) | (1 << 40))
    store(o, strings + 1, 95)
    i = 0
    while i < namesize:
        store(o, strings + 2 + i, byte(s, 24 + i))
        i = i + 1
    i = 0
    while i < code:
        store(o, 320 + i, byte(s, 24 + namesize + i))
        i = i + 1
    return end
'''


def assemble():
    body = BODY.replace("MAGIC", str(int.from_bytes(b"HIASIM16", "little")))
    fn, = ast.parse(body).body
    params = [a.annotation.id for a in fn.args.args]
    builder = Builder(fn, {fn.name: "f0"}, {fn.name: (params, "u32")}, total_scalar_functions([fn]))
    builder.statements(fn.body)
    doc = dict(schema="hepta.hia.program.v9", module="selfhost_exec", functions=[
        dict(name="f0", params=[builder.param(p) for p in builder.params], returns=["u32"],
             effects=["read", "write", "trap"], entry="b0", blocks=builder.blocks)])
    return render_assembly(compact_authoring_cfg(doc))


if __name__ == "__main__":
    sys.stdout.write(assemble())
