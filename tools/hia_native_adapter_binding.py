"""Original v95 native adapter identity and ELF placement checks.

Shared by the explicit Store builders. These host build checks never emit or
replace a native application body. Current native-filter generation is separate.
"""
from hashlib import sha256
import struct
from hepta.hia_agent_assembly import assemble_program


def elf_header():
    return (b'\x7fELF\x02\x01\x01'+bytes(9)+struct.pack('<HHIQQQIHHHHHH',2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)
        +struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,0,0,4096)
        +struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16))


def _binding_declaration(words):
    return {'name': 'adapter_binding', 'params': [], 'returns': [], 'effects': [], 'entry': 'entry',
            'blocks': [{'id': 'entry', 'params': [],
                        'ops': [{'op': 'const', 'args': [], 'attrs': {'value': value},
                                 'out': [{'name': f'word{index}', 'type': 'u64'}]}
                                for index, value in enumerate(words)],
                        'term': {'op': 'ret', 'values': []}}]}


def bind_adapter(packer, source, adapter, holes):
    """Attach ordinary HIA constants for independent build-time ELF checking."""
    payload = struct.pack(f'<32s32s{1 + len(holes)}Q', sha256(source).digest(), sha256(adapter).digest(),
                          len(adapter), *holes)
    packer['functions'].append(_binding_declaration(struct.unpack(f'<{len(payload) // 8}Q', payload)))
    return packer


def read_adapter_binding(packer, adapter_source, *, calls):
    """Read the generated source and transport binding without an assembler."""
    document = assemble_program(packer).as_dict()
    records = [fn for fn in document['functions'] if fn['name'] == 'adapter_binding']
    if len(records) != 1:
        raise ValueError('HIA packer does not bind one syscall adapter')
    record = records[0]
    try:
        words = tuple(op['attrs']['value'] for op in record['blocks'][0]['ops'])
        payload = struct.pack(f'<{9 + calls}Q', *words)
    except (KeyError, struct.error) as exc:
        raise ValueError('invalid HIA adapter binding declaration') from exc
    if record != _binding_declaration(words):
        raise ValueError('invalid HIA adapter binding declaration')
    source, adapter, size, *holes = struct.unpack(f'<32s32s{1 + calls}Q', payload)
    if (source != sha256(adapter_source).digest() or not 0 < size < 1 << 20
            or len(set(holes)) != calls or any(not 0 < hole <= size - 4 for hole in holes)):
        raise ValueError('HIA packer adapter binding differs from its admitted source')
    return adapter, size, tuple(holes)


def verify_adapter(binary, code, binding, *, entries, instructions=None):
    adapter_digest, size, holes = binding
    header = bytearray(elf_header())
    end = len(header) + size
    length = end + len(code)
    struct.pack_into('<2Q', header, 96, length, length)
    if len(binary) != length or binary[:len(header)] != header or binary[end:] != code:
        raise ValueError('HIA packer changed the ELF envelope or application image')
    adapter = bytearray(binary[len(header):end])
    if instructions is None:
        instructions = (b'\xe8',) * len(holes)
    for hole, entry, instruction in zip(holes, entries, instructions, strict=True):
        if (hole < len(instruction)
                or adapter[hole - len(instruction):hole + 4]
                != instruction + struct.pack('<i', size + entry - hole - 4)):
            raise ValueError('HIA packer changed an admitted application relocation')
        adapter[hole:hole + 4] = bytes(4)
    if sha256(adapter).digest() != adapter_digest:
        raise ValueError('HIA packer changed the admitted syscall adapter')
