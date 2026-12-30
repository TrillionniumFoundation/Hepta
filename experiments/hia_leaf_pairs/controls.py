"""Independent JSON pair oracle and width-matched optimized control sources."""
from struct import pack, unpack
from hashlib import sha256


def transition(byte, state):
    if state == 0:
        if byte == 34:
            return 1, 1
        return (byte if byte in b'{}[]:,' else 0), 0
    if state == 2:
        return 0, 1
    if byte == 34:
        return 2, 0
    return 0, (2 if byte == 92 else 1)


def oracle():
    # The independent JSON classifier assigns nine byte classes. The HIA
    # backend can classify up to sixteen, and gets no JSON-specific constants.
    alphabet = sorted({0, *b'{}[]:,"', 92})
    classify = bytes(alphabet.index(b) if b in alphabet else 0 for b in range(256))
    keys = bytes(x*9 + y for y in classify for x in classify)
    rows = [None] * (9*9*4)
    for key, group in enumerate(keys):
        for s in range(4):
            first, mid = transition(key & 255, s)
            second, end = transition(key >> 8, mid)
            value = first | (second << 8) | (end << 16)
            pos = 4*group+s
            if rows[pos] not in (None, value):
                raise ValueError('inconsistent JSON classifier')
            rows[pos] = value
    return keys, pack('<324Q', *rows)


CPP = """
    static const uint8_t keys[65536] = {
#include "keys.inc"
    };
    static const uint64_t rows[324] = {
#include "rows.inc"
    };
    uint64_t i = 0;
    for (; n-i >= 8; i += 8) {
        for (unsigned j = 0; j < 8; j += 2) {
            uint16_t key;
            std::memcpy(&key, p+i+j, 2);
            uint64_t v = rows[4*keys[key]+state];
            std::memcpy(q+i+j, &v, 2);
            state = v >> 16;
        }
    }
    for (; i < n; ++i) {
"""

RUST = """
    static KEYS: &[u8; 65536] = include_bytes!("keys.bin");
    static ROWS: [u64; 324] = include!("rows.rs");
    let bulk = n & !7;
    for i in (0..bulk).step_by(8) {
        for j in (0..8).step_by(2) {
            let key = p.add(i+j).cast::<u16>().read_unaligned();
            // KEYS <= 80 and both the initial and successor states are <= 2.
            let v = *ROWS.get_unchecked(4 * KEYS[key as usize] as usize + state as usize);
            q.add(i+j).cast::<u16>().write_unaligned(v as u16);
            state = (v >> 16) as u32;
        }
    }
    let bytes = std::slice::from_raw_parts(p.add(bulk), n-bulk);
    let marks = std::slice::from_raw_parts_mut(q.add(bulk), n-bulk);
"""


def generate(work, tables):
    keys, rows = oracle()
    for actual, expected in zip(tables[1:], (keys, rows), strict=True):
        if actual['sha256'] != sha256(expected).hexdigest() or actual['bytes'] != len(expected):
            raise ValueError('HIA pair table differs from independent oracle')
    (work/'keys.bin').write_bytes(keys)
    (work/'keys.inc').write_text(','.join(map(str, keys)))
    numbers = ','.join(map(str, unpack('<324Q', rows)))
    (work/'rows.inc').write_text(numbers)
    (work/'rows.rs').write_text('['+numbers+']')
    cpp = (work/'matched.cpp').read_text()
    rust = (work/'matched.rs').read_text()
    start = cpp.index('    for (uint64_t i = 0; i < n; ++i) {', cpp.index('uint64_t json_marks'))
    end = cpp.index('        uint16_t entry', start)
    (work/'pair.cpp').write_text(cpp[:start] + CPP + cpp[end:])
    start = rust.index('    let bytes = ', rust.index('fn json_marks'))
    end = rust.index('    for (&byte', start)
    (work/'pair.rs').write_text(rust[:start] + RUST + rust[end:])
