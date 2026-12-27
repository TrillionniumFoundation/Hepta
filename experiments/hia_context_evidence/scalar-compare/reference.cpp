#include <cstdint>
#include <type_traits>
using U = std::uint64_t;
static_assert(sizeof(U) == 8 && std::is_unsigned_v<U>);

extern "C" [[gnu::noinline]] U weighted([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2, [[maybe_unused]] U _a3) noexcept {
    const U v0 = _a0 * _a1;
    const U v1 = v0 + _a2;
    const U v2 = v1 - _a3;
    return v2;
}

extern "C" [[gnu::noinline]] U identity([[maybe_unused]] U _a0) noexcept {
    return _a0;
}

extern "C" [[gnu::noinline]] U square([[maybe_unused]] U _a0) noexcept {
    const U v0 = _a0 * _a0;
    return v0;
}

extern "C" [[gnu::noinline]] U constant([[maybe_unused]] U _a0) noexcept {
    const U v0 = U{18446744073709551615ULL};
    return v0;
}

extern "C" [[gnu::noinline]] U swap([[maybe_unused]] U _a0, [[maybe_unused]] U _a1) noexcept {
    const U v0 = _a0 + _a1;
    const U v1 = v0 - _a0;
    return v1;
}

extern "C" [[gnu::noinline]] U shared([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2) noexcept {
    const U v0 = _a0 * _a1;
    const U v1 = v0 + _a2;
    const U v2 = v0 - _a1;
    const U v3 = v1 * v2;
    return v3;
}

extern "C" [[gnu::noinline]] U bounds([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2) noexcept {
    const U v0 = U{127ULL};
    const U v1 = U{128ULL};
    const U v2 = U{18446744073709551488ULL};
    const U v3 = U{18446744071562067968ULL};
    const U v4 = U{2147483648ULL};
    const U v5 = U{4294967296ULL};
    const U v6 = v0 + _a0;
    const U v7 = _a1 - v1;
    const U v8 = _a2 + v2;
    const U v9 = v6 - v3;
    const U v10 = v7 * v4;
    const U v11 = v8 + v5;
    const U v12 = v10 - v9;
    const U v13 = v12 + v11;
    return v13;
}

extern "C" [[gnu::noinline]] U wide([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2, [[maybe_unused]] U _a3, [[maybe_unused]] U _a4) noexcept {
    const U v0 = _a0 * _a4;
    const U v1 = _a1 * _a3;
    const U v2 = v0 - v1;
    const U v3 = v2 + _a2;
    return v3;
}

extern "C" [[gnu::noinline]] U peak9([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2, [[maybe_unused]] U _a3, [[maybe_unused]] U _a4, [[maybe_unused]] U _a5) noexcept {
    const U v0 = _a0 + _a1;
    const U v1 = v0 + _a2;
    const U v2 = v1 + _a3;
    const U v3 = v2 + v1;
    const U v4 = v3 + v0;
    const U v5 = v4 + _a0;
    const U v6 = v5 + _a1;
    const U v7 = v6 + _a2;
    const U v8 = v7 + _a3;
    const U v9 = v8 + _a4;
    const U v10 = v9 + _a5;
    return v10;
}

extern "C" [[gnu::noinline]] U reschedule([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2, [[maybe_unused]] U _a3, [[maybe_unused]] U _a4, [[maybe_unused]] U _a5) noexcept {
    const U v0 = _a0 * _a1;
    const U v1 = _a1 * _a2;
    const U v2 = _a2 * _a3;
    const U v3 = _a3 * _a4;
    const U v4 = v0 + v1;
    const U v5 = v2 - v3;
    const U v6 = v4 + v5;
    const U v7 = v6 + _a0;
    const U v8 = v7 + _a1;
    const U v9 = v8 + _a2;
    const U v10 = v9 + _a3;
    const U v11 = v10 + _a4;
    const U v12 = v11 + _a5;
    return v12;
}

extern "C" [[gnu::noinline]] U limit64([[maybe_unused]] U _a0, [[maybe_unused]] U _a1) noexcept {
    const U v0 = _a0 + _a1;
    const U v1 = v0 + _a0;
    const U v2 = v1 + _a0;
    const U v3 = v2 + _a0;
    const U v4 = v3 + _a0;
    const U v5 = v4 + _a0;
    const U v6 = v5 + _a0;
    const U v7 = v6 + _a0;
    const U v8 = v7 + _a0;
    const U v9 = v8 + _a0;
    const U v10 = v9 + _a0;
    const U v11 = v10 + _a0;
    const U v12 = v11 + _a0;
    const U v13 = v12 + _a0;
    const U v14 = v13 + _a0;
    const U v15 = v14 + _a0;
    const U v16 = v15 + _a0;
    const U v17 = v16 + _a0;
    const U v18 = v17 + _a0;
    const U v19 = v18 + _a0;
    const U v20 = v19 + _a0;
    const U v21 = v20 + _a0;
    const U v22 = v21 + _a0;
    const U v23 = v22 + _a0;
    const U v24 = v23 + _a0;
    const U v25 = v24 + _a0;
    const U v26 = v25 + _a0;
    const U v27 = v26 + _a0;
    const U v28 = v27 + _a0;
    const U v29 = v28 + _a0;
    const U v30 = v29 + _a0;
    const U v31 = v30 + _a0;
    const U v32 = v31 + _a0;
    const U v33 = v32 + _a0;
    const U v34 = v33 + _a0;
    const U v35 = v34 + _a0;
    const U v36 = v35 + _a0;
    const U v37 = v36 + _a0;
    const U v38 = v37 + _a0;
    const U v39 = v38 + _a0;
    const U v40 = v39 + _a0;
    const U v41 = v40 + _a0;
    const U v42 = v41 + _a0;
    const U v43 = v42 + _a0;
    const U v44 = v43 + _a0;
    const U v45 = v44 + _a0;
    const U v46 = v45 + _a0;
    const U v47 = v46 + _a0;
    const U v48 = v47 + _a0;
    const U v49 = v48 + _a0;
    const U v50 = v49 + _a0;
    const U v51 = v50 + _a0;
    const U v52 = v51 + _a0;
    const U v53 = v52 + _a0;
    const U v54 = v53 + _a0;
    const U v55 = v54 + _a0;
    const U v56 = v55 + _a0;
    const U v57 = v56 + _a0;
    const U v58 = v57 + _a0;
    const U v59 = v58 + _a0;
    const U v60 = v59 + _a0;
    const U v61 = v60 + _a0;
    const U v62 = v61 + _a0;
    const U v63 = v62 + _a0;
    return v63;
}

extern "C" [[gnu::noinline]] U dag00([[maybe_unused]] U _a0) noexcept {
    const U v0 = _a0 * _a0;
    const U v1 = U{18446744073709551487ULL};
    const U v2 = v0 + v1;
    const U v3 = v0 - _a0;
    const U v4 = v2 - v3;
    const U v5 = U{1ULL};
    const U v6 = v4 + v5;
    const U v7 = v4 - _a0;
    const U v8 = v6 * v7;
    const U v9 = U{4294967296ULL};
    const U v10 = v8 - v9;
    const U v11 = v8 * _a0;
    const U v12 = v10 - v11;
    return v12;
}

extern "C" [[gnu::noinline]] U dag01([[maybe_unused]] U _a0, [[maybe_unused]] U _a1) noexcept {
    const U v0 = _a0 * _a1;
    const U v1 = U{255ULL};
    const U v2 = v0 + v1;
    const U v3 = v0 + _a0;
    const U v4 = v2 + v3;
    const U v5 = U{1ULL};
    const U v6 = v4 * v5;
    const U v7 = v4 - _a1;
    const U v8 = v6 + v7;
    const U v9 = U{255ULL};
    const U v10 = v8 + v9;
    const U v11 = v8 + _a0;
    const U v12 = v10 * v11;
    const U v13 = U{4294967295ULL};
    const U v14 = v12 - v13;
    const U v15 = v12 + _a1;
    const U v16 = v14 + v15;
    return v16;
}

extern "C" [[gnu::noinline]] U dag02([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2) noexcept {
    const U v0 = _a0 * _a2;
    const U v1 = U{0ULL};
    const U v2 = v0 + v1;
    const U v3 = v0 * _a0;
    const U v4 = v2 - v3;
    const U v5 = U{128ULL};
    const U v6 = v4 + v5;
    const U v7 = v4 * _a0;
    const U v8 = v6 - v7;
    const U v9 = U{255ULL};
    const U v10 = v8 + v9;
    const U v11 = v8 - _a2;
    const U v12 = v10 - v11;
    const U v13 = U{1ULL};
    const U v14 = v12 + v13;
    const U v15 = v12 - _a0;
    const U v16 = v14 - v15;
    const U v17 = U{127ULL};
    const U v18 = v16 + v17;
    const U v19 = v16 * _a1;
    const U v20 = v18 * v19;
    return v20;
}

extern "C" [[gnu::noinline]] U dag03([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2, [[maybe_unused]] U _a3) noexcept {
    const U v0 = _a0 * _a3;
    const U v1 = U{2147483647ULL};
    const U v2 = v0 - v1;
    const U v3 = v0 + _a3;
    const U v4 = v2 * v3;
    const U v5 = U{2147483648ULL};
    const U v6 = v4 + v5;
    const U v7 = v4 * _a3;
    const U v8 = v6 + v7;
    const U v9 = U{1ULL};
    const U v10 = v8 + v9;
    const U v11 = v8 - _a0;
    const U v12 = v10 * v11;
    return v12;
}

extern "C" [[gnu::noinline]] U dag04([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2, [[maybe_unused]] U _a3, [[maybe_unused]] U _a4) noexcept {
    const U v0 = _a0 * _a4;
    const U v1 = U{18446744073709551487ULL};
    const U v2 = v0 - v1;
    const U v3 = v0 + _a0;
    const U v4 = v2 - v3;
    const U v5 = U{2147483647ULL};
    const U v6 = v4 + v5;
    const U v7 = v4 * _a1;
    const U v8 = v6 * v7;
    const U v9 = U{2147483647ULL};
    const U v10 = v8 - v9;
    const U v11 = v8 - _a3;
    const U v12 = v10 * v11;
    const U v13 = U{2147483648ULL};
    const U v14 = v12 + v13;
    const U v15 = v12 + _a1;
    const U v16 = v14 * v15;
    return v16;
}

extern "C" [[gnu::noinline]] U dag05([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2, [[maybe_unused]] U _a3, [[maybe_unused]] U _a4, [[maybe_unused]] U _a5) noexcept {
    const U v0 = _a0 * _a5;
    const U v1 = U{0ULL};
    const U v2 = v0 + v1;
    const U v3 = v0 + _a1;
    const U v4 = v2 - v3;
    const U v5 = U{18446744073709551615ULL};
    const U v6 = v4 * v5;
    const U v7 = v4 * _a5;
    const U v8 = v6 - v7;
    const U v9 = U{127ULL};
    const U v10 = v8 * v9;
    const U v11 = v8 - _a0;
    const U v12 = v10 * v11;
    const U v13 = U{127ULL};
    const U v14 = v12 + v13;
    const U v15 = v12 * _a3;
    const U v16 = v14 + v15;
    const U v17 = U{128ULL};
    const U v18 = v16 - v17;
    const U v19 = v16 - _a5;
    const U v20 = v18 * v19;
    return v20;
}

extern "C" [[gnu::noinline]] U dag06([[maybe_unused]] U _a0) noexcept {
    const U v0 = _a0 * _a0;
    const U v1 = U{18446744073709551488ULL};
    const U v2 = v0 + v1;
    const U v3 = v0 * _a0;
    const U v4 = v2 * v3;
    const U v5 = U{4294967295ULL};
    const U v6 = v4 * v5;
    const U v7 = v4 - _a0;
    const U v8 = v6 + v7;
    const U v9 = U{18446744073709551488ULL};
    const U v10 = v8 + v9;
    const U v11 = v8 * _a0;
    const U v12 = v10 * v11;
    return v12;
}

extern "C" [[gnu::noinline]] U dag07([[maybe_unused]] U _a0, [[maybe_unused]] U _a1) noexcept {
    const U v0 = _a0 * _a1;
    const U v1 = U{4294967295ULL};
    const U v2 = v0 + v1;
    const U v3 = v0 * _a1;
    const U v4 = v2 - v3;
    const U v5 = U{128ULL};
    const U v6 = v4 - v5;
    const U v7 = v4 * _a0;
    const U v8 = v6 * v7;
    const U v9 = U{0ULL};
    const U v10 = v8 + v9;
    const U v11 = v8 * _a1;
    const U v12 = v10 - v11;
    const U v13 = U{18446744073709551488ULL};
    const U v14 = v12 * v13;
    const U v15 = v12 + _a0;
    const U v16 = v14 * v15;
    return v16;
}

extern "C" [[gnu::noinline]] U dag08([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2) noexcept {
    const U v0 = _a0 * _a2;
    const U v1 = U{128ULL};
    const U v2 = v0 * v1;
    const U v3 = v0 * _a0;
    const U v4 = v2 - v3;
    const U v5 = U{0ULL};
    const U v6 = v4 + v5;
    const U v7 = v4 + _a1;
    const U v8 = v6 * v7;
    const U v9 = U{128ULL};
    const U v10 = v8 - v9;
    const U v11 = v8 + _a0;
    const U v12 = v10 - v11;
    const U v13 = U{18446744073709551488ULL};
    const U v14 = v12 * v13;
    const U v15 = v12 * _a0;
    const U v16 = v14 + v15;
    const U v17 = U{2147483647ULL};
    const U v18 = v16 * v17;
    const U v19 = v16 + _a2;
    const U v20 = v18 - v19;
    return v20;
}

extern "C" [[gnu::noinline]] U dag09([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2, [[maybe_unused]] U _a3) noexcept {
    const U v0 = _a0 * _a3;
    const U v1 = U{127ULL};
    const U v2 = v0 + v1;
    const U v3 = v0 - _a2;
    const U v4 = v2 - v3;
    const U v5 = U{128ULL};
    const U v6 = v4 * v5;
    const U v7 = v4 * _a2;
    const U v8 = v6 + v7;
    const U v9 = U{1ULL};
    const U v10 = v8 + v9;
    const U v11 = v8 * _a0;
    const U v12 = v10 + v11;
    return v12;
}

extern "C" [[gnu::noinline]] U dag10([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2, [[maybe_unused]] U _a3, [[maybe_unused]] U _a4) noexcept {
    const U v0 = _a0 * _a4;
    const U v1 = U{2147483648ULL};
    const U v2 = v0 * v1;
    const U v3 = v0 * _a0;
    const U v4 = v2 * v3;
    const U v5 = U{1ULL};
    const U v6 = v4 - v5;
    const U v7 = v4 - _a4;
    const U v8 = v6 - v7;
    const U v9 = U{0ULL};
    const U v10 = v8 + v9;
    const U v11 = v8 - _a3;
    const U v12 = v10 - v11;
    const U v13 = U{4294967295ULL};
    const U v14 = v12 + v13;
    const U v15 = v12 - _a3;
    const U v16 = v14 * v15;
    return v16;
}

extern "C" [[gnu::noinline]] U dag11([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2, [[maybe_unused]] U _a3, [[maybe_unused]] U _a4, [[maybe_unused]] U _a5) noexcept {
    const U v0 = _a0 * _a5;
    const U v1 = U{2147483648ULL};
    const U v2 = v0 - v1;
    const U v3 = v0 - _a3;
    const U v4 = v2 + v3;
    const U v5 = U{18446744073709551488ULL};
    const U v6 = v4 - v5;
    const U v7 = v4 * _a1;
    const U v8 = v6 - v7;
    const U v9 = U{127ULL};
    const U v10 = v8 * v9;
    const U v11 = v8 + _a3;
    const U v12 = v10 - v11;
    const U v13 = U{18446744073709551615ULL};
    const U v14 = v12 + v13;
    const U v15 = v12 - _a5;
    const U v16 = v14 + v15;
    const U v17 = U{18446744073709551487ULL};
    const U v18 = v16 - v17;
    const U v19 = v16 - _a5;
    const U v20 = v18 * v19;
    return v20;
}

extern "C" [[gnu::noinline]] U dag12([[maybe_unused]] U _a0) noexcept {
    const U v0 = _a0 * _a0;
    const U v1 = U{1ULL};
    const U v2 = v0 + v1;
    const U v3 = v0 + _a0;
    const U v4 = v2 - v3;
    const U v5 = U{18446744073709551488ULL};
    const U v6 = v4 * v5;
    const U v7 = v4 * _a0;
    const U v8 = v6 + v7;
    const U v9 = U{2147483647ULL};
    const U v10 = v8 + v9;
    const U v11 = v8 + _a0;
    const U v12 = v10 + v11;
    return v12;
}

extern "C" [[gnu::noinline]] U dag13([[maybe_unused]] U _a0, [[maybe_unused]] U _a1) noexcept {
    const U v0 = _a0 * _a1;
    const U v1 = U{1ULL};
    const U v2 = v0 * v1;
    const U v3 = v0 * _a1;
    const U v4 = v2 * v3;
    const U v5 = U{18446744073709551488ULL};
    const U v6 = v4 * v5;
    const U v7 = v4 + _a1;
    const U v8 = v6 + v7;
    const U v9 = U{2147483648ULL};
    const U v10 = v8 + v9;
    const U v11 = v8 - _a1;
    const U v12 = v10 * v11;
    const U v13 = U{4294967296ULL};
    const U v14 = v12 * v13;
    const U v15 = v12 - _a0;
    const U v16 = v14 * v15;
    return v16;
}

extern "C" [[gnu::noinline]] U dag14([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2) noexcept {
    const U v0 = _a0 * _a2;
    const U v1 = U{255ULL};
    const U v2 = v0 * v1;
    const U v3 = v0 - _a2;
    const U v4 = v2 - v3;
    const U v5 = U{255ULL};
    const U v6 = v4 - v5;
    const U v7 = v4 + _a1;
    const U v8 = v6 * v7;
    const U v9 = U{0ULL};
    const U v10 = v8 - v9;
    const U v11 = v8 + _a2;
    const U v12 = v10 + v11;
    const U v13 = U{18446744073709551487ULL};
    const U v14 = v12 + v13;
    const U v15 = v12 + _a1;
    const U v16 = v14 + v15;
    const U v17 = U{18446744073709551488ULL};
    const U v18 = v16 - v17;
    const U v19 = v16 * _a1;
    const U v20 = v18 - v19;
    return v20;
}

extern "C" [[gnu::noinline]] U dag15([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2, [[maybe_unused]] U _a3) noexcept {
    const U v0 = _a0 * _a3;
    const U v1 = U{18446744073709551487ULL};
    const U v2 = v0 + v1;
    const U v3 = v0 + _a3;
    const U v4 = v2 + v3;
    const U v5 = U{18446744073709551487ULL};
    const U v6 = v4 * v5;
    const U v7 = v4 * _a0;
    const U v8 = v6 * v7;
    const U v9 = U{128ULL};
    const U v10 = v8 + v9;
    const U v11 = v8 + _a1;
    const U v12 = v10 + v11;
    return v12;
}

extern "C" [[gnu::noinline]] U dag16([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2, [[maybe_unused]] U _a3, [[maybe_unused]] U _a4) noexcept {
    const U v0 = _a0 * _a4;
    const U v1 = U{4294967296ULL};
    const U v2 = v0 * v1;
    const U v3 = v0 * _a1;
    const U v4 = v2 + v3;
    const U v5 = U{18446744073709551615ULL};
    const U v6 = v4 * v5;
    const U v7 = v4 - _a1;
    const U v8 = v6 * v7;
    const U v9 = U{18446744073709551488ULL};
    const U v10 = v8 - v9;
    const U v11 = v8 - _a3;
    const U v12 = v10 + v11;
    const U v13 = U{18446744073709551487ULL};
    const U v14 = v12 + v13;
    const U v15 = v12 + _a3;
    const U v16 = v14 - v15;
    return v16;
}

extern "C" [[gnu::noinline]] U dag17([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2, [[maybe_unused]] U _a3, [[maybe_unused]] U _a4, [[maybe_unused]] U _a5) noexcept {
    const U v0 = _a0 * _a5;
    const U v1 = U{18446744073709551487ULL};
    const U v2 = v0 + v1;
    const U v3 = v0 + _a2;
    const U v4 = v2 * v3;
    const U v5 = U{255ULL};
    const U v6 = v4 + v5;
    const U v7 = v4 + _a1;
    const U v8 = v6 - v7;
    const U v9 = U{128ULL};
    const U v10 = v8 + v9;
    const U v11 = v8 - _a1;
    const U v12 = v10 + v11;
    const U v13 = U{18446744073709551615ULL};
    const U v14 = v12 - v13;
    const U v15 = v12 + _a1;
    const U v16 = v14 - v15;
    const U v17 = U{2147483647ULL};
    const U v18 = v16 + v17;
    const U v19 = v16 - _a2;
    const U v20 = v18 - v19;
    return v20;
}

extern "C" [[gnu::noinline]] U dag18([[maybe_unused]] U _a0) noexcept {
    const U v0 = _a0 * _a0;
    const U v1 = U{255ULL};
    const U v2 = v0 * v1;
    const U v3 = v0 + _a0;
    const U v4 = v2 * v3;
    const U v5 = U{0ULL};
    const U v6 = v4 - v5;
    const U v7 = v4 + _a0;
    const U v8 = v6 - v7;
    const U v9 = U{255ULL};
    const U v10 = v8 + v9;
    const U v11 = v8 - _a0;
    const U v12 = v10 + v11;
    return v12;
}

extern "C" [[gnu::noinline]] U dag19([[maybe_unused]] U _a0, [[maybe_unused]] U _a1) noexcept {
    const U v0 = _a0 * _a1;
    const U v1 = U{127ULL};
    const U v2 = v0 - v1;
    const U v3 = v0 * _a1;
    const U v4 = v2 * v3;
    const U v5 = U{128ULL};
    const U v6 = v4 - v5;
    const U v7 = v4 - _a0;
    const U v8 = v6 * v7;
    const U v9 = U{127ULL};
    const U v10 = v8 * v9;
    const U v11 = v8 * _a1;
    const U v12 = v10 + v11;
    const U v13 = U{4294967296ULL};
    const U v14 = v12 * v13;
    const U v15 = v12 - _a1;
    const U v16 = v14 - v15;
    return v16;
}

extern "C" [[gnu::noinline]] U dag20([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2) noexcept {
    const U v0 = _a0 * _a2;
    const U v1 = U{127ULL};
    const U v2 = v0 + v1;
    const U v3 = v0 * _a2;
    const U v4 = v2 + v3;
    const U v5 = U{128ULL};
    const U v6 = v4 - v5;
    const U v7 = v4 + _a2;
    const U v8 = v6 + v7;
    const U v9 = U{4294967296ULL};
    const U v10 = v8 - v9;
    const U v11 = v8 + _a0;
    const U v12 = v10 - v11;
    const U v13 = U{2147483648ULL};
    const U v14 = v12 * v13;
    const U v15 = v12 * _a1;
    const U v16 = v14 - v15;
    const U v17 = U{4294967295ULL};
    const U v18 = v16 * v17;
    const U v19 = v16 - _a2;
    const U v20 = v18 - v19;
    return v20;
}

extern "C" [[gnu::noinline]] U dag21([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2, [[maybe_unused]] U _a3) noexcept {
    const U v0 = _a0 * _a3;
    const U v1 = U{2147483647ULL};
    const U v2 = v0 * v1;
    const U v3 = v0 + _a0;
    const U v4 = v2 - v3;
    const U v5 = U{127ULL};
    const U v6 = v4 - v5;
    const U v7 = v4 + _a1;
    const U v8 = v6 - v7;
    const U v9 = U{18446744073709551488ULL};
    const U v10 = v8 + v9;
    const U v11 = v8 + _a0;
    const U v12 = v10 - v11;
    return v12;
}

extern "C" [[gnu::noinline]] U dag22([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2, [[maybe_unused]] U _a3, [[maybe_unused]] U _a4) noexcept {
    const U v0 = _a0 * _a4;
    const U v1 = U{2147483647ULL};
    const U v2 = v0 + v1;
    const U v3 = v0 - _a0;
    const U v4 = v2 - v3;
    const U v5 = U{2147483647ULL};
    const U v6 = v4 - v5;
    const U v7 = v4 - _a3;
    const U v8 = v6 - v7;
    const U v9 = U{128ULL};
    const U v10 = v8 + v9;
    const U v11 = v8 + _a1;
    const U v12 = v10 * v11;
    const U v13 = U{18446744073709551488ULL};
    const U v14 = v12 + v13;
    const U v15 = v12 + _a3;
    const U v16 = v14 + v15;
    return v16;
}

extern "C" [[gnu::noinline]] U dag23([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2, [[maybe_unused]] U _a3, [[maybe_unused]] U _a4, [[maybe_unused]] U _a5) noexcept {
    const U v0 = _a0 * _a5;
    const U v1 = U{2147483648ULL};
    const U v2 = v0 - v1;
    const U v3 = v0 - _a1;
    const U v4 = v2 + v3;
    const U v5 = U{0ULL};
    const U v6 = v4 + v5;
    const U v7 = v4 * _a3;
    const U v8 = v6 + v7;
    const U v9 = U{1ULL};
    const U v10 = v8 * v9;
    const U v11 = v8 * _a2;
    const U v12 = v10 + v11;
    const U v13 = U{2147483648ULL};
    const U v14 = v12 * v13;
    const U v15 = v12 + _a1;
    const U v16 = v14 - v15;
    const U v17 = U{127ULL};
    const U v18 = v16 - v17;
    const U v19 = v16 * _a2;
    const U v20 = v18 + v19;
    return v20;
}

extern "C" [[gnu::noinline]] U dag24([[maybe_unused]] U _a0) noexcept {
    const U v0 = _a0 * _a0;
    const U v1 = U{2147483648ULL};
    const U v2 = v0 - v1;
    const U v3 = v0 + _a0;
    const U v4 = v2 + v3;
    const U v5 = U{0ULL};
    const U v6 = v4 * v5;
    const U v7 = v4 - _a0;
    const U v8 = v6 * v7;
    const U v9 = U{4294967295ULL};
    const U v10 = v8 + v9;
    const U v11 = v8 - _a0;
    const U v12 = v10 * v11;
    return v12;
}

extern "C" [[gnu::noinline]] U dag25([[maybe_unused]] U _a0, [[maybe_unused]] U _a1) noexcept {
    const U v0 = _a0 * _a1;
    const U v1 = U{18446744073709551615ULL};
    const U v2 = v0 - v1;
    const U v3 = v0 * _a0;
    const U v4 = v2 + v3;
    const U v5 = U{127ULL};
    const U v6 = v4 + v5;
    const U v7 = v4 - _a0;
    const U v8 = v6 * v7;
    const U v9 = U{128ULL};
    const U v10 = v8 * v9;
    const U v11 = v8 * _a0;
    const U v12 = v10 - v11;
    const U v13 = U{18446744073709551488ULL};
    const U v14 = v12 * v13;
    const U v15 = v12 + _a1;
    const U v16 = v14 + v15;
    return v16;
}

extern "C" [[gnu::noinline]] U dag26([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2) noexcept {
    const U v0 = _a0 * _a2;
    const U v1 = U{4294967295ULL};
    const U v2 = v0 + v1;
    const U v3 = v0 - _a0;
    const U v4 = v2 * v3;
    const U v5 = U{4294967295ULL};
    const U v6 = v4 * v5;
    const U v7 = v4 * _a2;
    const U v8 = v6 + v7;
    const U v9 = U{0ULL};
    const U v10 = v8 - v9;
    const U v11 = v8 + _a2;
    const U v12 = v10 + v11;
    const U v13 = U{2147483648ULL};
    const U v14 = v12 + v13;
    const U v15 = v12 * _a0;
    const U v16 = v14 + v15;
    const U v17 = U{18446744073709551487ULL};
    const U v18 = v16 + v17;
    const U v19 = v16 * _a1;
    const U v20 = v18 + v19;
    return v20;
}

extern "C" [[gnu::noinline]] U dag27([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2, [[maybe_unused]] U _a3) noexcept {
    const U v0 = _a0 * _a3;
    const U v1 = U{18446744073709551488ULL};
    const U v2 = v0 * v1;
    const U v3 = v0 + _a0;
    const U v4 = v2 - v3;
    const U v5 = U{127ULL};
    const U v6 = v4 * v5;
    const U v7 = v4 + _a1;
    const U v8 = v6 - v7;
    const U v9 = U{4294967295ULL};
    const U v10 = v8 * v9;
    const U v11 = v8 + _a3;
    const U v12 = v10 + v11;
    return v12;
}

extern "C" [[gnu::noinline]] U dag28([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2, [[maybe_unused]] U _a3, [[maybe_unused]] U _a4) noexcept {
    const U v0 = _a0 * _a4;
    const U v1 = U{18446744073709551487ULL};
    const U v2 = v0 - v1;
    const U v3 = v0 + _a3;
    const U v4 = v2 - v3;
    const U v5 = U{128ULL};
    const U v6 = v4 - v5;
    const U v7 = v4 * _a1;
    const U v8 = v6 - v7;
    const U v9 = U{2147483647ULL};
    const U v10 = v8 * v9;
    const U v11 = v8 - _a3;
    const U v12 = v10 * v11;
    const U v13 = U{0ULL};
    const U v14 = v12 - v13;
    const U v15 = v12 + _a2;
    const U v16 = v14 + v15;
    return v16;
}

extern "C" [[gnu::noinline]] U dag29([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2, [[maybe_unused]] U _a3, [[maybe_unused]] U _a4, [[maybe_unused]] U _a5) noexcept {
    const U v0 = _a0 * _a5;
    const U v1 = U{4294967296ULL};
    const U v2 = v0 + v1;
    const U v3 = v0 * _a3;
    const U v4 = v2 - v3;
    const U v5 = U{255ULL};
    const U v6 = v4 + v5;
    const U v7 = v4 - _a1;
    const U v8 = v6 * v7;
    const U v9 = U{4294967296ULL};
    const U v10 = v8 + v9;
    const U v11 = v8 - _a5;
    const U v12 = v10 + v11;
    const U v13 = U{4294967296ULL};
    const U v14 = v12 - v13;
    const U v15 = v12 * _a2;
    const U v16 = v14 + v15;
    const U v17 = U{127ULL};
    const U v18 = v16 - v17;
    const U v19 = v16 + _a4;
    const U v20 = v18 + v19;
    return v20;
}

extern "C" [[gnu::noinline]] U dag30([[maybe_unused]] U _a0) noexcept {
    const U v0 = _a0 * _a0;
    const U v1 = U{255ULL};
    const U v2 = v0 - v1;
    const U v3 = v0 - _a0;
    const U v4 = v2 + v3;
    const U v5 = U{4294967295ULL};
    const U v6 = v4 - v5;
    const U v7 = v4 * _a0;
    const U v8 = v6 + v7;
    const U v9 = U{0ULL};
    const U v10 = v8 - v9;
    const U v11 = v8 - _a0;
    const U v12 = v10 + v11;
    return v12;
}

extern "C" [[gnu::noinline]] U dag31([[maybe_unused]] U _a0, [[maybe_unused]] U _a1) noexcept {
    const U v0 = _a0 * _a1;
    const U v1 = U{127ULL};
    const U v2 = v0 - v1;
    const U v3 = v0 + _a0;
    const U v4 = v2 * v3;
    const U v5 = U{18446744073709551615ULL};
    const U v6 = v4 * v5;
    const U v7 = v4 + _a0;
    const U v8 = v6 * v7;
    const U v9 = U{2147483647ULL};
    const U v10 = v8 * v9;
    const U v11 = v8 - _a0;
    const U v12 = v10 * v11;
    const U v13 = U{18446744073709551615ULL};
    const U v14 = v12 + v13;
    const U v15 = v12 - _a0;
    const U v16 = v14 + v15;
    return v16;
}

extern "C" [[gnu::noinline]] U dag32([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2) noexcept {
    const U v0 = _a0 * _a2;
    const U v1 = U{18446744073709551488ULL};
    const U v2 = v0 + v1;
    const U v3 = v0 + _a2;
    const U v4 = v2 * v3;
    const U v5 = U{2147483648ULL};
    const U v6 = v4 + v5;
    const U v7 = v4 * _a0;
    const U v8 = v6 - v7;
    const U v9 = U{4294967295ULL};
    const U v10 = v8 + v9;
    const U v11 = v8 - _a1;
    const U v12 = v10 + v11;
    const U v13 = U{0ULL};
    const U v14 = v12 + v13;
    const U v15 = v12 + _a2;
    const U v16 = v14 + v15;
    const U v17 = U{18446744073709551488ULL};
    const U v18 = v16 + v17;
    const U v19 = v16 + _a0;
    const U v20 = v18 + v19;
    return v20;
}

extern "C" [[gnu::noinline]] U dag33([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2, [[maybe_unused]] U _a3) noexcept {
    const U v0 = _a0 * _a3;
    const U v1 = U{1ULL};
    const U v2 = v0 + v1;
    const U v3 = v0 - _a3;
    const U v4 = v2 - v3;
    const U v5 = U{18446744073709551615ULL};
    const U v6 = v4 + v5;
    const U v7 = v4 + _a3;
    const U v8 = v6 + v7;
    const U v9 = U{128ULL};
    const U v10 = v8 - v9;
    const U v11 = v8 - _a3;
    const U v12 = v10 + v11;
    return v12;
}

extern "C" [[gnu::noinline]] U dag34([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2, [[maybe_unused]] U _a3, [[maybe_unused]] U _a4) noexcept {
    const U v0 = _a0 * _a4;
    const U v1 = U{127ULL};
    const U v2 = v0 - v1;
    const U v3 = v0 + _a2;
    const U v4 = v2 * v3;
    const U v5 = U{4294967295ULL};
    const U v6 = v4 + v5;
    const U v7 = v4 + _a3;
    const U v8 = v6 + v7;
    const U v9 = U{2147483647ULL};
    const U v10 = v8 - v9;
    const U v11 = v8 * _a4;
    const U v12 = v10 + v11;
    const U v13 = U{18446744073709551488ULL};
    const U v14 = v12 + v13;
    const U v15 = v12 - _a2;
    const U v16 = v14 - v15;
    return v16;
}

extern "C" [[gnu::noinline]] U dag35([[maybe_unused]] U _a0, [[maybe_unused]] U _a1, [[maybe_unused]] U _a2, [[maybe_unused]] U _a3, [[maybe_unused]] U _a4, [[maybe_unused]] U _a5) noexcept {
    const U v0 = _a0 * _a5;
    const U v1 = U{127ULL};
    const U v2 = v0 * v1;
    const U v3 = v0 - _a4;
    const U v4 = v2 - v3;
    const U v5 = U{18446744073709551615ULL};
    const U v6 = v4 + v5;
    const U v7 = v4 - _a4;
    const U v8 = v6 - v7;
    const U v9 = U{18446744073709551488ULL};
    const U v10 = v8 + v9;
    const U v11 = v8 * _a0;
    const U v12 = v10 - v11;
    const U v13 = U{18446744073709551615ULL};
    const U v14 = v12 + v13;
    const U v15 = v12 - _a3;
    const U v16 = v14 + v15;
    const U v17 = U{0ULL};
    const U v18 = v16 * v17;
    const U v19 = v16 + _a1;
    const U v20 = v18 - v19;
    return v20;
}
