"""Keep matched ABI, count eight bytes per iteration across four bins arrays."""

CPP = '''
    uint64_t i = 0;
    if (n >= 4096) {
        uint64_t other[3][256]{};
        for (; n-i >= 8; i+=8) {
            for (unsigned j = 0; j < 8; j += 4) {
                inc(p[i+j]);
                ++other[0][p[i+j+1]];
                ++other[1][p[i+j+2]];
                ++other[2][p[i+j+3]];
            }
        }
        for (unsigned j = 0; j < 256; ++j) {
            uint64_t delta = other[0][j] + other[1][j] + other[2][j];
            if (delta) {
                uint64_t value;
                std::memcpy(&value, q+8*j, 8);
                value += delta;
                std::memcpy(q+8*j, &value, 8);
            }
        }
    }
'''

RUST = '''
    if n >= 4096 {
        let mut other = [[0u64; 256]; 3];
        for bytes in &mut chunks {
            for j in [0, 4] {
                inc(bytes[j]);
                other[0][bytes[j+1] as usize] += 1;
                other[1][bytes[j+2] as usize] += 1;
                other[2][bytes[j+3] as usize] += 1;
            }
        }
        for j in 0..256 {
            let delta = other[0][j] + other[1][j] + other[2][j];
            if delta != 0 {
                let slot = q.add(8*j).cast::<u64>();
                slot.write_unaligned(slot.read_unaligned().wrapping_add(delta));
            }
        }
    }
'''


def generate(work):
    cpp = (work/'matched.cpp').read_text()
    start = cpp.index('    uint64_t i = 0;')
    end = cpp.index('    for (; n-i >= 8;', start)
    (work/'lanes.cpp').write_text(cpp[:start] + CPP + cpp[end:])
    rust = (work/'matched.rs').read_text()
    where = rust.index('    for bytes in &mut chunks')
    (work/'lanes.rs').write_text(rust[:where] + RUST + rust[where:])
