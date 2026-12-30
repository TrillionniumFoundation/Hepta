"""Regenerate the HIA packer for one Linux x86-64 process with explicit profiles."""
from hashlib import sha256
from pathlib import Path
import sys

# r12 is the anonymous arena. r13/r15 are the length and start of the current request.
# The ordinary path is unchanged after both new tag comparisons miss.
PROFILE_TESTS = r'''
    x86("41 81 3c 24")
    pc = emit(o, pc, 4, FLOAT_TAG)
    pc = branch(o, w, pc, 4, FLOAT_ROUTE)
    x86("41 81 3c 24")
    pc = emit(o, pc, 4, WIDE_TAG)
    pc = branch(o, w, pc, 4, WIDE_ROUTE)
'''

# Both paths enter the existing ELF64 ET_REL output checks directly. Neither is
# reachable through a failed ordinary request. Scratch ranges start on fresh pages.
PROFILE_CODE = r'''
    label(w, FLOAT_ROUTE, pc)
    pc = strip(o, pc)
    pc = transform(o, w, pc, 15, 2, 4, 3)
    pc = branch(o, w, pc, 16, CHECK_OBJECT)
    label(w, WIDE_ROUTE, pc)
    pc = strip(o, pc)
    pc = transform(o, w, pc, 5, 1, 3, 1)
    pc = call_buffer(o, w, pc, 16, 4, 12, 8, 8)
    pc = validate(o, w, pc)
    x86("41 89 c5")
    pc = address(o, pc, 15, 4)
    pc = branch(o, w, pc, 16, CHECK_OBJECT)
'''

# HIABLD01 uses the original packer to reproduce previous 13-module tools.
# HIABLD02 uses the new one to build 16 modules. Magic was checked before BUILD.
# At offset 16 MiB + 8 the linker packet records the corresponding object count.
COUNTS = r'''    pc = immediate(o, pc, 0, 14)
    pc = immediate(o, pc, 1, 17)
    x86("41 80 7c 24 07 32")
    x86("0f 44 c1")'''
PACKAGE = r'''    pc = address(o, pc, 1, 4)
    x86("48 8b 41 08 49 89 47 08")
    x86("41 80 7c 24 07 31")
    pc = branch(o, w, pc, 4, OLD_PACK)
    x86("48 b8")
    pc = emit(o, pc, 8, REQUEST)
    x86("49 89 07")
    pc = call_buffer(o, w, pc, 13, 13, 15, 2, 1)
    pc = branch(o, w, pc, 16, PACKED)
    label(w, OLD_PACK, pc)
    x86("48 b8")
    pc = emit(o, pc, 8, OLD_REQUEST)
    x86("49 89 07")
    pc = call_buffer(o, w, pc, 17, 13, 15, 2, 1)
    label(w, PACKED, pc)'''


def generate(root):
    exp = root / "experiments"
    path = exp / "hia_inprocess_build/author.py"
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != "f6c3d6a17b3c879a808bb66d91fe9183765d3bbcb54c25ea25f6fc70b4398b65":
        raise ValueError("unexpected in-process packer source")
    text = raw.decode().replace("    code = dict(__name__='single_rebuild')", "    return text")
    base = dict(__name__="prepare_packer")
    exec(compile(text, str(path), "exec"), base)
    source = base["generate"](root, exp/"hia_all_pipeline", exp/"hia_composite_native",
                              exp/"hia_complete_nominal")

    def change(old, new, count=1):
        nonlocal source
        if source.count(old) != count:
            raise ValueError(f"generator drift at {old!r}")
        source = source.replace(old, new)

    change("key > 26 or", "key > 31 or")
    change("mode > 13:", "mode > 16:")
    change("count = 15", "count = 18")
    change("load_word(w, 0) != 18:", "load_word(w, 0) != 22:")
    # 22 relocation records end at 536. The label table spans [576,832).
    # 200 branch patches at [840,4040) still fit the 4096-byte checked area.
    change("512 + key * 8", "576 + key * 8", 2)
    change("w, 768", "w, 832", 3)
    change("w, 776 +", "w, 840 +", 2)
    change("w, 784 +", "w, 848 +", 2)
    change("sym(o, symbols, 14, LINKER, 0, 0)", """sym(o, symbols, 14, LINKER, 0, 0)
        sym(o, symbols, 15, FP64, 0, 0)
        sym(o, symbols, 16, WIDE, 0, 0)
        sym(o, symbols, 17, LEGACY, 0, 0)""")
    change("sym(o, symbols, 1, LINKER, 1, end - start)", """sym(o, symbols, 1, LINKER, 1, end - start)
        if mode == 14:
            sym(o, symbols, 1, FP64, 1, end - start)
        if mode == 15:
            sym(o, symbols, 1, WIDE, 1, end - start)
        if mode == 16:
            sym(o, symbols, 1, LEGACY, 1, end - start)""")
    change("LINKER='hia_link',", "LINKER='hia_link', FP64='hia_fp64', WIDE='hia_wide', LEGACY='hia_legacy',")
    change("HIAXKL05", "HIAXKL06")
    change("44 MiB", "48 MiB")
    change("44 * MIB", "48 * MIB")
    change("PACKAGE=26,", """PACKAGE=26,
                  FLOAT_ROUTE=27, WIDE_ROUTE=28, CHECK_OBJECT=29, OLD_PACK=30, PACKED=31,
                  FLOAT_TAG=int.from_bytes(b'HBF1', 'little'),
                  WIDE_TAG=int.from_bytes(b'HBW1', 'little'),
                  OLD_REQUEST=int.from_bytes(b'HIAXKL05', 'little'),
                  NEW_BUNDLE=int.from_bytes(b'HIABLD02', 'little'),""")
    change("    pc = branch(o, w, pc, 4, BUILD)", """    pc = branch(o, w, pc, 4, BUILD)
    x86("48 b8")
    pc = emit(o, pc, 8, NEW_BUNDLE)
    x86("49 39 04 24")
    pc = branch(o, w, pc, 4, BUILD)""")
    change('    x86("4d 89 e7")  # r15 = input', '    x86("4d 89 e7")' + PROFILE_TESTS)
    change("    label(w, V6, pc)", PROFILE_CODE + "    label(w, V6, pc)")
    change('    x86("49 83 fe 14")', '''    label(w, CHECK_OBJECT, pc)
    x86("4d 89 ee")
    x86("49 83 fe 14")''')
    change("    pc = immediate(o, pc, 0, 14)         # start + 13 objects", COUNTS)
    change('''    x86("48 b8")
    pc = emit(o, pc, 8, REQUEST)
    x86("49 89 07")
    pc = address(o, pc, 1, 4)
    x86("48 8b 41 08 49 89 47 08")
    pc = call_buffer(o, w, pc, 13, 13, 15, 2, 1)''', PACKAGE)
    change('''    x86("48 ff 42 08 48 83 7a 08")
    x86("0e")                           # continue until mode 13 was appended''', '''    x86("48 ff 42 08")
    x86("49 8b 8c 24 08 00 00 01")
    x86("48 39 4a 08")''')
    # HIALNK01 at [16,24), ELF at [24,32), linker scratch at [32,48) MiB.
    change("pc, 14, 24, 28, 4, 16)", "pc, 14, 24, 32, 8, 16)")
    change('x86("3d 00 00 40 00")', 'x86("3d 00 00 80 00")')
    generator = dict(__name__="dispatch_packer")
    exec(compile(source, str(path), "exec"), generator)
    return generator["generate"](root).replace(b" selfhost_exec\n", b" dispatch_packer\n", 1)


if __name__ == "__main__":
    sys.stdout.buffer.write(generate(Path(sys.argv[1]).resolve(strict=True)))
