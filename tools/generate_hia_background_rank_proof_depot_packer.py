"""Four explicit native HIA leaves for the fixed depot proof capture.

The stable-file mechanical entry shares the same single streaming SHA body
as the second sealed-byte admission. No dynamic imports or request pointers.
"""
from pathlib import Path
import struct
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools import generate_hia_multiversion_image_packer as common
from tools import generate_hia_multiversion_prepare_build_packer as generic
from tools import generate_hia_clang_stable_file_packer as stable

ROOT = Path(__file__).resolve().parents[1]
ROLES = ('resources', 'catalog', 'stable', 'sha')
MAGIC = int.from_bytes(b'HIABPDP2', 'little')
OUTER_HOLES = {'policy': 527, 'catalog': 869, 'stable': 876, 'sha': 883}
# OUTER_BYTES is inserted from the checked mechanical assembly, not inferred.
OUTER = bytes.fromhex('535541544155415641574881eca80000004989fc4989f74989d54889cd4d89c64c89cb4d85e40f84a90300004d85ed0f84a00300004d85f60f849703000049f7c6070000000f858a0300004981ff800000000f857d0300004881fd000002000f82700300004881fb000080000f85630300004c89e04c01f80f825703000048898424800000004c89e84801e80f824303000048898424880000004c89f04801d80f822f03000048898424900000004c3ba42488000000730e4c3bac24800000000f820f0300004c3ba42490000000730e4c3bb424800000000f82f70200004c3bac2490000000730e4c3bb424880000000f82df02000048b84849414250525132493904240f85cb0200004d8b5424084983fa040f87bc02000031c9b9100000004d85d2751683f910752149817c2410ffffff7f0f879c020000eb1b4983fa03750a83f918720583f928760b49833c0c000f857f02000083c10881f98000000072bfb8270000000f054885c00f8e6402000048898424a000000049833e00743a49bb48494142505257324d391e0f85430200004d3976080f8539020000493946100f852f020000488d0553feffff493946180f851e020000eb0c49837c2408000f851002000048c70424000000004c897424084c896424104c896c241849c78580000000000000004d89b500020000488d050bfeffff498985080200004c89e74c89fe4c89ea4889e94d89f04989d9e80000000085c00f84b601000083f8010f845701000083f802742683f803743583f807743f83f80a0f829901000083f80c0f86a200000083f80f74b2e98601000031c0b901000000f0410fb14e28f390e96201000049c746280000000031c0e953010000498b4d204885c97465498b55004883fa030f874c010000498b7508480334d40f823e0100004885f60f84350100004889f04801c80f8229010000498b55104883fa030f871b010000498b7d1848033cd40f820d0100004885ff0f84040100004889f84801c80f82f8000000fcf3a431c0e9de00000089842498000000498b7d00498b75084889f84801f00f82d30000004839d80f87ca0000004c01f7498b5510498b4d184889d04801c80f82b30000004839d80f87aa0000004c01f24d8b45204d8b4d284c89c04c01c80f82930000004839d80f878a0000004d01f083bc24980000000a740c83bc24980000000b7409eb0ee800000000eb0ce800000000eb05e80000000089c0eb4a4d8b550831c9498b44cd104d89d34183e3034a0304dc488944cc2049c1ea02ffc183f90672e0488b7c2420488b742428488b5424304c8b5424384c8b4424404c8b4c2448498b45000f0549898588000000e92bfeffff31c0eb05b8fdffffff4881c4a8000000415f415e415d415c5d5bc3')


def bridges():
    raw = bytearray(OUTER)
    holes = {role: [] for role in ROLES}
    for label in ('policy', 'catalog', 'sha'):
        holes['resources' if label == 'policy' else label].append(OUTER_HOLES[label])
    raw.extend(bytes((-len(raw)) % 16))
    at = len(raw)
    raw.extend(stable.BRIDGE)
    struct.pack_into('<i', raw, OUTER_HOLES['stable'], at - OUTER_HOLES['stable'] - 4)
    for role, offset in stable.FIXUPS:
        holes['stable' if role == 'owner' else role].append(at + offset)
    return bytes(raw), holes


BRIDGE, HOLES = bridges()


def fixed_parts():
    name = 'hia_background_rank_proof_depot'
    strings = b'\0' + name.encode() + b'\0'
    symbols = b''.join([bytes(24), struct.pack('<IBBHQQ', 0, 3, 0, 1, 0, 0),
                       struct.pack('<IBBHQQ', 1, 18, 0, 1, 0, len(OUTER))])
    header = struct.pack('<16sHHIQQQIHHHHHH', b'\x7fELF\x02\x01\x01' + bytes(9),
                         1, 62, 1, 0, 0, 0, 0, 64, 0, 0, 64, 7, 5)
    sections = [bytes(64)]
    for name, kind, flags, size, link, info, align, extent in [
        ('.text', 1, 6, 0, 0, 0, 16, 0), ('.rela.text', 4, 0, 0, 3, 1, 8, 24),
        ('.symtab', 2, 0, len(symbols), 4, 2, 8, 24),
        ('.strtab', 3, 0, len(strings), 0, 0, 1, 0),
        ('.shstrtab', 3, 0, len(common.SECTIONS), 0, 0, 1, 0),
        ('.note.GNU-stack', 1, 0, 0, 0, 0, 1, 0)]:
        sections.append(struct.pack('<IIQQQQIIQQ', common.SECTIONS.index(name.encode() + b'\0'),
                                    kind, flags, 0, 0, size, link, info, align, extent))
    return header + BRIDGE, b'', symbols, strings, b''.join(sections)


def source_program():
    changes = dict(ROLES=ROLES, MAGIC=MAGIC, BRIDGE=BRIDGE, HOLES=HOLES, fixed_parts=fixed_parts)
    saved = {name: getattr(generic, name) for name in changes}
    try:
        for name, value in changes.items():
            setattr(generic, name, value)
        source = generic.source_program()
    finally:
        for name, value in saved.items():
            setattr(generic, name, value)
    return source


def reference_object(flats):
    if len(flats) != 4 or any(not part or len(part) > 4194304 for part in flats):
        raise ValueError('four actual bounded native leaves required')
    prefix, relas, symbols, strings, sections = fixed_parts()
    raw = bytearray(prefix)
    for name, part in zip(ROLES, flats):
        raw.extend(bytes((-len(raw)) % 16))
        for offset in HOLES[name]:
            struct.pack_into('<i', raw, 64 + offset, len(raw) - 64 - offset - 4)
        raw.extend(part)
    textsize = len(raw) - 64
    if textsize > 16777216:
        raise ValueError('original 16 MiB text domain')
    raw.extend(bytes((-len(raw)) % 8))
    offsets = []
    for part in [relas, symbols, strings, common.SECTIONS]:
        offsets.append(len(raw))
        raw.extend(part)
    offsets.append(len(raw))
    raw.extend(bytes((-len(raw)) % 8))
    section_at = len(raw)
    raw.extend(sections)
    struct.pack_into('<Q', raw, 40, section_at)
    struct.pack_into('<QQ', raw, section_at + 88, 64, textsize)
    for index, offset in enumerate(offsets, 2):
        struct.pack_into('<Q', raw, section_at + 64 * index + 24, offset)
    return bytes(raw)


def main():
    name = 'background_rank_proof_depot_packer'
    tree = document(source_program(), name)
    assert len(tree['functions']) <= 128
    assert all(len(f['blocks']) < 256 for f in tree['functions'])
    assert sum(len(f['blocks']) for f in tree['functions']) <= 1536
    assert sum(len(b['ops']) for f in tree['functions'] for b in f['blocks']) <= 8192
    path = ROOT / 'examples/hia_bootstrap' / (name + '.hepta')
    path.write_text(render_assembly(tree))
    print(path.name, path.stat().st_size, len(tree['functions']),
          sum(len(f['blocks']) for f in tree['functions']),
          sum(len(b['ops']) for f in tree['functions'] for b in f['blocks']), flush=True)


if __name__ == '__main__':
    main()
