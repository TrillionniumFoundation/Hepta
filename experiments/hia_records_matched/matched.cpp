// Standalone assembly reader, C++20. All word operations are little endian.
#include <bit>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <span>

namespace {
using U = std::uint64_t;
using Read = std::span<const unsigned char>;
using Mut = std::span<unsigned char>;
static_assert(std::endian::native==std::endian::little);
constexpr std::size_t cap=1048576;
unsigned char input[cap+1], output[cap], scratch[cap];
inline bool truth(U v) {return v!=0;}
inline U p_choose(U condition,U a,U b) {return condition ? a:b;}
inline U p_length(Read s) {return s.size();}
inline U shl(U v,U n) {if(n>=64) std::exit(4);return v<<n;}
inline U shr(U v,U n) {if(n>=64) std::exit(4);return v>>n;}
inline void require_extent(U pos,U n,U size) {
    if (pos>size || n>size-pos) std::exit(4);
}
inline U p_byte(U pos, Read s) {
    require_extent(pos,1,s.size());
    return s[pos];
}
inline U p_load_word(U pos, Read s) {
    require_extent(pos,8,s.size());
    U value;
    std::memcpy(&value,s.data()+pos,8);
    return value;
}
inline void p_store(U pos,U value,Mut m) {
    require_extent(pos,1,m.size());
    m[pos]=static_cast<unsigned char>(value);
}
inline void p_store_word(U pos,U value,Mut m) {
    require_extent(pos,8,m.size());
    std::memcpy(m.data()+pos,&value,8);
}
inline void p_fill_range(U pos,U size,U value,Mut m) {
    require_extent(pos,size,m.size());
    std::memset(m.data()+pos,static_cast<unsigned char>(value),size);
}
inline void p_transfer(U at,U start,U size,Mut dest,Read src) {
    require_extent(at,size,dest.size());
    require_extent(start,size,src.size());
    std::memcpy(dest.data()+at,src.data()+start,size);
}

U p_parse(Read v_s, Mut v_o, Mut v_w);
U p_line(U v_start, U v_end, Read v_s, Mut v_o, Mut v_w);
U p_header(U v_start, U v_end, Read v_s, Mut v_o, Mut v_w);
U p_function(U v_start, U v_end, Read v_s, Mut v_o, Mut v_w);
U p_block(U v_start, U v_end, Read v_s, Mut v_o, Mut v_w);
U p_operation(U v_start, U v_end, Read v_s, Mut v_o, Mut v_w);
U p_instruction(U v_start, U v_end, Read v_s, Mut v_o, Mut v_w);
U p_call_function_position(U v_start, U v_end, Read v_s, Mut v_w);
U p_target(U v_start, U v_end, U v_role, Read v_s, Mut v_o, Mut v_w);
U p_list_json(U v_start, U v_end, U v_typed, U v_role, Read v_s, Mut v_o, Mut v_w);
U p_loans(U v_start, U v_end, Read v_s, Mut v_w);
U p_json_region(U v_start, U v_end, U v_nodes, U v_depth, Read v_s, Mut v_w);
U p_json_size(U v_start, U v_end, Read v_s);
U p_close_paren(U v_start, U v_end, Read v_s);
U p_opcode_end(U v_start, U v_end, Read v_s);
U p_ascii_space(U v_start, U v_end, Read v_s);
U p_ascii_trim(U v_start, U v_end, Read v_s);
U p_space(U v_start, U v_end, Read v_s);
U p_space_width(U v_start, U v_end, Read v_s);
U p_copy(U v_start, U v_end, Read v_s, Mut v_o, Mut v_w);
U p_append(U v_value, Mut v_o, Mut v_w);
U p_mark(U v_kind, U v_path, U v_item, U v_start, U v_end, U v_value_start, U v_value_end, U v_flags, Mut v_w);
U p_text_valid(Read v_s);
U p_literal(U v_start, U v_end, Read v_s);
U p_name_end(U v_start, U v_end, Read v_s);
U p_initial(U v_ch);
U p_comment_end(U v_start, U v_end, Read v_s);
U p_equal(U v_start, U v_end, U v_other, U v_stop, Read v_s);
U p_matches(U v_start, U v_end, U v_n, U v_a, U v_b, U v_c, Read v_s);
U p_emit(U v_n, U v_a, U v_b, U v_c, U v_d, U v_e, U v_f, Mut v_o, Mut v_w);
U p_json_preflight(U v_start, U v_end, U v_maximum, U v_maximum_depth, Read v_s, Mut v_w);
U p_json_whitespace(U v_index, U v_end, Read v_s);
U p_json_atom(U v_index, U v_end, Read v_s);
U p_json_string_token(U v_end, Read v_s, Mut v_w);
U p_json_insert_key(U v_slots, U v_scope, U v_start, U v_end, Read v_s, Mut v_w);
U p_json_same_key(U v_left, U v_right, U v_end, Read v_s);
U p_json_hex4(U v_index, U v_end, Read v_s);
U p_json_decoded(U v_index, U v_end, Read v_s);
U p_literal_0(Mut v_o, Mut v_w);
U p_literal_1(Mut v_o, Mut v_w);
U p_literal_2(Mut v_o, Mut v_w);
U p_literal_3(Mut v_o, Mut v_w);
U p_literal_4(Mut v_o, Mut v_w);
U p_literal_5(Mut v_o, Mut v_w);
U p_literal_6(Mut v_o, Mut v_w);
U p_literal_7(Mut v_o, Mut v_w);
U p_literal_8(Mut v_o, Mut v_w);
U p_literal_9(Mut v_o, Mut v_w);
U p_literal_10(Mut v_o, Mut v_w);
U p_literal_11(Mut v_o, Mut v_w);
U p_literal_12(Mut v_o, Mut v_w);
U p_literal_13(Mut v_o, Mut v_w);
U p_literal_14(Mut v_o, Mut v_w);
U p_literal_15(Mut v_o, Mut v_w);
U p_literal_16(Mut v_o, Mut v_w);
U p_literal_17(Mut v_o, Mut v_w);
U p_literal_18(Mut v_o, Mut v_w);
U p_literal_19(Mut v_o, Mut v_w);
U p_literal_20(Mut v_o, Mut v_w);
U p_literal_21(Mut v_o, Mut v_w);
U p_literal_22(Mut v_o, Mut v_w);
U p_literal_23(Mut v_o, Mut v_w);
U p_literal_24(Mut v_o, Mut v_w);
U p_literal_25(Mut v_o, Mut v_w);
U p_literal_26(Mut v_o, Mut v_w);
U p_literal_27(Mut v_o, Mut v_w);
U p_literal_28(Mut v_o, Mut v_w);
U p_literal_29(Mut v_o, Mut v_w);
U p_literal_30(Mut v_o, Mut v_w);
U p_literal_31(Mut v_o, Mut v_w);
U p_literal_32(Mut v_o, Mut v_w);
U p_literal_33(Mut v_o, Mut v_w);
U p_literal_34(Mut v_o, Mut v_w);
U p_literal_35(Mut v_o, Mut v_w);
U p_compact(U v_start, U v_end, U v_typed, Read v_s, Mut v_o, Mut v_w);
U p_attribute(U v_start, U v_end, Read v_s, Mut v_w);
U p_regular(U v_start, U v_end, Read v_s, Mut v_o, Mut v_w);
U p_newline(U v_at, Read v_s);
U p_simple(Read v_s);
U p_digits_end(U v_start, U v_end, Read v_s);
U p_indexed(U v_start, U v_end, Read v_s);

U p_parse(Read v_s, Mut v_o, Mut v_w) {
    U v_consumed;
    U v_end;
    U v_first;
    U v_number;
    U v_phase;
    U v_positions;
    U v_result;
    U v_rows;
    U v_start;
    U v_stop;
    U v_total;
    U v_valid;
    U v_version;
    U v_width;
    if (truth(U(p_length(v_w) < 65536ULL))) {
        return 4294967293ULL;
    }
    if (truth(U(p_length(v_s) > 1048576ULL))) {
        return 4294967294ULL;
    }
    v_positions = 0ULL;
    if (truth(U(p_load_word(136ULL, v_w) == 1ULL))) {
        v_positions = 1ULL;
    }
    p_fill_range(0ULL, 256ULL, 0ULL, v_w);
    p_store_word(136ULL, v_positions, v_w);
    v_valid = p_text_valid(v_s);
    if (truth(U(v_valid != 0ULL))) {
        return v_valid;
    }
    v_start = 0ULL;
    v_number = 1ULL;
    while (truth(U(v_start < p_length(v_s)))) {
        v_stop = p_newline(v_start, v_s);
        v_end = v_stop;
        if (truth(U(truth(U(v_end > v_start)) && truth(U(p_byte((v_end - 1ULL), v_s) == 13ULL))))) {
            v_end = (v_end - 1ULL);
        }
        p_store_word(112ULL, v_number, v_w);
        p_store_word(120ULL, v_start, v_w);
        p_store_word(216ULL, 0ULL, v_w);
        v_consumed = 0ULL;
        if (truth(U((v_start + 8ULL) <= v_end))) {
            v_first = p_load_word(v_start, v_s);
            if (truth(U((v_first & 16777215ULL) == 7741472ULL))) {
                v_version = p_load_word(16ULL, v_w);
                v_phase = p_load_word(48ULL, v_w);
                if (truth(U(truth(U(v_version == 1ULL)) && truth(U(v_phase == 3ULL))))) {
                    v_consumed = p_regular((v_start + 2ULL), v_end, v_s, v_o, v_w);
                }
            }
        }
        v_result = 0ULL;
        if (truth(U(v_consumed == 0ULL))) {
            v_result = p_line(v_start, v_end, v_s, v_o, v_w);
        }
        if (truth(U(v_result != 0ULL))) {
            return v_result;
        }
        if (truth(U(p_load_word(8ULL, v_w) != 0ULL))) {
            return p_load_word(8ULL, v_w);
        }
        if (truth(U(truth(U(p_load_word(16ULL, v_w) == 2ULL)) && truth(U(p_load_word(216ULL, v_w) != 0ULL))))) {
            v_width = p_load_word(216ULL, v_w);
            v_total = (p_load_word(224ULL, v_w) + v_width);
            v_rows = (p_load_word(248ULL, v_w) + 1ULL);
            if (truth(U(truth(U(v_width > 16385ULL)) || truth(U(v_total > 1048576ULL)) || truth(U(v_rows >= 16384ULL))))) {
                return 4294967294ULL;
            }
            p_store_word(224ULL, v_total, v_w);
            p_store_word(248ULL, v_rows, v_w);
        }
        v_start = (v_stop + 1ULL);
        v_number = (v_number + 1ULL);
    }
    if (truth(U(p_load_word(48ULL, v_w) != 1ULL))) {
        return 4294967295ULL;
    }
    if (truth(U(p_load_word(24ULL, v_w) == 0ULL))) {
        p_literal_0(v_o, v_w);
    } else {
        p_literal_1(v_o, v_w);
    }
    if (truth(U(p_load_word(8ULL, v_w) != 0ULL))) {
        return p_load_word(8ULL, v_w);
    }
    return p_load_word(0ULL, v_w);
}

U p_line(U v_start, U v_end, Read v_s, Mut v_o, Mut v_w) {
    U v_close;
    U v_phase;
    U v_result;
    v_start = p_ascii_space(v_start, v_end, v_s);
    v_end = p_ascii_trim(v_start, v_end, v_s);
    if (truth(U(v_start == v_end))) {
        return 0ULL;
    }
    v_phase = p_load_word(48ULL, v_w);
    if (truth(U(truth(U(v_phase == 3ULL)) && truth(U(p_load_word(16ULL, v_w) == 1ULL)) && truth(U(truth(U(p_byte(v_start, v_s) == 118ULL)) || truth(U(p_byte(v_start, v_s) == 95ULL))))))) {
        if (truth(U(p_regular(v_start, v_end, v_s, v_o, v_w) == 1ULL))) {
            return 0ULL;
        }
        return p_instruction(v_start, v_end, v_s, v_o, v_w);
    }
    if (truth(U(v_phase == 0ULL))) {
        if (truth(U(p_byte(v_start, v_s) == 35ULL))) {
            p_store_word(56ULL, 1ULL, v_w);
            return 0ULL;
        }
        return p_header(v_start, v_end, v_s, v_o, v_w);
    }
    if (truth(U(p_load_word(16ULL, v_w) == 2ULL))) {
        v_end = p_ascii_trim(v_start, p_comment_end(v_start, v_end, v_s), v_s);
        if (truth(U(v_start == v_end))) {
            return 0ULL;
        }
    }
    if (truth(U(v_phase == 1ULL))) {
        if (truth(U(p_matches(v_start, v_end, 8ULL, 2914801418683578469ULL, 0ULL, 0ULL, v_s) == 1ULL))) {
            if (truth(U(truth(U(p_load_word(24ULL, v_w) != 0ULL)) || truth(U(p_load_word(56ULL, v_w) != 0ULL))))) {
                return 4294967295ULL;
            }
            v_close = p_close_paren((v_start + 7ULL), v_end, v_s);
            if (truth(U((v_close + 1ULL) != v_end))) {
                return 4294967295ULL;
            }
            p_literal_2(v_o, v_w);
            p_mark(2ULL, 2ULL, 0ULL, v_start, v_end, 18446744073709551615ULL, 18446744073709551615ULL, 1ULL, v_w);
            v_result = p_list_json((v_start + 8ULL), v_close, 0ULL, 0ULL, v_s, v_o, v_w);
            p_store_word(216ULL, (10ULL + p_load_word(232ULL, v_w)), v_w);
            p_store_word(56ULL, 1ULL, v_w);
            return v_result;
        }
        return p_function(v_start, v_end, v_s, v_o, v_w);
    }
    if (truth(U(truth(U(p_matches(v_start, v_end, 3ULL, 6581861ULL, 0ULL, 0ULL, v_s) == 1ULL)) && truth(U((v_end - v_start) == 3ULL))))) {
        if (truth(U(v_phase != 4ULL))) {
            return 4294967295ULL;
        }
        p_literal_1(v_o, v_w);
        p_store_word(216ULL, 4ULL, v_w);
        p_store_word(48ULL, 1ULL, v_w);
        return 0ULL;
    }
    if (truth(U(truth(U(p_matches(v_start, v_end, 5ULL, 461229747298ULL, 0ULL, 0ULL, v_s) == 1ULL)) && truth(U(p_space((v_start + 5ULL), v_end, v_s) > (v_start + 5ULL)))))) {
        return p_block(v_start, v_end, v_s, v_o, v_w);
    }
    if (truth(U(v_phase != 3ULL))) {
        return 4294967295ULL;
    }
    return p_operation(v_start, v_end, v_s, v_o, v_w);
}

U p_header(U v_start, U v_end, Read v_s, Mut v_o, Mut v_w) {
    U v_module;
    U v_revision;
    U v_schema;
    U v_version;
    v_version = 0ULL;
    if (truth(U(p_matches(v_start, v_end, 10ULL, 3345456959416527208ULL, 12662ULL, 0ULL, v_s) == 1ULL))) {
        v_version = 1ULL;
    }
    if (truth(U(p_matches(v_start, v_end, 10ULL, 3345456959416527208ULL, 12918ULL, 0ULL, v_s) == 1ULL))) {
        v_version = 2ULL;
    }
    if (truth(U(truth(U(v_version == 0ULL)) || truth(U((v_start + 10ULL) >= v_end)) || truth(U(p_space((v_start + 10ULL), v_end, v_s) == (v_start + 10ULL)))))) {
        return 4294967295ULL;
    }
    if (truth(U(truth(U(v_version == 1ULL)) && truth(U(p_load_word(56ULL, v_w) != 0ULL))))) {
        return 4294967295ULL;
    }
    if (truth(U(v_version == 2ULL))) {
        v_end = p_ascii_trim(v_start, p_comment_end(v_start, v_end, v_s), v_s);
    }
    v_schema = p_space((v_start + 10ULL), v_end, v_s);
    if (truth(U(truth(U((v_schema + 20ULL) >= v_end)) || truth(U(p_matches(v_schema, v_end, 19ULL, 7595371767660569960ULL, 7021788497383009889ULL, 7745133ULL, v_s) == 0ULL))))) {
        return 4294967295ULL;
    }
    v_revision = p_byte((v_schema + 19ULL), v_s);
    if (truth(U(truth(U(v_revision < 54ULL)) || truth(U(v_revision > 57ULL))))) {
        return 4294967295ULL;
    }
    v_module = p_space((v_schema + 20ULL), v_end, v_s);
    if (truth(U(truth(U(v_module == (v_schema + 20ULL))) || truth(U(v_module == v_end)) || truth(U(p_name_end(v_module, v_end, v_s) != v_end))))) {
        return 4294967295ULL;
    }
    p_literal_3(v_o, v_w);
    p_copy(v_schema, (v_schema + 20ULL), v_s, v_o, v_w);
    p_literal_4(v_o, v_w);
    p_copy(v_module, v_end, v_s, v_o, v_w);
    p_append(34ULL, v_o, v_w);
    p_store_word(16ULL, v_version, v_w);
    p_store_word(48ULL, 1ULL, v_w);
    p_store_word(56ULL, 0ULL, v_w);
    p_store_word(128ULL, v_revision, v_w);
    p_store_word(216ULL, ((33ULL + v_end) - v_module), v_w);
    p_mark(1ULL, 1ULL, 0ULL, v_module, v_end, v_module, v_end, 0ULL, v_w);
    return 0ULL;
}

U p_function(U v_start, U v_end, Read v_s, Mut v_o, Mut v_w) {
    U v_at;
    U v_close;
    U v_count;
    U v_name;
    U v_open;
    U v_result;
    if (truth(U(truth(U(p_matches(v_start, v_end, 2ULL, 28262ULL, 0ULL, 0ULL, v_s) == 0ULL)) || truth(U(p_space((v_start + 2ULL), v_end, v_s) == (v_start + 2ULL)))))) {
        return 4294967295ULL;
    }
    v_count = p_load_word(24ULL, v_w);
    if (truth(U(v_count >= 256ULL))) {
        return 4294967294ULL;
    }
    v_name = p_space((v_start + 2ULL), v_end, v_s);
    v_open = p_name_end(v_name, v_end, v_s);
    v_close = p_close_paren(v_open, v_end, v_s);
    if (truth(U(truth(U(v_open == v_name)) || truth(U(v_close == 18446744073709551615ULL))))) {
        return 4294967295ULL;
    }
    p_store_word(24ULL, (v_count + 1ULL), v_w);
    p_store_word(48ULL, 2ULL, v_w);
    p_store_word(96ULL, 0ULL, v_w);
    p_store_word(160ULL, v_name, v_w);
    p_store_word(168ULL, v_open, v_w);
    p_store_word(216ULL, ((30ULL + v_open) - v_name), v_w);
    p_mark(3ULL, 3ULL, 0ULL, v_start, v_end, 18446744073709551615ULL, 18446744073709551615ULL, 1ULL, v_w);
    if (truth(U(v_count == 0ULL))) {
        p_literal_5(v_o, v_w);
    } else {
        p_append(44ULL, v_o, v_w);
    }
    p_literal_6(v_o, v_w);
    p_copy(v_name, v_open, v_s, v_o, v_w);
    p_literal_7(v_o, v_w);
    v_result = p_list_json((v_open + 1ULL), v_close, 1ULL, 11ULL, v_s, v_o, v_w);
    p_store_word(216ULL, (p_load_word(216ULL, v_w) + p_load_word(232ULL, v_w)), v_w);
    if (truth(U(v_result != 0ULL))) {
        return v_result;
    }
    p_store_word(64ULL, (v_open + 1ULL), v_w);
    p_store_word(72ULL, v_close, v_w);
    v_at = p_space((v_close + 1ULL), v_end, v_s);
    if (truth(U(p_matches(v_at, v_end, 2ULL, 15917ULL, 0ULL, 0ULL, v_s) == 0ULL))) {
        return 4294967295ULL;
    }
    v_open = p_space((v_at + 2ULL), v_end, v_s);
    v_close = p_close_paren(v_open, v_end, v_s);
    if (truth(U(v_close == 18446744073709551615ULL))) {
        return 4294967295ULL;
    }
    p_literal_8(v_o, v_w);
    v_result = p_list_json((v_open + 1ULL), v_close, 0ULL, 0ULL, v_s, v_o, v_w);
    p_store_word(216ULL, (p_load_word(216ULL, v_w) + p_load_word(232ULL, v_w)), v_w);
    if (truth(U(v_result != 0ULL))) {
        return v_result;
    }
    v_at = p_space((v_close + 1ULL), v_end, v_s);
    if (truth(U(truth(U(v_at == (v_close + 1ULL))) || truth(U(p_matches(v_at, v_end, 8ULL, 2914801354090636901ULL, 0ULL, 0ULL, v_s) == 0ULL))))) {
        return 4294967295ULL;
    }
    v_open = (v_at + 7ULL);
    v_close = p_close_paren(v_open, v_end, v_s);
    if (truth(U(v_close == 18446744073709551615ULL))) {
        return 4294967295ULL;
    }
    p_literal_9(v_o, v_w);
    v_result = p_list_json((v_open + 1ULL), v_close, 0ULL, 0ULL, v_s, v_o, v_w);
    p_store_word(216ULL, (p_load_word(216ULL, v_w) + p_load_word(232ULL, v_w)), v_w);
    if (truth(U(v_result != 0ULL))) {
        return v_result;
    }
    v_at = p_space((v_close + 1ULL), v_end, v_s);
    if (truth(U(truth(U(v_at == (v_close + 1ULL))) || truth(U(p_matches(v_at, v_end, 6ULL, 44502076386917ULL, 0ULL, 0ULL, v_s) == 0ULL))))) {
        return 4294967295ULL;
    }
    v_name = (v_at + 6ULL);
    v_close = p_name_end(v_name, v_end, v_s);
    if (truth(U(truth(U(v_close == v_name)) || truth(U(v_close >= v_end)) || truth(U(p_byte(v_close, v_s) != 41ULL))))) {
        return 4294967295ULL;
    }
    p_literal_10(v_o, v_w);
    p_copy(v_name, v_close, v_s, v_o, v_w);
    p_append(34ULL, v_o, v_w);
    p_store_word(80ULL, v_name, v_w);
    p_store_word(88ULL, v_close, v_w);
    p_store_word(216ULL, ((p_load_word(216ULL, v_w) + v_close) - v_name), v_w);
    v_at = p_space((v_close + 1ULL), v_end, v_s);
    if (truth(U(v_at != v_end))) {
        if (truth(U(truth(U(v_at == (v_close + 1ULL))) || truth(U(p_matches(v_at, v_end, 13ULL, 7809081716759618930ULL, 173735305583ULL, 0ULL, v_s) == 0ULL)) || truth(U(p_load_word(128ULL, v_w) < 56ULL))))) {
            return 4294967295ULL;
        }
        v_close = p_close_paren((v_at + 12ULL), v_end, v_s);
        if (truth(U((v_close + 1ULL) != v_end))) {
            return 4294967295ULL;
        }
        v_result = p_json_region((v_at + 13ULL), v_close, 257ULL, 2ULL, v_s, v_w);
        if (truth(U(v_result != 0ULL))) {
            return v_result;
        }
        if (truth(U(p_loans((v_at + 13ULL), v_close, v_s, v_w) == 0ULL))) {
            return 4294967295ULL;
        }
        p_literal_11(v_o, v_w);
        p_copy((v_at + 13ULL), v_close, v_s, v_o, v_w);
        p_store_word(216ULL, ((p_load_word(216ULL, v_w) + 15ULL) + p_json_size((v_at + 13ULL), v_close, v_s)), v_w);
    }
    p_literal_12(v_o, v_w);
    return 0ULL;
}

U p_block(U v_start, U v_end, Read v_s, Mut v_o, Mut v_w) {
    U v_at;
    U v_close;
    U v_count;
    U v_name;
    U v_open;
    U v_result;
    if (truth(U(p_load_word(48ULL, v_w) == 3ULL))) {
        return 4294967295ULL;
    }
    v_count = p_load_word(32ULL, v_w);
    if (truth(U(v_count >= 4096ULL))) {
        return 4294967294ULL;
    }
    v_name = p_space((v_start + 5ULL), v_end, v_s);
    v_open = p_indexed(v_name, v_end, v_s);
    v_close = p_close_paren(v_open, v_end, v_s);
    if (truth(U(truth(U(v_open == v_name)) || truth(U((v_close + 1ULL) != v_end))))) {
        return 4294967295ULL;
    }
    if (truth(U(p_load_word(96ULL, v_w) != 0ULL))) {
        p_append(44ULL, v_o, v_w);
    }
    p_store_word(96ULL, (p_load_word(96ULL, v_w) + 1ULL), v_w);
    p_store_word(48ULL, 3ULL, v_w);
    p_store_word(176ULL, v_name, v_w);
    p_store_word(184ULL, v_open, v_w);
    p_store_word(216ULL, ((9ULL + v_open) - v_name), v_w);
    p_mark(4ULL, 4ULL, 0ULL, v_start, v_end, 18446744073709551615ULL, 18446744073709551615ULL, 1ULL, v_w);
    p_literal_13(v_o, v_w);
    p_copy(v_name, v_open, v_s, v_o, v_w);
    p_literal_7(v_o, v_w);
    v_at = p_space((v_open + 1ULL), v_close, v_s);
    v_result = 0ULL;
    if (truth(U(truth(U(v_at < v_close)) && truth(U(p_byte(v_at, v_s) == 42ULL)) && truth(U(p_space((v_at + 1ULL), v_close, v_s) == v_close))))) {
        if (truth(U(truth(U(p_load_word(16ULL, v_w) != 2ULL)) || truth(U(p_equal(v_name, v_open, p_load_word(80ULL, v_w), p_load_word(88ULL, v_w), v_s) == 0ULL))))) {
            return 4294967295ULL;
        }
        p_store_word(192ULL, (v_open + 1ULL), v_w);
        p_store_word(200ULL, v_close, v_w);
        v_result = p_list_json(p_load_word(64ULL, v_w), p_load_word(72ULL, v_w), 1ULL, 26ULL, v_s, v_o, v_w);
    } else {
        v_result = p_list_json((v_open + 1ULL), v_close, 1ULL, 12ULL, v_s, v_o, v_w);
    }
    if (truth(U(v_result != 0ULL))) {
        return v_result;
    }
    p_literal_14(v_o, v_w);
    p_store_word(216ULL, (p_load_word(216ULL, v_w) + p_load_word(232ULL, v_w)), v_w);
    p_store_word(32ULL, (v_count + 1ULL), v_w);
    p_store_word(104ULL, 0ULL, v_w);
    return 0ULL;
}

U p_operation(U v_start, U v_end, Read v_s, Mut v_o, Mut v_w) {
    U v_at;
    U v_close;
    U v_next;
    U v_result;
    U v_stop;
    if (truth(U(p_matches(v_start, v_end, 4ULL, 678716786ULL, 0ULL, 0ULL, v_s) == 1ULL))) {
        v_close = p_close_paren((v_start + 3ULL), v_end, v_s);
        if (truth(U((v_close + 1ULL) != v_end))) {
            return 4294967295ULL;
        }
        p_literal_15(v_o, v_w);
        v_result = p_list_json((v_start + 4ULL), v_close, 0ULL, 15ULL, v_s, v_o, v_w);
        p_store_word(216ULL, (8ULL + p_load_word(232ULL, v_w)), v_w);
        if (truth(U(v_result != 0ULL))) {
            return v_result;
        }
        p_literal_16(v_o, v_w);
        p_mark(6ULL, 6ULL, 0ULL, v_start, v_end, 18446744073709551615ULL, 18446744073709551615ULL, 1ULL, v_w);
        p_store_word(48ULL, 4ULL, v_w);
        return 0ULL;
    }
    if (truth(U(truth(U(p_matches(v_start, v_end, 4ULL, 1886221674ULL, 0ULL, 0ULL, v_s) == 1ULL)) && truth(U(p_space((v_start + 4ULL), v_end, v_s) > (v_start + 4ULL)))))) {
        p_literal_17(v_o, v_w);
        p_store_word(216ULL, 10ULL, v_w);
        v_next = p_target(p_space((v_start + 4ULL), v_end, v_s), v_end, 21ULL, v_s, v_o, v_w);
        if (truth(U(v_next != v_end))) {
            return 4294967295ULL;
        }
        p_literal_16(v_o, v_w);
        p_mark(6ULL, 6ULL, 0ULL, v_start, v_end, 18446744073709551615ULL, 18446744073709551615ULL, 1ULL, v_w);
        p_store_word(48ULL, 4ULL, v_w);
        return 0ULL;
    }
    if (truth(U(truth(U(p_matches(v_start, v_end, 6ULL, 114776262931042ULL, 0ULL, 0ULL, v_s) == 1ULL)) && truth(U(p_space((v_start + 6ULL), v_end, v_s) > (v_start + 6ULL)))))) {
        v_at = p_space((v_start + 6ULL), v_end, v_s);
        v_stop = p_indexed(v_at, v_end, v_s);
        if (truth(U(truth(U(v_stop == v_at)) || truth(U(p_space(v_stop, v_end, v_s) == v_stop))))) {
            return 4294967295ULL;
        }
        p_literal_18(v_o, v_w);
        p_copy(v_at, v_stop, v_s, v_o, v_w);
        p_mark(8ULL, 19ULL, 0ULL, v_at, v_stop, v_at, v_stop, 0ULL, v_w);
        p_store_word(216ULL, ((16ULL + v_stop) - v_at), v_w);
        p_literal_19(v_o, v_w);
        v_next = p_target(p_space(v_stop, v_end, v_s), v_end, 22ULL, v_s, v_o, v_w);
        if (truth(U(truth(U(v_next == 18446744073709551615ULL)) || truth(U(p_space(v_next, v_end, v_s) == v_next))))) {
            return 4294967295ULL;
        }
        p_literal_20(v_o, v_w);
        v_next = p_target(p_space(v_next, v_end, v_s), v_end, 23ULL, v_s, v_o, v_w);
        if (truth(U(v_next != v_end))) {
            return 4294967295ULL;
        }
        p_literal_21(v_o, v_w);
        p_mark(6ULL, 6ULL, 0ULL, v_start, v_end, 18446744073709551615ULL, 18446744073709551615ULL, 1ULL, v_w);
        p_store_word(48ULL, 4ULL, v_w);
        return 0ULL;
    }
    if (truth(U(truth(U(p_matches(v_start, v_end, 4ULL, 1885434484ULL, 0ULL, 0ULL, v_s) == 1ULL)) && truth(U(p_space((v_start + 4ULL), v_end, v_s) > (v_start + 4ULL)))))) {
        v_at = p_space((v_start + 4ULL), v_end, v_s);
        if (truth(U(truth(U(v_at == v_end)) || truth(U(p_indexed(v_at, v_end, v_s) != v_end))))) {
            return 4294967295ULL;
        }
        p_literal_22(v_o, v_w);
        p_copy(v_at, v_end, v_s, v_o, v_w);
        p_literal_23(v_o, v_w);
        p_store_word(216ULL, ((8ULL + v_end) - v_at), v_w);
        p_mark(6ULL, 6ULL, 0ULL, v_start, v_end, 18446744073709551615ULL, 18446744073709551615ULL, 1ULL, v_w);
        p_store_word(48ULL, 4ULL, v_w);
        return 0ULL;
    }
    return p_instruction(v_start, v_end, v_s, v_o, v_w);
}

U p_instruction(U v_start, U v_end, Read v_s, Mut v_o, Mut v_w) {
    U v_at;
    U v_canonical;
    U v_close;
    U v_count;
    U v_equal_at;
    U v_left;
    U v_name;
    U v_no_outputs;
    U v_open;
    U v_quick;
    U v_result;
    U v_rhs;
    U v_short_call;
    U v_short_const;
    U v_value;
    v_equal_at = v_start;
    while (truth(U(truth(U(v_equal_at < v_end)) && truth(U(p_byte(v_equal_at, v_s) != 61ULL))))) {
        v_equal_at = (v_equal_at + 1ULL);
    }
    if (truth(U(truth(U(v_equal_at == v_start)) || truth(U(v_equal_at == v_end))))) {
        return 4294967295ULL;
    }
    v_count = p_load_word(40ULL, v_w);
    if (truth(U(v_count >= 16384ULL))) {
        return 4294967294ULL;
    }
    p_mark(5ULL, 5ULL, 0ULL, v_start, v_end, 18446744073709551615ULL, 18446744073709551615ULL, 1ULL, v_w);
    if (truth(U(p_load_word(104ULL, v_w) != 0ULL))) {
        p_append(44ULL, v_o, v_w);
    }
    p_literal_24(v_o, v_w);
    p_store_word(216ULL, 8ULL, v_w);
    v_left = p_space(v_start, v_equal_at, v_s);
    v_no_outputs = U(truth(U(v_left < v_equal_at)) && truth(U(p_byte(v_left, v_s) == 95ULL)) && truth(U(p_space((v_left + 1ULL), v_equal_at, v_s) == v_equal_at)));
    v_rhs = p_space((v_equal_at + 1ULL), v_end, v_s);
    v_short_const = U(truth(U(p_load_word(16ULL, v_w) == 2ULL)) && truth(U(p_matches(v_rhs, v_end, 5ULL, 500152823651ULL, 0ULL, 0ULL, v_s) == 1ULL)) && truth(U(p_space((v_rhs + 5ULL), v_end, v_s) > (v_rhs + 5ULL))));
    if (truth(v_no_outputs)) {
        if (truth(v_short_const)) {
            return 4294967295ULL;
        }
        p_literal_25(v_o, v_w);
        p_store_word(216ULL, 9ULL, v_w);
    } else {
        v_result = p_list_json(v_start, v_equal_at, 1ULL, 13ULL, v_s, v_o, v_w);
        p_store_word(216ULL, (8ULL + p_load_word(232ULL, v_w)), v_w);
        if (truth(U(v_result != 0ULL))) {
            return v_result;
        }
    }
    if (truth(v_short_const)) {
        v_value = p_space((v_rhs + 5ULL), v_end, v_s);
        if (truth(U(p_literal(v_value, v_end, v_s) == 0ULL))) {
            return 4294967295ULL;
        }
        p_literal_26(v_o, v_w);
        p_copy(v_value, v_end, v_s, v_o, v_w);
        p_literal_16(v_o, v_w);
        p_store_word(216ULL, ((p_load_word(216ULL, v_w) + 16ULL) + p_json_size(v_value, v_end, v_s)), v_w);
        p_mark(14ULL, 27ULL, 0ULL, v_value, v_end, 18446744073709551615ULL, 18446744073709551615ULL, 1ULL, v_w);
    } else {
        v_short_call = U(truth(U(p_load_word(16ULL, v_w) == 2ULL)) && truth(U(p_matches(v_rhs, v_end, 4ULL, 1819042147ULL, 0ULL, 0ULL, v_s) == 1ULL)) && truth(U(p_space((v_rhs + 4ULL), v_end, v_s) > (v_rhs + 4ULL))));
        if (truth(v_short_call)) {
            v_name = p_space((v_rhs + 4ULL), v_end, v_s);
            v_open = p_name_end(v_name, v_end, v_s);
            v_close = p_close_paren(v_open, v_end, v_s);
            if (truth(U(truth(U(v_open == v_name)) || truth(U((v_close + 1ULL) != v_end))))) {
                return 4294967295ULL;
            }
            p_literal_27(v_o, v_w);
            v_result = p_list_json((v_open + 1ULL), v_close, 0ULL, 14ULL, v_s, v_o, v_w);
            p_store_word(216ULL, ((((p_load_word(216ULL, v_w) + 20ULL) + v_open) - v_name) + p_load_word(232ULL, v_w)), v_w);
            if (truth(U(v_result != 0ULL))) {
                return v_result;
            }
            p_literal_28(v_o, v_w);
            p_copy(v_name, v_open, v_s, v_o, v_w);
            p_literal_23(v_o, v_w);
            p_mark(14ULL, 27ULL, 0ULL, v_name, v_open, 18446744073709551615ULL, 18446744073709551615ULL, 1ULL, v_w);
            p_mark(9ULL, 20ULL, 0ULL, v_name, v_open, v_name, v_open, 0ULL, v_w);
        } else {
            v_open = p_opcode_end(v_rhs, v_end, v_s);
            v_close = p_close_paren(v_open, v_end, v_s);
            if (truth(U(truth(U(v_open == v_rhs)) || truth(U(v_close == 18446744073709551615ULL))))) {
                return 4294967295ULL;
            }
            p_literal_29(v_o, v_w);
            p_copy(v_rhs, v_open, v_s, v_o, v_w);
            p_literal_30(v_o, v_w);
            v_result = p_list_json((v_open + 1ULL), v_close, 0ULL, 14ULL, v_s, v_o, v_w);
            p_store_word(216ULL, (((p_load_word(216ULL, v_w) + v_open) - v_rhs) + p_load_word(232ULL, v_w)), v_w);
            if (truth(U(v_result != 0ULL))) {
                return v_result;
            }
            p_literal_31(v_o, v_w);
            v_at = p_space((v_close + 1ULL), v_end, v_s);
            if (truth(U(v_at == v_end))) {
                p_literal_32(v_o, v_w);
            } else {
                if (truth(U(truth(U(v_at == (v_close + 1ULL))) || truth(U(p_byte(v_at, v_s) != 123ULL))))) {
                    return 4294967295ULL;
                }
                v_quick = p_attribute(v_at, v_end, v_s, v_w);
                v_result = 0ULL;
                if (truth(U(v_quick == 0ULL))) {
                    v_result = p_json_region(v_at, v_end, 2048ULL, 16ULL, v_s, v_w);
                }
                if (truth(U(v_result != 0ULL))) {
                    return v_result;
                }
                p_copy(v_at, v_end, v_s, v_o, v_w);
                v_canonical = (v_end - v_at);
                if (truth(U(v_quick == 0ULL))) {
                    v_canonical = p_json_size(v_at, v_end, v_s);
                }
                if (truth(U(v_canonical > 2ULL))) {
                    p_store_word(216ULL, ((p_load_word(216ULL, v_w) + 1ULL) + v_canonical), v_w);
                    p_mark(13ULL, 25ULL, 0ULL, v_at, v_end, 18446744073709551615ULL, 18446744073709551615ULL, 1ULL, v_w);
                    if (truth(U(truth(U((v_open - v_rhs) == 4ULL)) && truth(U(p_matches(v_rhs, v_open, 4ULL, 1819042147ULL, 0ULL, 0ULL, v_s) == 1ULL))))) {
                        p_call_function_position(v_at, v_end, v_s, v_w);
                    }
                }
            }
            p_append(125ULL, v_o, v_w);
        }
    }
    p_store_word(40ULL, (v_count + 1ULL), v_w);
    p_store_word(104ULL, (p_load_word(104ULL, v_w) + 1ULL), v_w);
    return 0ULL;
}

U p_call_function_position(U v_start, U v_end, Read v_s, Mut v_w) {
    U v_at;
    U v_begin;
    U v_ch;
    U v_colon;
    U v_count;
    U v_decoded;
    U v_depth;
    U v_reading;
    U v_same;
    U v_value;
    if (truth(U(p_load_word(136ULL, v_w) != 1ULL))) {
        return 0ULL;
    }
    v_at = v_start;
    v_depth = 0ULL;
    while (truth(U(v_at < v_end))) {
        v_ch = p_byte(v_at, v_s);
        if (truth(U(v_ch == 34ULL))) {
            v_at = (v_at + 1ULL);
            v_count = 0ULL;
            v_same = 1ULL;
            v_reading = 1ULL;
            while (truth(v_reading)) {
                v_decoded = p_json_decoded(v_at, v_end, v_s);
                v_ch = (v_decoded & 4294967295ULL);
                v_at = shr(v_decoded, 32ULL);
                if (truth(U(v_ch == 1114112ULL))) {
                    v_reading = 0ULL;
                } else {
                    if (truth(U(truth(U(v_count >= 8ULL)) || truth(U(v_ch != (shr(7957695015192261990ULL, (v_count * 8ULL)) & 255ULL)))))) {
                        v_same = 0ULL;
                    }
                    v_count = (v_count + 1ULL);
                }
            }
            if (truth(U(truth(U(v_depth == 1ULL)) && truth(v_same) && truth(U(v_count == 8ULL))))) {
                v_colon = p_ascii_space(v_at, v_end, v_s);
                if (truth(U(truth(U(v_colon < v_end)) && truth(U(p_byte(v_colon, v_s) == 58ULL))))) {
                    v_value = p_ascii_space((v_colon + 1ULL), v_end, v_s);
                    if (truth(U(truth(U(v_value < v_end)) && truth(U(p_byte(v_value, v_s) == 34ULL))))) {
                        v_begin = (v_value + 1ULL);
                        v_at = v_begin;
                        v_reading = 1ULL;
                        while (truth(v_reading)) {
                            v_decoded = p_json_decoded(v_at, v_end, v_s);
                            v_ch = (v_decoded & 4294967295ULL);
                            v_at = shr(v_decoded, 32ULL);
                            if (truth(U(v_ch == 1114112ULL))) {
                                v_reading = 0ULL;
                            }
                        }
                        p_mark(9ULL, 20ULL, 0ULL, v_begin, (v_at - 1ULL), v_begin, (v_at - 1ULL), 2ULL, v_w);
                        return 0ULL;
                    }
                }
            }
        } else {
            if (truth(U(truth(U(v_ch == 123ULL)) || truth(U(v_ch == 91ULL))))) {
                v_depth = (v_depth + 1ULL);
            }
            if (truth(U(truth(U(v_ch == 125ULL)) || truth(U(v_ch == 93ULL))))) {
                v_depth = (v_depth - 1ULL);
            }
            v_at = (v_at + 1ULL);
        }
    }
    return 0ULL;
}

U p_target(U v_start, U v_end, U v_role, Read v_s, Mut v_o, Mut v_w) {
    U v_close;
    U v_open;
    U v_result;
    v_open = p_indexed(v_start, v_end, v_s);
    v_close = p_close_paren(v_open, v_end, v_s);
    if (truth(U(truth(U(v_open == v_start)) || truth(U(v_close == 18446744073709551615ULL))))) {
        return 18446744073709551615ULL;
    }
    p_literal_33(v_o, v_w);
    p_copy(v_start, v_open, v_s, v_o, v_w);
    p_mark(10ULL, v_role, 0ULL, v_start, v_open, v_start, v_open, 0ULL, v_w);
    p_literal_30(v_o, v_w);
    v_result = p_list_json((v_open + 1ULL), v_close, 0ULL, (v_role - 5ULL), v_s, v_o, v_w);
    p_store_word(216ULL, (((p_load_word(216ULL, v_w) + v_open) - v_start) + p_load_word(232ULL, v_w)), v_w);
    if (truth(U(v_result != 0ULL))) {
        p_store_word(8ULL, v_result, v_w);
        return 18446744073709551615ULL;
    }
    return (v_close + 1ULL);
}

U p_list_json(U v_start, U v_end, U v_typed, U v_role, Read v_s, Mut v_o, Mut v_w) {
    U v_at;
    U v_count;
    U v_kind;
    U v_stop;
    if (truth(U(p_compact(v_start, v_end, v_typed, v_s, v_o, v_w) == 1ULL))) {
        return 0ULL;
    }
    p_append(91ULL, v_o, v_w);
    p_store_word(232ULL, 0ULL, v_w);
    v_at = p_space(v_start, v_end, v_s);
    v_count = 0ULL;
    while (truth(U(v_at < v_end))) {
        if (truth(U(v_count >= 256ULL))) {
            return 4294967294ULL;
        }
        v_stop = p_name_end(v_at, v_end, v_s);
        if (truth(U(v_stop == v_at))) {
            return 4294967295ULL;
        }
        p_store_word(232ULL, (((p_load_word(232ULL, v_w) + v_stop) - v_at) + p_choose(U(v_count == 0ULL), 0ULL, 1ULL)), v_w);
        if (truth(U(v_role != 0ULL))) {
            v_kind = p_choose(U(v_typed == 1ULL), 7ULL, 8ULL);
            if (truth(U(v_role == 26ULL))) {
                p_mark(12ULL, v_role, v_count, p_load_word(192ULL, v_w), p_load_word(200ULL, v_w), v_at, v_stop, 0ULL, v_w);
            } else {
                p_mark(v_kind, v_role, v_count, v_at, v_stop, v_at, v_stop, 0ULL, v_w);
            }
        }
        if (truth(U(v_count != 0ULL))) {
            p_append(44ULL, v_o, v_w);
        }
        if (truth(U(v_typed == 1ULL))) {
            p_literal_6(v_o, v_w);
        } else {
            p_append(34ULL, v_o, v_w);
        }
        p_copy(v_at, v_stop, v_s, v_o, v_w);
        p_append(34ULL, v_o, v_w);
        v_at = p_space(v_stop, v_end, v_s);
        if (truth(U(v_typed == 1ULL))) {
            if (truth(U(truth(U(v_at == v_end)) || truth(U(p_byte(v_at, v_s) != 58ULL))))) {
                return 4294967295ULL;
            }
            v_at = p_space((v_at + 1ULL), v_end, v_s);
            v_stop = p_name_end(v_at, v_end, v_s);
            if (truth(U(v_stop == v_at))) {
                return 4294967295ULL;
            }
            p_store_word(232ULL, (((p_load_word(232ULL, v_w) + 1ULL) + v_stop) - v_at), v_w);
            p_literal_34(v_o, v_w);
            p_copy(v_at, v_stop, v_s, v_o, v_w);
            p_literal_35(v_o, v_w);
            v_at = p_space(v_stop, v_end, v_s);
        }
        v_count = (v_count + 1ULL);
        if (truth(U(v_at < v_end))) {
            if (truth(U(p_byte(v_at, v_s) != 44ULL))) {
                return 4294967295ULL;
            }
            v_at = p_space((v_at + 1ULL), v_end, v_s);
            if (truth(U(v_at == v_end))) {
                return 4294967295ULL;
            }
        }
    }
    p_append(93ULL, v_o, v_w);
    return 0ULL;
}

U p_loans(U v_start, U v_end, Read v_s, Mut v_w) {
    U v_at;
    U v_begin;
    U v_ch;
    U v_count;
    U v_decoded;
    U v_reading;
    U v_width;
    v_at = p_space(v_start, v_end, v_s);
    if (truth(U(truth(U(v_at == v_end)) || truth(U(p_byte(v_at, v_s) != 91ULL))))) {
        return 0ULL;
    }
    v_at = p_space((v_at + 1ULL), v_end, v_s);
    v_count = 0ULL;
    while (truth(U(truth(U(v_at < v_end)) && truth(U(p_byte(v_at, v_s) != 93ULL))))) {
        if (truth(U(v_count >= 256ULL))) {
            return 0ULL;
        }
        if (truth(U(p_matches(v_at, v_end, 4ULL, 1819047278ULL, 0ULL, 0ULL, v_s) == 1ULL))) {
            p_mark(11ULL, 24ULL, v_count, v_at, (v_at + 4ULL), 18446744073709551615ULL, 18446744073709551615ULL, 3ULL, v_w);
            v_at = (v_at + 4ULL);
        } else {
            if (truth(U(p_byte(v_at, v_s) != 34ULL))) {
                return 0ULL;
            }
            v_at = (v_at + 1ULL);
            v_begin = v_at;
            v_width = 0ULL;
            v_reading = 1ULL;
            while (truth(v_reading)) {
                v_decoded = p_json_decoded(v_at, v_end, v_s);
                v_ch = (v_decoded & 4294967295ULL);
                if (truth(U(v_ch == 1114112ULL))) {
                    v_reading = 0ULL;
                } else {
                    if (truth(U(truth(U(p_initial(v_ch) == 0ULL)) && truth(U(truth(U(v_width == 0ULL)) || truth(U(v_ch < 48ULL)) || truth(U(v_ch > 57ULL))))))) {
                        return 0ULL;
                    }
                    v_width = (v_width + 1ULL);
                    if (truth(U(v_width > 128ULL))) {
                        return 0ULL;
                    }
                }
                v_at = shr(v_decoded, 32ULL);
            }
            if (truth(U(v_width == 0ULL))) {
                return 0ULL;
            }
            p_mark(11ULL, 24ULL, v_count, v_begin, (v_at - 1ULL), v_begin, (v_at - 1ULL), 2ULL, v_w);
        }
        v_count = (v_count + 1ULL);
        v_at = p_space(v_at, v_end, v_s);
        if (truth(U(truth(U(v_at < v_end)) && truth(U(p_byte(v_at, v_s) != 93ULL))))) {
            if (truth(U(p_byte(v_at, v_s) != 44ULL))) {
                return 0ULL;
            }
            v_at = p_space((v_at + 1ULL), v_end, v_s);
            if (truth(U(truth(U(v_at == v_end)) || truth(U(p_byte(v_at, v_s) == 93ULL))))) {
                return 0ULL;
            }
        }
    }
    if (truth(U(truth(U(v_at == v_end)) || truth(U(p_byte(v_at, v_s) != 93ULL)) || truth(U(p_space((v_at + 1ULL), v_end, v_s) != v_end))))) {
        return 0ULL;
    }
    return 1ULL;
}

U p_json_region(U v_start, U v_end, U v_nodes, U v_depth, Read v_s, Mut v_w) {
    U v_result;
    v_result = p_json_preflight(v_start, v_end, v_nodes, v_depth, v_s, v_w);
    if (truth(U(v_result == 2ULL))) {
        return 4294967294ULL;
    }
    if (truth(U(v_result != 0ULL))) {
        return 4294967295ULL;
    }
    return 0ULL;
}

U p_json_size(U v_start, U v_end, Read v_s) {
    U v_at;
    U v_ch;
    U v_cp;
    U v_reading;
    U v_total;
    U v_unit;
    U v_width;
    v_total = 0ULL;
    v_at = v_start;
    while (truth(U(v_at < v_end))) {
        v_ch = p_byte(v_at, v_s);
        if (truth(U(truth(U(v_ch == 32ULL)) || truth(U(v_ch == 9ULL)) || truth(U(v_ch == 10ULL)) || truth(U(v_ch == 13ULL))))) {
            v_at = (v_at + 1ULL);
        } else {
            if (truth(U(v_ch == 34ULL))) {
                v_total = (v_total + 2ULL);
                v_at = (v_at + 1ULL);
                v_reading = 1ULL;
                while (truth(v_reading)) {
                    v_unit = p_json_decoded(v_at, v_end, v_s);
                    v_cp = (v_unit & 4294967295ULL);
                    if (truth(U(v_cp == 1114112ULL))) {
                        v_reading = 0ULL;
                    } else {
                        if (truth(U(v_cp > 1114111ULL))) {
                            return 8388609ULL;
                        }
                        v_width = 1ULL;
                        if (truth(U(truth(U(v_cp == 34ULL)) || truth(U(v_cp == 92ULL)) || truth(U(v_cp == 8ULL)) || truth(U(v_cp == 9ULL)) || truth(U(v_cp == 10ULL)) || truth(U(v_cp == 12ULL)) || truth(U(v_cp == 13ULL))))) {
                            v_width = 2ULL;
                        } else {
                            if (truth(U(v_cp < 32ULL))) {
                                v_width = 6ULL;
                            } else {
                                if (truth(U(v_cp >= 128ULL))) {
                                    v_width = 2ULL;
                                }
                                if (truth(U(v_cp >= 2048ULL))) {
                                    v_width = 3ULL;
                                }
                                if (truth(U(v_cp >= 65536ULL))) {
                                    v_width = 4ULL;
                                }
                            }
                        }
                        v_total = (v_total + v_width);
                    }
                    v_at = shr(v_unit, 32ULL);
                }
            } else {
                v_total = (v_total + 1ULL);
                if (truth(U(truth(U(v_ch == 45ULL)) && truth(U((v_at + 1ULL) < v_end)) && truth(U(p_byte((v_at + 1ULL), v_s) == 48ULL))))) {
                    v_at = (v_at + 1ULL);
                }
                v_at = (v_at + 1ULL);
            }
        }
    }
    return v_total;
}

U p_close_paren(U v_start, U v_end, Read v_s) {
    U v_at;
    U v_bits;
    U v_lane;
    U v_low;
    U v_octet;
    U v_probe;
    if (truth(U(truth(U(v_start >= v_end)) || truth(U(p_byte(v_start, v_s) != 40ULL))))) {
        return 18446744073709551615ULL;
    }
    v_at = (v_start + 1ULL);
    while (truth(U((v_at + 8ULL) <= v_end))) {
        v_octet = p_load_word(v_at, v_s);
        v_probe = ((v_octet & 18374403900871474942ULL) ^ 2893606913523066920ULL);
        v_bits = (((v_probe - 72340172838076673ULL) & (v_probe ^ 18446744073709551615ULL)) & 9259542123273814144ULL);
        if (truth(U(v_bits != 0ULL))) {
            v_low = shr((v_bits & (0ULL - v_bits)), 7ULL);
            v_lane = shr((v_low * 283686952306183ULL), 56ULL);
            if (truth(U(p_byte((v_at + v_lane), v_s) == 40ULL))) {
                return 18446744073709551615ULL;
            }
            return (v_at + v_lane);
        }
        v_at = (v_at + 8ULL);
    }
    while (truth(U(truth(U(v_at < v_end)) && truth(U(p_byte(v_at, v_s) != 41ULL))))) {
        if (truth(U(p_byte(v_at, v_s) == 40ULL))) {
            return 18446744073709551615ULL;
        }
        v_at = (v_at + 1ULL);
    }
    if (truth(U(v_at == v_end))) {
        return 18446744073709551615ULL;
    }
    return v_at;
}

U p_opcode_end(U v_start, U v_end, Read v_s) {
    U v_at;
    U v_ch;
    U v_part;
    if (truth(U((v_start + 8ULL) <= p_length(v_s)))) {
        v_part = p_load_word(v_start, v_s);
        if (truth(U(truth(U((v_start + 5ULL) < v_end)) && truth(U((v_part & 281474976710655ULL) == 44480617934691ULL))))) {
            return (v_start + 5ULL);
        }
        if (truth(U(truth(U((v_start + 4ULL) < v_end)) && truth(U((v_part & 1099511627775ULL) == 173617733987ULL))))) {
            return (v_start + 4ULL);
        }
        if (truth(U(truth(U((v_start + 6ULL) < v_end)) && truth(U((v_part & 72057594037927935ULL) == 11386969320613235ULL))))) {
            return (v_start + 6ULL);
        }
        if (truth(U(truth(U((v_start + 6ULL) < v_end)) && truth(U((v_part & 72057594037927935ULL) == 11384820914743650ULL))))) {
            return (v_start + 6ULL);
        }
        if (truth(U(truth(U((v_start + 7ULL) < v_end)) && truth(U((v_part & 18446744073709551615ULL) == 2914514470828271970ULL))))) {
            return (v_start + 7ULL);
        }
        if (truth(U(truth(U(v_part == 3342907191969738345ULL)) && truth(U((v_start + 12ULL) < v_end))))) {
            if (truth(U(p_load_word((v_start + 5ULL), v_s) == 2913936103162405988ULL))) {
                return (v_start + 12ULL);
            }
        }
        if (truth(U(truth(U(v_part == 8391157609330404969ULL)) && truth(U((v_start + 8ULL) < v_end))))) {
            if (truth(U(p_load_word((v_start + 1ULL), v_s) == 2915081720928564334ULL))) {
                return (v_start + 8ULL);
            }
        }
        if (truth(U(truth(U(v_part == 3343204061216075619ULL)) && truth(U((v_start + 10ULL) < v_end))))) {
            if (truth(U(p_load_word((v_start + 3ULL), v_s) == 2914221683830317424ULL))) {
                return (v_start + 10ULL);
            }
        }
        if (truth(U(truth(U(v_part == 3343204061216075619ULL)) && truth(U((v_start + 10ULL) < v_end))))) {
            if (truth(U(p_load_word((v_start + 3ULL), v_s) == 2910853879714439536ULL))) {
                return (v_start + 10ULL);
            }
        }
        if (truth(U(truth(U(v_part == 8299696943125656930ULL)) && truth(U((v_start + 12ULL) < v_end))))) {
            if (truth(U(p_load_word((v_start + 5ULL), v_s) == 2910858557185535602ULL))) {
                return (v_start + 12ULL);
            }
        }
        if (truth(U(truth(U(v_part == 7795293784860161378ULL)) && truth(U((v_start + 11ULL) < v_end))))) {
            if (truth(U(p_load_word((v_start + 4ULL), v_s) == 2910558390372430437ULL))) {
                return (v_start + 11ULL);
            }
        }
        if (truth(U(truth(U(v_part == 3343204061216075619ULL)) && truth(U((v_start + 10ULL) < v_end))))) {
            if (truth(U(p_load_word((v_start + 3ULL), v_s) == 2915073805341843824ULL))) {
                return (v_start + 10ULL);
            }
        }
        if (truth(U(truth(U(v_part == 3342363011023400553ULL)) && truth(U((v_start + 12ULL) < v_end))))) {
            if (truth(U(p_load_word((v_start + 5ULL), v_s) == 2913936103162405493ULL))) {
                return (v_start + 12ULL);
            }
        }
    }
    if (truth(U(v_start >= v_end))) {
        return v_start;
    }
    v_ch = p_byte(v_start, v_s);
    if (truth(U(truth(U(v_ch != 95ULL)) && truth(U(((v_ch | 32ULL) - 97ULL) > 25ULL))))) {
        return v_start;
    }
    v_at = (v_start + 1ULL);
    while (truth(U(v_at < v_end))) {
        v_ch = p_byte(v_at, v_s);
        if (truth(U(truth(U(v_ch != 95ULL)) && truth(U(((v_ch | 32ULL) - 97ULL) > 25ULL)) && truth(U((v_ch - 48ULL) > 9ULL)) && truth(U(v_ch != 46ULL))))) {
            return v_at;
        }
        v_at = (v_at + 1ULL);
        if (truth(U((v_at - v_start) > 128ULL))) {
            return v_start;
        }
    }
    return v_at;
}

U p_ascii_space(U v_start, U v_end, Read v_s) {
    while (truth(U(truth(U(v_start < v_end)) && truth(U(truth(U(p_byte(v_start, v_s) == 32ULL)) || truth(U(p_byte(v_start, v_s) == 9ULL))))))) {
        v_start = (v_start + 1ULL);
    }
    return v_start;
}

U p_ascii_trim(U v_start, U v_end, Read v_s) {
    while (truth(U(truth(U(v_end > v_start)) && truth(U(truth(U(p_byte((v_end - 1ULL), v_s) == 32ULL)) || truth(U(p_byte((v_end - 1ULL), v_s) == 9ULL))))))) {
        v_end = (v_end - 1ULL);
    }
    return v_end;
}

U p_space(U v_start, U v_end, Read v_s) {
    U v_ch;
    U v_count;
    U v_going;
    if (truth(U(v_start >= v_end))) {
        return v_start;
    }
    v_ch = p_byte(v_start, v_s);
    if (truth(U(truth(U(v_ch < 128ULL)) && truth(U(v_ch != 9ULL)) && truth(U(v_ch != 32ULL))))) {
        return v_start;
    }
    v_going = 1ULL;
    while (truth(U(truth(v_going) && truth(U(v_start < v_end))))) {
        v_count = p_space_width(v_start, v_end, v_s);
        if (truth(U(v_count == 0ULL))) {
            v_going = 0ULL;
        } else {
            v_start = (v_start + v_count);
        }
    }
    return v_start;
}

U p_space_width(U v_start, U v_end, Read v_s) {
    U v_ch;
    [[maybe_unused]] U v_mid;
    [[maybe_unused]] U v_tail;
    if (truth(U(v_start >= v_end))) {
        return 0ULL;
    }
    v_ch = p_byte(v_start, v_s);
    if (truth(U(truth(U(v_ch == 32ULL)) || truth(U(v_ch == 9ULL))))) {
        return 1ULL;
    }
    if (truth(U(truth(U((v_end - v_start) >= 2ULL)) && truth(U(v_ch == 194ULL))))) {
        v_tail = p_byte((v_start + 1ULL), v_s);
        if (truth(U(truth(U(v_tail == 133ULL)) || truth(U(v_tail == 160ULL))))) {
            return 2ULL;
        }
    }
    if (truth(U((v_end - v_start) >= 3ULL))) {
        if (truth(U(truth(U(v_ch == 225ULL)) && truth(U(p_byte((v_start + 1ULL), v_s) == 154ULL)) && truth(U(p_byte((v_start + 2ULL), v_s) == 128ULL))))) {
            return 3ULL;
        }
        if (truth(U(v_ch == 226ULL))) {
            v_mid = p_byte((v_start + 1ULL), v_s);
            v_tail = p_byte((v_start + 2ULL), v_s);
            if (truth(U(truth(U(v_mid == 128ULL)) && truth(U(truth(U(truth(U(v_tail >= 128ULL)) && truth(U(v_tail <= 138ULL)))) || truth(U(v_tail == 168ULL)) || truth(U(v_tail == 169ULL)) || truth(U(v_tail == 175ULL))))))) {
                return 3ULL;
            }
            if (truth(U(truth(U(v_mid == 129ULL)) && truth(U(v_tail == 159ULL))))) {
                return 3ULL;
            }
        }
        if (truth(U(truth(U(v_ch == 227ULL)) && truth(U(p_byte((v_start + 1ULL), v_s) == 128ULL)) && truth(U(p_byte((v_start + 2ULL), v_s) == 128ULL))))) {
            return 3ULL;
        }
    }
    return 0ULL;
}

U p_copy(U v_start, U v_end, Read v_s, Mut v_o, Mut v_w) {
    U v_at;
    U v_n;
    if (truth(U(truth(U(v_start < v_end)) && truth(U(v_end <= p_length(v_s)))))) {
        v_at = p_load_word(0ULL, v_w);
        v_n = (v_end - v_start);
        if (truth(U(truth(U(v_at <= 8388608ULL)) && truth(U(v_n <= (8388608ULL - v_at))) && truth(U((v_at + v_n) <= p_length(v_o)))))) {
            p_transfer(v_at, v_start, v_n, v_o, v_s);
            p_store_word(0ULL, (v_at + v_n), v_w);
            return 0ULL;
        }
    }
    while (truth(U(v_start < v_end))) {
        p_append(p_byte(v_start, v_s), v_o, v_w);
        v_start = (v_start + 1ULL);
    }
    return 0ULL;
}

U p_append(U v_value, Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at >= p_length(v_o))) || truth(U(v_at >= 8388608ULL))))) {
        p_store_word(8ULL, 4294967294ULL, v_w);
    } else {
        p_store(v_at, v_value, v_o);
        p_store_word(0ULL, (v_at + 1ULL), v_w);
    }
    return 0ULL;
}

U p_mark(U v_kind, U v_path, U v_item, U v_start, U v_end, U v_value_start, U v_value_end, U v_flags, Mut v_w) {
    U v_at;
    U v_count;
    if (truth(U(p_load_word(136ULL, v_w) != 1ULL))) {
        return 0ULL;
    }
    v_count = p_load_word(144ULL, v_w);
    v_at = (65536ULL + (v_count * 128ULL));
    if (truth(U((v_at + 128ULL) > p_length(v_w)))) {
        p_store_word(8ULL, 4294967294ULL, v_w);
        return 0ULL;
    }
    p_fill_range(v_at, 128ULL, 255ULL, v_w);
    p_store_word(v_at, v_kind, v_w);
    p_store_word((v_at + 8ULL), v_path, v_w);
    p_store_word((v_at + 40ULL), v_item, v_w);
    p_store_word((v_at + 48ULL), v_start, v_w);
    p_store_word((v_at + 56ULL), v_end, v_w);
    p_store_word((v_at + 64ULL), v_value_start, v_w);
    p_store_word((v_at + 72ULL), v_value_end, v_w);
    p_store_word((v_at + 80ULL), p_load_word(112ULL, v_w), v_w);
    p_store_word((v_at + 88ULL), v_flags, v_w);
    if (truth(U(v_path > 2ULL))) {
        p_store_word((v_at + 16ULL), (p_load_word(24ULL, v_w) - 1ULL), v_w);
        p_store_word((v_at + 96ULL), p_load_word(160ULL, v_w), v_w);
        p_store_word((v_at + 104ULL), p_load_word(168ULL, v_w), v_w);
        if (truth(U(truth(U(v_path != 3ULL)) && truth(U(v_path != 11ULL)) && truth(U(v_path != 24ULL))))) {
            p_store_word((v_at + 24ULL), (p_load_word(96ULL, v_w) - 1ULL), v_w);
            p_store_word((v_at + 112ULL), p_load_word(176ULL, v_w), v_w);
            p_store_word((v_at + 120ULL), p_load_word(184ULL, v_w), v_w);
        }
    }
    if (truth(U(truth(U(v_path == 5ULL)) || truth(U(v_path == 13ULL)) || truth(U(v_path == 14ULL)) || truth(U(v_path == 20ULL)) || truth(U(v_path == 25ULL)) || truth(U(v_path == 27ULL))))) {
        p_store_word((v_at + 32ULL), p_load_word(104ULL, v_w), v_w);
    }
    p_store_word(144ULL, (v_count + 1ULL), v_w);
    return 0ULL;
}

U p_text_valid(Read v_s) {
    U v_at;
    U v_ch;
    U v_extra;
    U v_high;
    U v_i;
    U v_lines;
    U v_low;
    U v_plain;
    U v_width;
    U v_word;
    if (truth(U(p_simple(v_s) == 1ULL))) {
        return 0ULL;
    }
    v_at = 0ULL;
    v_lines = 1ULL;
    v_width = 0ULL;
    while (truth(U(v_at < p_length(v_s)))) {
        v_plain = 0ULL;
        if (truth(U((v_at + 8ULL) <= p_length(v_s)))) {
            v_word = p_load_word(v_at, v_s);
            v_plain = U(((v_word | (v_word - 2314885530818453536ULL)) & 9259542123273814144ULL) == 0ULL);
        }
        if (truth(v_plain)) {
            v_width = (v_width + 8ULL);
            if (truth(U(v_width > 16384ULL))) {
                return 4294967294ULL;
            }
            v_at = (v_at + 8ULL);
        } else {
            v_ch = p_byte(v_at, v_s);
            if (truth(U(v_ch == 10ULL))) {
                v_lines = (v_lines + 1ULL);
                v_width = 0ULL;
                if (truth(U(v_lines > 16384ULL))) {
                    return 4294967294ULL;
                }
            } else {
                v_width = (v_width + 1ULL);
                if (truth(U(v_width > 16384ULL))) {
                    return 4294967294ULL;
                }
            }
            if (truth(U(truth(U(v_ch < 32ULL)) && truth(U(v_ch != 9ULL)) && truth(U(v_ch != 10ULL)) && truth(U(v_ch != 13ULL))))) {
                return 4294967295ULL;
            }
            if (truth(U(truth(U(v_ch == 13ULL)) && truth(U((v_at + 1ULL) < p_length(v_s))) && truth(U(p_byte((v_at + 1ULL), v_s) != 10ULL))))) {
                return 4294967295ULL;
            }
            if (truth(U(v_ch >= 128ULL))) {
                v_extra = 0ULL;
                v_low = 128ULL;
                v_high = 191ULL;
                if (truth(U(truth(U(v_ch >= 194ULL)) && truth(U(v_ch <= 223ULL))))) {
                    v_extra = 1ULL;
                }
                if (truth(U(truth(U(v_ch >= 224ULL)) && truth(U(v_ch <= 239ULL))))) {
                    v_extra = 2ULL;
                    if (truth(U(v_ch == 224ULL))) {
                        v_low = 160ULL;
                    }
                    if (truth(U(v_ch == 237ULL))) {
                        v_high = 159ULL;
                    }
                }
                if (truth(U(truth(U(v_ch >= 240ULL)) && truth(U(v_ch <= 244ULL))))) {
                    v_extra = 3ULL;
                    if (truth(U(v_ch == 240ULL))) {
                        v_low = 144ULL;
                    }
                    if (truth(U(v_ch == 244ULL))) {
                        v_high = 143ULL;
                    }
                }
                if (truth(U(truth(U(v_extra == 0ULL)) || truth(U((v_at + v_extra) >= p_length(v_s)))))) {
                    return 4294967295ULL;
                }
                if (truth(U(truth(U(p_byte((v_at + 1ULL), v_s) < v_low)) || truth(U(p_byte((v_at + 1ULL), v_s) > v_high))))) {
                    return 4294967295ULL;
                }
                if (truth(U(truth(U(v_ch == 239ULL)) && truth(U(p_byte((v_at + 1ULL), v_s) == 187ULL)) && truth(U(p_byte((v_at + 2ULL), v_s) == 191ULL))))) {
                    return 4294967295ULL;
                }
                v_i = 2ULL;
                while (truth(U(v_i <= v_extra))) {
                    if (truth(U(truth(U(p_byte((v_at + v_i), v_s) < 128ULL)) || truth(U(p_byte((v_at + v_i), v_s) > 191ULL))))) {
                        return 4294967295ULL;
                    }
                    v_i = (v_i + 1ULL);
                }
                v_width = (v_width + v_extra);
                if (truth(U(v_width > 16384ULL))) {
                    return 4294967294ULL;
                }
                v_at = (v_at + v_extra);
            }
            v_at = (v_at + 1ULL);
        }
    }
    return 0ULL;
}

U p_literal(U v_start, U v_end, Read v_s) {
    U v_at;
    if (truth(U(truth(U((v_end - v_start) == 4ULL)) && truth(U(p_matches(v_start, v_end, 4ULL, 1702195828ULL, 0ULL, 0ULL, v_s) == 1ULL))))) {
        return 1ULL;
    }
    if (truth(U(truth(U((v_end - v_start) == 5ULL)) && truth(U(p_matches(v_start, v_end, 5ULL, 435728179558ULL, 0ULL, 0ULL, v_s) == 1ULL))))) {
        return 1ULL;
    }
    if (truth(U(truth(U((v_end - v_start) == 4ULL)) && truth(U(p_matches(v_start, v_end, 4ULL, 1819047278ULL, 0ULL, 0ULL, v_s) == 1ULL))))) {
        return 1ULL;
    }
    v_at = v_start;
    if (truth(U(truth(U(v_at < v_end)) && truth(U(p_byte(v_at, v_s) == 45ULL))))) {
        v_at = (v_at + 1ULL);
    }
    if (truth(U(v_at == v_end))) {
        return 0ULL;
    }
    if (truth(U(truth(U(p_byte(v_at, v_s) == 48ULL)) && truth(U((v_at + 1ULL) != v_end))))) {
        return 0ULL;
    }
    while (truth(U(v_at < v_end))) {
        if (truth(U(truth(U(p_byte(v_at, v_s) < 48ULL)) || truth(U(p_byte(v_at, v_s) > 57ULL))))) {
            return 0ULL;
        }
        v_at = (v_at + 1ULL);
    }
    return 1ULL;
}

U p_name_end(U v_start, U v_end, Read v_s) {
    U v_at;
    U v_ch;
    if (truth(U(v_start >= v_end))) {
        return v_start;
    }
    v_ch = p_byte(v_start, v_s);
    if (truth(U(truth(U(v_ch != 95ULL)) && truth(U(((v_ch | 32ULL) - 97ULL) > 25ULL))))) {
        return v_start;
    }
    v_at = (v_start + 1ULL);
    while (truth(U(v_at < v_end))) {
        v_ch = p_byte(v_at, v_s);
        if (truth(U(truth(U(v_ch != 95ULL)) && truth(U(((v_ch | 32ULL) - 97ULL) > 25ULL)) && truth(U((v_ch - 48ULL) > 9ULL))))) {
            return v_at;
        }
        v_at = (v_at + 1ULL);
        if (truth(U((v_at - v_start) > 128ULL))) {
            return v_start;
        }
    }
    return v_at;
}

U p_initial(U v_ch) {
    if (truth(U(truth(U(v_ch == 95ULL)) || truth(U(truth(U(v_ch >= 65ULL)) && truth(U(v_ch <= 90ULL)))) || truth(U(truth(U(v_ch >= 97ULL)) && truth(U(v_ch <= 122ULL))))))) {
        return 1ULL;
    }
    return 0ULL;
}

U p_comment_end(U v_start, U v_end, Read v_s) {
    U v_ch;
    U v_escape;
    U v_quote;
    v_quote = 0ULL;
    v_escape = 0ULL;
    while (truth(U(v_start < v_end))) {
        v_ch = p_byte(v_start, v_s);
        if (truth(U(v_quote == 1ULL))) {
            if (truth(U(v_escape == 1ULL))) {
                v_escape = 0ULL;
            } else {
                if (truth(U(v_ch == 92ULL))) {
                    v_escape = 1ULL;
                } else {
                    if (truth(U(v_ch == 34ULL))) {
                        v_quote = 0ULL;
                    }
                }
            }
        } else {
            if (truth(U(v_ch == 35ULL))) {
                return v_start;
            }
            if (truth(U(v_ch == 34ULL))) {
                v_quote = 1ULL;
            }
        }
        v_start = (v_start + 1ULL);
    }
    return v_end;
}

U p_equal(U v_start, U v_end, U v_other, U v_stop, Read v_s) {
    if (truth(U((v_end - v_start) != (v_stop - v_other)))) {
        return 0ULL;
    }
    while (truth(U(v_start < v_end))) {
        if (truth(U(p_byte(v_start, v_s) != p_byte(v_other, v_s)))) {
            return 0ULL;
        }
        v_start = (v_start + 1ULL);
        v_other = (v_other + 1ULL);
    }
    return 1ULL;
}

U p_matches(U v_start, U v_end, U v_n, U v_a, U v_b, U v_c, Read v_s) {
    U v_i;
    U v_shift;
    U v_word;
    if (truth(U(truth(U(v_start > v_end)) || truth(U((v_end - v_start) < v_n))))) {
        return 0ULL;
    }
    v_i = 0ULL;
    while (truth(U(v_i < v_n))) {
        v_word = v_a;
        v_shift = (v_i * 8ULL);
        if (truth(U(v_i >= 8ULL))) {
            v_word = v_b;
            v_shift = ((v_i - 8ULL) * 8ULL);
        }
        if (truth(U(v_i >= 16ULL))) {
            v_word = v_c;
            v_shift = ((v_i - 16ULL) * 8ULL);
        }
        if (truth(U(p_byte((v_start + v_i), v_s) != (shr(v_word, v_shift) & 255ULL)))) {
            return 0ULL;
        }
        v_i = (v_i + 1ULL);
    }
    return 1ULL;
}

U p_emit(U v_n, U v_a, U v_b, U v_c, U v_d, U v_e, U v_f, Mut v_o, Mut v_w) {
    U v_i;
    U v_shift;
    U v_word;
    v_i = 0ULL;
    while (truth(U(v_i < v_n))) {
        v_word = v_a;
        v_shift = (v_i * 8ULL);
        if (truth(U(v_i >= 8ULL))) {
            v_word = v_b;
            v_shift = ((v_i - 8ULL) * 8ULL);
        }
        if (truth(U(v_i >= 16ULL))) {
            v_word = v_c;
            v_shift = ((v_i - 16ULL) * 8ULL);
        }
        if (truth(U(v_i >= 24ULL))) {
            v_word = v_d;
            v_shift = ((v_i - 24ULL) * 8ULL);
        }
        if (truth(U(v_i >= 32ULL))) {
            v_word = v_e;
            v_shift = ((v_i - 32ULL) * 8ULL);
        }
        if (truth(U(v_i >= 40ULL))) {
            v_word = v_f;
            v_shift = ((v_i - 40ULL) * 8ULL);
        }
        p_append((shr(v_word, v_shift) & 255ULL), v_o, v_w);
        v_i = (v_i + 1ULL);
    }
    return 0ULL;
}

U p_json_preflight(U v_start, U v_end, U v_maximum, U v_maximum_depth, Read v_s, Mut v_w) {
    U v_ch;
    U v_clear;
    U v_closing;
    U v_depth;
    U v_done;
    U v_index;
    U v_key_bound;
    U v_kind;
    U v_nodes;
    U v_result;
    U v_slot;
    U v_slots;
    U v_state;
    U v_want_value;
    if (truth(U(truth(U(v_end > 8388608ULL)) || truth(U((p_length(v_w) - 4096ULL) < 128ULL))))) {
        return 3ULL;
    }
    p_store_word((32ULL + 4096ULL), 0ULL, v_w);
    if (truth(U(truth(U(v_maximum < 1ULL)) || truth(U(v_maximum > 1048576ULL)) || truth(U(v_maximum_depth > 128ULL))))) {
        return 3ULL;
    }
    if (truth(U((p_length(v_w) - 4096ULL) < (128ULL + ((v_maximum_depth + 1ULL) * 32ULL))))) {
        return 3ULL;
    }
    v_key_bound = p_choose(U(v_maximum < (shr((v_end - v_start), 2ULL) + 1ULL)), v_maximum, (shr((v_end - v_start), 2ULL) + 1ULL));
    v_slots = 2ULL;
    while (truth(U(v_slots < (v_key_bound * 2ULL)))) {
        v_slots = (v_slots * 2ULL);
    }
    if (truth(U((p_length(v_w) - 8192ULL) < (v_slots * 8ULL)))) {
        return 3ULL;
    }
    v_clear = 0ULL;
    while (truth(U(v_clear < (v_slots * 8ULL)))) {
        p_store_word((v_clear + 8192ULL), 0ULL, v_w);
        v_clear = (v_clear + 8ULL);
    }
    p_store_word((0ULL + 4096ULL), v_start, v_w);
    v_nodes = 0ULL;
    v_depth = 0ULL;
    v_want_value = 1ULL;
    v_done = 0ULL;
    while (truth(1ULL)) {
        v_index = p_json_whitespace(p_load_word((0ULL + 4096ULL), v_w), v_end, v_s);
        p_store_word((0ULL + 4096ULL), v_index, v_w);
        if (truth(v_done)) {
            if (truth(U(v_index == v_end))) {
                return 0ULL;
            }
            p_store_word((32ULL + 4096ULL), 12ULL, v_w);
            return 1ULL;
        }
        if (truth(v_want_value)) {
            if (truth(U(v_index >= v_end))) {
                p_store_word((32ULL + 4096ULL), 9ULL, v_w);
                return 1ULL;
            }
            v_nodes = (v_nodes + 1ULL);
            if (truth(U(truth(U(v_nodes > v_maximum)) || truth(U(v_depth > v_maximum_depth))))) {
                return 2ULL;
            }
            v_ch = p_byte(v_index, v_s);
            if (truth(U(truth(U(v_ch == 91ULL)) || truth(U(v_ch == 123ULL))))) {
                v_slot = (128ULL + (v_depth * 32ULL));
                p_store_word((v_slot + 4096ULL), p_choose(U(v_ch == 91ULL), 1ULL, 2ULL), v_w);
                p_store_word(((v_slot + 8ULL) + 4096ULL), 0ULL, v_w);
                p_store_word(((v_slot + 16ULL) + 4096ULL), (v_index + 1ULL), v_w);
                v_depth = (v_depth + 1ULL);
                p_store_word((0ULL + 4096ULL), (v_index + 1ULL), v_w);
            } else {
                if (truth(U(v_ch == 34ULL))) {
                    v_result = p_json_string_token(v_end, v_s, v_w);
                    if (truth(U(v_result != 0ULL))) {
                        return 1ULL;
                    }
                } else {
                    v_result = p_json_atom(v_index, v_end, v_s);
                    if (truth(U(v_result == 4294967295ULL))) {
                        p_store_word((32ULL + 4096ULL), 10ULL, v_w);
                        return 1ULL;
                    }
                    p_store_word((0ULL + 4096ULL), v_result, v_w);
                }
                if (truth(U(v_depth == 0ULL))) {
                    v_done = 1ULL;
                } else {
                    p_store_word((((128ULL + ((v_depth - 1ULL) * 32ULL)) + 8ULL) + 4096ULL), 5ULL, v_w);
                }
            }
            v_want_value = 0ULL;
        } else {
            if (truth(U(v_depth == 0ULL))) {
                p_store_word((32ULL + 4096ULL), 13ULL, v_w);
                return 1ULL;
            }
            v_slot = (128ULL + ((v_depth - 1ULL) * 32ULL));
            v_kind = p_load_word((v_slot + 4096ULL), v_w);
            v_state = p_load_word(((v_slot + 8ULL) + 4096ULL), v_w);
            v_ch = 256ULL;
            if (truth(U(v_index < v_end))) {
                v_ch = p_byte(v_index, v_s);
            }
            v_closing = 0ULL;
            if (truth(U(v_kind == 1ULL))) {
                if (truth(U(truth(U(v_state == 0ULL)) || truth(U(v_state == 1ULL))))) {
                    if (truth(U(truth(U(v_state == 0ULL)) && truth(U(v_ch == 93ULL))))) {
                        v_closing = 1ULL;
                    } else {
                        p_store_word(((v_slot + 8ULL) + 4096ULL), 4ULL, v_w);
                        v_want_value = 1ULL;
                    }
                } else {
                    if (truth(U(v_state != 5ULL))) {
                        p_store_word((32ULL + 4096ULL), 15ULL, v_w);
                        return 1ULL;
                    }
                    if (truth(U(v_ch == 44ULL))) {
                        p_store_word((0ULL + 4096ULL), (v_index + 1ULL), v_w);
                        p_store_word(((v_slot + 8ULL) + 4096ULL), 1ULL, v_w);
                    } else {
                        if (truth(U(v_ch == 93ULL))) {
                            v_closing = 1ULL;
                        } else {
                            p_store_word((32ULL + 4096ULL), 14ULL, v_w);
                            return 1ULL;
                        }
                    }
                }
            } else {
                if (truth(U(truth(U(v_state == 0ULL)) || truth(U(v_state == 1ULL))))) {
                    if (truth(U(truth(U(v_state == 0ULL)) && truth(U(v_ch == 125ULL))))) {
                        v_closing = 1ULL;
                    } else {
                        if (truth(U(v_ch != 34ULL))) {
                            p_store_word((32ULL + 4096ULL), 16ULL, v_w);
                            return 1ULL;
                        }
                        v_result = p_json_string_token(v_end, v_s, v_w);
                        if (truth(U(v_result != 0ULL))) {
                            return 1ULL;
                        }
                        v_result = p_json_insert_key(v_slots, p_load_word(((v_slot + 16ULL) + 4096ULL), v_w), (v_index + 1ULL), v_end, v_s, v_w);
                        if (truth(U(v_result != 0ULL))) {
                            return v_result;
                        }
                        p_store_word(((v_slot + 8ULL) + 4096ULL), 2ULL, v_w);
                    }
                } else {
                    if (truth(U(v_state == 2ULL))) {
                        if (truth(U(v_ch != 58ULL))) {
                            p_store_word((32ULL + 4096ULL), 17ULL, v_w);
                            return 1ULL;
                        }
                        p_store_word((0ULL + 4096ULL), (v_index + 1ULL), v_w);
                        p_store_word(((v_slot + 8ULL) + 4096ULL), 3ULL, v_w);
                    } else {
                        if (truth(U(v_state == 3ULL))) {
                            p_store_word(((v_slot + 8ULL) + 4096ULL), 4ULL, v_w);
                            v_want_value = 1ULL;
                        } else {
                            if (truth(U(v_state != 5ULL))) {
                                p_store_word((32ULL + 4096ULL), 19ULL, v_w);
                                return 1ULL;
                            }
                            if (truth(U(v_ch == 44ULL))) {
                                p_store_word((0ULL + 4096ULL), (v_index + 1ULL), v_w);
                                p_store_word(((v_slot + 8ULL) + 4096ULL), 1ULL, v_w);
                            } else {
                                if (truth(U(v_ch == 125ULL))) {
                                    v_closing = 1ULL;
                                } else {
                                    p_store_word((32ULL + 4096ULL), 18ULL, v_w);
                                    return 1ULL;
                                }
                            }
                        }
                    }
                }
            }
            if (truth(v_closing)) {
                p_store_word((0ULL + 4096ULL), (v_index + 1ULL), v_w);
                v_depth = (v_depth - 1ULL);
                if (truth(U(v_depth == 0ULL))) {
                    v_done = 1ULL;
                } else {
                    p_store_word((((128ULL + ((v_depth - 1ULL) * 32ULL)) + 8ULL) + 4096ULL), 5ULL, v_w);
                }
            }
        }
    }
    p_store_word((32ULL + 4096ULL), 13ULL, v_w);
    return 1ULL;
}

U p_json_whitespace(U v_index, U v_end, Read v_s) {
    U v_ch;
    U v_going;
    v_going = 1ULL;
    while (truth(U(truth(v_going) && truth(U(v_index < v_end))))) {
        v_ch = p_byte(v_index, v_s);
        if (truth(U(truth(U(v_ch == 32ULL)) || truth(U(v_ch == 9ULL)) || truth(U(v_ch == 10ULL)) || truth(U(v_ch == 13ULL))))) {
            v_index = (v_index + 1ULL);
        } else {
            v_going = 0ULL;
        }
    }
    return v_index;
}

U p_json_atom(U v_index, U v_end, Read v_s) {
    U v_ch;
    U v_going;
    U v_size;
    v_size = v_end;
    if (truth(U((v_size - v_index) >= 4ULL))) {
        if (truth(U(truth(U(p_byte(v_index, v_s) == 116ULL)) && truth(U(p_byte((v_index + 1ULL), v_s) == 114ULL)) && truth(U(p_byte((v_index + 2ULL), v_s) == 117ULL)) && truth(U(p_byte((v_index + 3ULL), v_s) == 101ULL))))) {
            return (v_index + 4ULL);
        }
        if (truth(U(truth(U(p_byte(v_index, v_s) == 110ULL)) && truth(U(p_byte((v_index + 1ULL), v_s) == 117ULL)) && truth(U(p_byte((v_index + 2ULL), v_s) == 108ULL)) && truth(U(p_byte((v_index + 3ULL), v_s) == 108ULL))))) {
            return (v_index + 4ULL);
        }
    }
    if (truth(U((v_size - v_index) >= 5ULL))) {
        if (truth(U(truth(U(p_byte(v_index, v_s) == 102ULL)) && truth(U(p_byte((v_index + 1ULL), v_s) == 97ULL)) && truth(U(p_byte((v_index + 2ULL), v_s) == 108ULL)) && truth(U(p_byte((v_index + 3ULL), v_s) == 115ULL)) && truth(U(p_byte((v_index + 4ULL), v_s) == 101ULL))))) {
            return (v_index + 5ULL);
        }
    }
    if (truth(U(p_byte(v_index, v_s) == 45ULL))) {
        v_index = (v_index + 1ULL);
    }
    if (truth(U(v_index >= v_size))) {
        return 4294967295ULL;
    }
    v_ch = p_byte(v_index, v_s);
    if (truth(U(truth(U(v_ch < 48ULL)) || truth(U(v_ch > 57ULL))))) {
        return 4294967295ULL;
    }
    if (truth(U(v_ch == 48ULL))) {
        return (v_index + 1ULL);
    }
    v_going = 1ULL;
    while (truth(U(truth(v_going) && truth(U(v_index < v_size))))) {
        v_ch = p_byte(v_index, v_s);
        if (truth(U(truth(U(v_ch >= 48ULL)) && truth(U(v_ch <= 57ULL))))) {
            v_index = (v_index + 1ULL);
        } else {
            v_going = 0ULL;
        }
    }
    return v_index;
}

U p_json_string_token(U v_end, Read v_s, Mut v_w) {
    U v_cp;
    U v_going;
    U v_hash;
    U v_index;
    U v_unit;
    v_index = (p_load_word((0ULL + 4096ULL), v_w) + 1ULL);
    v_hash = 14695981039346656037ULL;
    v_going = 1ULL;
    while (truth(v_going)) {
        v_unit = p_json_decoded(v_index, v_end, v_s);
        v_cp = (v_unit & 4294967295ULL);
        if (truth(U(v_cp == 1114113ULL))) {
            p_store_word((32ULL + 4096ULL), shr(v_unit, 32ULL), v_w);
            return 1ULL;
        }
        v_index = shr(v_unit, 32ULL);
        if (truth(U(v_cp == 1114112ULL))) {
            v_going = 0ULL;
        } else {
            v_hash = ((v_hash ^ v_cp) * 1099511628211ULL);
        }
    }
    p_store_word((0ULL + 4096ULL), v_index, v_w);
    p_store_word((40ULL + 4096ULL), v_hash, v_w);
    return 0ULL;
}

U p_json_insert_key(U v_slots, U v_scope, U v_start, U v_end, Read v_s, Mut v_w) {
    U v_item;
    U v_probes;
    U v_slot;
    v_slot = ((p_load_word((40ULL + 4096ULL), v_w) ^ (v_scope * 1099511628211ULL)) & (v_slots - 1ULL));
    v_probes = 0ULL;
    while (truth(U(v_probes < v_slots))) {
        v_item = p_load_word(((v_slot * 8ULL) + 8192ULL), v_w);
        if (truth(U(v_item == 0ULL))) {
            p_store_word(((v_slot * 8ULL) + 8192ULL), (shl(v_scope, 32ULL) | v_start), v_w);
            return 0ULL;
        }
        if (truth(U(shr(v_item, 32ULL) == v_scope))) {
            if (truth(U(p_json_same_key((v_item & 4294967295ULL), v_start, v_end, v_s) == 1ULL))) {
                return 4ULL;
            }
        }
        v_slot = ((v_slot + 1ULL) & (v_slots - 1ULL));
        v_probes = (v_probes + 1ULL);
    }
    return 3ULL;
}

U p_json_same_key(U v_left, U v_right, U v_end, Read v_s) {
    U v_cp;
    U v_going;
    U v_l;
    U v_r;
    v_going = 1ULL;
    while (truth(v_going)) {
        v_l = p_json_decoded(v_left, v_end, v_s);
        v_r = p_json_decoded(v_right, v_end, v_s);
        v_cp = (v_l & 4294967295ULL);
        if (truth(U(v_cp != (v_r & 4294967295ULL)))) {
            return 0ULL;
        }
        if (truth(U(v_cp == 1114112ULL))) {
            return 1ULL;
        }
        if (truth(U(v_cp == 1114113ULL))) {
            return 0ULL;
        }
        v_left = shr(v_l, 32ULL);
        v_right = shr(v_r, 32ULL);
    }
    return 0ULL;
}

U p_json_hex4(U v_index, U v_end, Read v_s) {
    U v_ch;
    U v_count;
    U v_digit;
    U v_value;
    if (truth(U((v_index + 4ULL) > v_end))) {
        return 4294967295ULL;
    }
    v_count = 0ULL;
    v_value = 0ULL;
    while (truth(U(v_count < 4ULL))) {
        v_ch = p_byte((v_index + v_count), v_s);
        v_digit = 16ULL;
        if (truth(U(truth(U(v_ch >= 48ULL)) && truth(U(v_ch <= 57ULL))))) {
            v_digit = (v_ch - 48ULL);
        }
        if (truth(U(truth(U(v_ch >= 65ULL)) && truth(U(v_ch <= 70ULL))))) {
            v_digit = (v_ch - 55ULL);
        }
        if (truth(U(truth(U(v_ch >= 97ULL)) && truth(U(v_ch <= 102ULL))))) {
            v_digit = (v_ch - 87ULL);
        }
        if (truth(U(v_digit == 16ULL))) {
            return 4294967295ULL;
        }
        v_value = ((v_value * 16ULL) + v_digit);
        v_count = (v_count + 1ULL);
    }
    return v_value;
}

U p_json_decoded(U v_index, U v_end, Read v_s) {
    U v_ch;
    U v_characters;
    U v_count;
    U v_cp;
    U v_cursor;
    U v_esc;
    U v_low;
    U v_minimum;
    U v_needed;
    U v_size;
    U v_unit;
    v_size = v_end;
    if (truth(U(v_index >= v_size))) {
        return (shl(8ULL, 32ULL) | 1114113ULL);
    }
    v_ch = p_byte(v_index, v_s);
    v_index = (v_index + 1ULL);
    if (truth(U(v_ch == 34ULL))) {
        return (shl(v_index, 32ULL) | 1114112ULL);
    }
    if (truth(U(v_ch < 32ULL))) {
        return (shl(2ULL, 32ULL) | 1114113ULL);
    }
    if (truth(U(v_ch == 92ULL))) {
        if (truth(U(v_index >= v_size))) {
            return (shl(3ULL, 32ULL) | 1114113ULL);
        }
        v_esc = p_byte(v_index, v_s);
        v_index = (v_index + 1ULL);
        if (truth(U(truth(U(v_esc == 34ULL)) || truth(U(v_esc == 92ULL)) || truth(U(v_esc == 47ULL))))) {
            return (shl(v_index, 32ULL) | v_esc);
        }
        if (truth(U(v_esc == 98ULL))) {
            return (shl(v_index, 32ULL) | 8ULL);
        }
        if (truth(U(v_esc == 102ULL))) {
            return (shl(v_index, 32ULL) | 12ULL);
        }
        if (truth(U(v_esc == 110ULL))) {
            return (shl(v_index, 32ULL) | 10ULL);
        }
        if (truth(U(v_esc == 114ULL))) {
            return (shl(v_index, 32ULL) | 13ULL);
        }
        if (truth(U(v_esc == 116ULL))) {
            return (shl(v_index, 32ULL) | 9ULL);
        }
        if (truth(U(truth(U(v_esc != 117ULL)) || truth(U((v_index + 4ULL) > v_size))))) {
            return (shl(4ULL, 32ULL) | 1114113ULL);
        }
        v_cursor = v_index;
        v_characters = 0ULL;
        while (truth(U(truth(U(v_cursor < v_size)) && truth(U(v_characters < 4ULL))))) {
            v_unit = p_byte(v_cursor, v_s);
            if (truth(U(truth(U(v_unit < 128ULL)) || truth(U(v_unit >= 192ULL))))) {
                v_characters = (v_characters + 1ULL);
            }
            v_cursor = (v_cursor + 1ULL);
        }
        if (truth(U(v_characters < 4ULL))) {
            return (shl(4ULL, 32ULL) | 1114113ULL);
        }
        v_cp = p_json_hex4(v_index, v_end, v_s);
        if (truth(U(v_cp == 4294967295ULL))) {
            return (shl(5ULL, 32ULL) | 1114113ULL);
        }
        v_index = (v_index + 4ULL);
        if (truth(U(truth(U(v_cp >= 55296ULL)) && truth(U(v_cp <= 56319ULL))))) {
            if (truth(U((v_index + 6ULL) > v_size))) {
                return (shl(6ULL, 32ULL) | 1114113ULL);
            }
            if (truth(U(truth(U(p_byte(v_index, v_s) != 92ULL)) || truth(U(p_byte((v_index + 1ULL), v_s) != 117ULL))))) {
                return (shl(6ULL, 32ULL) | 1114113ULL);
            }
            v_low = p_json_hex4((v_index + 2ULL), v_end, v_s);
            if (truth(U(truth(U(v_low < 56320ULL)) || truth(U(v_low > 57343ULL))))) {
                return (shl(6ULL, 32ULL) | 1114113ULL);
            }
            v_cp = (((65536ULL + ((v_cp - 55296ULL) * 1024ULL)) + v_low) - 56320ULL);
            v_index = (v_index + 6ULL);
        } else {
            if (truth(U(truth(U(v_cp >= 56320ULL)) && truth(U(v_cp <= 57343ULL))))) {
                return (shl(7ULL, 32ULL) | 1114113ULL);
            }
        }
        return (shl(v_index, 32ULL) | v_cp);
    }
    if (truth(U(v_ch < 128ULL))) {
        return (shl(v_index, 32ULL) | v_ch);
    }
    v_needed = 0ULL;
    v_minimum = 0ULL;
    v_cp = 0ULL;
    if (truth(U(truth(U(v_ch >= 194ULL)) && truth(U(v_ch <= 223ULL))))) {
        v_needed = 1ULL;
        v_minimum = 128ULL;
        v_cp = (v_ch & 31ULL);
    }
    if (truth(U(truth(U(v_ch >= 224ULL)) && truth(U(v_ch <= 239ULL))))) {
        v_needed = 2ULL;
        v_minimum = 2048ULL;
        v_cp = (v_ch & 15ULL);
    }
    if (truth(U(truth(U(v_ch >= 240ULL)) && truth(U(v_ch <= 244ULL))))) {
        v_needed = 3ULL;
        v_minimum = 65536ULL;
        v_cp = (v_ch & 7ULL);
    }
    if (truth(U(truth(U(v_needed == 0ULL)) || truth(U((v_index + v_needed) > v_size))))) {
        return (shl(20ULL, 32ULL) | 1114113ULL);
    }
    v_count = 0ULL;
    while (truth(U(v_count < v_needed))) {
        v_ch = p_byte(v_index, v_s);
        if (truth(U(truth(U(v_ch < 128ULL)) || truth(U(v_ch > 191ULL))))) {
            return (shl(20ULL, 32ULL) | 1114113ULL);
        }
        v_cp = ((v_cp * 64ULL) + (v_ch & 63ULL));
        v_index = (v_index + 1ULL);
        v_count = (v_count + 1ULL);
    }
    if (truth(U(truth(U(v_cp < v_minimum)) || truth(U(v_cp > 1114111ULL))))) {
        return (shl(20ULL, 32ULL) | 1114113ULL);
    }
    if (truth(U(truth(U(v_cp >= 55296ULL)) && truth(U(v_cp <= 57343ULL))))) {
        return (shl(20ULL, 32ULL) | 1114113ULL);
    }
    return (shl(v_index, 32ULL) | v_cp);
}

U p_literal_0(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388592ULL)) || truth(U((v_at + 16ULL) > p_length(v_o)))))) {
        return p_emit(16ULL, 7598807797348049452ULL, 9033476732819304047ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store_word((v_at + 0ULL), 7598807797348049452ULL, v_o);
    p_store_word((v_at + 8ULL), 9033476732819304047ULL, v_o);
    p_store_word(0ULL, (v_at + 16ULL), v_w);
    return 0ULL;
}

U p_literal_1(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388606ULL)) || truth(U((v_at + 2ULL) > p_length(v_o)))))) {
        return p_emit(2ULL, 32093ULL, 0ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store((v_at + 0ULL), 93ULL, v_o);
    p_store((v_at + 1ULL), 125ULL, v_o);
    p_store_word(0ULL, (v_at + 2ULL), v_w);
    return 0ULL;
}

U p_literal_2(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388597ULL)) || truth(U((v_at + 11ULL) > p_length(v_o)))))) {
        return p_emit(11ULL, 8390891584591569452ULL, 3809907ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store_word((v_at + 0ULL), 8390891584591569452ULL, v_o);
    p_store_word((v_at + 3ULL), 4189037547381289080ULL, v_o);
    p_store_word(0ULL, (v_at + 11ULL), v_w);
    return 0ULL;
}

U p_literal_3(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388597ULL)) || truth(U((v_at + 11ULL) > p_length(v_o)))))) {
        return p_emit(11ULL, 7020378893159965307ULL, 2243106ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store_word((v_at + 0ULL), 7020378893159965307ULL, v_o);
    p_store_word((v_at + 3ULL), 2466321547781302371ULL, v_o);
    p_store_word(0ULL, (v_at + 11ULL), v_w);
    return 0ULL;
}

U p_literal_4(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388596ULL)) || truth(U((v_at + 12ULL) > p_length(v_o)))))) {
        return p_emit(12ULL, 7815263158106467362ULL, 574235237ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store_word((v_at + 0ULL), 7815263158106467362ULL, v_o);
    p_store_word((v_at + 4ULL), 2466321564945441903ULL, v_o);
    p_store_word(0ULL, (v_at + 12ULL), v_w);
    return 0ULL;
}

U p_literal_5(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388594ULL)) || truth(U((v_at + 14ULL) > p_length(v_o)))))) {
        return p_emit(14ULL, 7598807797348049452ULL, 100305244221039ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store_word((v_at + 0ULL), 7598807797348049452ULL, v_o);
    p_store_word((v_at + 6ULL), 6573604485270038900ULL, v_o);
    p_store_word(0ULL, (v_at + 14ULL), v_w);
    return 0ULL;
}

U p_literal_6(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388599ULL)) || truth(U((v_at + 9ULL) > p_length(v_o)))))) {
        return p_emit(9ULL, 4189022123868430971ULL, 34ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store_word((v_at + 0ULL), 4189022123868430971ULL, v_o);
    p_store_word((v_at + 1ULL), 2466321564960910882ULL, v_o);
    p_store_word(0ULL, (v_at + 9ULL), v_w);
    return 0ULL;
}

U p_literal_7(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388597ULL)) || truth(U((v_at + 11ULL) > p_length(v_o)))))) {
        return p_emit(11ULL, 7881706585693760546ULL, 3809907ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store_word((v_at + 0ULL), 7881706585693760546ULL, v_o);
    p_store_word((v_at + 3ULL), 4189037517031498096ULL, v_o);
    p_store_word(0ULL, (v_at + 11ULL), v_w);
    return 0ULL;
}

U p_literal_8(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388597ULL)) || truth(U((v_at + 11ULL) > p_length(v_o)))))) {
        return p_emit(11ULL, 7958552634295722540ULL, 3809907ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store_word((v_at + 0ULL), 7958552634295722540ULL, v_o);
    p_store_word((v_at + 3ULL), 4189037521611879525ULL, v_o);
    p_store_word(0ULL, (v_at + 11ULL), v_w);
    return 0ULL;
}

U p_literal_9(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388597ULL)) || truth(U((v_at + 11ULL) > p_length(v_o)))))) {
        return p_emit(11ULL, 8386658421572969004ULL, 3809907ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store_word((v_at + 0ULL), 8386658421572969004ULL, v_o);
    p_store_word((v_at + 3ULL), 4189037547128972902ULL, v_o);
    p_store_word(0ULL, (v_at + 11ULL), v_w);
    return 0ULL;
}

U p_literal_10(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388598ULL)) || truth(U((v_at + 10ULL) > p_length(v_o)))))) {
        return p_emit(10ULL, 2484142513865433644ULL, 8762ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store_word((v_at + 0ULL), 2484142513865433644ULL, v_o);
    p_store_word((v_at + 2ULL), 2466321650945388133ULL, v_o);
    p_store_word(0ULL, (v_at + 10ULL), v_w);
    return 0ULL;
}

U p_literal_11(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388592ULL)) || truth(U((v_at + 16ULL) > p_length(v_o)))))) {
        return p_emit(16ULL, 7958552634295722540ULL, 4189037521326271583ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store_word((v_at + 0ULL), 7958552634295722540ULL, v_o);
    p_store_word((v_at + 8ULL), 4189037521326271583ULL, v_o);
    p_store_word(0ULL, (v_at + 16ULL), v_w);
    return 0ULL;
}

U p_literal_12(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388597ULL)) || truth(U((v_at + 11ULL) > p_length(v_o)))))) {
        return p_emit(11ULL, 8316850467080643116ULL, 5978658ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store_word((v_at + 0ULL), 8316850467080643116ULL, v_o);
    p_store_word((v_at + 3ULL), 6573604485218922348ULL, v_o);
    p_store_word(0ULL, (v_at + 11ULL), v_w);
    return 0ULL;
}

U p_literal_13(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388601ULL)) || truth(U((v_at + 7ULL) > p_length(v_o)))))) {
        return p_emit(7ULL, 9634068596073083ULL, 0ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store((v_at + 0ULL), 123ULL, v_o);
    p_store((v_at + 1ULL), 34ULL, v_o);
    p_store((v_at + 2ULL), 105ULL, v_o);
    p_store((v_at + 3ULL), 100ULL, v_o);
    p_store((v_at + 4ULL), 34ULL, v_o);
    p_store((v_at + 5ULL), 58ULL, v_o);
    p_store((v_at + 6ULL), 34ULL, v_o);
    p_store_word(0ULL, (v_at + 7ULL), v_w);
    return 0ULL;
}

U p_literal_14(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388600ULL)) || truth(U((v_at + 8ULL) > p_length(v_o)))))) {
        return p_emit(8ULL, 6573604485303575084ULL, 0ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store_word((v_at + 0ULL), 6573604485303575084ULL, v_o);
    p_store_word(0ULL, (v_at + 8ULL), v_w);
    return 0ULL;
}

U p_literal_15(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388578ULL)) || truth(U((v_at + 30ULL) > p_length(v_o)))))) {
        return p_emit(30ULL, 2480764749816671325ULL, 2466321612234980154ULL, 7022838241882826098ULL, 63919639328108ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store_word((v_at + 0ULL), 2480764749816671325ULL, v_o);
    p_store_word((v_at + 8ULL), 2466321612234980154ULL, v_o);
    p_store_word((v_at + 16ULL), 7022838241882826098ULL, v_o);
    p_store_word((v_at + 22ULL), 4189037483006910838ULL, v_o);
    p_store_word(0ULL, (v_at + 30ULL), v_w);
    return 0ULL;
}

U p_literal_16(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388606ULL)) || truth(U((v_at + 2ULL) > p_length(v_o)))))) {
        return p_emit(2ULL, 32125ULL, 0ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store((v_at + 0ULL), 125ULL, v_o);
    p_store((v_at + 1ULL), 125ULL, v_o);
    p_store_word(0ULL, (v_at + 2ULL), v_w);
    return 0ULL;
}

U p_literal_17(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388586ULL)) || truth(U((v_at + 22ULL) > p_length(v_o)))))) {
        return p_emit(22ULL, 2480764749816671325ULL, 2466321612234980154ULL, 48526426731882ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store_word((v_at + 0ULL), 2480764749816671325ULL, v_o);
    p_store_word((v_at + 8ULL), 2466321612234980154ULL, v_o);
    p_store_word((v_at + 14ULL), 3180227902300627514ULL, v_o);
    p_store_word(0ULL, (v_at + 22ULL), v_w);
    return 0ULL;
}

U p_literal_18(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388576ULL)) || truth(U((v_at + 32ULL) > p_length(v_o)))))) {
        return p_emit(32ULL, 2480764749816671325ULL, 2466321612234980154ULL, 3180219063139922530ULL, 2466321560683635490ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store_word((v_at + 0ULL), 2480764749816671325ULL, v_o);
    p_store_word((v_at + 8ULL), 2466321612234980154ULL, v_o);
    p_store_word((v_at + 16ULL), 3180219063139922530ULL, v_o);
    p_store_word((v_at + 24ULL), 2466321560683635490ULL, v_o);
    p_store_word(0ULL, (v_at + 32ULL), v_w);
    return 0ULL;
}

U p_literal_19(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388598ULL)) || truth(U((v_at + 10ULL) > p_length(v_o)))))) {
        return p_emit(10ULL, 2481031944027122722ULL, 31546ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store_word((v_at + 0ULL), 2481031944027122722ULL, v_o);
    p_store_word((v_at + 2ULL), 8879447472857445410ULL, v_o);
    p_store_word(0ULL, (v_at + 10ULL), v_w);
    return 0ULL;
}

U p_literal_20(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388598ULL)) || truth(U((v_at + 10ULL) > p_length(v_o)))))) {
        return p_emit(10ULL, 2478514079327726717ULL, 31546ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store_word((v_at + 0ULL), 2478514079327726717ULL, v_o);
    p_store_word((v_at + 2ULL), 8879447434437879074ULL, v_o);
    p_store_word(0ULL, (v_at + 10ULL), v_w);
    return 0ULL;
}

U p_literal_21(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388605ULL)) || truth(U((v_at + 3ULL) > p_length(v_o)))))) {
        return p_emit(3ULL, 8224125ULL, 0ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store((v_at + 0ULL), 125ULL, v_o);
    p_store((v_at + 1ULL), 125ULL, v_o);
    p_store((v_at + 2ULL), 125ULL, v_o);
    p_store_word(0ULL, (v_at + 3ULL), v_w);
    return 0ULL;
}

U p_literal_22(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388578ULL)) || truth(U((v_at + 30ULL) > p_length(v_o)))))) {
        return p_emit(30ULL, 2480764749816671325ULL, 2466321612234980154ULL, 7143320485388972660ULL, 37633080517743ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store_word((v_at + 0ULL), 2480764749816671325ULL, v_o);
    p_store_word((v_at + 8ULL), 2466321612234980154ULL, v_o);
    p_store_word((v_at + 16ULL), 7143320485388972660ULL, v_o);
    p_store_word((v_at + 22ULL), 2466321564810830626ULL, v_o);
    p_store_word(0ULL, (v_at + 30ULL), v_w);
    return 0ULL;
}

U p_literal_23(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388605ULL)) || truth(U((v_at + 3ULL) > p_length(v_o)))))) {
        return p_emit(3ULL, 8224034ULL, 0ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store((v_at + 0ULL), 34ULL, v_o);
    p_store((v_at + 1ULL), 125ULL, v_o);
    p_store((v_at + 2ULL), 125ULL, v_o);
    p_store_word(0ULL, (v_at + 3ULL), v_w);
    return 0ULL;
}

U p_literal_24(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388601ULL)) || truth(U((v_at + 7ULL) > p_length(v_o)))))) {
        return p_emit(7ULL, 16363432230986363ULL, 0ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store((v_at + 0ULL), 123ULL, v_o);
    p_store((v_at + 1ULL), 34ULL, v_o);
    p_store((v_at + 2ULL), 111ULL, v_o);
    p_store((v_at + 3ULL), 117ULL, v_o);
    p_store((v_at + 4ULL), 116ULL, v_o);
    p_store((v_at + 5ULL), 34ULL, v_o);
    p_store((v_at + 6ULL), 58ULL, v_o);
    p_store_word(0ULL, (v_at + 7ULL), v_w);
    return 0ULL;
}

U p_literal_25(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388606ULL)) || truth(U((v_at + 2ULL) > p_length(v_o)))))) {
        return p_emit(2ULL, 23899ULL, 0ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store((v_at + 0ULL), 91ULL, v_o);
    p_store((v_at + 1ULL), 93ULL, v_o);
    p_store_word(0ULL, (v_at + 2ULL), v_w);
    return 0ULL;
}

U p_literal_26(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388567ULL)) || truth(U((v_at + 41ULL) > p_length(v_o)))))) {
        return p_emit(41ULL, 7143335878552658476ULL, 6999205297381404271ULL, 3196811615747139442ULL, 4189037538825232674ULL, 2478516278289375867ULL, 58ULL, v_o, v_w);
    }
    p_store_word((v_at + 0ULL), 7143335878552658476ULL, v_o);
    p_store_word((v_at + 8ULL), 6999205297381404271ULL, v_o);
    p_store_word((v_at + 16ULL), 3196811615747139442ULL, v_o);
    p_store_word((v_at + 24ULL), 4189037538825232674ULL, v_o);
    p_store_word((v_at + 32ULL), 2478516278289375867ULL, v_o);
    p_store_word((v_at + 33ULL), 4189022158411888162ULL, v_o);
    p_store_word(0ULL, (v_at + 41ULL), v_w);
    return 0ULL;
}

U p_literal_27(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388588ULL)) || truth(U((v_at + 20ULL) > p_length(v_o)))))) {
        return p_emit(20ULL, 7143335878552658476ULL, 8241906366016154721ULL, 975336295ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store_word((v_at + 0ULL), 7143335878552658476ULL, v_o);
    p_store_word((v_at + 8ULL), 8241906366016154721ULL, v_o);
    p_store_word((v_at + 12ULL), 4189037491545776684ULL, v_o);
    p_store_word(0ULL, (v_at + 20ULL), v_w);
    return 0ULL;
}

U p_literal_28(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388586ULL)) || truth(U((v_at + 22ULL) > p_length(v_o)))))) {
        return p_emit(22ULL, 2482453664105570860ULL, 8386668381597760314ULL, 37633081110377ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store_word((v_at + 0ULL), 2482453664105570860ULL, v_o);
    p_store_word((v_at + 8ULL), 8386668381597760314ULL, v_o);
    p_store_word((v_at + 14ULL), 2466321603649696867ULL, v_o);
    p_store_word(0ULL, (v_at + 22ULL), v_w);
    return 0ULL;
}

U p_literal_29(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388601ULL)) || truth(U((v_at + 7ULL) > p_length(v_o)))))) {
        return p_emit(7ULL, 9634068797792812ULL, 0ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store((v_at + 0ULL), 44ULL, v_o);
    p_store((v_at + 1ULL), 34ULL, v_o);
    p_store((v_at + 2ULL), 111ULL, v_o);
    p_store((v_at + 3ULL), 112ULL, v_o);
    p_store((v_at + 4ULL), 34ULL, v_o);
    p_store((v_at + 5ULL), 58ULL, v_o);
    p_store((v_at + 6ULL), 34ULL, v_o);
    p_store_word(0ULL, (v_at + 7ULL), v_w);
    return 0ULL;
}

U p_literal_30(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388599ULL)) || truth(U((v_at + 9ULL) > p_length(v_o)))))) {
        return p_emit(9ULL, 2482441560564837410ULL, 58ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store_word((v_at + 0ULL), 2482441560564837410ULL, v_o);
    p_store_word((v_at + 1ULL), 4189037491545776684ULL, v_o);
    p_store_word(0ULL, (v_at + 9ULL), v_w);
    return 0ULL;
}

U p_literal_31(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388599ULL)) || truth(U((v_at + 9ULL) > p_length(v_o)))))) {
        return p_emit(9ULL, 2482453664105570860ULL, 58ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store_word((v_at + 0ULL), 2482453664105570860ULL, v_o);
    p_store_word((v_at + 1ULL), 4189037538825232674ULL, v_o);
    p_store_word(0ULL, (v_at + 9ULL), v_w);
    return 0ULL;
}

U p_literal_32(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388606ULL)) || truth(U((v_at + 2ULL) > p_length(v_o)))))) {
        return p_emit(2ULL, 32123ULL, 0ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store((v_at + 0ULL), 123ULL, v_o);
    p_store((v_at + 1ULL), 125ULL, v_o);
    p_store_word(0ULL, (v_at + 2ULL), v_w);
    return 0ULL;
}

U p_literal_33(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388598ULL)) || truth(U((v_at + 10ULL) > p_length(v_o)))))) {
        return p_emit(10ULL, 2482720789563012130ULL, 8762ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store_word((v_at + 0ULL), 2482720789563012130ULL, v_o);
    p_store_word((v_at + 2ULL), 2466321629251596897ULL, v_o);
    p_store_word(0ULL, (v_at + 10ULL), v_w);
    return 0ULL;
}

U p_literal_34(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388599ULL)) || truth(U((v_at + 9ULL) > p_length(v_o)))))) {
        return p_emit(9ULL, 4189022137156379180ULL, 34ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store_word((v_at + 0ULL), 4189022137156379180ULL, v_o);
    p_store_word((v_at + 1ULL), 2466321565012816930ULL, v_o);
    p_store_word(0ULL, (v_at + 9ULL), v_w);
    return 0ULL;
}

U p_literal_35(Mut v_o, Mut v_w) {
    U v_at;
    v_at = p_load_word(0ULL, v_w);
    if (truth(U(truth(U(v_at > 8388606ULL)) || truth(U((v_at + 2ULL) > p_length(v_o)))))) {
        return p_emit(2ULL, 32034ULL, 0ULL, 0ULL, 0ULL, 0ULL, 0ULL, v_o, v_w);
    }
    p_store((v_at + 0ULL), 34ULL, v_o);
    p_store((v_at + 1ULL), 125ULL, v_o);
    p_store_word(0ULL, (v_at + 2ULL), v_w);
    return 0ULL;
}

U p_compact(U v_start, U v_end, U v_typed, Read v_s, Mut v_o, Mut v_w) {
    U v_at;
    U v_bound;
    U v_count;
    U v_last;
    U v_length_name;
    U v_length_type;
    [[maybe_unused]] U v_mid;
    U v_out;
    U v_stop;
    [[maybe_unused]] U v_tail;
    U v_token;
    if (truth(U(truth(U(v_start > v_end)) || truth(U(v_end > p_length(v_s))) || truth(U(p_load_word(136ULL, v_w) == 1ULL))))) {
        return 0ULL;
    }
    if (truth(U(truth(U(v_start < v_end)) && truth(U(p_byte(v_start, v_s) == 32ULL))))) {
        v_start = (v_start + 1ULL);
    }
    if (truth(U(truth(U(v_start < v_end)) && truth(U(p_byte((v_end - 1ULL), v_s) == 32ULL))))) {
        v_end = (v_end - 1ULL);
    }
    v_out = p_load_word(0ULL, v_w);
    if (truth(U(v_out > 8388608ULL))) {
        return 0ULL;
    }
    v_bound = ((v_out + 2ULL) + (10ULL * (v_end - v_start)));
    if (truth(U(truth(U(v_bound > 8388608ULL)) || truth(U(v_bound > p_length(v_o)))))) {
        return 0ULL;
    }
    p_store(v_out, 91ULL, v_o);
    v_out = (v_out + 1ULL);
    v_at = v_start;
    v_count = 0ULL;
    while (truth(U(v_at < v_end))) {
        if (truth(U(v_count >= 256ULL))) {
            return 0ULL;
        }
        v_stop = p_indexed(v_at, v_end, v_s);
        if (truth(U(v_stop == v_at))) {
            return 0ULL;
        }
        v_last = v_stop;
        if (truth(U(v_typed == 1ULL))) {
            if (truth(U(truth(U(v_stop >= v_end)) || truth(U(p_byte(v_stop, v_s) != 58ULL))))) {
                return 0ULL;
            }
            v_last = 0ULL;
            v_tail = 0ULL;
            v_mid = 0ULL;
            if (truth(U((v_stop + 8ULL) <= p_length(v_s)))) {
                v_token = p_load_word(v_stop, v_s);
                if (truth(U((v_token & 4294967295ULL) == 875984186ULL))) {
                    v_last = (v_stop + 4ULL);
                    v_tail = 9016826812447210018ULL;
                    v_mid = 3762323328579298672ULL;
                } else {
                    if (truth(U((v_token & 72057594037927935ULL) == 28839513345584442ULL))) {
                        v_last = (v_stop + 7ULL);
                        v_tail = 9016882058298160493ULL;
                        v_mid = 8391733474446435696ULL;
                    } else {
                        if (truth(U((v_token & 18446744073709551615ULL) == 7382915347414086202ULL))) {
                            v_last = (v_stop + 8ULL);
                            v_tail = 9016882058297106789ULL;
                            v_mid = 7018141085656573296ULL;
                        } else {
                            if (truth(U((v_token & 1099511627775ULL) == 465726038586ULL))) {
                                v_last = (v_stop + 5ULL);
                                v_tail = 9016888629815026234ULL;
                                v_mid = 8029744559768626544ULL;
                            } else {
                                if (truth(U((v_token & 16777215ULL) == 3700026ULL))) {
                                    v_last = (v_stop + 3ULL);
                                    v_tail = 9016831479685718629ULL;
                                    v_mid = 2465849585850017136ULL;
                                } else {
                                    if (truth(U((v_token & 4294967295ULL) == 842233146ULL))) {
                                        v_last = (v_stop + 4ULL);
                                        v_tail = 9016824600539052578ULL;
                                        v_mid = 3617363715573310832ULL;
                                    } else {
                                        if (truth(U((v_token & 281474976710655ULL) == 111576429589818ULL))) {
                                            v_last = (v_stop + 6ULL);
                                            v_tail = 9016880980378744098ULL;
                                            v_mid = 7598545786168829296ULL;
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
            if (truth(U(truth(U(v_last == 0ULL)) || truth(U(v_last > v_end)) || truth(U(truth(U(v_last < v_end)) && truth(U(p_byte(v_last, v_s) != 44ULL))))))) {
                v_last = p_name_end((v_stop + 1ULL), v_end, v_s);
                v_tail = 0ULL;
            }
            if (truth(U(v_last == (v_stop + 1ULL)))) {
                return 0ULL;
            }
        }
        if (truth(U(truth(U(v_last < v_end)) && truth(U(truth(U(p_byte(v_last, v_s) != 44ULL)) || truth(U((v_last + 1ULL) == v_end))))))) {
            return 0ULL;
        }
        if (truth(U(v_count != 0ULL))) {
            p_store(v_out, 44ULL, v_o);
            v_out = (v_out + 1ULL);
        }
        if (truth(U(v_typed == 1ULL))) {
            p_store_word(v_out, 4189022123868430971ULL, v_o);
            v_out = (v_out + 8ULL);
        }
        p_store(v_out, 34ULL, v_o);
        v_length_name = (v_stop - v_at);
        p_transfer((v_out + 1ULL), v_at, v_length_name, v_o, v_s);
        v_out = ((v_out + 1ULL) + v_length_name);
        if (truth(U(v_typed == 1ULL))) {
            p_store_word(v_out, 2478510836879076386ULL, v_o);
            p_store((v_out + 8ULL), 58ULL, v_o);
            p_store((v_out + 9ULL), 34ULL, v_o);
            v_length_type = ((v_last - v_stop) - 1ULL);
            p_transfer((v_out + 10ULL), (v_stop + 1ULL), v_length_type, v_o, v_s);
            v_out = ((v_out + 10ULL) + v_length_type);
            p_store(v_out, 34ULL, v_o);
            p_store((v_out + 1ULL), 125ULL, v_o);
            v_out = (v_out + 2ULL);
        } else {
            p_store(v_out, 34ULL, v_o);
            v_out = (v_out + 1ULL);
        }
        v_at = (v_last + 1ULL);
        v_count = (v_count + 1ULL);
    }
    p_store(v_out, 93ULL, v_o);
    p_store_word(0ULL, (v_out + 1ULL), v_w);
    p_store_word(232ULL, (v_end - v_start), v_w);
    return 1ULL;
}

U p_attribute(U v_start, U v_end, Read v_s, Mut v_w) {
    U v_at;
    U v_ch;
    U v_first;
    U v_key;
    U v_scope;
    U v_slot;
    U v_slots;
    U v_value_hash;
    if (truth(U(truth(U((v_start + 11ULL) > v_end)) || truth(U(v_end > p_length(v_s))) || truth(U((v_end - v_start) > 31ULL)) || truth(U(p_byte((v_end - 1ULL), v_s) != 125ULL))))) {
        return 0ULL;
    }
    v_first = p_load_word(v_start, v_s);
    v_key = 0ULL;
    v_value_hash = 0ULL;
    if (truth(U(truth(U(v_first == 2478516278289375867ULL)) && truth(U(p_byte((v_start + 8ULL), v_s) == 58ULL))))) {
        if (truth(U(p_json_atom((v_start + 9ULL), (v_end - 1ULL), v_s) != (v_end - 1ULL)))) {
            return 0ULL;
        }
        if (truth(U(truth(U((v_end - v_start) == 12ULL)) && truth(U(p_byte((v_start + 9ULL), v_s) == 45ULL)) && truth(U(p_byte((v_start + 10ULL), v_s) == 48ULL))))) {
            return 0ULL;
        }
        v_key = 8999596768310594794ULL;
        v_value_hash = v_key;
    } else {
        v_at = v_start;
        if (truth(U(truth(U(v_first == 4189022085448540795ULL)) && truth(U(p_byte((v_start + 8ULL), v_s) == 34ULL))))) {
            v_key = 954177780379921842ULL;
            v_at = (v_start + 9ULL);
        } else {
            if (truth(U(truth(U((v_end - v_start) < 15ULL)) || truth(U(v_first != 7598807797348049531ULL)) || truth(U(p_load_word((v_start + 5ULL), v_s) != 2466321603649696867ULL))))) {
                return 0ULL;
            }
            v_key = 155458554138578825ULL;
            v_at = (v_start + 13ULL);
        }
        if (truth(U(p_byte((v_end - 2ULL), v_s) != 34ULL))) {
            return 0ULL;
        }
        v_value_hash = 14695981039346656037ULL;
        while (truth(U(v_at < (v_end - 2ULL)))) {
            v_ch = p_byte(v_at, v_s);
            if (truth(U(truth(U(v_ch < 32ULL)) || truth(U(v_ch > 126ULL)) || truth(U(v_ch == 34ULL)) || truth(U(v_ch == 92ULL))))) {
                return 0ULL;
            }
            v_value_hash = ((v_value_hash ^ v_ch) * 1099511628211ULL);
            v_at = (v_at + 1ULL);
        }
    }
    v_slots = p_choose(U((v_end - v_start) < 16ULL), 8ULL, 16ULL);
    v_scope = (v_start + 1ULL);
    v_slot = ((v_key ^ (v_scope * 1099511628211ULL)) & (v_slots - 1ULL));
    p_fill_range(8192ULL, (v_slots * 8ULL), 0ULL, v_w);
    p_store_word((8192ULL + (v_slot * 8ULL)), (shl(v_scope, 32ULL) | (v_start + 2ULL)), v_w);
    p_store_word(4096ULL, v_end, v_w);
    p_store_word(4128ULL, 0ULL, v_w);
    p_store_word(4136ULL, v_value_hash, v_w);
    p_store_word(4224ULL, 2ULL, v_w);
    p_store_word(4232ULL, 5ULL, v_w);
    p_store_word(4240ULL, v_scope, v_w);
    return 1ULL;
}

U p_regular(U v_start, U v_end, Read v_s, Mut v_o, Mut v_w) {
    U v_a;
    U v_b;
    U v_block_count;
    U v_bound;
    U v_c;
    U v_last;
    U v_op;
    U v_out;
    U v_rhs;
    U v_stop;
    U v_text;
    U v_width;
    if (truth(U(truth(U(p_load_word(136ULL, v_w) == 1ULL)) || truth(U(p_byte(v_start, v_s) != 118ULL))))) {
        return 0ULL;
    }
    if (truth(U(p_load_word(40ULL, v_w) >= 16384ULL))) {
        return 0ULL;
    }
    v_out = p_load_word(0ULL, v_w);
    v_bound = ((v_out + 96ULL) + (4ULL * (v_end - v_start)));
    if (truth(U(truth(U(v_bound > 8388608ULL)) || truth(U(v_bound > p_length(v_o)))))) {
        return 0ULL;
    }
    v_stop = p_digits_end(v_start, v_end, v_s);
    if (truth(U(truth(U(v_stop == v_start)) || truth(U(v_stop == v_end)) || truth(U(p_byte(v_stop, v_s) != 58ULL))))) {
        return 0ULL;
    }
    if (truth(U((v_stop + 26ULL) <= v_end))) {
        if (truth(U(truth(U(p_load_word(v_stop, v_s) == 7142776217533838650ULL)) && truth(U(p_load_word((v_stop + 7ULL), v_s) == 2317427963876765539ULL))))) {
            if (truth(U(p_attribute((v_stop + 15ULL), v_end, v_s, v_w) == 1ULL))) {
                if (truth(U(p_load_word(104ULL, v_w) != 0ULL))) {
                    p_store(v_out, 44ULL, v_o);
                    v_out = (v_out + 1ULL);
                }
                p_store_word((v_out + 0ULL), 6573604489682428539ULL, v_o);
                p_store_word((v_out + 8ULL), 4189022123868430971ULL, v_o);
                p_store_word((v_out + 9ULL), 2466321564960910882ULL, v_o);
                v_out = (v_out + 17ULL);
                p_transfer(v_out, v_start, (v_stop - v_start), v_o, v_s);
                v_out = ((v_out + v_stop) - v_start);
                p_store_word((v_out + 0ULL), 2478510836879076386ULL, v_o);
                p_store_word((v_out + 8ULL), 6736578225263419962ULL, v_o);
                p_store_word((v_out + 16ULL), 7143335878552658476ULL, v_o);
                p_store_word((v_out + 24ULL), 6999205297381404271ULL, v_o);
                p_store_word((v_out + 32ULL), 3196811615747139442ULL, v_o);
                p_store_word((v_out + 40ULL), 4189037538825232674ULL, v_o);
                v_out = (v_out + 48ULL);
                p_transfer(v_out, (v_stop + 15ULL), ((v_end - v_stop) - 15ULL), v_o, v_s);
                v_out = (((v_out + v_end) - v_stop) - 15ULL);
                p_store(v_out, 125ULL, v_o);
                p_store_word(0ULL, (v_out + 1ULL), v_w);
                p_store_word(232ULL, 0ULL, v_w);
                p_store_word(216ULL, ((v_end - v_start) + 3ULL), v_w);
                p_store_word(40ULL, (p_load_word(40ULL, v_w) + 1ULL), v_w);
                p_store_word(104ULL, (p_load_word(104ULL, v_w) + 1ULL), v_w);
                return 1ULL;
            }
        }
    }
    v_last = (v_stop + 1ULL);
    if (truth(U((v_stop + 8ULL) <= v_end))) {
        v_text = p_load_word(v_stop, v_s);
        if (truth(U((v_text & 1099511627775ULL) == 138314937658ULL))) {
            v_last = (v_stop + 4ULL);
        }
        if (truth(U((v_text & 281474976710655ULL) == 35650098127418ULL))) {
            v_last = (v_stop + 5ULL);
        }
        if (truth(U((v_text & 72057594037927935ULL) == 9118775684330810ULL))) {
            v_last = (v_stop + 6ULL);
        }
        if (truth(U((v_text & 4294967295ULL) == 540570938ULL))) {
            v_last = (v_stop + 3ULL);
        }
        if (truth(U((v_text & 1099511627775ULL) == 138281186618ULL))) {
            v_last = (v_stop + 4ULL);
        }
    }
    if (truth(U(v_last == (v_stop + 1ULL)))) {
        v_last = p_name_end((v_stop + 1ULL), v_end, v_s);
    }
    if (truth(U(truth(U(v_last == (v_stop + 1ULL))) || truth(U((v_last + 3ULL) >= v_end)) || truth(U(p_byte(v_last, v_s) != 32ULL)) || truth(U(p_byte((v_last + 1ULL), v_s) != 61ULL)) || truth(U(p_byte((v_last + 2ULL), v_s) != 32ULL))))) {
        return 0ULL;
    }
    v_rhs = (v_last + 3ULL);
    v_op = p_opcode_end(v_rhs, v_end, v_s);
    if (truth(U(truth(U(v_op == v_rhs)) || truth(U(v_op == v_end)) || truth(U(p_byte(v_op, v_s) != 40ULL))))) {
        return 0ULL;
    }
    v_a = (v_op + 1ULL);
    v_b = (v_op + 1ULL);
    v_c = (v_op + 1ULL);
    if (truth(U(truth(U((v_op + 1ULL) < v_end)) && truth(U(p_byte((v_op + 1ULL), v_s) != 41ULL))))) {
        v_a = p_digits_end((v_op + 1ULL), v_end, v_s);
        if (truth(U(v_a == (v_op + 1ULL)))) {
            return 0ULL;
        }
        v_b = v_a;
        v_c = v_a;
        if (truth(U(truth(U(v_a < v_end)) && truth(U(p_byte(v_a, v_s) == 44ULL))))) {
            v_b = p_digits_end((v_a + 1ULL), v_end, v_s);
            if (truth(U(v_b == (v_a + 1ULL)))) {
                return 0ULL;
            }
            v_c = v_b;
            if (truth(U(truth(U(v_b < v_end)) && truth(U(p_byte(v_b, v_s) == 44ULL))))) {
                v_c = p_digits_end((v_b + 1ULL), v_end, v_s);
                if (truth(U(v_c == (v_b + 1ULL)))) {
                    return 0ULL;
                }
            }
        }
    }
    if (truth(U(truth(U(v_c == v_end)) || truth(U(p_byte(v_c, v_s) != 41ULL))))) {
        return 0ULL;
    }
    v_width = (((((((8ULL + v_last) - v_start) + v_op) - v_rhs) + v_c) - v_op) - 1ULL);
    if (truth(U((v_c + 1ULL) != v_end))) {
        if (truth(U(truth(U((v_c + 2ULL) >= v_end)) || truth(U(p_byte((v_c + 1ULL), v_s) != 32ULL)) || truth(U(p_attribute((v_c + 2ULL), v_end, v_s, v_w) == 0ULL))))) {
            return 0ULL;
        }
        v_width = (((v_width + v_end) - v_c) - 1ULL);
    }
    v_block_count = p_load_word(104ULL, v_w);
    if (truth(U(v_block_count != 0ULL))) {
        p_store(v_out, 44ULL, v_o);
        v_out = (v_out + 1ULL);
    }
    p_store_word((v_out + 0ULL), 6573604489682428539ULL, v_o);
    p_store_word((v_out + 8ULL), 4189022123868430971ULL, v_o);
    p_store_word((v_out + 9ULL), 2466321564960910882ULL, v_o);
    v_out = (v_out + 17ULL);
    p_transfer(v_out, v_start, (v_stop - v_start), v_o, v_s);
    v_out = ((v_out + v_stop) - v_start);
    p_store_word((v_out + 0ULL), 2478510836879076386ULL, v_o);
    p_store_word((v_out + 2ULL), 2466321565012816930ULL, v_o);
    v_out = (v_out + 10ULL);
    p_transfer(v_out, (v_stop + 1ULL), ((v_last - v_stop) - 1ULL), v_o, v_s);
    v_out = (((v_out + v_last) - v_stop) - 1ULL);
    p_store_word((v_out + 0ULL), 2481605587245038882ULL, v_o);
    p_store_word((v_out + 2ULL), 2466321612234959965ULL, v_o);
    v_out = (v_out + 10ULL);
    p_transfer(v_out, v_rhs, (v_op - v_rhs), v_o, v_s);
    v_out = ((v_out + v_op) - v_rhs);
    p_store_word((v_out + 0ULL), 2482441560564837410ULL, v_o);
    p_store_word((v_out + 2ULL), 6573604485152792866ULL, v_o);
    v_out = (v_out + 10ULL);
    if (truth(U(v_a != (v_op + 1ULL)))) {
        p_store(v_out, 34ULL, v_o);
        p_transfer((v_out + 1ULL), (v_op + 1ULL), ((v_a - v_op) - 1ULL), v_o, v_s);
        v_out = ((v_out + v_a) - v_op);
        if (truth(U(v_b != v_a))) {
            p_store(v_out, 34ULL, v_o);
            p_store((v_out + 1ULL), 44ULL, v_o);
            p_store((v_out + 2ULL), 34ULL, v_o);
            p_transfer((v_out + 3ULL), (v_a + 1ULL), ((v_b - v_a) - 1ULL), v_o, v_s);
            v_out = (((v_out + 2ULL) + v_b) - v_a);
            if (truth(U(v_c != v_b))) {
                p_store(v_out, 34ULL, v_o);
                p_store((v_out + 1ULL), 44ULL, v_o);
                p_store((v_out + 2ULL), 34ULL, v_o);
                p_transfer((v_out + 3ULL), (v_b + 1ULL), ((v_c - v_b) - 1ULL), v_o, v_s);
                v_out = (((v_out + 2ULL) + v_c) - v_b);
            }
        }
        p_store(v_out, 34ULL, v_o);
        v_out = (v_out + 1ULL);
    }
    p_store_word((v_out + 0ULL), 8318839504901385309ULL, v_o);
    p_store_word((v_out + 2ULL), 4189037538825232674ULL, v_o);
    v_out = (v_out + 10ULL);
    if (truth(U((v_c + 1ULL) == v_end))) {
        p_store(v_out, 123ULL, v_o);
        p_store((v_out + 1ULL), 125ULL, v_o);
        v_out = (v_out + 2ULL);
    } else {
        p_transfer(v_out, (v_c + 2ULL), ((v_end - v_c) - 2ULL), v_o, v_s);
        v_out = (((v_out + v_end) - v_c) - 2ULL);
    }
    p_store(v_out, 125ULL, v_o);
    p_store_word(0ULL, (v_out + 1ULL), v_w);
    p_store_word(232ULL, ((v_c - v_op) - 1ULL), v_w);
    p_store_word(216ULL, v_width, v_w);
    p_store_word(40ULL, (p_load_word(40ULL, v_w) + 1ULL), v_w);
    p_store_word(104ULL, (v_block_count + 1ULL), v_w);
    return 1ULL;
}

U p_newline(U v_at, Read v_s) {
    U v_bits;
    U v_end;
    U v_low;
    U v_probe;
    v_end = p_length(v_s);
    while (truth(U((v_at + 8ULL) <= v_end))) {
        v_probe = (p_load_word(v_at, v_s) ^ 723401728380766730ULL);
        v_bits = (((v_probe - 72340172838076673ULL) & (v_probe ^ 18446744073709551615ULL)) & 9259542123273814144ULL);
        if (truth(U(v_bits != 0ULL))) {
            v_low = shr((v_bits & (0ULL - v_bits)), 7ULL);
            return (v_at + shr((v_low * 283686952306183ULL), 56ULL));
        }
        v_at = (v_at + 8ULL);
    }
    while (truth(U(truth(U(v_at < v_end)) && truth(U(p_byte(v_at, v_s) != 10ULL))))) {
        v_at = (v_at + 1ULL);
    }
    return v_at;
}

U p_simple(Read v_s) {
    U v_at;
    U v_bits;
    U v_ch;
    U v_end;
    U v_lane;
    U v_lines;
    U v_low;
    U v_octet;
    U v_width;
    v_at = 0ULL;
    v_lines = 1ULL;
    v_width = 0ULL;
    v_end = p_length(v_s);
    while (truth(U((v_at + 8ULL) <= v_end))) {
        v_octet = p_load_word(v_at, v_s);
        v_bits = ((v_octet | (v_octet - 2314885530818453536ULL)) & 9259542123273814144ULL);
        if (truth(U(v_bits == 0ULL))) {
            v_at = (v_at + 8ULL);
            v_width = (v_width + 8ULL);
            if (truth(U(v_width > 16384ULL))) {
                return 0ULL;
            }
        } else {
            v_low = shr((v_bits & (0ULL - v_bits)), 7ULL);
            v_lane = shr((v_low * 283686952306183ULL), 56ULL);
            if (truth(U(truth(U((v_width + v_lane) > 16384ULL)) || truth(U(v_lines >= 16384ULL))))) {
                return 0ULL;
            }
            v_at = (v_at + v_lane);
            if (truth(U(p_byte(v_at, v_s) != 10ULL))) {
                return 0ULL;
            }
            v_lines = (v_lines + 1ULL);
            v_width = 0ULL;
            v_at = (v_at + 1ULL);
        }
    }
    while (truth(U(v_at < v_end))) {
        v_ch = p_byte(v_at, v_s);
        if (truth(U(v_ch == 10ULL))) {
            v_lines = (v_lines + 1ULL);
            v_width = 0ULL;
        } else {
            if (truth(U(truth(U(v_ch < 32ULL)) || truth(U(v_ch >= 128ULL))))) {
                return 0ULL;
            }
            v_width = (v_width + 1ULL);
        }
        if (truth(U(truth(U(v_lines > 16384ULL)) || truth(U(v_width > 16384ULL))))) {
            return 0ULL;
        }
        v_at = (v_at + 1ULL);
    }
    return 1ULL;
}

U p_digits_end(U v_start, U v_end, Read v_s) {
    U v_bad;
    U v_bit;
    U v_bound;
    U v_diff;
    U v_mix;
    U v_n;
    U v_part;
    U v_rest;
    if (truth(U((v_start + 8ULL) <= p_length(v_s)))) {
        v_part = p_load_word(v_start, v_s);
        if (truth(U((v_part & 255ULL) == 118ULL))) {
            v_rest = shr(v_part, 8ULL);
            v_diff = ((v_rest | (v_rest + 434041037028460038ULL)) ^ 3472328296227680304ULL);
            v_mix = ((v_diff | (v_rest ^ 3472328296227680304ULL)) & 17361641481138401520ULL);
            v_bad = ((v_mix | (v_mix + 8102099357864587376ULL)) & 9259542123273814144ULL);
            v_bit = shr((v_bad & (0ULL - v_bad)), 7ULL);
            v_n = shr((v_bit * 283686952306183ULL), 56ULL);
            v_bound = ((v_start + 1ULL) + v_n);
            if (truth(U(v_bound <= v_end))) {
                return v_bound;
            }
        }
    }
    return p_name_end(v_start, v_end, v_s);
}

U p_indexed(U v_start, U v_end, Read v_s) {
    U v_bad;
    U v_bit;
    U v_diff;
    U v_mix;
    U v_n;
    U v_rest;
    U v_stop;
    U v_tag;
    U v_word;
    if (truth(U(truth(U(v_start < v_end)) && truth(U((v_start + 8ULL) <= p_length(v_s)))))) {
        v_word = p_load_word(v_start, v_s);
        if (truth(U(truth(U((v_word & 255ULL) == 118ULL)) || truth(U((v_word & 255ULL) == 98ULL))))) {
            v_rest = shr(v_word, 8ULL);
            v_diff = ((v_rest | (v_rest + 434041037028460038ULL)) ^ 3472328296227680304ULL);
            v_mix = ((v_diff | (v_rest ^ 3472328296227680304ULL)) & 17361641481138401520ULL);
            v_bad = ((v_mix | (v_mix + 8102099357864587376ULL)) & 9259542123273814144ULL);
            v_bit = shr((v_bad & (0ULL - v_bad)), 7ULL);
            v_n = shr((v_bit * 283686952306183ULL), 56ULL);
            v_stop = ((v_start + 1ULL) + v_n);
            if (truth(U(v_stop == v_end))) {
                return v_stop;
            }
            if (truth(U(v_stop < v_end))) {
                v_tag = p_byte(v_stop, v_s);
                if (truth(U(truth(U(v_tag == 44ULL)) || truth(U(v_tag == 58ULL)) || truth(U(v_tag == 40ULL)) || truth(U(v_tag == 32ULL))))) {
                    return v_stop;
                }
            }
        }
    }
    return p_name_end(v_start, v_end, v_s);
}

}

int main() {
    const auto n=std::fread(input,1,sizeof(input),stdin);
    if (std::ferror(stdin) || n>cap) return 2;
    const auto written=p_parse(Read(input,n),output,scratch);
    if (written>cap) return written==0xfffffffeu ? 3:2;
    return std::fwrite(output,1,written,stdout)==written ? 0:2;
}
