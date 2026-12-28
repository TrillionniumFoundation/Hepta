"""Independent check of three-stage wire and four-stage Linux AArch64 output layouts."""
from hashlib import sha256
from struct import pack, pack_into, unpack_from

BASE = 'f5a87ac7d4c9a3b5ff69e5fe8b6980b63f73f7b011a662c02753672e98c66c5b'
# Incoming branches in the original ELF reaching its existing terminal exits.
EXITS = (183, 230, 273, 295, 349, 360, 368, 379, 454, 462, 558, 569, 580, 588, 599)


def target_prefix(size):
    from experiments.hia_worker_public_f0.byte_arm64.link import header, STUB
    words = [*STUB]
    words[4] = 0x94000010
    raw = header(size)+pack('<20I', *words)
    if len(raw) != 256:
        raise ValueError('AArch64 fixed header length')
    return raw


def template(arm):
    from tools.generate_hia_core_workspace_pipeline import template as original, FRONTEND_OFFSET
    base, holes = original()
    if sha256(base).hexdigest() != BASE or tuple(holes.values()) != (338, 443, 547, 658):
        raise ValueError('unexpected pipeline entry')
    # Keep the complete existing setup and mandatory graph + Core calls,
    # then the usual third stage call with disjoint input, output and arena.
    code = bytearray(base[:606])
    pack_into('<I', code, 593, 1728)  # upper limit of the new representation
    targets = [338, 443, 547]
    guards = []

    def guard(instruction):
        code.extend(bytes.fromhex(instruction))
        guards.append(len(code))
        code.extend(bytes(4))

    # The third stage returned length in eax and r13d. Require at least
    # two records, an exact multiple of twelve and transform(u8) -> u8.
    guard('83 f8 18 0f 82')
    guard('31 d2 b9 0c 00 00 00 f7 f1 85 d2 0f 85')
    code.extend(bytes.fromhex('41 81 bc 24')+pack('<II', FRONTEND_OFFSET, 0x00010101))
    guard('0f 85')
    if arm:
        targets.append(len(code)+658-606)
        code.extend(base[606:662])  # clear arena and call the final HIA backend
        code.extend(b'\x3d'+pack('<I', 284))
        guard('0f 82')
        code.extend(b'\x3d'+pack('<I', 8320))
        guard('0f 87')
        guard('a8 03 0f 85')
        # Compare every byte of ELF header, RX segment, NX stack and fixed
        # AArch64 entry. File and memory extents must equal the actual length.
        prefix = target_prefix(0)
        for pos in range(0, 256, 8):
            if pos in (96, 104):
                code.extend(bytes.fromhex('49 39 84 24')+pack('<I', pos))
            else:
                code.extend(bytes.fromhex('48 b9')+prefix[pos:pos+8])
                code.extend(bytes.fromhex('49 39 8c 24')+pack('<I', pos))
            guard('0f 85')
        code.extend(base[733:739])
    else:
        code.extend(bytes.fromhex('45 89 ee 4d 8d bc 24')+pack('<I', FRONTEND_OFFSET))
    # Retain all existing I/O and exit paths. No new system calls.
    shift = len(code)-739
    code.extend(base[739:])
    for pos in EXITS:
        offset, = unpack_from('<i', base, pos)
        if pos+offset+4 not in (806, 816, 826, 836):
            raise ValueError('unexpected exit target')
        pack_into('<i', code, pos, offset+shift)
    for pos in guards:
        pack_into('<i', code, pos, 806+shift-pos-4)
    return code, targets


def expected(parts):
    if len(parts) not in (3, 4):
        raise ValueError('invalid composition arity')
    raw, targets = template(len(parts) == 4)
    size = len(raw)+sum(map(len, parts))
    pack_into('<QQ', raw, 96, size, size)
    for target, part in zip(targets, parts, strict=True):
        if raw[target-1] != 232 or raw[target:target+4] != bytes(4):
            raise ValueError('expected unbound call')
        pack_into('<i', raw, target, len(raw)-target-4)
        raw.extend(part)
    return bytes(raw)
