"""Equal-ABI independent pair controls, using the existing Rust and C++ oracles."""
from experiments.hia_leaf_pairs import controls

CPP = r'''
    if (n & 1) {
        uint16_t x = steps.table[p[0]][state];
        q[0] = uint8_t(x);
        state = x >> 8;
    }
    auto take = [&](uint64_t i) {
        uint16_t key;
        std::memcpy(&key, p+i, 2);
        const auto v = rows[4*keys[key] + state];
        std::memcpy(q+i, &v, 2);
        state = v >> 16;
    };
'''
RUST = r'''
    if n & 1 != 0 {
        let x = *STEPS[*p as usize].get_unchecked(state as usize);
        *q = x as u8;
        state = (x >> 8) as u32;
    }
    let mut take = |i:usize| {
        let key = p.add(i).cast::<u16>().read_unaligned();
        let v = *ROWS.get_unchecked(4 * KEYS[key as usize] as usize + state as usize);
        q.add(i).cast::<u16>().write_unaligned(v as u16);
        state = (v >> 16) as u32;
    };
'''


def generate(work, tables):
    controls.generate(work, tables)
    # The same spelling also occurs in histogram. Keep that export unchanged.
    prefix, sep, rest = (work/"pair.cpp").read_text().partition('extern "C" uint64_t json_marks')
    cpp = prefix + sep + rest.split("    uint64_t i = 0;", 1)[0] + CPP
    rust = (work/"pair.rs").read_text().split("    let bulk = n & !7;", 1)[0] + RUST
    for kind in ("loop", "short"):
        cbranch, rbranch = "", ""
        if kind == "short":
            cbranch = "    if (n <= 15) {\n"
            rbranch = "    if n <= 15 {\n"
            for remaining in range(14, 0, -2):
                cbranch += f"        if (n >= {remaining}) take(n-{remaining});\n"
                rbranch += f"        if n >= {remaining} {{ take(n-{remaining}); }}\n"
            cbranch += "    } else "
            rbranch += "    } else "
        cbody = "{ for (uint64_t i = n & 1; i < n; i += 2) take(i); }\n    return state;\n}\n"
        rbody = "{ let mut i = n & 1; while i < n { take(i); i += 2; } }\n    state as u64\n}\n"
        (work/(kind+".cpp")).write_text(cpp + cbranch + cbody)
        (work/(kind+".rs")).write_text(rust + rbranch + rbody)
