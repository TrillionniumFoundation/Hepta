"""Private single-entry Android ELF envelope, preserving the ordinary owner."""
from struct import pack, unpack_from

from hepta.hia_machine_aarch64_elf import write_elf_object
from packet import need
from scalar import complete

TEXT_MAX = 576 * 1024
OBJECT_MAX = TEXT_MAX + 1024
CAP = OBJECT_MAX + 8
MAGIC = b"HIA64SE1"


def private(raw):
    # Only this private source has wider text and object lengths. It has
    # a separate name, separate magic and accepts Android command 1 alone.
    edits = [(b"program.v8 arm64_object_container\n", b"program.v8 private_elf_envelope\n")]
    for v, old, new in ((17, 2720, TEXT_MAX+256), (29, 4104, CAP), (96, 2464, TEXT_MAX),
                        (233, 4096, OBJECT_MAX), (53, 3553116038646286664, int.from_bytes(MAGIC, "little")),
                        (71, 2, 1)):
        header = b'v%d:u64 = const() {"value":' % v
        edits.append((header+str(old).encode()+b"}", header+str(new).encode()+b"}"))
    for before, after in edits:
        need(raw.count(before) == 1, "held writer source")
        raw = raw.replace(before, after)
    return raw


def envelope(code, magic=MAGIC, command=1):
    return pack("<8s7Q", magic, command, 2, len(code), 0, 0, 0, 0)+b"f0"+code


def package(batch, writer, images, controls=False):
    checks = []
    for key, text in images.items():
        need(0 < len(text) <= TEXT_MAX and len(text) % 4 == 0, "private text size")
        raw = write_elf_object(text, [{"name":"f0", "global":True, "offset":0, "size":len(text)}], [])
        need(len(raw) <= OBJECT_MAX, "private object size")
        checks.append(complete(key, envelope(text), CAP, pack("<Q", len(raw))+raw))
    if controls:
        sample = next(iter(images.values()))
        cases = {"ordinary-domain": envelope(sample, b"HIAA64O1"),
                 "wrong-command": envelope(sample, command=2),
                 "partial": envelope(sample)[:-1], "unaligned": envelope(sample[:7]),
                 "too-large": envelope(bytes(TEXT_MAX+4))}
        checks += [complete(k, s, CAP, b"", True) for k, s in cases.items()]
    results = batch(writer, checks)
    return {k: results[k][8:8+unpack_from("<Q", results[k])[0]] for k in images}
