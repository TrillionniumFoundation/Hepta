// Standalone assembly reader. Arithmetic is wrapping except for checked shifts.
#![allow(unused_mut,unused_parens,unused_assignments)]
use std::io::{self,Read,Write};
use std::process::ExitCode;

const CAP:usize=1048576;
#[inline(always)]
fn truth(x:u64)->bool {x!=0}
#[inline(always)]
fn p_choose(c:u64,x:u64,y:u64)->u64 {if c!=0 {x} else {y}}
#[inline(always)]
fn p_length(s:&[u8])->u64 {s.len() as u64}
#[inline(always)]
fn shl(v:u64,n:u64)->u64 {assert!(n<64); v<<n}
#[inline(always)]
fn shr(v:u64,n:u64)->u64 {assert!(n<64); v>>n}
#[inline(always)]
fn p_byte(pos:u64,s:&[u8])->u64 {s[pos as usize] as u64}
#[inline(always)]
fn p_load_word(pos:u64,s:&[u8])->u64 {
    u64::from_le_bytes(s[pos as usize..][..8].try_into().unwrap())
}
#[inline(always)]
fn p_store(pos:u64,v:u64,s:&mut [u8]) {s[pos as usize]=v as u8;}
#[inline(always)]
fn p_store_word(pos:u64,v:u64,s:&mut [u8]) {
    s[pos as usize..][..8].copy_from_slice(&v.to_le_bytes());
}
#[inline(always)]
fn p_fill_range(pos:u64,n:u64,v:u64,s:&mut [u8]) {
    s[pos as usize..][..n as usize].fill(v as u8);
}
#[inline(always)]
fn p_transfer(pos:u64,start:u64,n:u64,dst:&mut [u8],src:&[u8]) {
    dst[pos as usize..][..n as usize].copy_from_slice(&src[start as usize..][..n as usize]);
}

fn p_parse(v_s: &[u8], v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_consumed: u64;
    let mut v_end: u64;
    let mut v_first: u64;
    let mut v_number: u64;
    let mut v_phase: u64;
    let mut v_positions: u64;
    let mut v_result: u64;
    let mut v_rows: u64;
    let mut v_start: u64;
    let mut v_stop: u64;
    let mut v_total: u64;
    let mut v_valid: u64;
    let mut v_version: u64;
    let mut v_width: u64;
    if truth(u64::from(p_length(v_w) < 65536u64)) {
        return 4294967293u64;
    }
    if truth(u64::from(p_length(v_s) > 1048576u64)) {
        return 4294967294u64;
    }
    v_positions = 0u64;
    if truth(u64::from(p_load_word(136u64, v_w) == 1u64)) {
        v_positions = 1u64;
    }
    p_fill_range(0u64, 256u64, 0u64, v_w);
    p_store_word(136u64, v_positions, v_w);
    v_valid = p_text_valid(v_s);
    if truth(u64::from(v_valid != 0u64)) {
        return v_valid;
    }
    v_start = 0u64;
    v_number = 1u64;
    while truth(u64::from(v_start < p_length(v_s))) {
        v_stop = p_newline(v_start, v_s);
        v_end = v_stop;
        if truth(u64::from(truth(u64::from(v_end > v_start)) && truth(u64::from(p_byte(v_end.wrapping_sub(1u64), v_s) == 13u64)))) {
            v_end = v_end.wrapping_sub(1u64);
        }
        p_store_word(112u64, v_number, v_w);
        p_store_word(120u64, v_start, v_w);
        p_store_word(216u64, 0u64, v_w);
        v_consumed = 0u64;
        if truth(u64::from(v_start.wrapping_add(8u64) <= v_end)) {
            v_first = p_load_word(v_start, v_s);
            if truth(u64::from((v_first & 16777215u64) == 7741472u64)) {
                v_version = p_load_word(16u64, v_w);
                v_phase = p_load_word(48u64, v_w);
                if truth(u64::from(truth(u64::from(v_version == 1u64)) && truth(u64::from(v_phase == 3u64)))) {
                    v_consumed = p_regular(v_start.wrapping_add(2u64), v_end, v_s, v_o, v_w);
                }
            }
        }
        v_result = 0u64;
        if truth(u64::from(v_consumed == 0u64)) {
            v_result = p_line(v_start, v_end, v_s, v_o, v_w);
        }
        if truth(u64::from(v_result != 0u64)) {
            return v_result;
        }
        if truth(u64::from(p_load_word(8u64, v_w) != 0u64)) {
            return p_load_word(8u64, v_w);
        }
        if truth(u64::from(truth(u64::from(p_load_word(16u64, v_w) == 2u64)) && truth(u64::from(p_load_word(216u64, v_w) != 0u64)))) {
            v_width = p_load_word(216u64, v_w);
            v_total = p_load_word(224u64, v_w).wrapping_add(v_width);
            v_rows = p_load_word(248u64, v_w).wrapping_add(1u64);
            if truth(u64::from(truth(u64::from(v_width > 16385u64)) || truth(u64::from(v_total > 1048576u64)) || truth(u64::from(v_rows >= 16384u64)))) {
                return 4294967294u64;
            }
            p_store_word(224u64, v_total, v_w);
            p_store_word(248u64, v_rows, v_w);
        }
        v_start = v_stop.wrapping_add(1u64);
        v_number = v_number.wrapping_add(1u64);
    }
    if truth(u64::from(p_load_word(48u64, v_w) != 1u64)) {
        return 4294967295u64;
    }
    if truth(u64::from(p_load_word(24u64, v_w) == 0u64)) {
        p_literal_0(v_o, v_w);
    } else {
        p_literal_1(v_o, v_w);
    }
    if truth(u64::from(p_load_word(8u64, v_w) != 0u64)) {
        return p_load_word(8u64, v_w);
    }
    return p_load_word(0u64, v_w);
}

fn p_line(mut v_start: u64, mut v_end: u64, v_s: &[u8], v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_close: u64;
    let mut v_phase: u64;
    let mut v_result: u64;
    v_start = p_ascii_space(v_start, v_end, v_s);
    v_end = p_ascii_trim(v_start, v_end, v_s);
    if truth(u64::from(v_start == v_end)) {
        return 0u64;
    }
    v_phase = p_load_word(48u64, v_w);
    if truth(u64::from(truth(u64::from(v_phase == 3u64)) && truth(u64::from(p_load_word(16u64, v_w) == 1u64)) && truth(u64::from(truth(u64::from(p_byte(v_start, v_s) == 118u64)) || truth(u64::from(p_byte(v_start, v_s) == 95u64)))))) {
        if truth(u64::from(p_regular(v_start, v_end, v_s, v_o, v_w) == 1u64)) {
            return 0u64;
        }
        return p_instruction(v_start, v_end, v_s, v_o, v_w);
    }
    if truth(u64::from(v_phase == 0u64)) {
        if truth(u64::from(p_byte(v_start, v_s) == 35u64)) {
            p_store_word(56u64, 1u64, v_w);
            return 0u64;
        }
        return p_header(v_start, v_end, v_s, v_o, v_w);
    }
    if truth(u64::from(p_load_word(16u64, v_w) == 2u64)) {
        v_end = p_ascii_trim(v_start, p_comment_end(v_start, v_end, v_s), v_s);
        if truth(u64::from(v_start == v_end)) {
            return 0u64;
        }
    }
    if truth(u64::from(v_phase == 1u64)) {
        if truth(u64::from(p_matches(v_start, v_end, 8u64, 2914801418683578469u64, 0u64, 0u64, v_s) == 1u64)) {
            if truth(u64::from(truth(u64::from(p_load_word(24u64, v_w) != 0u64)) || truth(u64::from(p_load_word(56u64, v_w) != 0u64)))) {
                return 4294967295u64;
            }
            v_close = p_close_paren(v_start.wrapping_add(7u64), v_end, v_s);
            if truth(u64::from(v_close.wrapping_add(1u64) != v_end)) {
                return 4294967295u64;
            }
            p_literal_2(v_o, v_w);
            p_mark(2u64, 2u64, 0u64, v_start, v_end, 18446744073709551615u64, 18446744073709551615u64, 1u64, v_w);
            v_result = p_list_json(v_start.wrapping_add(8u64), v_close, 0u64, 0u64, v_s, v_o, v_w);
            p_store_word(216u64, 10u64.wrapping_add(p_load_word(232u64, v_w)), v_w);
            p_store_word(56u64, 1u64, v_w);
            return v_result;
        }
        return p_function(v_start, v_end, v_s, v_o, v_w);
    }
    if truth(u64::from(truth(u64::from(p_matches(v_start, v_end, 3u64, 6581861u64, 0u64, 0u64, v_s) == 1u64)) && truth(u64::from(v_end.wrapping_sub(v_start) == 3u64)))) {
        if truth(u64::from(v_phase != 4u64)) {
            return 4294967295u64;
        }
        p_literal_1(v_o, v_w);
        p_store_word(216u64, 4u64, v_w);
        p_store_word(48u64, 1u64, v_w);
        return 0u64;
    }
    if truth(u64::from(truth(u64::from(p_matches(v_start, v_end, 5u64, 461229747298u64, 0u64, 0u64, v_s) == 1u64)) && truth(u64::from(p_space(v_start.wrapping_add(5u64), v_end, v_s) > v_start.wrapping_add(5u64))))) {
        return p_block(v_start, v_end, v_s, v_o, v_w);
    }
    if truth(u64::from(v_phase != 3u64)) {
        return 4294967295u64;
    }
    return p_operation(v_start, v_end, v_s, v_o, v_w);
}

fn p_header(v_start: u64, mut v_end: u64, v_s: &[u8], v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_module: u64;
    let mut v_revision: u64;
    let mut v_schema: u64;
    let mut v_version: u64;
    v_version = 0u64;
    if truth(u64::from(p_matches(v_start, v_end, 10u64, 3345456959416527208u64, 12662u64, 0u64, v_s) == 1u64)) {
        v_version = 1u64;
    }
    if truth(u64::from(p_matches(v_start, v_end, 10u64, 3345456959416527208u64, 12918u64, 0u64, v_s) == 1u64)) {
        v_version = 2u64;
    }
    if truth(u64::from(truth(u64::from(v_version == 0u64)) || truth(u64::from(v_start.wrapping_add(10u64) >= v_end)) || truth(u64::from(p_space(v_start.wrapping_add(10u64), v_end, v_s) == v_start.wrapping_add(10u64))))) {
        return 4294967295u64;
    }
    if truth(u64::from(truth(u64::from(v_version == 1u64)) && truth(u64::from(p_load_word(56u64, v_w) != 0u64)))) {
        return 4294967295u64;
    }
    if truth(u64::from(v_version == 2u64)) {
        v_end = p_ascii_trim(v_start, p_comment_end(v_start, v_end, v_s), v_s);
    }
    v_schema = p_space(v_start.wrapping_add(10u64), v_end, v_s);
    if truth(u64::from(truth(u64::from(v_schema.wrapping_add(20u64) >= v_end)) || truth(u64::from(p_matches(v_schema, v_end, 19u64, 7595371767660569960u64, 7021788497383009889u64, 7745133u64, v_s) == 0u64)))) {
        return 4294967295u64;
    }
    v_revision = p_byte(v_schema.wrapping_add(19u64), v_s);
    if truth(u64::from(truth(u64::from(v_revision < 54u64)) || truth(u64::from(v_revision > 57u64)))) {
        return 4294967295u64;
    }
    v_module = p_space(v_schema.wrapping_add(20u64), v_end, v_s);
    if truth(u64::from(truth(u64::from(v_module == v_schema.wrapping_add(20u64))) || truth(u64::from(v_module == v_end)) || truth(u64::from(p_name_end(v_module, v_end, v_s) != v_end)))) {
        return 4294967295u64;
    }
    p_literal_3(v_o, v_w);
    p_copy(v_schema, v_schema.wrapping_add(20u64), v_s, v_o, v_w);
    p_literal_4(v_o, v_w);
    p_copy(v_module, v_end, v_s, v_o, v_w);
    p_append(34u64, v_o, v_w);
    p_store_word(16u64, v_version, v_w);
    p_store_word(48u64, 1u64, v_w);
    p_store_word(56u64, 0u64, v_w);
    p_store_word(128u64, v_revision, v_w);
    p_store_word(216u64, 33u64.wrapping_add(v_end).wrapping_sub(v_module), v_w);
    p_mark(1u64, 1u64, 0u64, v_module, v_end, v_module, v_end, 0u64, v_w);
    return 0u64;
}

fn p_function(v_start: u64, v_end: u64, v_s: &[u8], v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    let mut v_close: u64;
    let mut v_count: u64;
    let mut v_name: u64;
    let mut v_open: u64;
    let mut v_result: u64;
    if truth(u64::from(truth(u64::from(p_matches(v_start, v_end, 2u64, 28262u64, 0u64, 0u64, v_s) == 0u64)) || truth(u64::from(p_space(v_start.wrapping_add(2u64), v_end, v_s) == v_start.wrapping_add(2u64))))) {
        return 4294967295u64;
    }
    v_count = p_load_word(24u64, v_w);
    if truth(u64::from(v_count >= 256u64)) {
        return 4294967294u64;
    }
    v_name = p_space(v_start.wrapping_add(2u64), v_end, v_s);
    v_open = p_name_end(v_name, v_end, v_s);
    v_close = p_close_paren(v_open, v_end, v_s);
    if truth(u64::from(truth(u64::from(v_open == v_name)) || truth(u64::from(v_close == 18446744073709551615u64)))) {
        return 4294967295u64;
    }
    p_store_word(24u64, v_count.wrapping_add(1u64), v_w);
    p_store_word(48u64, 2u64, v_w);
    p_store_word(96u64, 0u64, v_w);
    p_store_word(160u64, v_name, v_w);
    p_store_word(168u64, v_open, v_w);
    p_store_word(216u64, 30u64.wrapping_add(v_open).wrapping_sub(v_name), v_w);
    p_mark(3u64, 3u64, 0u64, v_start, v_end, 18446744073709551615u64, 18446744073709551615u64, 1u64, v_w);
    if truth(u64::from(v_count == 0u64)) {
        p_literal_5(v_o, v_w);
    } else {
        p_append(44u64, v_o, v_w);
    }
    p_literal_6(v_o, v_w);
    p_copy(v_name, v_open, v_s, v_o, v_w);
    p_literal_7(v_o, v_w);
    v_result = p_list_json(v_open.wrapping_add(1u64), v_close, 1u64, 11u64, v_s, v_o, v_w);
    p_store_word(216u64, p_load_word(216u64, v_w).wrapping_add(p_load_word(232u64, v_w)), v_w);
    if truth(u64::from(v_result != 0u64)) {
        return v_result;
    }
    p_store_word(64u64, v_open.wrapping_add(1u64), v_w);
    p_store_word(72u64, v_close, v_w);
    v_at = p_space(v_close.wrapping_add(1u64), v_end, v_s);
    if truth(u64::from(p_matches(v_at, v_end, 2u64, 15917u64, 0u64, 0u64, v_s) == 0u64)) {
        return 4294967295u64;
    }
    v_open = p_space(v_at.wrapping_add(2u64), v_end, v_s);
    v_close = p_close_paren(v_open, v_end, v_s);
    if truth(u64::from(v_close == 18446744073709551615u64)) {
        return 4294967295u64;
    }
    p_literal_8(v_o, v_w);
    v_result = p_list_json(v_open.wrapping_add(1u64), v_close, 0u64, 0u64, v_s, v_o, v_w);
    p_store_word(216u64, p_load_word(216u64, v_w).wrapping_add(p_load_word(232u64, v_w)), v_w);
    if truth(u64::from(v_result != 0u64)) {
        return v_result;
    }
    v_at = p_space(v_close.wrapping_add(1u64), v_end, v_s);
    if truth(u64::from(truth(u64::from(v_at == v_close.wrapping_add(1u64))) || truth(u64::from(p_matches(v_at, v_end, 8u64, 2914801354090636901u64, 0u64, 0u64, v_s) == 0u64)))) {
        return 4294967295u64;
    }
    v_open = v_at.wrapping_add(7u64);
    v_close = p_close_paren(v_open, v_end, v_s);
    if truth(u64::from(v_close == 18446744073709551615u64)) {
        return 4294967295u64;
    }
    p_literal_9(v_o, v_w);
    v_result = p_list_json(v_open.wrapping_add(1u64), v_close, 0u64, 0u64, v_s, v_o, v_w);
    p_store_word(216u64, p_load_word(216u64, v_w).wrapping_add(p_load_word(232u64, v_w)), v_w);
    if truth(u64::from(v_result != 0u64)) {
        return v_result;
    }
    v_at = p_space(v_close.wrapping_add(1u64), v_end, v_s);
    if truth(u64::from(truth(u64::from(v_at == v_close.wrapping_add(1u64))) || truth(u64::from(p_matches(v_at, v_end, 6u64, 44502076386917u64, 0u64, 0u64, v_s) == 0u64)))) {
        return 4294967295u64;
    }
    v_name = v_at.wrapping_add(6u64);
    v_close = p_name_end(v_name, v_end, v_s);
    if truth(u64::from(truth(u64::from(v_close == v_name)) || truth(u64::from(v_close >= v_end)) || truth(u64::from(p_byte(v_close, v_s) != 41u64)))) {
        return 4294967295u64;
    }
    p_literal_10(v_o, v_w);
    p_copy(v_name, v_close, v_s, v_o, v_w);
    p_append(34u64, v_o, v_w);
    p_store_word(80u64, v_name, v_w);
    p_store_word(88u64, v_close, v_w);
    p_store_word(216u64, p_load_word(216u64, v_w).wrapping_add(v_close).wrapping_sub(v_name), v_w);
    v_at = p_space(v_close.wrapping_add(1u64), v_end, v_s);
    if truth(u64::from(v_at != v_end)) {
        if truth(u64::from(truth(u64::from(v_at == v_close.wrapping_add(1u64))) || truth(u64::from(p_matches(v_at, v_end, 13u64, 7809081716759618930u64, 173735305583u64, 0u64, v_s) == 0u64)) || truth(u64::from(p_load_word(128u64, v_w) < 56u64)))) {
            return 4294967295u64;
        }
        v_close = p_close_paren(v_at.wrapping_add(12u64), v_end, v_s);
        if truth(u64::from(v_close.wrapping_add(1u64) != v_end)) {
            return 4294967295u64;
        }
        v_result = p_json_region(v_at.wrapping_add(13u64), v_close, 257u64, 2u64, v_s, v_w);
        if truth(u64::from(v_result != 0u64)) {
            return v_result;
        }
        if truth(u64::from(p_loans(v_at.wrapping_add(13u64), v_close, v_s, v_w) == 0u64)) {
            return 4294967295u64;
        }
        p_literal_11(v_o, v_w);
        p_copy(v_at.wrapping_add(13u64), v_close, v_s, v_o, v_w);
        p_store_word(216u64, p_load_word(216u64, v_w).wrapping_add(15u64).wrapping_add(p_json_size(v_at.wrapping_add(13u64), v_close, v_s)), v_w);
    }
    p_literal_12(v_o, v_w);
    return 0u64;
}

fn p_block(v_start: u64, v_end: u64, v_s: &[u8], v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    let mut v_close: u64;
    let mut v_count: u64;
    let mut v_name: u64;
    let mut v_open: u64;
    let mut v_result: u64;
    if truth(u64::from(p_load_word(48u64, v_w) == 3u64)) {
        return 4294967295u64;
    }
    v_count = p_load_word(32u64, v_w);
    if truth(u64::from(v_count >= 4096u64)) {
        return 4294967294u64;
    }
    v_name = p_space(v_start.wrapping_add(5u64), v_end, v_s);
    v_open = p_indexed(v_name, v_end, v_s);
    v_close = p_close_paren(v_open, v_end, v_s);
    if truth(u64::from(truth(u64::from(v_open == v_name)) || truth(u64::from(v_close.wrapping_add(1u64) != v_end)))) {
        return 4294967295u64;
    }
    if truth(u64::from(p_load_word(96u64, v_w) != 0u64)) {
        p_append(44u64, v_o, v_w);
    }
    p_store_word(96u64, p_load_word(96u64, v_w).wrapping_add(1u64), v_w);
    p_store_word(48u64, 3u64, v_w);
    p_store_word(176u64, v_name, v_w);
    p_store_word(184u64, v_open, v_w);
    p_store_word(216u64, 9u64.wrapping_add(v_open).wrapping_sub(v_name), v_w);
    p_mark(4u64, 4u64, 0u64, v_start, v_end, 18446744073709551615u64, 18446744073709551615u64, 1u64, v_w);
    p_literal_13(v_o, v_w);
    p_copy(v_name, v_open, v_s, v_o, v_w);
    p_literal_7(v_o, v_w);
    v_at = p_space(v_open.wrapping_add(1u64), v_close, v_s);
    v_result = 0u64;
    if truth(u64::from(truth(u64::from(v_at < v_close)) && truth(u64::from(p_byte(v_at, v_s) == 42u64)) && truth(u64::from(p_space(v_at.wrapping_add(1u64), v_close, v_s) == v_close)))) {
        if truth(u64::from(truth(u64::from(p_load_word(16u64, v_w) != 2u64)) || truth(u64::from(p_equal(v_name, v_open, p_load_word(80u64, v_w), p_load_word(88u64, v_w), v_s) == 0u64)))) {
            return 4294967295u64;
        }
        p_store_word(192u64, v_open.wrapping_add(1u64), v_w);
        p_store_word(200u64, v_close, v_w);
        v_result = p_list_json(p_load_word(64u64, v_w), p_load_word(72u64, v_w), 1u64, 26u64, v_s, v_o, v_w);
    } else {
        v_result = p_list_json(v_open.wrapping_add(1u64), v_close, 1u64, 12u64, v_s, v_o, v_w);
    }
    if truth(u64::from(v_result != 0u64)) {
        return v_result;
    }
    p_literal_14(v_o, v_w);
    p_store_word(216u64, p_load_word(216u64, v_w).wrapping_add(p_load_word(232u64, v_w)), v_w);
    p_store_word(32u64, v_count.wrapping_add(1u64), v_w);
    p_store_word(104u64, 0u64, v_w);
    return 0u64;
}

fn p_operation(v_start: u64, v_end: u64, v_s: &[u8], v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    let mut v_close: u64;
    let mut v_next: u64;
    let mut v_result: u64;
    let mut v_stop: u64;
    if truth(u64::from(p_matches(v_start, v_end, 4u64, 678716786u64, 0u64, 0u64, v_s) == 1u64)) {
        v_close = p_close_paren(v_start.wrapping_add(3u64), v_end, v_s);
        if truth(u64::from(v_close.wrapping_add(1u64) != v_end)) {
            return 4294967295u64;
        }
        p_literal_15(v_o, v_w);
        v_result = p_list_json(v_start.wrapping_add(4u64), v_close, 0u64, 15u64, v_s, v_o, v_w);
        p_store_word(216u64, 8u64.wrapping_add(p_load_word(232u64, v_w)), v_w);
        if truth(u64::from(v_result != 0u64)) {
            return v_result;
        }
        p_literal_16(v_o, v_w);
        p_mark(6u64, 6u64, 0u64, v_start, v_end, 18446744073709551615u64, 18446744073709551615u64, 1u64, v_w);
        p_store_word(48u64, 4u64, v_w);
        return 0u64;
    }
    if truth(u64::from(truth(u64::from(p_matches(v_start, v_end, 4u64, 1886221674u64, 0u64, 0u64, v_s) == 1u64)) && truth(u64::from(p_space(v_start.wrapping_add(4u64), v_end, v_s) > v_start.wrapping_add(4u64))))) {
        p_literal_17(v_o, v_w);
        p_store_word(216u64, 10u64, v_w);
        v_next = p_target(p_space(v_start.wrapping_add(4u64), v_end, v_s), v_end, 21u64, v_s, v_o, v_w);
        if truth(u64::from(v_next != v_end)) {
            return 4294967295u64;
        }
        p_literal_16(v_o, v_w);
        p_mark(6u64, 6u64, 0u64, v_start, v_end, 18446744073709551615u64, 18446744073709551615u64, 1u64, v_w);
        p_store_word(48u64, 4u64, v_w);
        return 0u64;
    }
    if truth(u64::from(truth(u64::from(p_matches(v_start, v_end, 6u64, 114776262931042u64, 0u64, 0u64, v_s) == 1u64)) && truth(u64::from(p_space(v_start.wrapping_add(6u64), v_end, v_s) > v_start.wrapping_add(6u64))))) {
        v_at = p_space(v_start.wrapping_add(6u64), v_end, v_s);
        v_stop = p_indexed(v_at, v_end, v_s);
        if truth(u64::from(truth(u64::from(v_stop == v_at)) || truth(u64::from(p_space(v_stop, v_end, v_s) == v_stop)))) {
            return 4294967295u64;
        }
        p_literal_18(v_o, v_w);
        p_copy(v_at, v_stop, v_s, v_o, v_w);
        p_mark(8u64, 19u64, 0u64, v_at, v_stop, v_at, v_stop, 0u64, v_w);
        p_store_word(216u64, 16u64.wrapping_add(v_stop).wrapping_sub(v_at), v_w);
        p_literal_19(v_o, v_w);
        v_next = p_target(p_space(v_stop, v_end, v_s), v_end, 22u64, v_s, v_o, v_w);
        if truth(u64::from(truth(u64::from(v_next == 18446744073709551615u64)) || truth(u64::from(p_space(v_next, v_end, v_s) == v_next)))) {
            return 4294967295u64;
        }
        p_literal_20(v_o, v_w);
        v_next = p_target(p_space(v_next, v_end, v_s), v_end, 23u64, v_s, v_o, v_w);
        if truth(u64::from(v_next != v_end)) {
            return 4294967295u64;
        }
        p_literal_21(v_o, v_w);
        p_mark(6u64, 6u64, 0u64, v_start, v_end, 18446744073709551615u64, 18446744073709551615u64, 1u64, v_w);
        p_store_word(48u64, 4u64, v_w);
        return 0u64;
    }
    if truth(u64::from(truth(u64::from(p_matches(v_start, v_end, 4u64, 1885434484u64, 0u64, 0u64, v_s) == 1u64)) && truth(u64::from(p_space(v_start.wrapping_add(4u64), v_end, v_s) > v_start.wrapping_add(4u64))))) {
        v_at = p_space(v_start.wrapping_add(4u64), v_end, v_s);
        if truth(u64::from(truth(u64::from(v_at == v_end)) || truth(u64::from(p_indexed(v_at, v_end, v_s) != v_end)))) {
            return 4294967295u64;
        }
        p_literal_22(v_o, v_w);
        p_copy(v_at, v_end, v_s, v_o, v_w);
        p_literal_23(v_o, v_w);
        p_store_word(216u64, 8u64.wrapping_add(v_end).wrapping_sub(v_at), v_w);
        p_mark(6u64, 6u64, 0u64, v_start, v_end, 18446744073709551615u64, 18446744073709551615u64, 1u64, v_w);
        p_store_word(48u64, 4u64, v_w);
        return 0u64;
    }
    return p_instruction(v_start, v_end, v_s, v_o, v_w);
}

fn p_instruction(v_start: u64, v_end: u64, v_s: &[u8], v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    let mut v_canonical: u64;
    let mut v_close: u64;
    let mut v_count: u64;
    let mut v_equal_at: u64;
    let mut v_left: u64;
    let mut v_name: u64;
    let mut v_no_outputs: u64;
    let mut v_open: u64;
    let mut v_quick: u64;
    let mut v_result: u64;
    let mut v_rhs: u64;
    let mut v_short_call: u64;
    let mut v_short_const: u64;
    let mut v_value: u64;
    v_equal_at = v_start;
    while truth(u64::from(truth(u64::from(v_equal_at < v_end)) && truth(u64::from(p_byte(v_equal_at, v_s) != 61u64)))) {
        v_equal_at = v_equal_at.wrapping_add(1u64);
    }
    if truth(u64::from(truth(u64::from(v_equal_at == v_start)) || truth(u64::from(v_equal_at == v_end)))) {
        return 4294967295u64;
    }
    v_count = p_load_word(40u64, v_w);
    if truth(u64::from(v_count >= 16384u64)) {
        return 4294967294u64;
    }
    p_mark(5u64, 5u64, 0u64, v_start, v_end, 18446744073709551615u64, 18446744073709551615u64, 1u64, v_w);
    if truth(u64::from(p_load_word(104u64, v_w) != 0u64)) {
        p_append(44u64, v_o, v_w);
    }
    p_literal_24(v_o, v_w);
    p_store_word(216u64, 8u64, v_w);
    v_left = p_space(v_start, v_equal_at, v_s);
    v_no_outputs = u64::from(truth(u64::from(v_left < v_equal_at)) && truth(u64::from(p_byte(v_left, v_s) == 95u64)) && truth(u64::from(p_space(v_left.wrapping_add(1u64), v_equal_at, v_s) == v_equal_at)));
    v_rhs = p_space(v_equal_at.wrapping_add(1u64), v_end, v_s);
    v_short_const = u64::from(truth(u64::from(p_load_word(16u64, v_w) == 2u64)) && truth(u64::from(p_matches(v_rhs, v_end, 5u64, 500152823651u64, 0u64, 0u64, v_s) == 1u64)) && truth(u64::from(p_space(v_rhs.wrapping_add(5u64), v_end, v_s) > v_rhs.wrapping_add(5u64))));
    if truth(v_no_outputs) {
        if truth(v_short_const) {
            return 4294967295u64;
        }
        p_literal_25(v_o, v_w);
        p_store_word(216u64, 9u64, v_w);
    } else {
        v_result = p_list_json(v_start, v_equal_at, 1u64, 13u64, v_s, v_o, v_w);
        p_store_word(216u64, 8u64.wrapping_add(p_load_word(232u64, v_w)), v_w);
        if truth(u64::from(v_result != 0u64)) {
            return v_result;
        }
    }
    if truth(v_short_const) {
        v_value = p_space(v_rhs.wrapping_add(5u64), v_end, v_s);
        if truth(u64::from(p_literal(v_value, v_end, v_s) == 0u64)) {
            return 4294967295u64;
        }
        p_literal_26(v_o, v_w);
        p_copy(v_value, v_end, v_s, v_o, v_w);
        p_literal_16(v_o, v_w);
        p_store_word(216u64, p_load_word(216u64, v_w).wrapping_add(16u64).wrapping_add(p_json_size(v_value, v_end, v_s)), v_w);
        p_mark(14u64, 27u64, 0u64, v_value, v_end, 18446744073709551615u64, 18446744073709551615u64, 1u64, v_w);
    } else {
        v_short_call = u64::from(truth(u64::from(p_load_word(16u64, v_w) == 2u64)) && truth(u64::from(p_matches(v_rhs, v_end, 4u64, 1819042147u64, 0u64, 0u64, v_s) == 1u64)) && truth(u64::from(p_space(v_rhs.wrapping_add(4u64), v_end, v_s) > v_rhs.wrapping_add(4u64))));
        if truth(v_short_call) {
            v_name = p_space(v_rhs.wrapping_add(4u64), v_end, v_s);
            v_open = p_name_end(v_name, v_end, v_s);
            v_close = p_close_paren(v_open, v_end, v_s);
            if truth(u64::from(truth(u64::from(v_open == v_name)) || truth(u64::from(v_close.wrapping_add(1u64) != v_end)))) {
                return 4294967295u64;
            }
            p_literal_27(v_o, v_w);
            v_result = p_list_json(v_open.wrapping_add(1u64), v_close, 0u64, 14u64, v_s, v_o, v_w);
            p_store_word(216u64, p_load_word(216u64, v_w).wrapping_add(20u64).wrapping_add(v_open).wrapping_sub(v_name).wrapping_add(p_load_word(232u64, v_w)), v_w);
            if truth(u64::from(v_result != 0u64)) {
                return v_result;
            }
            p_literal_28(v_o, v_w);
            p_copy(v_name, v_open, v_s, v_o, v_w);
            p_literal_23(v_o, v_w);
            p_mark(14u64, 27u64, 0u64, v_name, v_open, 18446744073709551615u64, 18446744073709551615u64, 1u64, v_w);
            p_mark(9u64, 20u64, 0u64, v_name, v_open, v_name, v_open, 0u64, v_w);
        } else {
            v_open = p_opcode_end(v_rhs, v_end, v_s);
            v_close = p_close_paren(v_open, v_end, v_s);
            if truth(u64::from(truth(u64::from(v_open == v_rhs)) || truth(u64::from(v_close == 18446744073709551615u64)))) {
                return 4294967295u64;
            }
            p_literal_29(v_o, v_w);
            p_copy(v_rhs, v_open, v_s, v_o, v_w);
            p_literal_30(v_o, v_w);
            v_result = p_list_json(v_open.wrapping_add(1u64), v_close, 0u64, 14u64, v_s, v_o, v_w);
            p_store_word(216u64, p_load_word(216u64, v_w).wrapping_add(v_open).wrapping_sub(v_rhs).wrapping_add(p_load_word(232u64, v_w)), v_w);
            if truth(u64::from(v_result != 0u64)) {
                return v_result;
            }
            p_literal_31(v_o, v_w);
            v_at = p_space(v_close.wrapping_add(1u64), v_end, v_s);
            if truth(u64::from(v_at == v_end)) {
                p_literal_32(v_o, v_w);
            } else {
                if truth(u64::from(truth(u64::from(v_at == v_close.wrapping_add(1u64))) || truth(u64::from(p_byte(v_at, v_s) != 123u64)))) {
                    return 4294967295u64;
                }
                v_quick = p_attribute(v_at, v_end, v_s, v_w);
                v_result = 0u64;
                if truth(u64::from(v_quick == 0u64)) {
                    v_result = p_json_region(v_at, v_end, 2048u64, 16u64, v_s, v_w);
                }
                if truth(u64::from(v_result != 0u64)) {
                    return v_result;
                }
                p_copy(v_at, v_end, v_s, v_o, v_w);
                v_canonical = v_end.wrapping_sub(v_at);
                if truth(u64::from(v_quick == 0u64)) {
                    v_canonical = p_json_size(v_at, v_end, v_s);
                }
                if truth(u64::from(v_canonical > 2u64)) {
                    p_store_word(216u64, p_load_word(216u64, v_w).wrapping_add(1u64).wrapping_add(v_canonical), v_w);
                    p_mark(13u64, 25u64, 0u64, v_at, v_end, 18446744073709551615u64, 18446744073709551615u64, 1u64, v_w);
                    if truth(u64::from(truth(u64::from(v_open.wrapping_sub(v_rhs) == 4u64)) && truth(u64::from(p_matches(v_rhs, v_open, 4u64, 1819042147u64, 0u64, 0u64, v_s) == 1u64)))) {
                        p_call_function_position(v_at, v_end, v_s, v_w);
                    }
                }
            }
            p_append(125u64, v_o, v_w);
        }
    }
    p_store_word(40u64, v_count.wrapping_add(1u64), v_w);
    p_store_word(104u64, p_load_word(104u64, v_w).wrapping_add(1u64), v_w);
    return 0u64;
}

fn p_call_function_position(v_start: u64, v_end: u64, v_s: &[u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    let mut v_begin: u64;
    let mut v_ch: u64;
    let mut v_colon: u64;
    let mut v_count: u64;
    let mut v_decoded: u64;
    let mut v_depth: u64;
    let mut v_reading: u64;
    let mut v_same: u64;
    let mut v_value: u64;
    if truth(u64::from(p_load_word(136u64, v_w) != 1u64)) {
        return 0u64;
    }
    v_at = v_start;
    v_depth = 0u64;
    while truth(u64::from(v_at < v_end)) {
        v_ch = p_byte(v_at, v_s);
        if truth(u64::from(v_ch == 34u64)) {
            v_at = v_at.wrapping_add(1u64);
            v_count = 0u64;
            v_same = 1u64;
            v_reading = 1u64;
            while truth(v_reading) {
                v_decoded = p_json_decoded(v_at, v_end, v_s);
                v_ch = (v_decoded & 4294967295u64);
                v_at = shr(v_decoded, 32u64);
                if truth(u64::from(v_ch == 1114112u64)) {
                    v_reading = 0u64;
                } else {
                    if truth(u64::from(truth(u64::from(v_count >= 8u64)) || truth(u64::from(v_ch != (shr(7957695015192261990u64, v_count.wrapping_mul(8u64)) & 255u64))))) {
                        v_same = 0u64;
                    }
                    v_count = v_count.wrapping_add(1u64);
                }
            }
            if truth(u64::from(truth(u64::from(v_depth == 1u64)) && truth(v_same) && truth(u64::from(v_count == 8u64)))) {
                v_colon = p_ascii_space(v_at, v_end, v_s);
                if truth(u64::from(truth(u64::from(v_colon < v_end)) && truth(u64::from(p_byte(v_colon, v_s) == 58u64)))) {
                    v_value = p_ascii_space(v_colon.wrapping_add(1u64), v_end, v_s);
                    if truth(u64::from(truth(u64::from(v_value < v_end)) && truth(u64::from(p_byte(v_value, v_s) == 34u64)))) {
                        v_begin = v_value.wrapping_add(1u64);
                        v_at = v_begin;
                        v_reading = 1u64;
                        while truth(v_reading) {
                            v_decoded = p_json_decoded(v_at, v_end, v_s);
                            v_ch = (v_decoded & 4294967295u64);
                            v_at = shr(v_decoded, 32u64);
                            if truth(u64::from(v_ch == 1114112u64)) {
                                v_reading = 0u64;
                            }
                        }
                        p_mark(9u64, 20u64, 0u64, v_begin, v_at.wrapping_sub(1u64), v_begin, v_at.wrapping_sub(1u64), 2u64, v_w);
                        return 0u64;
                    }
                }
            }
        } else {
            if truth(u64::from(truth(u64::from(v_ch == 123u64)) || truth(u64::from(v_ch == 91u64)))) {
                v_depth = v_depth.wrapping_add(1u64);
            }
            if truth(u64::from(truth(u64::from(v_ch == 125u64)) || truth(u64::from(v_ch == 93u64)))) {
                v_depth = v_depth.wrapping_sub(1u64);
            }
            v_at = v_at.wrapping_add(1u64);
        }
    }
    return 0u64;
}

fn p_target(v_start: u64, v_end: u64, v_role: u64, v_s: &[u8], v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_close: u64;
    let mut v_open: u64;
    let mut v_result: u64;
    v_open = p_indexed(v_start, v_end, v_s);
    v_close = p_close_paren(v_open, v_end, v_s);
    if truth(u64::from(truth(u64::from(v_open == v_start)) || truth(u64::from(v_close == 18446744073709551615u64)))) {
        return 18446744073709551615u64;
    }
    p_literal_33(v_o, v_w);
    p_copy(v_start, v_open, v_s, v_o, v_w);
    p_mark(10u64, v_role, 0u64, v_start, v_open, v_start, v_open, 0u64, v_w);
    p_literal_30(v_o, v_w);
    v_result = p_list_json(v_open.wrapping_add(1u64), v_close, 0u64, v_role.wrapping_sub(5u64), v_s, v_o, v_w);
    p_store_word(216u64, p_load_word(216u64, v_w).wrapping_add(v_open).wrapping_sub(v_start).wrapping_add(p_load_word(232u64, v_w)), v_w);
    if truth(u64::from(v_result != 0u64)) {
        p_store_word(8u64, v_result, v_w);
        return 18446744073709551615u64;
    }
    return v_close.wrapping_add(1u64);
}

fn p_list_json(v_start: u64, v_end: u64, v_typed: u64, v_role: u64, v_s: &[u8], v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    let mut v_count: u64;
    let mut v_kind: u64;
    let mut v_stop: u64;
    if truth(u64::from(p_compact(v_start, v_end, v_typed, v_s, v_o, v_w) == 1u64)) {
        return 0u64;
    }
    p_append(91u64, v_o, v_w);
    p_store_word(232u64, 0u64, v_w);
    v_at = p_space(v_start, v_end, v_s);
    v_count = 0u64;
    while truth(u64::from(v_at < v_end)) {
        if truth(u64::from(v_count >= 256u64)) {
            return 4294967294u64;
        }
        v_stop = p_name_end(v_at, v_end, v_s);
        if truth(u64::from(v_stop == v_at)) {
            return 4294967295u64;
        }
        p_store_word(232u64, p_load_word(232u64, v_w).wrapping_add(v_stop).wrapping_sub(v_at).wrapping_add(p_choose(u64::from(v_count == 0u64), 0u64, 1u64)), v_w);
        if truth(u64::from(v_role != 0u64)) {
            v_kind = p_choose(u64::from(v_typed == 1u64), 7u64, 8u64);
            if truth(u64::from(v_role == 26u64)) {
                p_mark(12u64, v_role, v_count, p_load_word(192u64, v_w), p_load_word(200u64, v_w), v_at, v_stop, 0u64, v_w);
            } else {
                p_mark(v_kind, v_role, v_count, v_at, v_stop, v_at, v_stop, 0u64, v_w);
            }
        }
        if truth(u64::from(v_count != 0u64)) {
            p_append(44u64, v_o, v_w);
        }
        if truth(u64::from(v_typed == 1u64)) {
            p_literal_6(v_o, v_w);
        } else {
            p_append(34u64, v_o, v_w);
        }
        p_copy(v_at, v_stop, v_s, v_o, v_w);
        p_append(34u64, v_o, v_w);
        v_at = p_space(v_stop, v_end, v_s);
        if truth(u64::from(v_typed == 1u64)) {
            if truth(u64::from(truth(u64::from(v_at == v_end)) || truth(u64::from(p_byte(v_at, v_s) != 58u64)))) {
                return 4294967295u64;
            }
            v_at = p_space(v_at.wrapping_add(1u64), v_end, v_s);
            v_stop = p_name_end(v_at, v_end, v_s);
            if truth(u64::from(v_stop == v_at)) {
                return 4294967295u64;
            }
            p_store_word(232u64, p_load_word(232u64, v_w).wrapping_add(1u64).wrapping_add(v_stop).wrapping_sub(v_at), v_w);
            p_literal_34(v_o, v_w);
            p_copy(v_at, v_stop, v_s, v_o, v_w);
            p_literal_35(v_o, v_w);
            v_at = p_space(v_stop, v_end, v_s);
        }
        v_count = v_count.wrapping_add(1u64);
        if truth(u64::from(v_at < v_end)) {
            if truth(u64::from(p_byte(v_at, v_s) != 44u64)) {
                return 4294967295u64;
            }
            v_at = p_space(v_at.wrapping_add(1u64), v_end, v_s);
            if truth(u64::from(v_at == v_end)) {
                return 4294967295u64;
            }
        }
    }
    p_append(93u64, v_o, v_w);
    return 0u64;
}

fn p_loans(v_start: u64, v_end: u64, v_s: &[u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    let mut v_begin: u64;
    let mut v_ch: u64;
    let mut v_count: u64;
    let mut v_decoded: u64;
    let mut v_reading: u64;
    let mut v_width: u64;
    v_at = p_space(v_start, v_end, v_s);
    if truth(u64::from(truth(u64::from(v_at == v_end)) || truth(u64::from(p_byte(v_at, v_s) != 91u64)))) {
        return 0u64;
    }
    v_at = p_space(v_at.wrapping_add(1u64), v_end, v_s);
    v_count = 0u64;
    while truth(u64::from(truth(u64::from(v_at < v_end)) && truth(u64::from(p_byte(v_at, v_s) != 93u64)))) {
        if truth(u64::from(v_count >= 256u64)) {
            return 0u64;
        }
        if truth(u64::from(p_matches(v_at, v_end, 4u64, 1819047278u64, 0u64, 0u64, v_s) == 1u64)) {
            p_mark(11u64, 24u64, v_count, v_at, v_at.wrapping_add(4u64), 18446744073709551615u64, 18446744073709551615u64, 3u64, v_w);
            v_at = v_at.wrapping_add(4u64);
        } else {
            if truth(u64::from(p_byte(v_at, v_s) != 34u64)) {
                return 0u64;
            }
            v_at = v_at.wrapping_add(1u64);
            v_begin = v_at;
            v_width = 0u64;
            v_reading = 1u64;
            while truth(v_reading) {
                v_decoded = p_json_decoded(v_at, v_end, v_s);
                v_ch = (v_decoded & 4294967295u64);
                if truth(u64::from(v_ch == 1114112u64)) {
                    v_reading = 0u64;
                } else {
                    if truth(u64::from(truth(u64::from(p_initial(v_ch) == 0u64)) && truth(u64::from(truth(u64::from(v_width == 0u64)) || truth(u64::from(v_ch < 48u64)) || truth(u64::from(v_ch > 57u64)))))) {
                        return 0u64;
                    }
                    v_width = v_width.wrapping_add(1u64);
                    if truth(u64::from(v_width > 128u64)) {
                        return 0u64;
                    }
                }
                v_at = shr(v_decoded, 32u64);
            }
            if truth(u64::from(v_width == 0u64)) {
                return 0u64;
            }
            p_mark(11u64, 24u64, v_count, v_begin, v_at.wrapping_sub(1u64), v_begin, v_at.wrapping_sub(1u64), 2u64, v_w);
        }
        v_count = v_count.wrapping_add(1u64);
        v_at = p_space(v_at, v_end, v_s);
        if truth(u64::from(truth(u64::from(v_at < v_end)) && truth(u64::from(p_byte(v_at, v_s) != 93u64)))) {
            if truth(u64::from(p_byte(v_at, v_s) != 44u64)) {
                return 0u64;
            }
            v_at = p_space(v_at.wrapping_add(1u64), v_end, v_s);
            if truth(u64::from(truth(u64::from(v_at == v_end)) || truth(u64::from(p_byte(v_at, v_s) == 93u64)))) {
                return 0u64;
            }
        }
    }
    if truth(u64::from(truth(u64::from(v_at == v_end)) || truth(u64::from(p_byte(v_at, v_s) != 93u64)) || truth(u64::from(p_space(v_at.wrapping_add(1u64), v_end, v_s) != v_end)))) {
        return 0u64;
    }
    return 1u64;
}

fn p_json_region(v_start: u64, v_end: u64, v_nodes: u64, v_depth: u64, v_s: &[u8], v_w: &mut [u8]) -> u64 {
    let mut v_result: u64;
    v_result = p_json_preflight(v_start, v_end, v_nodes, v_depth, v_s, v_w);
    if truth(u64::from(v_result == 2u64)) {
        return 4294967294u64;
    }
    if truth(u64::from(v_result != 0u64)) {
        return 4294967295u64;
    }
    return 0u64;
}

fn p_json_size(v_start: u64, v_end: u64, v_s: &[u8]) -> u64 {
    let mut v_at: u64;
    let mut v_ch: u64;
    let mut v_cp: u64;
    let mut v_reading: u64;
    let mut v_total: u64;
    let mut v_unit: u64;
    let mut v_width: u64;
    v_total = 0u64;
    v_at = v_start;
    while truth(u64::from(v_at < v_end)) {
        v_ch = p_byte(v_at, v_s);
        if truth(u64::from(truth(u64::from(v_ch == 32u64)) || truth(u64::from(v_ch == 9u64)) || truth(u64::from(v_ch == 10u64)) || truth(u64::from(v_ch == 13u64)))) {
            v_at = v_at.wrapping_add(1u64);
        } else {
            if truth(u64::from(v_ch == 34u64)) {
                v_total = v_total.wrapping_add(2u64);
                v_at = v_at.wrapping_add(1u64);
                v_reading = 1u64;
                while truth(v_reading) {
                    v_unit = p_json_decoded(v_at, v_end, v_s);
                    v_cp = (v_unit & 4294967295u64);
                    if truth(u64::from(v_cp == 1114112u64)) {
                        v_reading = 0u64;
                    } else {
                        if truth(u64::from(v_cp > 1114111u64)) {
                            return 8388609u64;
                        }
                        v_width = 1u64;
                        if truth(u64::from(truth(u64::from(v_cp == 34u64)) || truth(u64::from(v_cp == 92u64)) || truth(u64::from(v_cp == 8u64)) || truth(u64::from(v_cp == 9u64)) || truth(u64::from(v_cp == 10u64)) || truth(u64::from(v_cp == 12u64)) || truth(u64::from(v_cp == 13u64)))) {
                            v_width = 2u64;
                        } else {
                            if truth(u64::from(v_cp < 32u64)) {
                                v_width = 6u64;
                            } else {
                                if truth(u64::from(v_cp >= 128u64)) {
                                    v_width = 2u64;
                                }
                                if truth(u64::from(v_cp >= 2048u64)) {
                                    v_width = 3u64;
                                }
                                if truth(u64::from(v_cp >= 65536u64)) {
                                    v_width = 4u64;
                                }
                            }
                        }
                        v_total = v_total.wrapping_add(v_width);
                    }
                    v_at = shr(v_unit, 32u64);
                }
            } else {
                v_total = v_total.wrapping_add(1u64);
                if truth(u64::from(truth(u64::from(v_ch == 45u64)) && truth(u64::from(v_at.wrapping_add(1u64) < v_end)) && truth(u64::from(p_byte(v_at.wrapping_add(1u64), v_s) == 48u64)))) {
                    v_at = v_at.wrapping_add(1u64);
                }
                v_at = v_at.wrapping_add(1u64);
            }
        }
    }
    return v_total;
}

fn p_close_paren(v_start: u64, v_end: u64, v_s: &[u8]) -> u64 {
    let mut v_at: u64;
    let mut v_bits: u64;
    let mut v_lane: u64;
    let mut v_low: u64;
    let mut v_octet: u64;
    let mut v_probe: u64;
    if truth(u64::from(truth(u64::from(v_start >= v_end)) || truth(u64::from(p_byte(v_start, v_s) != 40u64)))) {
        return 18446744073709551615u64;
    }
    v_at = v_start.wrapping_add(1u64);
    while truth(u64::from(v_at.wrapping_add(8u64) <= v_end)) {
        v_octet = p_load_word(v_at, v_s);
        v_probe = ((v_octet & 18374403900871474942u64) ^ 2893606913523066920u64);
        v_bits = ((v_probe.wrapping_sub(72340172838076673u64) & (v_probe ^ 18446744073709551615u64)) & 9259542123273814144u64);
        if truth(u64::from(v_bits != 0u64)) {
            v_low = shr((v_bits & 0u64.wrapping_sub(v_bits)), 7u64);
            v_lane = shr(v_low.wrapping_mul(283686952306183u64), 56u64);
            if truth(u64::from(p_byte(v_at.wrapping_add(v_lane), v_s) == 40u64)) {
                return 18446744073709551615u64;
            }
            return v_at.wrapping_add(v_lane);
        }
        v_at = v_at.wrapping_add(8u64);
    }
    while truth(u64::from(truth(u64::from(v_at < v_end)) && truth(u64::from(p_byte(v_at, v_s) != 41u64)))) {
        if truth(u64::from(p_byte(v_at, v_s) == 40u64)) {
            return 18446744073709551615u64;
        }
        v_at = v_at.wrapping_add(1u64);
    }
    if truth(u64::from(v_at == v_end)) {
        return 18446744073709551615u64;
    }
    return v_at;
}

fn p_opcode_end(v_start: u64, v_end: u64, v_s: &[u8]) -> u64 {
    let mut v_at: u64;
    let mut v_ch: u64;
    let mut v_part: u64;
    if truth(u64::from(v_start.wrapping_add(8u64) <= p_length(v_s))) {
        v_part = p_load_word(v_start, v_s);
        if truth(u64::from(truth(u64::from(v_start.wrapping_add(5u64) < v_end)) && truth(u64::from((v_part & 281474976710655u64) == 44480617934691u64)))) {
            return v_start.wrapping_add(5u64);
        }
        if truth(u64::from(truth(u64::from(v_start.wrapping_add(4u64) < v_end)) && truth(u64::from((v_part & 1099511627775u64) == 173617733987u64)))) {
            return v_start.wrapping_add(4u64);
        }
        if truth(u64::from(truth(u64::from(v_start.wrapping_add(6u64) < v_end)) && truth(u64::from((v_part & 72057594037927935u64) == 11386969320613235u64)))) {
            return v_start.wrapping_add(6u64);
        }
        if truth(u64::from(truth(u64::from(v_start.wrapping_add(6u64) < v_end)) && truth(u64::from((v_part & 72057594037927935u64) == 11384820914743650u64)))) {
            return v_start.wrapping_add(6u64);
        }
        if truth(u64::from(truth(u64::from(v_start.wrapping_add(7u64) < v_end)) && truth(u64::from((v_part & 18446744073709551615u64) == 2914514470828271970u64)))) {
            return v_start.wrapping_add(7u64);
        }
        if truth(u64::from(truth(u64::from(v_part == 3342907191969738345u64)) && truth(u64::from(v_start.wrapping_add(12u64) < v_end)))) {
            if truth(u64::from(p_load_word(v_start.wrapping_add(5u64), v_s) == 2913936103162405988u64)) {
                return v_start.wrapping_add(12u64);
            }
        }
        if truth(u64::from(truth(u64::from(v_part == 8391157609330404969u64)) && truth(u64::from(v_start.wrapping_add(8u64) < v_end)))) {
            if truth(u64::from(p_load_word(v_start.wrapping_add(1u64), v_s) == 2915081720928564334u64)) {
                return v_start.wrapping_add(8u64);
            }
        }
        if truth(u64::from(truth(u64::from(v_part == 3343204061216075619u64)) && truth(u64::from(v_start.wrapping_add(10u64) < v_end)))) {
            if truth(u64::from(p_load_word(v_start.wrapping_add(3u64), v_s) == 2914221683830317424u64)) {
                return v_start.wrapping_add(10u64);
            }
        }
        if truth(u64::from(truth(u64::from(v_part == 3343204061216075619u64)) && truth(u64::from(v_start.wrapping_add(10u64) < v_end)))) {
            if truth(u64::from(p_load_word(v_start.wrapping_add(3u64), v_s) == 2910853879714439536u64)) {
                return v_start.wrapping_add(10u64);
            }
        }
        if truth(u64::from(truth(u64::from(v_part == 8299696943125656930u64)) && truth(u64::from(v_start.wrapping_add(12u64) < v_end)))) {
            if truth(u64::from(p_load_word(v_start.wrapping_add(5u64), v_s) == 2910858557185535602u64)) {
                return v_start.wrapping_add(12u64);
            }
        }
        if truth(u64::from(truth(u64::from(v_part == 7795293784860161378u64)) && truth(u64::from(v_start.wrapping_add(11u64) < v_end)))) {
            if truth(u64::from(p_load_word(v_start.wrapping_add(4u64), v_s) == 2910558390372430437u64)) {
                return v_start.wrapping_add(11u64);
            }
        }
        if truth(u64::from(truth(u64::from(v_part == 3343204061216075619u64)) && truth(u64::from(v_start.wrapping_add(10u64) < v_end)))) {
            if truth(u64::from(p_load_word(v_start.wrapping_add(3u64), v_s) == 2915073805341843824u64)) {
                return v_start.wrapping_add(10u64);
            }
        }
        if truth(u64::from(truth(u64::from(v_part == 3342363011023400553u64)) && truth(u64::from(v_start.wrapping_add(12u64) < v_end)))) {
            if truth(u64::from(p_load_word(v_start.wrapping_add(5u64), v_s) == 2913936103162405493u64)) {
                return v_start.wrapping_add(12u64);
            }
        }
    }
    if truth(u64::from(v_start >= v_end)) {
        return v_start;
    }
    v_ch = p_byte(v_start, v_s);
    if truth(u64::from(truth(u64::from(v_ch != 95u64)) && truth(u64::from((v_ch | 32u64).wrapping_sub(97u64) > 25u64)))) {
        return v_start;
    }
    v_at = v_start.wrapping_add(1u64);
    while truth(u64::from(v_at < v_end)) {
        v_ch = p_byte(v_at, v_s);
        if truth(u64::from(truth(u64::from(v_ch != 95u64)) && truth(u64::from((v_ch | 32u64).wrapping_sub(97u64) > 25u64)) && truth(u64::from(v_ch.wrapping_sub(48u64) > 9u64)) && truth(u64::from(v_ch != 46u64)))) {
            return v_at;
        }
        v_at = v_at.wrapping_add(1u64);
        if truth(u64::from(v_at.wrapping_sub(v_start) > 128u64)) {
            return v_start;
        }
    }
    return v_at;
}

fn p_ascii_space(mut v_start: u64, v_end: u64, v_s: &[u8]) -> u64 {
    while truth(u64::from(truth(u64::from(v_start < v_end)) && truth(u64::from(truth(u64::from(p_byte(v_start, v_s) == 32u64)) || truth(u64::from(p_byte(v_start, v_s) == 9u64)))))) {
        v_start = v_start.wrapping_add(1u64);
    }
    return v_start;
}

fn p_ascii_trim(v_start: u64, mut v_end: u64, v_s: &[u8]) -> u64 {
    while truth(u64::from(truth(u64::from(v_end > v_start)) && truth(u64::from(truth(u64::from(p_byte(v_end.wrapping_sub(1u64), v_s) == 32u64)) || truth(u64::from(p_byte(v_end.wrapping_sub(1u64), v_s) == 9u64)))))) {
        v_end = v_end.wrapping_sub(1u64);
    }
    return v_end;
}

fn p_space(mut v_start: u64, v_end: u64, v_s: &[u8]) -> u64 {
    let mut v_ch: u64;
    let mut v_count: u64;
    let mut v_going: u64;
    if truth(u64::from(v_start >= v_end)) {
        return v_start;
    }
    v_ch = p_byte(v_start, v_s);
    if truth(u64::from(truth(u64::from(v_ch < 128u64)) && truth(u64::from(v_ch != 9u64)) && truth(u64::from(v_ch != 32u64)))) {
        return v_start;
    }
    v_going = 1u64;
    while truth(u64::from(truth(v_going) && truth(u64::from(v_start < v_end)))) {
        v_count = p_space_width(v_start, v_end, v_s);
        if truth(u64::from(v_count == 0u64)) {
            v_going = 0u64;
        } else {
            v_start = v_start.wrapping_add(v_count);
        }
    }
    return v_start;
}

fn p_space_width(v_start: u64, v_end: u64, v_s: &[u8]) -> u64 {
    let mut v_ch: u64;
    let mut _v_mid: u64;
    let mut _v_tail: u64;
    if truth(u64::from(v_start >= v_end)) {
        return 0u64;
    }
    v_ch = p_byte(v_start, v_s);
    if truth(u64::from(truth(u64::from(v_ch == 32u64)) || truth(u64::from(v_ch == 9u64)))) {
        return 1u64;
    }
    if truth(u64::from(truth(u64::from(v_end.wrapping_sub(v_start) >= 2u64)) && truth(u64::from(v_ch == 194u64)))) {
        _v_tail = p_byte(v_start.wrapping_add(1u64), v_s);
        if truth(u64::from(truth(u64::from(_v_tail == 133u64)) || truth(u64::from(_v_tail == 160u64)))) {
            return 2u64;
        }
    }
    if truth(u64::from(v_end.wrapping_sub(v_start) >= 3u64)) {
        if truth(u64::from(truth(u64::from(v_ch == 225u64)) && truth(u64::from(p_byte(v_start.wrapping_add(1u64), v_s) == 154u64)) && truth(u64::from(p_byte(v_start.wrapping_add(2u64), v_s) == 128u64)))) {
            return 3u64;
        }
        if truth(u64::from(v_ch == 226u64)) {
            _v_mid = p_byte(v_start.wrapping_add(1u64), v_s);
            _v_tail = p_byte(v_start.wrapping_add(2u64), v_s);
            if truth(u64::from(truth(u64::from(_v_mid == 128u64)) && truth(u64::from(truth(u64::from(truth(u64::from(_v_tail >= 128u64)) && truth(u64::from(_v_tail <= 138u64)))) || truth(u64::from(_v_tail == 168u64)) || truth(u64::from(_v_tail == 169u64)) || truth(u64::from(_v_tail == 175u64)))))) {
                return 3u64;
            }
            if truth(u64::from(truth(u64::from(_v_mid == 129u64)) && truth(u64::from(_v_tail == 159u64)))) {
                return 3u64;
            }
        }
        if truth(u64::from(truth(u64::from(v_ch == 227u64)) && truth(u64::from(p_byte(v_start.wrapping_add(1u64), v_s) == 128u64)) && truth(u64::from(p_byte(v_start.wrapping_add(2u64), v_s) == 128u64)))) {
            return 3u64;
        }
    }
    return 0u64;
}

fn p_copy(mut v_start: u64, v_end: u64, v_s: &[u8], v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    let mut v_n: u64;
    if truth(u64::from(truth(u64::from(v_start < v_end)) && truth(u64::from(v_end <= p_length(v_s))))) {
        v_at = p_load_word(0u64, v_w);
        v_n = v_end.wrapping_sub(v_start);
        if truth(u64::from(truth(u64::from(v_at <= 8388608u64)) && truth(u64::from(v_n <= 8388608u64.wrapping_sub(v_at))) && truth(u64::from(v_at.wrapping_add(v_n) <= p_length(v_o))))) {
            p_transfer(v_at, v_start, v_n, v_o, v_s);
            p_store_word(0u64, v_at.wrapping_add(v_n), v_w);
            return 0u64;
        }
    }
    while truth(u64::from(v_start < v_end)) {
        p_append(p_byte(v_start, v_s), v_o, v_w);
        v_start = v_start.wrapping_add(1u64);
    }
    return 0u64;
}

fn p_append(v_value: u64, v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at >= p_length(v_o))) || truth(u64::from(v_at >= 8388608u64)))) {
        p_store_word(8u64, 4294967294u64, v_w);
    } else {
        p_store(v_at, v_value, v_o);
        p_store_word(0u64, v_at.wrapping_add(1u64), v_w);
    }
    return 0u64;
}

fn p_mark(v_kind: u64, v_path: u64, v_item: u64, v_start: u64, v_end: u64, v_value_start: u64, v_value_end: u64, v_flags: u64, v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    let mut v_count: u64;
    if truth(u64::from(p_load_word(136u64, v_w) != 1u64)) {
        return 0u64;
    }
    v_count = p_load_word(144u64, v_w);
    v_at = 65536u64.wrapping_add(v_count.wrapping_mul(128u64));
    if truth(u64::from(v_at.wrapping_add(128u64) > p_length(v_w))) {
        p_store_word(8u64, 4294967294u64, v_w);
        return 0u64;
    }
    p_fill_range(v_at, 128u64, 255u64, v_w);
    p_store_word(v_at, v_kind, v_w);
    p_store_word(v_at.wrapping_add(8u64), v_path, v_w);
    p_store_word(v_at.wrapping_add(40u64), v_item, v_w);
    p_store_word(v_at.wrapping_add(48u64), v_start, v_w);
    p_store_word(v_at.wrapping_add(56u64), v_end, v_w);
    p_store_word(v_at.wrapping_add(64u64), v_value_start, v_w);
    p_store_word(v_at.wrapping_add(72u64), v_value_end, v_w);
    p_store_word(v_at.wrapping_add(80u64), p_load_word(112u64, v_w), v_w);
    p_store_word(v_at.wrapping_add(88u64), v_flags, v_w);
    if truth(u64::from(v_path > 2u64)) {
        p_store_word(v_at.wrapping_add(16u64), p_load_word(24u64, v_w).wrapping_sub(1u64), v_w);
        p_store_word(v_at.wrapping_add(96u64), p_load_word(160u64, v_w), v_w);
        p_store_word(v_at.wrapping_add(104u64), p_load_word(168u64, v_w), v_w);
        if truth(u64::from(truth(u64::from(v_path != 3u64)) && truth(u64::from(v_path != 11u64)) && truth(u64::from(v_path != 24u64)))) {
            p_store_word(v_at.wrapping_add(24u64), p_load_word(96u64, v_w).wrapping_sub(1u64), v_w);
            p_store_word(v_at.wrapping_add(112u64), p_load_word(176u64, v_w), v_w);
            p_store_word(v_at.wrapping_add(120u64), p_load_word(184u64, v_w), v_w);
        }
    }
    if truth(u64::from(truth(u64::from(v_path == 5u64)) || truth(u64::from(v_path == 13u64)) || truth(u64::from(v_path == 14u64)) || truth(u64::from(v_path == 20u64)) || truth(u64::from(v_path == 25u64)) || truth(u64::from(v_path == 27u64)))) {
        p_store_word(v_at.wrapping_add(32u64), p_load_word(104u64, v_w), v_w);
    }
    p_store_word(144u64, v_count.wrapping_add(1u64), v_w);
    return 0u64;
}

fn p_text_valid(v_s: &[u8]) -> u64 {
    let mut v_at: u64;
    let mut v_ch: u64;
    let mut v_extra: u64;
    let mut v_high: u64;
    let mut v_i: u64;
    let mut v_lines: u64;
    let mut v_low: u64;
    let mut v_plain: u64;
    let mut v_width: u64;
    let mut v_word: u64;
    if truth(u64::from(p_simple(v_s) == 1u64)) {
        return 0u64;
    }
    v_at = 0u64;
    v_lines = 1u64;
    v_width = 0u64;
    while truth(u64::from(v_at < p_length(v_s))) {
        v_plain = 0u64;
        if truth(u64::from(v_at.wrapping_add(8u64) <= p_length(v_s))) {
            v_word = p_load_word(v_at, v_s);
            v_plain = u64::from(((v_word | v_word.wrapping_sub(2314885530818453536u64)) & 9259542123273814144u64) == 0u64);
        }
        if truth(v_plain) {
            v_width = v_width.wrapping_add(8u64);
            if truth(u64::from(v_width > 16384u64)) {
                return 4294967294u64;
            }
            v_at = v_at.wrapping_add(8u64);
        } else {
            v_ch = p_byte(v_at, v_s);
            if truth(u64::from(v_ch == 10u64)) {
                v_lines = v_lines.wrapping_add(1u64);
                v_width = 0u64;
                if truth(u64::from(v_lines > 16384u64)) {
                    return 4294967294u64;
                }
            } else {
                v_width = v_width.wrapping_add(1u64);
                if truth(u64::from(v_width > 16384u64)) {
                    return 4294967294u64;
                }
            }
            if truth(u64::from(truth(u64::from(v_ch < 32u64)) && truth(u64::from(v_ch != 9u64)) && truth(u64::from(v_ch != 10u64)) && truth(u64::from(v_ch != 13u64)))) {
                return 4294967295u64;
            }
            if truth(u64::from(truth(u64::from(v_ch == 13u64)) && truth(u64::from(v_at.wrapping_add(1u64) < p_length(v_s))) && truth(u64::from(p_byte(v_at.wrapping_add(1u64), v_s) != 10u64)))) {
                return 4294967295u64;
            }
            if truth(u64::from(v_ch >= 128u64)) {
                v_extra = 0u64;
                v_low = 128u64;
                v_high = 191u64;
                if truth(u64::from(truth(u64::from(v_ch >= 194u64)) && truth(u64::from(v_ch <= 223u64)))) {
                    v_extra = 1u64;
                }
                if truth(u64::from(truth(u64::from(v_ch >= 224u64)) && truth(u64::from(v_ch <= 239u64)))) {
                    v_extra = 2u64;
                    if truth(u64::from(v_ch == 224u64)) {
                        v_low = 160u64;
                    }
                    if truth(u64::from(v_ch == 237u64)) {
                        v_high = 159u64;
                    }
                }
                if truth(u64::from(truth(u64::from(v_ch >= 240u64)) && truth(u64::from(v_ch <= 244u64)))) {
                    v_extra = 3u64;
                    if truth(u64::from(v_ch == 240u64)) {
                        v_low = 144u64;
                    }
                    if truth(u64::from(v_ch == 244u64)) {
                        v_high = 143u64;
                    }
                }
                if truth(u64::from(truth(u64::from(v_extra == 0u64)) || truth(u64::from(v_at.wrapping_add(v_extra) >= p_length(v_s))))) {
                    return 4294967295u64;
                }
                if truth(u64::from(truth(u64::from(p_byte(v_at.wrapping_add(1u64), v_s) < v_low)) || truth(u64::from(p_byte(v_at.wrapping_add(1u64), v_s) > v_high)))) {
                    return 4294967295u64;
                }
                if truth(u64::from(truth(u64::from(v_ch == 239u64)) && truth(u64::from(p_byte(v_at.wrapping_add(1u64), v_s) == 187u64)) && truth(u64::from(p_byte(v_at.wrapping_add(2u64), v_s) == 191u64)))) {
                    return 4294967295u64;
                }
                v_i = 2u64;
                while truth(u64::from(v_i <= v_extra)) {
                    if truth(u64::from(truth(u64::from(p_byte(v_at.wrapping_add(v_i), v_s) < 128u64)) || truth(u64::from(p_byte(v_at.wrapping_add(v_i), v_s) > 191u64)))) {
                        return 4294967295u64;
                    }
                    v_i = v_i.wrapping_add(1u64);
                }
                v_width = v_width.wrapping_add(v_extra);
                if truth(u64::from(v_width > 16384u64)) {
                    return 4294967294u64;
                }
                v_at = v_at.wrapping_add(v_extra);
            }
            v_at = v_at.wrapping_add(1u64);
        }
    }
    return 0u64;
}

fn p_literal(v_start: u64, v_end: u64, v_s: &[u8]) -> u64 {
    let mut v_at: u64;
    if truth(u64::from(truth(u64::from(v_end.wrapping_sub(v_start) == 4u64)) && truth(u64::from(p_matches(v_start, v_end, 4u64, 1702195828u64, 0u64, 0u64, v_s) == 1u64)))) {
        return 1u64;
    }
    if truth(u64::from(truth(u64::from(v_end.wrapping_sub(v_start) == 5u64)) && truth(u64::from(p_matches(v_start, v_end, 5u64, 435728179558u64, 0u64, 0u64, v_s) == 1u64)))) {
        return 1u64;
    }
    if truth(u64::from(truth(u64::from(v_end.wrapping_sub(v_start) == 4u64)) && truth(u64::from(p_matches(v_start, v_end, 4u64, 1819047278u64, 0u64, 0u64, v_s) == 1u64)))) {
        return 1u64;
    }
    v_at = v_start;
    if truth(u64::from(truth(u64::from(v_at < v_end)) && truth(u64::from(p_byte(v_at, v_s) == 45u64)))) {
        v_at = v_at.wrapping_add(1u64);
    }
    if truth(u64::from(v_at == v_end)) {
        return 0u64;
    }
    if truth(u64::from(truth(u64::from(p_byte(v_at, v_s) == 48u64)) && truth(u64::from(v_at.wrapping_add(1u64) != v_end)))) {
        return 0u64;
    }
    while truth(u64::from(v_at < v_end)) {
        if truth(u64::from(truth(u64::from(p_byte(v_at, v_s) < 48u64)) || truth(u64::from(p_byte(v_at, v_s) > 57u64)))) {
            return 0u64;
        }
        v_at = v_at.wrapping_add(1u64);
    }
    return 1u64;
}

fn p_name_end(v_start: u64, v_end: u64, v_s: &[u8]) -> u64 {
    let mut v_at: u64;
    let mut v_ch: u64;
    if truth(u64::from(v_start >= v_end)) {
        return v_start;
    }
    v_ch = p_byte(v_start, v_s);
    if truth(u64::from(truth(u64::from(v_ch != 95u64)) && truth(u64::from((v_ch | 32u64).wrapping_sub(97u64) > 25u64)))) {
        return v_start;
    }
    v_at = v_start.wrapping_add(1u64);
    while truth(u64::from(v_at < v_end)) {
        v_ch = p_byte(v_at, v_s);
        if truth(u64::from(truth(u64::from(v_ch != 95u64)) && truth(u64::from((v_ch | 32u64).wrapping_sub(97u64) > 25u64)) && truth(u64::from(v_ch.wrapping_sub(48u64) > 9u64)))) {
            return v_at;
        }
        v_at = v_at.wrapping_add(1u64);
        if truth(u64::from(v_at.wrapping_sub(v_start) > 128u64)) {
            return v_start;
        }
    }
    return v_at;
}

fn p_initial(v_ch: u64) -> u64 {
    if truth(u64::from(truth(u64::from(v_ch == 95u64)) || truth(u64::from(truth(u64::from(v_ch >= 65u64)) && truth(u64::from(v_ch <= 90u64)))) || truth(u64::from(truth(u64::from(v_ch >= 97u64)) && truth(u64::from(v_ch <= 122u64)))))) {
        return 1u64;
    }
    return 0u64;
}

fn p_comment_end(mut v_start: u64, v_end: u64, v_s: &[u8]) -> u64 {
    let mut v_ch: u64;
    let mut v_escape: u64;
    let mut v_quote: u64;
    v_quote = 0u64;
    v_escape = 0u64;
    while truth(u64::from(v_start < v_end)) {
        v_ch = p_byte(v_start, v_s);
        if truth(u64::from(v_quote == 1u64)) {
            if truth(u64::from(v_escape == 1u64)) {
                v_escape = 0u64;
            } else {
                if truth(u64::from(v_ch == 92u64)) {
                    v_escape = 1u64;
                } else {
                    if truth(u64::from(v_ch == 34u64)) {
                        v_quote = 0u64;
                    }
                }
            }
        } else {
            if truth(u64::from(v_ch == 35u64)) {
                return v_start;
            }
            if truth(u64::from(v_ch == 34u64)) {
                v_quote = 1u64;
            }
        }
        v_start = v_start.wrapping_add(1u64);
    }
    return v_end;
}

fn p_equal(mut v_start: u64, v_end: u64, mut v_other: u64, v_stop: u64, v_s: &[u8]) -> u64 {
    if truth(u64::from(v_end.wrapping_sub(v_start) != v_stop.wrapping_sub(v_other))) {
        return 0u64;
    }
    while truth(u64::from(v_start < v_end)) {
        if truth(u64::from(p_byte(v_start, v_s) != p_byte(v_other, v_s))) {
            return 0u64;
        }
        v_start = v_start.wrapping_add(1u64);
        v_other = v_other.wrapping_add(1u64);
    }
    return 1u64;
}

fn p_matches(v_start: u64, v_end: u64, v_n: u64, v_a: u64, v_b: u64, v_c: u64, v_s: &[u8]) -> u64 {
    let mut v_i: u64;
    let mut v_shift: u64;
    let mut v_word: u64;
    if truth(u64::from(truth(u64::from(v_start > v_end)) || truth(u64::from(v_end.wrapping_sub(v_start) < v_n)))) {
        return 0u64;
    }
    v_i = 0u64;
    while truth(u64::from(v_i < v_n)) {
        v_word = v_a;
        v_shift = v_i.wrapping_mul(8u64);
        if truth(u64::from(v_i >= 8u64)) {
            v_word = v_b;
            v_shift = v_i.wrapping_sub(8u64).wrapping_mul(8u64);
        }
        if truth(u64::from(v_i >= 16u64)) {
            v_word = v_c;
            v_shift = v_i.wrapping_sub(16u64).wrapping_mul(8u64);
        }
        if truth(u64::from(p_byte(v_start.wrapping_add(v_i), v_s) != (shr(v_word, v_shift) & 255u64))) {
            return 0u64;
        }
        v_i = v_i.wrapping_add(1u64);
    }
    return 1u64;
}

fn p_emit(v_n: u64, v_a: u64, v_b: u64, v_c: u64, v_d: u64, v_e: u64, v_f: u64, v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_i: u64;
    let mut v_shift: u64;
    let mut v_word: u64;
    v_i = 0u64;
    while truth(u64::from(v_i < v_n)) {
        v_word = v_a;
        v_shift = v_i.wrapping_mul(8u64);
        if truth(u64::from(v_i >= 8u64)) {
            v_word = v_b;
            v_shift = v_i.wrapping_sub(8u64).wrapping_mul(8u64);
        }
        if truth(u64::from(v_i >= 16u64)) {
            v_word = v_c;
            v_shift = v_i.wrapping_sub(16u64).wrapping_mul(8u64);
        }
        if truth(u64::from(v_i >= 24u64)) {
            v_word = v_d;
            v_shift = v_i.wrapping_sub(24u64).wrapping_mul(8u64);
        }
        if truth(u64::from(v_i >= 32u64)) {
            v_word = v_e;
            v_shift = v_i.wrapping_sub(32u64).wrapping_mul(8u64);
        }
        if truth(u64::from(v_i >= 40u64)) {
            v_word = v_f;
            v_shift = v_i.wrapping_sub(40u64).wrapping_mul(8u64);
        }
        p_append((shr(v_word, v_shift) & 255u64), v_o, v_w);
        v_i = v_i.wrapping_add(1u64);
    }
    return 0u64;
}

fn p_json_preflight(v_start: u64, v_end: u64, v_maximum: u64, v_maximum_depth: u64, v_s: &[u8], v_w: &mut [u8]) -> u64 {
    let mut v_ch: u64;
    let mut v_clear: u64;
    let mut v_closing: u64;
    let mut v_depth: u64;
    let mut v_done: u64;
    let mut v_index: u64;
    let mut v_key_bound: u64;
    let mut v_kind: u64;
    let mut v_nodes: u64;
    let mut v_result: u64;
    let mut v_slot: u64;
    let mut v_slots: u64;
    let mut v_state: u64;
    let mut v_want_value: u64;
    if truth(u64::from(truth(u64::from(v_end > 8388608u64)) || truth(u64::from(p_length(v_w).wrapping_sub(4096u64) < 128u64)))) {
        return 3u64;
    }
    p_store_word(32u64.wrapping_add(4096u64), 0u64, v_w);
    if truth(u64::from(truth(u64::from(v_maximum < 1u64)) || truth(u64::from(v_maximum > 1048576u64)) || truth(u64::from(v_maximum_depth > 128u64)))) {
        return 3u64;
    }
    if truth(u64::from(p_length(v_w).wrapping_sub(4096u64) < 128u64.wrapping_add(v_maximum_depth.wrapping_add(1u64).wrapping_mul(32u64)))) {
        return 3u64;
    }
    v_key_bound = p_choose(u64::from(v_maximum < shr(v_end.wrapping_sub(v_start), 2u64).wrapping_add(1u64)), v_maximum, shr(v_end.wrapping_sub(v_start), 2u64).wrapping_add(1u64));
    v_slots = 2u64;
    while truth(u64::from(v_slots < v_key_bound.wrapping_mul(2u64))) {
        v_slots = v_slots.wrapping_mul(2u64);
    }
    if truth(u64::from(p_length(v_w).wrapping_sub(8192u64) < v_slots.wrapping_mul(8u64))) {
        return 3u64;
    }
    v_clear = 0u64;
    while truth(u64::from(v_clear < v_slots.wrapping_mul(8u64))) {
        p_store_word(v_clear.wrapping_add(8192u64), 0u64, v_w);
        v_clear = v_clear.wrapping_add(8u64);
    }
    p_store_word(0u64.wrapping_add(4096u64), v_start, v_w);
    v_nodes = 0u64;
    v_depth = 0u64;
    v_want_value = 1u64;
    v_done = 0u64;
    while truth(1u64) {
        v_index = p_json_whitespace(p_load_word(0u64.wrapping_add(4096u64), v_w), v_end, v_s);
        p_store_word(0u64.wrapping_add(4096u64), v_index, v_w);
        if truth(v_done) {
            if truth(u64::from(v_index == v_end)) {
                return 0u64;
            }
            p_store_word(32u64.wrapping_add(4096u64), 12u64, v_w);
            return 1u64;
        }
        if truth(v_want_value) {
            if truth(u64::from(v_index >= v_end)) {
                p_store_word(32u64.wrapping_add(4096u64), 9u64, v_w);
                return 1u64;
            }
            v_nodes = v_nodes.wrapping_add(1u64);
            if truth(u64::from(truth(u64::from(v_nodes > v_maximum)) || truth(u64::from(v_depth > v_maximum_depth)))) {
                return 2u64;
            }
            v_ch = p_byte(v_index, v_s);
            if truth(u64::from(truth(u64::from(v_ch == 91u64)) || truth(u64::from(v_ch == 123u64)))) {
                v_slot = 128u64.wrapping_add(v_depth.wrapping_mul(32u64));
                p_store_word(v_slot.wrapping_add(4096u64), p_choose(u64::from(v_ch == 91u64), 1u64, 2u64), v_w);
                p_store_word(v_slot.wrapping_add(8u64).wrapping_add(4096u64), 0u64, v_w);
                p_store_word(v_slot.wrapping_add(16u64).wrapping_add(4096u64), v_index.wrapping_add(1u64), v_w);
                v_depth = v_depth.wrapping_add(1u64);
                p_store_word(0u64.wrapping_add(4096u64), v_index.wrapping_add(1u64), v_w);
            } else {
                if truth(u64::from(v_ch == 34u64)) {
                    v_result = p_json_string_token(v_end, v_s, v_w);
                    if truth(u64::from(v_result != 0u64)) {
                        return 1u64;
                    }
                } else {
                    v_result = p_json_atom(v_index, v_end, v_s);
                    if truth(u64::from(v_result == 4294967295u64)) {
                        p_store_word(32u64.wrapping_add(4096u64), 10u64, v_w);
                        return 1u64;
                    }
                    p_store_word(0u64.wrapping_add(4096u64), v_result, v_w);
                }
                if truth(u64::from(v_depth == 0u64)) {
                    v_done = 1u64;
                } else {
                    p_store_word(128u64.wrapping_add(v_depth.wrapping_sub(1u64).wrapping_mul(32u64)).wrapping_add(8u64).wrapping_add(4096u64), 5u64, v_w);
                }
            }
            v_want_value = 0u64;
        } else {
            if truth(u64::from(v_depth == 0u64)) {
                p_store_word(32u64.wrapping_add(4096u64), 13u64, v_w);
                return 1u64;
            }
            v_slot = 128u64.wrapping_add(v_depth.wrapping_sub(1u64).wrapping_mul(32u64));
            v_kind = p_load_word(v_slot.wrapping_add(4096u64), v_w);
            v_state = p_load_word(v_slot.wrapping_add(8u64).wrapping_add(4096u64), v_w);
            v_ch = 256u64;
            if truth(u64::from(v_index < v_end)) {
                v_ch = p_byte(v_index, v_s);
            }
            v_closing = 0u64;
            if truth(u64::from(v_kind == 1u64)) {
                if truth(u64::from(truth(u64::from(v_state == 0u64)) || truth(u64::from(v_state == 1u64)))) {
                    if truth(u64::from(truth(u64::from(v_state == 0u64)) && truth(u64::from(v_ch == 93u64)))) {
                        v_closing = 1u64;
                    } else {
                        p_store_word(v_slot.wrapping_add(8u64).wrapping_add(4096u64), 4u64, v_w);
                        v_want_value = 1u64;
                    }
                } else {
                    if truth(u64::from(v_state != 5u64)) {
                        p_store_word(32u64.wrapping_add(4096u64), 15u64, v_w);
                        return 1u64;
                    }
                    if truth(u64::from(v_ch == 44u64)) {
                        p_store_word(0u64.wrapping_add(4096u64), v_index.wrapping_add(1u64), v_w);
                        p_store_word(v_slot.wrapping_add(8u64).wrapping_add(4096u64), 1u64, v_w);
                    } else {
                        if truth(u64::from(v_ch == 93u64)) {
                            v_closing = 1u64;
                        } else {
                            p_store_word(32u64.wrapping_add(4096u64), 14u64, v_w);
                            return 1u64;
                        }
                    }
                }
            } else {
                if truth(u64::from(truth(u64::from(v_state == 0u64)) || truth(u64::from(v_state == 1u64)))) {
                    if truth(u64::from(truth(u64::from(v_state == 0u64)) && truth(u64::from(v_ch == 125u64)))) {
                        v_closing = 1u64;
                    } else {
                        if truth(u64::from(v_ch != 34u64)) {
                            p_store_word(32u64.wrapping_add(4096u64), 16u64, v_w);
                            return 1u64;
                        }
                        v_result = p_json_string_token(v_end, v_s, v_w);
                        if truth(u64::from(v_result != 0u64)) {
                            return 1u64;
                        }
                        v_result = p_json_insert_key(v_slots, p_load_word(v_slot.wrapping_add(16u64).wrapping_add(4096u64), v_w), v_index.wrapping_add(1u64), v_end, v_s, v_w);
                        if truth(u64::from(v_result != 0u64)) {
                            return v_result;
                        }
                        p_store_word(v_slot.wrapping_add(8u64).wrapping_add(4096u64), 2u64, v_w);
                    }
                } else {
                    if truth(u64::from(v_state == 2u64)) {
                        if truth(u64::from(v_ch != 58u64)) {
                            p_store_word(32u64.wrapping_add(4096u64), 17u64, v_w);
                            return 1u64;
                        }
                        p_store_word(0u64.wrapping_add(4096u64), v_index.wrapping_add(1u64), v_w);
                        p_store_word(v_slot.wrapping_add(8u64).wrapping_add(4096u64), 3u64, v_w);
                    } else {
                        if truth(u64::from(v_state == 3u64)) {
                            p_store_word(v_slot.wrapping_add(8u64).wrapping_add(4096u64), 4u64, v_w);
                            v_want_value = 1u64;
                        } else {
                            if truth(u64::from(v_state != 5u64)) {
                                p_store_word(32u64.wrapping_add(4096u64), 19u64, v_w);
                                return 1u64;
                            }
                            if truth(u64::from(v_ch == 44u64)) {
                                p_store_word(0u64.wrapping_add(4096u64), v_index.wrapping_add(1u64), v_w);
                                p_store_word(v_slot.wrapping_add(8u64).wrapping_add(4096u64), 1u64, v_w);
                            } else {
                                if truth(u64::from(v_ch == 125u64)) {
                                    v_closing = 1u64;
                                } else {
                                    p_store_word(32u64.wrapping_add(4096u64), 18u64, v_w);
                                    return 1u64;
                                }
                            }
                        }
                    }
                }
            }
            if truth(v_closing) {
                p_store_word(0u64.wrapping_add(4096u64), v_index.wrapping_add(1u64), v_w);
                v_depth = v_depth.wrapping_sub(1u64);
                if truth(u64::from(v_depth == 0u64)) {
                    v_done = 1u64;
                } else {
                    p_store_word(128u64.wrapping_add(v_depth.wrapping_sub(1u64).wrapping_mul(32u64)).wrapping_add(8u64).wrapping_add(4096u64), 5u64, v_w);
                }
            }
        }
    }
    p_store_word(32u64.wrapping_add(4096u64), 13u64, v_w);
    return 1u64;
}

fn p_json_whitespace(mut v_index: u64, v_end: u64, v_s: &[u8]) -> u64 {
    let mut v_ch: u64;
    let mut v_going: u64;
    v_going = 1u64;
    while truth(u64::from(truth(v_going) && truth(u64::from(v_index < v_end)))) {
        v_ch = p_byte(v_index, v_s);
        if truth(u64::from(truth(u64::from(v_ch == 32u64)) || truth(u64::from(v_ch == 9u64)) || truth(u64::from(v_ch == 10u64)) || truth(u64::from(v_ch == 13u64)))) {
            v_index = v_index.wrapping_add(1u64);
        } else {
            v_going = 0u64;
        }
    }
    return v_index;
}

fn p_json_atom(mut v_index: u64, v_end: u64, v_s: &[u8]) -> u64 {
    let mut v_ch: u64;
    let mut v_going: u64;
    let mut v_size: u64;
    v_size = v_end;
    if truth(u64::from(v_size.wrapping_sub(v_index) >= 4u64)) {
        if truth(u64::from(truth(u64::from(p_byte(v_index, v_s) == 116u64)) && truth(u64::from(p_byte(v_index.wrapping_add(1u64), v_s) == 114u64)) && truth(u64::from(p_byte(v_index.wrapping_add(2u64), v_s) == 117u64)) && truth(u64::from(p_byte(v_index.wrapping_add(3u64), v_s) == 101u64)))) {
            return v_index.wrapping_add(4u64);
        }
        if truth(u64::from(truth(u64::from(p_byte(v_index, v_s) == 110u64)) && truth(u64::from(p_byte(v_index.wrapping_add(1u64), v_s) == 117u64)) && truth(u64::from(p_byte(v_index.wrapping_add(2u64), v_s) == 108u64)) && truth(u64::from(p_byte(v_index.wrapping_add(3u64), v_s) == 108u64)))) {
            return v_index.wrapping_add(4u64);
        }
    }
    if truth(u64::from(v_size.wrapping_sub(v_index) >= 5u64)) {
        if truth(u64::from(truth(u64::from(p_byte(v_index, v_s) == 102u64)) && truth(u64::from(p_byte(v_index.wrapping_add(1u64), v_s) == 97u64)) && truth(u64::from(p_byte(v_index.wrapping_add(2u64), v_s) == 108u64)) && truth(u64::from(p_byte(v_index.wrapping_add(3u64), v_s) == 115u64)) && truth(u64::from(p_byte(v_index.wrapping_add(4u64), v_s) == 101u64)))) {
            return v_index.wrapping_add(5u64);
        }
    }
    if truth(u64::from(p_byte(v_index, v_s) == 45u64)) {
        v_index = v_index.wrapping_add(1u64);
    }
    if truth(u64::from(v_index >= v_size)) {
        return 4294967295u64;
    }
    v_ch = p_byte(v_index, v_s);
    if truth(u64::from(truth(u64::from(v_ch < 48u64)) || truth(u64::from(v_ch > 57u64)))) {
        return 4294967295u64;
    }
    if truth(u64::from(v_ch == 48u64)) {
        return v_index.wrapping_add(1u64);
    }
    v_going = 1u64;
    while truth(u64::from(truth(v_going) && truth(u64::from(v_index < v_size)))) {
        v_ch = p_byte(v_index, v_s);
        if truth(u64::from(truth(u64::from(v_ch >= 48u64)) && truth(u64::from(v_ch <= 57u64)))) {
            v_index = v_index.wrapping_add(1u64);
        } else {
            v_going = 0u64;
        }
    }
    return v_index;
}

fn p_json_string_token(v_end: u64, v_s: &[u8], v_w: &mut [u8]) -> u64 {
    let mut v_cp: u64;
    let mut v_going: u64;
    let mut v_hash: u64;
    let mut v_index: u64;
    let mut v_unit: u64;
    v_index = p_load_word(0u64.wrapping_add(4096u64), v_w).wrapping_add(1u64);
    v_hash = 14695981039346656037u64;
    v_going = 1u64;
    while truth(v_going) {
        v_unit = p_json_decoded(v_index, v_end, v_s);
        v_cp = (v_unit & 4294967295u64);
        if truth(u64::from(v_cp == 1114113u64)) {
            p_store_word(32u64.wrapping_add(4096u64), shr(v_unit, 32u64), v_w);
            return 1u64;
        }
        v_index = shr(v_unit, 32u64);
        if truth(u64::from(v_cp == 1114112u64)) {
            v_going = 0u64;
        } else {
            v_hash = (v_hash ^ v_cp).wrapping_mul(1099511628211u64);
        }
    }
    p_store_word(0u64.wrapping_add(4096u64), v_index, v_w);
    p_store_word(40u64.wrapping_add(4096u64), v_hash, v_w);
    return 0u64;
}

fn p_json_insert_key(v_slots: u64, v_scope: u64, v_start: u64, v_end: u64, v_s: &[u8], v_w: &mut [u8]) -> u64 {
    let mut v_item: u64;
    let mut v_probes: u64;
    let mut v_slot: u64;
    v_slot = ((p_load_word(40u64.wrapping_add(4096u64), v_w) ^ v_scope.wrapping_mul(1099511628211u64)) & v_slots.wrapping_sub(1u64));
    v_probes = 0u64;
    while truth(u64::from(v_probes < v_slots)) {
        v_item = p_load_word(v_slot.wrapping_mul(8u64).wrapping_add(8192u64), v_w);
        if truth(u64::from(v_item == 0u64)) {
            p_store_word(v_slot.wrapping_mul(8u64).wrapping_add(8192u64), (shl(v_scope, 32u64) | v_start), v_w);
            return 0u64;
        }
        if truth(u64::from(shr(v_item, 32u64) == v_scope)) {
            if truth(u64::from(p_json_same_key((v_item & 4294967295u64), v_start, v_end, v_s) == 1u64)) {
                return 4u64;
            }
        }
        v_slot = (v_slot.wrapping_add(1u64) & v_slots.wrapping_sub(1u64));
        v_probes = v_probes.wrapping_add(1u64);
    }
    return 3u64;
}

fn p_json_same_key(mut v_left: u64, mut v_right: u64, v_end: u64, v_s: &[u8]) -> u64 {
    let mut v_cp: u64;
    let mut v_going: u64;
    let mut v_l: u64;
    let mut v_r: u64;
    v_going = 1u64;
    while truth(v_going) {
        v_l = p_json_decoded(v_left, v_end, v_s);
        v_r = p_json_decoded(v_right, v_end, v_s);
        v_cp = (v_l & 4294967295u64);
        if truth(u64::from(v_cp != (v_r & 4294967295u64))) {
            return 0u64;
        }
        if truth(u64::from(v_cp == 1114112u64)) {
            return 1u64;
        }
        if truth(u64::from(v_cp == 1114113u64)) {
            return 0u64;
        }
        v_left = shr(v_l, 32u64);
        v_right = shr(v_r, 32u64);
    }
    return 0u64;
}

fn p_json_hex4(v_index: u64, v_end: u64, v_s: &[u8]) -> u64 {
    let mut v_ch: u64;
    let mut v_count: u64;
    let mut v_digit: u64;
    let mut v_value: u64;
    if truth(u64::from(v_index.wrapping_add(4u64) > v_end)) {
        return 4294967295u64;
    }
    v_count = 0u64;
    v_value = 0u64;
    while truth(u64::from(v_count < 4u64)) {
        v_ch = p_byte(v_index.wrapping_add(v_count), v_s);
        v_digit = 16u64;
        if truth(u64::from(truth(u64::from(v_ch >= 48u64)) && truth(u64::from(v_ch <= 57u64)))) {
            v_digit = v_ch.wrapping_sub(48u64);
        }
        if truth(u64::from(truth(u64::from(v_ch >= 65u64)) && truth(u64::from(v_ch <= 70u64)))) {
            v_digit = v_ch.wrapping_sub(55u64);
        }
        if truth(u64::from(truth(u64::from(v_ch >= 97u64)) && truth(u64::from(v_ch <= 102u64)))) {
            v_digit = v_ch.wrapping_sub(87u64);
        }
        if truth(u64::from(v_digit == 16u64)) {
            return 4294967295u64;
        }
        v_value = v_value.wrapping_mul(16u64).wrapping_add(v_digit);
        v_count = v_count.wrapping_add(1u64);
    }
    return v_value;
}

fn p_json_decoded(mut v_index: u64, v_end: u64, v_s: &[u8]) -> u64 {
    let mut v_ch: u64;
    let mut v_characters: u64;
    let mut v_count: u64;
    let mut v_cp: u64;
    let mut v_cursor: u64;
    let mut v_esc: u64;
    let mut v_low: u64;
    let mut v_minimum: u64;
    let mut v_needed: u64;
    let mut v_size: u64;
    let mut v_unit: u64;
    v_size = v_end;
    if truth(u64::from(v_index >= v_size)) {
        return (shl(8u64, 32u64) | 1114113u64);
    }
    v_ch = p_byte(v_index, v_s);
    v_index = v_index.wrapping_add(1u64);
    if truth(u64::from(v_ch == 34u64)) {
        return (shl(v_index, 32u64) | 1114112u64);
    }
    if truth(u64::from(v_ch < 32u64)) {
        return (shl(2u64, 32u64) | 1114113u64);
    }
    if truth(u64::from(v_ch == 92u64)) {
        if truth(u64::from(v_index >= v_size)) {
            return (shl(3u64, 32u64) | 1114113u64);
        }
        v_esc = p_byte(v_index, v_s);
        v_index = v_index.wrapping_add(1u64);
        if truth(u64::from(truth(u64::from(v_esc == 34u64)) || truth(u64::from(v_esc == 92u64)) || truth(u64::from(v_esc == 47u64)))) {
            return (shl(v_index, 32u64) | v_esc);
        }
        if truth(u64::from(v_esc == 98u64)) {
            return (shl(v_index, 32u64) | 8u64);
        }
        if truth(u64::from(v_esc == 102u64)) {
            return (shl(v_index, 32u64) | 12u64);
        }
        if truth(u64::from(v_esc == 110u64)) {
            return (shl(v_index, 32u64) | 10u64);
        }
        if truth(u64::from(v_esc == 114u64)) {
            return (shl(v_index, 32u64) | 13u64);
        }
        if truth(u64::from(v_esc == 116u64)) {
            return (shl(v_index, 32u64) | 9u64);
        }
        if truth(u64::from(truth(u64::from(v_esc != 117u64)) || truth(u64::from(v_index.wrapping_add(4u64) > v_size)))) {
            return (shl(4u64, 32u64) | 1114113u64);
        }
        v_cursor = v_index;
        v_characters = 0u64;
        while truth(u64::from(truth(u64::from(v_cursor < v_size)) && truth(u64::from(v_characters < 4u64)))) {
            v_unit = p_byte(v_cursor, v_s);
            if truth(u64::from(truth(u64::from(v_unit < 128u64)) || truth(u64::from(v_unit >= 192u64)))) {
                v_characters = v_characters.wrapping_add(1u64);
            }
            v_cursor = v_cursor.wrapping_add(1u64);
        }
        if truth(u64::from(v_characters < 4u64)) {
            return (shl(4u64, 32u64) | 1114113u64);
        }
        v_cp = p_json_hex4(v_index, v_end, v_s);
        if truth(u64::from(v_cp == 4294967295u64)) {
            return (shl(5u64, 32u64) | 1114113u64);
        }
        v_index = v_index.wrapping_add(4u64);
        if truth(u64::from(truth(u64::from(v_cp >= 55296u64)) && truth(u64::from(v_cp <= 56319u64)))) {
            if truth(u64::from(v_index.wrapping_add(6u64) > v_size)) {
                return (shl(6u64, 32u64) | 1114113u64);
            }
            if truth(u64::from(truth(u64::from(p_byte(v_index, v_s) != 92u64)) || truth(u64::from(p_byte(v_index.wrapping_add(1u64), v_s) != 117u64)))) {
                return (shl(6u64, 32u64) | 1114113u64);
            }
            v_low = p_json_hex4(v_index.wrapping_add(2u64), v_end, v_s);
            if truth(u64::from(truth(u64::from(v_low < 56320u64)) || truth(u64::from(v_low > 57343u64)))) {
                return (shl(6u64, 32u64) | 1114113u64);
            }
            v_cp = 65536u64.wrapping_add(v_cp.wrapping_sub(55296u64).wrapping_mul(1024u64)).wrapping_add(v_low).wrapping_sub(56320u64);
            v_index = v_index.wrapping_add(6u64);
        } else {
            if truth(u64::from(truth(u64::from(v_cp >= 56320u64)) && truth(u64::from(v_cp <= 57343u64)))) {
                return (shl(7u64, 32u64) | 1114113u64);
            }
        }
        return (shl(v_index, 32u64) | v_cp);
    }
    if truth(u64::from(v_ch < 128u64)) {
        return (shl(v_index, 32u64) | v_ch);
    }
    v_needed = 0u64;
    v_minimum = 0u64;
    v_cp = 0u64;
    if truth(u64::from(truth(u64::from(v_ch >= 194u64)) && truth(u64::from(v_ch <= 223u64)))) {
        v_needed = 1u64;
        v_minimum = 128u64;
        v_cp = (v_ch & 31u64);
    }
    if truth(u64::from(truth(u64::from(v_ch >= 224u64)) && truth(u64::from(v_ch <= 239u64)))) {
        v_needed = 2u64;
        v_minimum = 2048u64;
        v_cp = (v_ch & 15u64);
    }
    if truth(u64::from(truth(u64::from(v_ch >= 240u64)) && truth(u64::from(v_ch <= 244u64)))) {
        v_needed = 3u64;
        v_minimum = 65536u64;
        v_cp = (v_ch & 7u64);
    }
    if truth(u64::from(truth(u64::from(v_needed == 0u64)) || truth(u64::from(v_index.wrapping_add(v_needed) > v_size)))) {
        return (shl(20u64, 32u64) | 1114113u64);
    }
    v_count = 0u64;
    while truth(u64::from(v_count < v_needed)) {
        v_ch = p_byte(v_index, v_s);
        if truth(u64::from(truth(u64::from(v_ch < 128u64)) || truth(u64::from(v_ch > 191u64)))) {
            return (shl(20u64, 32u64) | 1114113u64);
        }
        v_cp = v_cp.wrapping_mul(64u64).wrapping_add((v_ch & 63u64));
        v_index = v_index.wrapping_add(1u64);
        v_count = v_count.wrapping_add(1u64);
    }
    if truth(u64::from(truth(u64::from(v_cp < v_minimum)) || truth(u64::from(v_cp > 1114111u64)))) {
        return (shl(20u64, 32u64) | 1114113u64);
    }
    if truth(u64::from(truth(u64::from(v_cp >= 55296u64)) && truth(u64::from(v_cp <= 57343u64)))) {
        return (shl(20u64, 32u64) | 1114113u64);
    }
    return (shl(v_index, 32u64) | v_cp);
}

fn p_literal_0(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388592u64)) || truth(u64::from(v_at.wrapping_add(16u64) > p_length(v_o))))) {
        return p_emit(16u64, 7598807797348049452u64, 9033476732819304047u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store_word(v_at.wrapping_add(0u64), 7598807797348049452u64, v_o);
    p_store_word(v_at.wrapping_add(8u64), 9033476732819304047u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(16u64), v_w);
    return 0u64;
}

fn p_literal_1(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388606u64)) || truth(u64::from(v_at.wrapping_add(2u64) > p_length(v_o))))) {
        return p_emit(2u64, 32093u64, 0u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store(v_at.wrapping_add(0u64), 93u64, v_o);
    p_store(v_at.wrapping_add(1u64), 125u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(2u64), v_w);
    return 0u64;
}

fn p_literal_2(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388597u64)) || truth(u64::from(v_at.wrapping_add(11u64) > p_length(v_o))))) {
        return p_emit(11u64, 8390891584591569452u64, 3809907u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store_word(v_at.wrapping_add(0u64), 8390891584591569452u64, v_o);
    p_store_word(v_at.wrapping_add(3u64), 4189037547381289080u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(11u64), v_w);
    return 0u64;
}

fn p_literal_3(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388597u64)) || truth(u64::from(v_at.wrapping_add(11u64) > p_length(v_o))))) {
        return p_emit(11u64, 7020378893159965307u64, 2243106u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store_word(v_at.wrapping_add(0u64), 7020378893159965307u64, v_o);
    p_store_word(v_at.wrapping_add(3u64), 2466321547781302371u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(11u64), v_w);
    return 0u64;
}

fn p_literal_4(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388596u64)) || truth(u64::from(v_at.wrapping_add(12u64) > p_length(v_o))))) {
        return p_emit(12u64, 7815263158106467362u64, 574235237u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store_word(v_at.wrapping_add(0u64), 7815263158106467362u64, v_o);
    p_store_word(v_at.wrapping_add(4u64), 2466321564945441903u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(12u64), v_w);
    return 0u64;
}

fn p_literal_5(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388594u64)) || truth(u64::from(v_at.wrapping_add(14u64) > p_length(v_o))))) {
        return p_emit(14u64, 7598807797348049452u64, 100305244221039u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store_word(v_at.wrapping_add(0u64), 7598807797348049452u64, v_o);
    p_store_word(v_at.wrapping_add(6u64), 6573604485270038900u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(14u64), v_w);
    return 0u64;
}

fn p_literal_6(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388599u64)) || truth(u64::from(v_at.wrapping_add(9u64) > p_length(v_o))))) {
        return p_emit(9u64, 4189022123868430971u64, 34u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store_word(v_at.wrapping_add(0u64), 4189022123868430971u64, v_o);
    p_store_word(v_at.wrapping_add(1u64), 2466321564960910882u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(9u64), v_w);
    return 0u64;
}

fn p_literal_7(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388597u64)) || truth(u64::from(v_at.wrapping_add(11u64) > p_length(v_o))))) {
        return p_emit(11u64, 7881706585693760546u64, 3809907u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store_word(v_at.wrapping_add(0u64), 7881706585693760546u64, v_o);
    p_store_word(v_at.wrapping_add(3u64), 4189037517031498096u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(11u64), v_w);
    return 0u64;
}

fn p_literal_8(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388597u64)) || truth(u64::from(v_at.wrapping_add(11u64) > p_length(v_o))))) {
        return p_emit(11u64, 7958552634295722540u64, 3809907u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store_word(v_at.wrapping_add(0u64), 7958552634295722540u64, v_o);
    p_store_word(v_at.wrapping_add(3u64), 4189037521611879525u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(11u64), v_w);
    return 0u64;
}

fn p_literal_9(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388597u64)) || truth(u64::from(v_at.wrapping_add(11u64) > p_length(v_o))))) {
        return p_emit(11u64, 8386658421572969004u64, 3809907u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store_word(v_at.wrapping_add(0u64), 8386658421572969004u64, v_o);
    p_store_word(v_at.wrapping_add(3u64), 4189037547128972902u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(11u64), v_w);
    return 0u64;
}

fn p_literal_10(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388598u64)) || truth(u64::from(v_at.wrapping_add(10u64) > p_length(v_o))))) {
        return p_emit(10u64, 2484142513865433644u64, 8762u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store_word(v_at.wrapping_add(0u64), 2484142513865433644u64, v_o);
    p_store_word(v_at.wrapping_add(2u64), 2466321650945388133u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(10u64), v_w);
    return 0u64;
}

fn p_literal_11(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388592u64)) || truth(u64::from(v_at.wrapping_add(16u64) > p_length(v_o))))) {
        return p_emit(16u64, 7958552634295722540u64, 4189037521326271583u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store_word(v_at.wrapping_add(0u64), 7958552634295722540u64, v_o);
    p_store_word(v_at.wrapping_add(8u64), 4189037521326271583u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(16u64), v_w);
    return 0u64;
}

fn p_literal_12(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388597u64)) || truth(u64::from(v_at.wrapping_add(11u64) > p_length(v_o))))) {
        return p_emit(11u64, 8316850467080643116u64, 5978658u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store_word(v_at.wrapping_add(0u64), 8316850467080643116u64, v_o);
    p_store_word(v_at.wrapping_add(3u64), 6573604485218922348u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(11u64), v_w);
    return 0u64;
}

fn p_literal_13(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388601u64)) || truth(u64::from(v_at.wrapping_add(7u64) > p_length(v_o))))) {
        return p_emit(7u64, 9634068596073083u64, 0u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store(v_at.wrapping_add(0u64), 123u64, v_o);
    p_store(v_at.wrapping_add(1u64), 34u64, v_o);
    p_store(v_at.wrapping_add(2u64), 105u64, v_o);
    p_store(v_at.wrapping_add(3u64), 100u64, v_o);
    p_store(v_at.wrapping_add(4u64), 34u64, v_o);
    p_store(v_at.wrapping_add(5u64), 58u64, v_o);
    p_store(v_at.wrapping_add(6u64), 34u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(7u64), v_w);
    return 0u64;
}

fn p_literal_14(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388600u64)) || truth(u64::from(v_at.wrapping_add(8u64) > p_length(v_o))))) {
        return p_emit(8u64, 6573604485303575084u64, 0u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store_word(v_at.wrapping_add(0u64), 6573604485303575084u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(8u64), v_w);
    return 0u64;
}

fn p_literal_15(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388578u64)) || truth(u64::from(v_at.wrapping_add(30u64) > p_length(v_o))))) {
        return p_emit(30u64, 2480764749816671325u64, 2466321612234980154u64, 7022838241882826098u64, 63919639328108u64, 0u64, 0u64, v_o, v_w);
    }
    p_store_word(v_at.wrapping_add(0u64), 2480764749816671325u64, v_o);
    p_store_word(v_at.wrapping_add(8u64), 2466321612234980154u64, v_o);
    p_store_word(v_at.wrapping_add(16u64), 7022838241882826098u64, v_o);
    p_store_word(v_at.wrapping_add(22u64), 4189037483006910838u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(30u64), v_w);
    return 0u64;
}

fn p_literal_16(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388606u64)) || truth(u64::from(v_at.wrapping_add(2u64) > p_length(v_o))))) {
        return p_emit(2u64, 32125u64, 0u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store(v_at.wrapping_add(0u64), 125u64, v_o);
    p_store(v_at.wrapping_add(1u64), 125u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(2u64), v_w);
    return 0u64;
}

fn p_literal_17(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388586u64)) || truth(u64::from(v_at.wrapping_add(22u64) > p_length(v_o))))) {
        return p_emit(22u64, 2480764749816671325u64, 2466321612234980154u64, 48526426731882u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store_word(v_at.wrapping_add(0u64), 2480764749816671325u64, v_o);
    p_store_word(v_at.wrapping_add(8u64), 2466321612234980154u64, v_o);
    p_store_word(v_at.wrapping_add(14u64), 3180227902300627514u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(22u64), v_w);
    return 0u64;
}

fn p_literal_18(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388576u64)) || truth(u64::from(v_at.wrapping_add(32u64) > p_length(v_o))))) {
        return p_emit(32u64, 2480764749816671325u64, 2466321612234980154u64, 3180219063139922530u64, 2466321560683635490u64, 0u64, 0u64, v_o, v_w);
    }
    p_store_word(v_at.wrapping_add(0u64), 2480764749816671325u64, v_o);
    p_store_word(v_at.wrapping_add(8u64), 2466321612234980154u64, v_o);
    p_store_word(v_at.wrapping_add(16u64), 3180219063139922530u64, v_o);
    p_store_word(v_at.wrapping_add(24u64), 2466321560683635490u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(32u64), v_w);
    return 0u64;
}

fn p_literal_19(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388598u64)) || truth(u64::from(v_at.wrapping_add(10u64) > p_length(v_o))))) {
        return p_emit(10u64, 2481031944027122722u64, 31546u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store_word(v_at.wrapping_add(0u64), 2481031944027122722u64, v_o);
    p_store_word(v_at.wrapping_add(2u64), 8879447472857445410u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(10u64), v_w);
    return 0u64;
}

fn p_literal_20(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388598u64)) || truth(u64::from(v_at.wrapping_add(10u64) > p_length(v_o))))) {
        return p_emit(10u64, 2478514079327726717u64, 31546u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store_word(v_at.wrapping_add(0u64), 2478514079327726717u64, v_o);
    p_store_word(v_at.wrapping_add(2u64), 8879447434437879074u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(10u64), v_w);
    return 0u64;
}

fn p_literal_21(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388605u64)) || truth(u64::from(v_at.wrapping_add(3u64) > p_length(v_o))))) {
        return p_emit(3u64, 8224125u64, 0u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store(v_at.wrapping_add(0u64), 125u64, v_o);
    p_store(v_at.wrapping_add(1u64), 125u64, v_o);
    p_store(v_at.wrapping_add(2u64), 125u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(3u64), v_w);
    return 0u64;
}

fn p_literal_22(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388578u64)) || truth(u64::from(v_at.wrapping_add(30u64) > p_length(v_o))))) {
        return p_emit(30u64, 2480764749816671325u64, 2466321612234980154u64, 7143320485388972660u64, 37633080517743u64, 0u64, 0u64, v_o, v_w);
    }
    p_store_word(v_at.wrapping_add(0u64), 2480764749816671325u64, v_o);
    p_store_word(v_at.wrapping_add(8u64), 2466321612234980154u64, v_o);
    p_store_word(v_at.wrapping_add(16u64), 7143320485388972660u64, v_o);
    p_store_word(v_at.wrapping_add(22u64), 2466321564810830626u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(30u64), v_w);
    return 0u64;
}

fn p_literal_23(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388605u64)) || truth(u64::from(v_at.wrapping_add(3u64) > p_length(v_o))))) {
        return p_emit(3u64, 8224034u64, 0u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store(v_at.wrapping_add(0u64), 34u64, v_o);
    p_store(v_at.wrapping_add(1u64), 125u64, v_o);
    p_store(v_at.wrapping_add(2u64), 125u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(3u64), v_w);
    return 0u64;
}

fn p_literal_24(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388601u64)) || truth(u64::from(v_at.wrapping_add(7u64) > p_length(v_o))))) {
        return p_emit(7u64, 16363432230986363u64, 0u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store(v_at.wrapping_add(0u64), 123u64, v_o);
    p_store(v_at.wrapping_add(1u64), 34u64, v_o);
    p_store(v_at.wrapping_add(2u64), 111u64, v_o);
    p_store(v_at.wrapping_add(3u64), 117u64, v_o);
    p_store(v_at.wrapping_add(4u64), 116u64, v_o);
    p_store(v_at.wrapping_add(5u64), 34u64, v_o);
    p_store(v_at.wrapping_add(6u64), 58u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(7u64), v_w);
    return 0u64;
}

fn p_literal_25(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388606u64)) || truth(u64::from(v_at.wrapping_add(2u64) > p_length(v_o))))) {
        return p_emit(2u64, 23899u64, 0u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store(v_at.wrapping_add(0u64), 91u64, v_o);
    p_store(v_at.wrapping_add(1u64), 93u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(2u64), v_w);
    return 0u64;
}

fn p_literal_26(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388567u64)) || truth(u64::from(v_at.wrapping_add(41u64) > p_length(v_o))))) {
        return p_emit(41u64, 7143335878552658476u64, 6999205297381404271u64, 3196811615747139442u64, 4189037538825232674u64, 2478516278289375867u64, 58u64, v_o, v_w);
    }
    p_store_word(v_at.wrapping_add(0u64), 7143335878552658476u64, v_o);
    p_store_word(v_at.wrapping_add(8u64), 6999205297381404271u64, v_o);
    p_store_word(v_at.wrapping_add(16u64), 3196811615747139442u64, v_o);
    p_store_word(v_at.wrapping_add(24u64), 4189037538825232674u64, v_o);
    p_store_word(v_at.wrapping_add(32u64), 2478516278289375867u64, v_o);
    p_store_word(v_at.wrapping_add(33u64), 4189022158411888162u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(41u64), v_w);
    return 0u64;
}

fn p_literal_27(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388588u64)) || truth(u64::from(v_at.wrapping_add(20u64) > p_length(v_o))))) {
        return p_emit(20u64, 7143335878552658476u64, 8241906366016154721u64, 975336295u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store_word(v_at.wrapping_add(0u64), 7143335878552658476u64, v_o);
    p_store_word(v_at.wrapping_add(8u64), 8241906366016154721u64, v_o);
    p_store_word(v_at.wrapping_add(12u64), 4189037491545776684u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(20u64), v_w);
    return 0u64;
}

fn p_literal_28(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388586u64)) || truth(u64::from(v_at.wrapping_add(22u64) > p_length(v_o))))) {
        return p_emit(22u64, 2482453664105570860u64, 8386668381597760314u64, 37633081110377u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store_word(v_at.wrapping_add(0u64), 2482453664105570860u64, v_o);
    p_store_word(v_at.wrapping_add(8u64), 8386668381597760314u64, v_o);
    p_store_word(v_at.wrapping_add(14u64), 2466321603649696867u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(22u64), v_w);
    return 0u64;
}

fn p_literal_29(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388601u64)) || truth(u64::from(v_at.wrapping_add(7u64) > p_length(v_o))))) {
        return p_emit(7u64, 9634068797792812u64, 0u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store(v_at.wrapping_add(0u64), 44u64, v_o);
    p_store(v_at.wrapping_add(1u64), 34u64, v_o);
    p_store(v_at.wrapping_add(2u64), 111u64, v_o);
    p_store(v_at.wrapping_add(3u64), 112u64, v_o);
    p_store(v_at.wrapping_add(4u64), 34u64, v_o);
    p_store(v_at.wrapping_add(5u64), 58u64, v_o);
    p_store(v_at.wrapping_add(6u64), 34u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(7u64), v_w);
    return 0u64;
}

fn p_literal_30(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388599u64)) || truth(u64::from(v_at.wrapping_add(9u64) > p_length(v_o))))) {
        return p_emit(9u64, 2482441560564837410u64, 58u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store_word(v_at.wrapping_add(0u64), 2482441560564837410u64, v_o);
    p_store_word(v_at.wrapping_add(1u64), 4189037491545776684u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(9u64), v_w);
    return 0u64;
}

fn p_literal_31(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388599u64)) || truth(u64::from(v_at.wrapping_add(9u64) > p_length(v_o))))) {
        return p_emit(9u64, 2482453664105570860u64, 58u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store_word(v_at.wrapping_add(0u64), 2482453664105570860u64, v_o);
    p_store_word(v_at.wrapping_add(1u64), 4189037538825232674u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(9u64), v_w);
    return 0u64;
}

fn p_literal_32(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388606u64)) || truth(u64::from(v_at.wrapping_add(2u64) > p_length(v_o))))) {
        return p_emit(2u64, 32123u64, 0u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store(v_at.wrapping_add(0u64), 123u64, v_o);
    p_store(v_at.wrapping_add(1u64), 125u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(2u64), v_w);
    return 0u64;
}

fn p_literal_33(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388598u64)) || truth(u64::from(v_at.wrapping_add(10u64) > p_length(v_o))))) {
        return p_emit(10u64, 2482720789563012130u64, 8762u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store_word(v_at.wrapping_add(0u64), 2482720789563012130u64, v_o);
    p_store_word(v_at.wrapping_add(2u64), 2466321629251596897u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(10u64), v_w);
    return 0u64;
}

fn p_literal_34(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388599u64)) || truth(u64::from(v_at.wrapping_add(9u64) > p_length(v_o))))) {
        return p_emit(9u64, 4189022137156379180u64, 34u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store_word(v_at.wrapping_add(0u64), 4189022137156379180u64, v_o);
    p_store_word(v_at.wrapping_add(1u64), 2466321565012816930u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(9u64), v_w);
    return 0u64;
}

fn p_literal_35(v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    v_at = p_load_word(0u64, v_w);
    if truth(u64::from(truth(u64::from(v_at > 8388606u64)) || truth(u64::from(v_at.wrapping_add(2u64) > p_length(v_o))))) {
        return p_emit(2u64, 32034u64, 0u64, 0u64, 0u64, 0u64, 0u64, v_o, v_w);
    }
    p_store(v_at.wrapping_add(0u64), 34u64, v_o);
    p_store(v_at.wrapping_add(1u64), 125u64, v_o);
    p_store_word(0u64, v_at.wrapping_add(2u64), v_w);
    return 0u64;
}

fn p_compact(mut v_start: u64, mut v_end: u64, v_typed: u64, v_s: &[u8], v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    let mut v_bound: u64;
    let mut v_count: u64;
    let mut v_last: u64;
    let mut v_length_name: u64;
    let mut v_length_type: u64;
    let mut _v_mid: u64;
    let mut v_out: u64;
    let mut v_stop: u64;
    let mut _v_tail: u64;
    let mut v_token: u64;
    if truth(u64::from(truth(u64::from(v_start > v_end)) || truth(u64::from(v_end > p_length(v_s))) || truth(u64::from(p_load_word(136u64, v_w) == 1u64)))) {
        return 0u64;
    }
    if truth(u64::from(truth(u64::from(v_start < v_end)) && truth(u64::from(p_byte(v_start, v_s) == 32u64)))) {
        v_start = v_start.wrapping_add(1u64);
    }
    if truth(u64::from(truth(u64::from(v_start < v_end)) && truth(u64::from(p_byte(v_end.wrapping_sub(1u64), v_s) == 32u64)))) {
        v_end = v_end.wrapping_sub(1u64);
    }
    v_out = p_load_word(0u64, v_w);
    if truth(u64::from(v_out > 8388608u64)) {
        return 0u64;
    }
    v_bound = v_out.wrapping_add(2u64).wrapping_add(10u64.wrapping_mul(v_end.wrapping_sub(v_start)));
    if truth(u64::from(truth(u64::from(v_bound > 8388608u64)) || truth(u64::from(v_bound > p_length(v_o))))) {
        return 0u64;
    }
    p_store(v_out, 91u64, v_o);
    v_out = v_out.wrapping_add(1u64);
    v_at = v_start;
    v_count = 0u64;
    while truth(u64::from(v_at < v_end)) {
        if truth(u64::from(v_count >= 256u64)) {
            return 0u64;
        }
        v_stop = p_indexed(v_at, v_end, v_s);
        if truth(u64::from(v_stop == v_at)) {
            return 0u64;
        }
        v_last = v_stop;
        if truth(u64::from(v_typed == 1u64)) {
            if truth(u64::from(truth(u64::from(v_stop >= v_end)) || truth(u64::from(p_byte(v_stop, v_s) != 58u64)))) {
                return 0u64;
            }
            v_last = 0u64;
            _v_tail = 0u64;
            _v_mid = 0u64;
            if truth(u64::from(v_stop.wrapping_add(8u64) <= p_length(v_s))) {
                v_token = p_load_word(v_stop, v_s);
                if truth(u64::from((v_token & 4294967295u64) == 875984186u64)) {
                    v_last = v_stop.wrapping_add(4u64);
                    _v_tail = 9016826812447210018u64;
                    _v_mid = 3762323328579298672u64;
                } else {
                    if truth(u64::from((v_token & 72057594037927935u64) == 28839513345584442u64)) {
                        v_last = v_stop.wrapping_add(7u64);
                        _v_tail = 9016882058298160493u64;
                        _v_mid = 8391733474446435696u64;
                    } else {
                        if truth(u64::from((v_token & 18446744073709551615u64) == 7382915347414086202u64)) {
                            v_last = v_stop.wrapping_add(8u64);
                            _v_tail = 9016882058297106789u64;
                            _v_mid = 7018141085656573296u64;
                        } else {
                            if truth(u64::from((v_token & 1099511627775u64) == 465726038586u64)) {
                                v_last = v_stop.wrapping_add(5u64);
                                _v_tail = 9016888629815026234u64;
                                _v_mid = 8029744559768626544u64;
                            } else {
                                if truth(u64::from((v_token & 16777215u64) == 3700026u64)) {
                                    v_last = v_stop.wrapping_add(3u64);
                                    _v_tail = 9016831479685718629u64;
                                    _v_mid = 2465849585850017136u64;
                                } else {
                                    if truth(u64::from((v_token & 4294967295u64) == 842233146u64)) {
                                        v_last = v_stop.wrapping_add(4u64);
                                        _v_tail = 9016824600539052578u64;
                                        _v_mid = 3617363715573310832u64;
                                    } else {
                                        if truth(u64::from((v_token & 281474976710655u64) == 111576429589818u64)) {
                                            v_last = v_stop.wrapping_add(6u64);
                                            _v_tail = 9016880980378744098u64;
                                            _v_mid = 7598545786168829296u64;
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
            if truth(u64::from(truth(u64::from(v_last == 0u64)) || truth(u64::from(v_last > v_end)) || truth(u64::from(truth(u64::from(v_last < v_end)) && truth(u64::from(p_byte(v_last, v_s) != 44u64)))))) {
                v_last = p_name_end(v_stop.wrapping_add(1u64), v_end, v_s);
                _v_tail = 0u64;
            }
            if truth(u64::from(v_last == v_stop.wrapping_add(1u64))) {
                return 0u64;
            }
        }
        if truth(u64::from(truth(u64::from(v_last < v_end)) && truth(u64::from(truth(u64::from(p_byte(v_last, v_s) != 44u64)) || truth(u64::from(v_last.wrapping_add(1u64) == v_end)))))) {
            return 0u64;
        }
        if truth(u64::from(v_count != 0u64)) {
            p_store(v_out, 44u64, v_o);
            v_out = v_out.wrapping_add(1u64);
        }
        if truth(u64::from(v_typed == 1u64)) {
            p_store_word(v_out, 4189022123868430971u64, v_o);
            v_out = v_out.wrapping_add(8u64);
        }
        p_store(v_out, 34u64, v_o);
        v_length_name = v_stop.wrapping_sub(v_at);
        p_transfer(v_out.wrapping_add(1u64), v_at, v_length_name, v_o, v_s);
        v_out = v_out.wrapping_add(1u64).wrapping_add(v_length_name);
        if truth(u64::from(v_typed == 1u64)) {
            p_store_word(v_out, 2478510836879076386u64, v_o);
            p_store(v_out.wrapping_add(8u64), 58u64, v_o);
            p_store(v_out.wrapping_add(9u64), 34u64, v_o);
            v_length_type = v_last.wrapping_sub(v_stop).wrapping_sub(1u64);
            p_transfer(v_out.wrapping_add(10u64), v_stop.wrapping_add(1u64), v_length_type, v_o, v_s);
            v_out = v_out.wrapping_add(10u64).wrapping_add(v_length_type);
            p_store(v_out, 34u64, v_o);
            p_store(v_out.wrapping_add(1u64), 125u64, v_o);
            v_out = v_out.wrapping_add(2u64);
        } else {
            p_store(v_out, 34u64, v_o);
            v_out = v_out.wrapping_add(1u64);
        }
        v_at = v_last.wrapping_add(1u64);
        v_count = v_count.wrapping_add(1u64);
    }
    p_store(v_out, 93u64, v_o);
    p_store_word(0u64, v_out.wrapping_add(1u64), v_w);
    p_store_word(232u64, v_end.wrapping_sub(v_start), v_w);
    return 1u64;
}

fn p_attribute(v_start: u64, v_end: u64, v_s: &[u8], v_w: &mut [u8]) -> u64 {
    let mut v_at: u64;
    let mut v_ch: u64;
    let mut v_first: u64;
    let mut v_key: u64;
    let mut v_scope: u64;
    let mut v_slot: u64;
    let mut v_slots: u64;
    let mut v_value_hash: u64;
    if truth(u64::from(truth(u64::from(v_start.wrapping_add(11u64) > v_end)) || truth(u64::from(v_end > p_length(v_s))) || truth(u64::from(v_end.wrapping_sub(v_start) > 31u64)) || truth(u64::from(p_byte(v_end.wrapping_sub(1u64), v_s) != 125u64)))) {
        return 0u64;
    }
    v_first = p_load_word(v_start, v_s);
    v_key = 0u64;
    v_value_hash = 0u64;
    if truth(u64::from(truth(u64::from(v_first == 2478516278289375867u64)) && truth(u64::from(p_byte(v_start.wrapping_add(8u64), v_s) == 58u64)))) {
        if truth(u64::from(p_json_atom(v_start.wrapping_add(9u64), v_end.wrapping_sub(1u64), v_s) != v_end.wrapping_sub(1u64))) {
            return 0u64;
        }
        if truth(u64::from(truth(u64::from(v_end.wrapping_sub(v_start) == 12u64)) && truth(u64::from(p_byte(v_start.wrapping_add(9u64), v_s) == 45u64)) && truth(u64::from(p_byte(v_start.wrapping_add(10u64), v_s) == 48u64)))) {
            return 0u64;
        }
        v_key = 8999596768310594794u64;
        v_value_hash = v_key;
    } else {
        v_at = v_start;
        if truth(u64::from(truth(u64::from(v_first == 4189022085448540795u64)) && truth(u64::from(p_byte(v_start.wrapping_add(8u64), v_s) == 34u64)))) {
            v_key = 954177780379921842u64;
            v_at = v_start.wrapping_add(9u64);
        } else {
            if truth(u64::from(truth(u64::from(v_end.wrapping_sub(v_start) < 15u64)) || truth(u64::from(v_first != 7598807797348049531u64)) || truth(u64::from(p_load_word(v_start.wrapping_add(5u64), v_s) != 2466321603649696867u64)))) {
                return 0u64;
            }
            v_key = 155458554138578825u64;
            v_at = v_start.wrapping_add(13u64);
        }
        if truth(u64::from(p_byte(v_end.wrapping_sub(2u64), v_s) != 34u64)) {
            return 0u64;
        }
        v_value_hash = 14695981039346656037u64;
        while truth(u64::from(v_at < v_end.wrapping_sub(2u64))) {
            v_ch = p_byte(v_at, v_s);
            if truth(u64::from(truth(u64::from(v_ch < 32u64)) || truth(u64::from(v_ch > 126u64)) || truth(u64::from(v_ch == 34u64)) || truth(u64::from(v_ch == 92u64)))) {
                return 0u64;
            }
            v_value_hash = (v_value_hash ^ v_ch).wrapping_mul(1099511628211u64);
            v_at = v_at.wrapping_add(1u64);
        }
    }
    v_slots = p_choose(u64::from(v_end.wrapping_sub(v_start) < 16u64), 8u64, 16u64);
    v_scope = v_start.wrapping_add(1u64);
    v_slot = ((v_key ^ v_scope.wrapping_mul(1099511628211u64)) & v_slots.wrapping_sub(1u64));
    p_fill_range(8192u64, v_slots.wrapping_mul(8u64), 0u64, v_w);
    p_store_word(8192u64.wrapping_add(v_slot.wrapping_mul(8u64)), (shl(v_scope, 32u64) | v_start.wrapping_add(2u64)), v_w);
    p_store_word(4096u64, v_end, v_w);
    p_store_word(4128u64, 0u64, v_w);
    p_store_word(4136u64, v_value_hash, v_w);
    p_store_word(4224u64, 2u64, v_w);
    p_store_word(4232u64, 5u64, v_w);
    p_store_word(4240u64, v_scope, v_w);
    return 1u64;
}

fn p_regular(v_start: u64, v_end: u64, v_s: &[u8], v_o: &mut [u8], v_w: &mut [u8]) -> u64 {
    let mut v_a: u64;
    let mut v_b: u64;
    let mut v_block_count: u64;
    let mut v_bound: u64;
    let mut v_c: u64;
    let mut v_last: u64;
    let mut v_op: u64;
    let mut v_out: u64;
    let mut v_rhs: u64;
    let mut v_stop: u64;
    let mut v_text: u64;
    let mut v_width: u64;
    if truth(u64::from(truth(u64::from(p_load_word(136u64, v_w) == 1u64)) || truth(u64::from(p_byte(v_start, v_s) != 118u64)))) {
        return 0u64;
    }
    if truth(u64::from(p_load_word(40u64, v_w) >= 16384u64)) {
        return 0u64;
    }
    v_out = p_load_word(0u64, v_w);
    v_bound = v_out.wrapping_add(96u64).wrapping_add(4u64.wrapping_mul(v_end.wrapping_sub(v_start)));
    if truth(u64::from(truth(u64::from(v_bound > 8388608u64)) || truth(u64::from(v_bound > p_length(v_o))))) {
        return 0u64;
    }
    v_stop = p_digits_end(v_start, v_end, v_s);
    if truth(u64::from(truth(u64::from(v_stop == v_start)) || truth(u64::from(v_stop == v_end)) || truth(u64::from(p_byte(v_stop, v_s) != 58u64)))) {
        return 0u64;
    }
    if truth(u64::from(v_stop.wrapping_add(26u64) <= v_end)) {
        if truth(u64::from(truth(u64::from(p_load_word(v_stop, v_s) == 7142776217533838650u64)) && truth(u64::from(p_load_word(v_stop.wrapping_add(7u64), v_s) == 2317427963876765539u64)))) {
            if truth(u64::from(p_attribute(v_stop.wrapping_add(15u64), v_end, v_s, v_w) == 1u64)) {
                if truth(u64::from(p_load_word(104u64, v_w) != 0u64)) {
                    p_store(v_out, 44u64, v_o);
                    v_out = v_out.wrapping_add(1u64);
                }
                p_store_word(v_out.wrapping_add(0u64), 6573604489682428539u64, v_o);
                p_store_word(v_out.wrapping_add(8u64), 4189022123868430971u64, v_o);
                p_store_word(v_out.wrapping_add(9u64), 2466321564960910882u64, v_o);
                v_out = v_out.wrapping_add(17u64);
                p_transfer(v_out, v_start, v_stop.wrapping_sub(v_start), v_o, v_s);
                v_out = v_out.wrapping_add(v_stop).wrapping_sub(v_start);
                p_store_word(v_out.wrapping_add(0u64), 2478510836879076386u64, v_o);
                p_store_word(v_out.wrapping_add(8u64), 6736578225263419962u64, v_o);
                p_store_word(v_out.wrapping_add(16u64), 7143335878552658476u64, v_o);
                p_store_word(v_out.wrapping_add(24u64), 6999205297381404271u64, v_o);
                p_store_word(v_out.wrapping_add(32u64), 3196811615747139442u64, v_o);
                p_store_word(v_out.wrapping_add(40u64), 4189037538825232674u64, v_o);
                v_out = v_out.wrapping_add(48u64);
                p_transfer(v_out, v_stop.wrapping_add(15u64), v_end.wrapping_sub(v_stop).wrapping_sub(15u64), v_o, v_s);
                v_out = v_out.wrapping_add(v_end).wrapping_sub(v_stop).wrapping_sub(15u64);
                p_store(v_out, 125u64, v_o);
                p_store_word(0u64, v_out.wrapping_add(1u64), v_w);
                p_store_word(232u64, 0u64, v_w);
                p_store_word(216u64, v_end.wrapping_sub(v_start).wrapping_add(3u64), v_w);
                p_store_word(40u64, p_load_word(40u64, v_w).wrapping_add(1u64), v_w);
                p_store_word(104u64, p_load_word(104u64, v_w).wrapping_add(1u64), v_w);
                return 1u64;
            }
        }
    }
    v_last = v_stop.wrapping_add(1u64);
    if truth(u64::from(v_stop.wrapping_add(8u64) <= v_end)) {
        v_text = p_load_word(v_stop, v_s);
        if truth(u64::from((v_text & 1099511627775u64) == 138314937658u64)) {
            v_last = v_stop.wrapping_add(4u64);
        }
        if truth(u64::from((v_text & 281474976710655u64) == 35650098127418u64)) {
            v_last = v_stop.wrapping_add(5u64);
        }
        if truth(u64::from((v_text & 72057594037927935u64) == 9118775684330810u64)) {
            v_last = v_stop.wrapping_add(6u64);
        }
        if truth(u64::from((v_text & 4294967295u64) == 540570938u64)) {
            v_last = v_stop.wrapping_add(3u64);
        }
        if truth(u64::from((v_text & 1099511627775u64) == 138281186618u64)) {
            v_last = v_stop.wrapping_add(4u64);
        }
    }
    if truth(u64::from(v_last == v_stop.wrapping_add(1u64))) {
        v_last = p_name_end(v_stop.wrapping_add(1u64), v_end, v_s);
    }
    if truth(u64::from(truth(u64::from(v_last == v_stop.wrapping_add(1u64))) || truth(u64::from(v_last.wrapping_add(3u64) >= v_end)) || truth(u64::from(p_byte(v_last, v_s) != 32u64)) || truth(u64::from(p_byte(v_last.wrapping_add(1u64), v_s) != 61u64)) || truth(u64::from(p_byte(v_last.wrapping_add(2u64), v_s) != 32u64)))) {
        return 0u64;
    }
    v_rhs = v_last.wrapping_add(3u64);
    v_op = p_opcode_end(v_rhs, v_end, v_s);
    if truth(u64::from(truth(u64::from(v_op == v_rhs)) || truth(u64::from(v_op == v_end)) || truth(u64::from(p_byte(v_op, v_s) != 40u64)))) {
        return 0u64;
    }
    v_a = v_op.wrapping_add(1u64);
    v_b = v_op.wrapping_add(1u64);
    v_c = v_op.wrapping_add(1u64);
    if truth(u64::from(truth(u64::from(v_op.wrapping_add(1u64) < v_end)) && truth(u64::from(p_byte(v_op.wrapping_add(1u64), v_s) != 41u64)))) {
        v_a = p_digits_end(v_op.wrapping_add(1u64), v_end, v_s);
        if truth(u64::from(v_a == v_op.wrapping_add(1u64))) {
            return 0u64;
        }
        v_b = v_a;
        v_c = v_a;
        if truth(u64::from(truth(u64::from(v_a < v_end)) && truth(u64::from(p_byte(v_a, v_s) == 44u64)))) {
            v_b = p_digits_end(v_a.wrapping_add(1u64), v_end, v_s);
            if truth(u64::from(v_b == v_a.wrapping_add(1u64))) {
                return 0u64;
            }
            v_c = v_b;
            if truth(u64::from(truth(u64::from(v_b < v_end)) && truth(u64::from(p_byte(v_b, v_s) == 44u64)))) {
                v_c = p_digits_end(v_b.wrapping_add(1u64), v_end, v_s);
                if truth(u64::from(v_c == v_b.wrapping_add(1u64))) {
                    return 0u64;
                }
            }
        }
    }
    if truth(u64::from(truth(u64::from(v_c == v_end)) || truth(u64::from(p_byte(v_c, v_s) != 41u64)))) {
        return 0u64;
    }
    v_width = 8u64.wrapping_add(v_last).wrapping_sub(v_start).wrapping_add(v_op).wrapping_sub(v_rhs).wrapping_add(v_c).wrapping_sub(v_op).wrapping_sub(1u64);
    if truth(u64::from(v_c.wrapping_add(1u64) != v_end)) {
        if truth(u64::from(truth(u64::from(v_c.wrapping_add(2u64) >= v_end)) || truth(u64::from(p_byte(v_c.wrapping_add(1u64), v_s) != 32u64)) || truth(u64::from(p_attribute(v_c.wrapping_add(2u64), v_end, v_s, v_w) == 0u64)))) {
            return 0u64;
        }
        v_width = v_width.wrapping_add(v_end).wrapping_sub(v_c).wrapping_sub(1u64);
    }
    v_block_count = p_load_word(104u64, v_w);
    if truth(u64::from(v_block_count != 0u64)) {
        p_store(v_out, 44u64, v_o);
        v_out = v_out.wrapping_add(1u64);
    }
    p_store_word(v_out.wrapping_add(0u64), 6573604489682428539u64, v_o);
    p_store_word(v_out.wrapping_add(8u64), 4189022123868430971u64, v_o);
    p_store_word(v_out.wrapping_add(9u64), 2466321564960910882u64, v_o);
    v_out = v_out.wrapping_add(17u64);
    p_transfer(v_out, v_start, v_stop.wrapping_sub(v_start), v_o, v_s);
    v_out = v_out.wrapping_add(v_stop).wrapping_sub(v_start);
    p_store_word(v_out.wrapping_add(0u64), 2478510836879076386u64, v_o);
    p_store_word(v_out.wrapping_add(2u64), 2466321565012816930u64, v_o);
    v_out = v_out.wrapping_add(10u64);
    p_transfer(v_out, v_stop.wrapping_add(1u64), v_last.wrapping_sub(v_stop).wrapping_sub(1u64), v_o, v_s);
    v_out = v_out.wrapping_add(v_last).wrapping_sub(v_stop).wrapping_sub(1u64);
    p_store_word(v_out.wrapping_add(0u64), 2481605587245038882u64, v_o);
    p_store_word(v_out.wrapping_add(2u64), 2466321612234959965u64, v_o);
    v_out = v_out.wrapping_add(10u64);
    p_transfer(v_out, v_rhs, v_op.wrapping_sub(v_rhs), v_o, v_s);
    v_out = v_out.wrapping_add(v_op).wrapping_sub(v_rhs);
    p_store_word(v_out.wrapping_add(0u64), 2482441560564837410u64, v_o);
    p_store_word(v_out.wrapping_add(2u64), 6573604485152792866u64, v_o);
    v_out = v_out.wrapping_add(10u64);
    if truth(u64::from(v_a != v_op.wrapping_add(1u64))) {
        p_store(v_out, 34u64, v_o);
        p_transfer(v_out.wrapping_add(1u64), v_op.wrapping_add(1u64), v_a.wrapping_sub(v_op).wrapping_sub(1u64), v_o, v_s);
        v_out = v_out.wrapping_add(v_a).wrapping_sub(v_op);
        if truth(u64::from(v_b != v_a)) {
            p_store(v_out, 34u64, v_o);
            p_store(v_out.wrapping_add(1u64), 44u64, v_o);
            p_store(v_out.wrapping_add(2u64), 34u64, v_o);
            p_transfer(v_out.wrapping_add(3u64), v_a.wrapping_add(1u64), v_b.wrapping_sub(v_a).wrapping_sub(1u64), v_o, v_s);
            v_out = v_out.wrapping_add(2u64).wrapping_add(v_b).wrapping_sub(v_a);
            if truth(u64::from(v_c != v_b)) {
                p_store(v_out, 34u64, v_o);
                p_store(v_out.wrapping_add(1u64), 44u64, v_o);
                p_store(v_out.wrapping_add(2u64), 34u64, v_o);
                p_transfer(v_out.wrapping_add(3u64), v_b.wrapping_add(1u64), v_c.wrapping_sub(v_b).wrapping_sub(1u64), v_o, v_s);
                v_out = v_out.wrapping_add(2u64).wrapping_add(v_c).wrapping_sub(v_b);
            }
        }
        p_store(v_out, 34u64, v_o);
        v_out = v_out.wrapping_add(1u64);
    }
    p_store_word(v_out.wrapping_add(0u64), 8318839504901385309u64, v_o);
    p_store_word(v_out.wrapping_add(2u64), 4189037538825232674u64, v_o);
    v_out = v_out.wrapping_add(10u64);
    if truth(u64::from(v_c.wrapping_add(1u64) == v_end)) {
        p_store(v_out, 123u64, v_o);
        p_store(v_out.wrapping_add(1u64), 125u64, v_o);
        v_out = v_out.wrapping_add(2u64);
    } else {
        p_transfer(v_out, v_c.wrapping_add(2u64), v_end.wrapping_sub(v_c).wrapping_sub(2u64), v_o, v_s);
        v_out = v_out.wrapping_add(v_end).wrapping_sub(v_c).wrapping_sub(2u64);
    }
    p_store(v_out, 125u64, v_o);
    p_store_word(0u64, v_out.wrapping_add(1u64), v_w);
    p_store_word(232u64, v_c.wrapping_sub(v_op).wrapping_sub(1u64), v_w);
    p_store_word(216u64, v_width, v_w);
    p_store_word(40u64, p_load_word(40u64, v_w).wrapping_add(1u64), v_w);
    p_store_word(104u64, v_block_count.wrapping_add(1u64), v_w);
    return 1u64;
}

fn p_newline(mut v_at: u64, v_s: &[u8]) -> u64 {
    let mut v_bits: u64;
    let mut v_end: u64;
    let mut v_low: u64;
    let mut v_probe: u64;
    v_end = p_length(v_s);
    while truth(u64::from(v_at.wrapping_add(8u64) <= v_end)) {
        v_probe = (p_load_word(v_at, v_s) ^ 723401728380766730u64);
        v_bits = ((v_probe.wrapping_sub(72340172838076673u64) & (v_probe ^ 18446744073709551615u64)) & 9259542123273814144u64);
        if truth(u64::from(v_bits != 0u64)) {
            v_low = shr((v_bits & 0u64.wrapping_sub(v_bits)), 7u64);
            return v_at.wrapping_add(shr(v_low.wrapping_mul(283686952306183u64), 56u64));
        }
        v_at = v_at.wrapping_add(8u64);
    }
    while truth(u64::from(truth(u64::from(v_at < v_end)) && truth(u64::from(p_byte(v_at, v_s) != 10u64)))) {
        v_at = v_at.wrapping_add(1u64);
    }
    return v_at;
}

fn p_simple(v_s: &[u8]) -> u64 {
    let mut v_at: u64;
    let mut v_bits: u64;
    let mut v_ch: u64;
    let mut v_end: u64;
    let mut v_lane: u64;
    let mut v_lines: u64;
    let mut v_low: u64;
    let mut v_octet: u64;
    let mut v_width: u64;
    v_at = 0u64;
    v_lines = 1u64;
    v_width = 0u64;
    v_end = p_length(v_s);
    while truth(u64::from(v_at.wrapping_add(8u64) <= v_end)) {
        v_octet = p_load_word(v_at, v_s);
        v_bits = ((v_octet | v_octet.wrapping_sub(2314885530818453536u64)) & 9259542123273814144u64);
        if truth(u64::from(v_bits == 0u64)) {
            v_at = v_at.wrapping_add(8u64);
            v_width = v_width.wrapping_add(8u64);
            if truth(u64::from(v_width > 16384u64)) {
                return 0u64;
            }
        } else {
            v_low = shr((v_bits & 0u64.wrapping_sub(v_bits)), 7u64);
            v_lane = shr(v_low.wrapping_mul(283686952306183u64), 56u64);
            if truth(u64::from(truth(u64::from(v_width.wrapping_add(v_lane) > 16384u64)) || truth(u64::from(v_lines >= 16384u64)))) {
                return 0u64;
            }
            v_at = v_at.wrapping_add(v_lane);
            if truth(u64::from(p_byte(v_at, v_s) != 10u64)) {
                return 0u64;
            }
            v_lines = v_lines.wrapping_add(1u64);
            v_width = 0u64;
            v_at = v_at.wrapping_add(1u64);
        }
    }
    while truth(u64::from(v_at < v_end)) {
        v_ch = p_byte(v_at, v_s);
        if truth(u64::from(v_ch == 10u64)) {
            v_lines = v_lines.wrapping_add(1u64);
            v_width = 0u64;
        } else {
            if truth(u64::from(truth(u64::from(v_ch < 32u64)) || truth(u64::from(v_ch >= 128u64)))) {
                return 0u64;
            }
            v_width = v_width.wrapping_add(1u64);
        }
        if truth(u64::from(truth(u64::from(v_lines > 16384u64)) || truth(u64::from(v_width > 16384u64)))) {
            return 0u64;
        }
        v_at = v_at.wrapping_add(1u64);
    }
    return 1u64;
}

fn p_digits_end(v_start: u64, v_end: u64, v_s: &[u8]) -> u64 {
    let mut v_bad: u64;
    let mut v_bit: u64;
    let mut v_bound: u64;
    let mut v_diff: u64;
    let mut v_mix: u64;
    let mut v_n: u64;
    let mut v_part: u64;
    let mut v_rest: u64;
    if truth(u64::from(v_start.wrapping_add(8u64) <= p_length(v_s))) {
        v_part = p_load_word(v_start, v_s);
        if truth(u64::from((v_part & 255u64) == 118u64)) {
            v_rest = shr(v_part, 8u64);
            v_diff = ((v_rest | v_rest.wrapping_add(434041037028460038u64)) ^ 3472328296227680304u64);
            v_mix = ((v_diff | (v_rest ^ 3472328296227680304u64)) & 17361641481138401520u64);
            v_bad = ((v_mix | v_mix.wrapping_add(8102099357864587376u64)) & 9259542123273814144u64);
            v_bit = shr((v_bad & 0u64.wrapping_sub(v_bad)), 7u64);
            v_n = shr(v_bit.wrapping_mul(283686952306183u64), 56u64);
            v_bound = v_start.wrapping_add(1u64).wrapping_add(v_n);
            if truth(u64::from(v_bound <= v_end)) {
                return v_bound;
            }
        }
    }
    return p_name_end(v_start, v_end, v_s);
}

fn p_indexed(v_start: u64, v_end: u64, v_s: &[u8]) -> u64 {
    let mut v_bad: u64;
    let mut v_bit: u64;
    let mut v_diff: u64;
    let mut v_mix: u64;
    let mut v_n: u64;
    let mut v_rest: u64;
    let mut v_stop: u64;
    let mut v_tag: u64;
    let mut v_word: u64;
    if truth(u64::from(truth(u64::from(v_start < v_end)) && truth(u64::from(v_start.wrapping_add(8u64) <= p_length(v_s))))) {
        v_word = p_load_word(v_start, v_s);
        if truth(u64::from(truth(u64::from((v_word & 255u64) == 118u64)) || truth(u64::from((v_word & 255u64) == 98u64)))) {
            v_rest = shr(v_word, 8u64);
            v_diff = ((v_rest | v_rest.wrapping_add(434041037028460038u64)) ^ 3472328296227680304u64);
            v_mix = ((v_diff | (v_rest ^ 3472328296227680304u64)) & 17361641481138401520u64);
            v_bad = ((v_mix | v_mix.wrapping_add(8102099357864587376u64)) & 9259542123273814144u64);
            v_bit = shr((v_bad & 0u64.wrapping_sub(v_bad)), 7u64);
            v_n = shr(v_bit.wrapping_mul(283686952306183u64), 56u64);
            v_stop = v_start.wrapping_add(1u64).wrapping_add(v_n);
            if truth(u64::from(v_stop == v_end)) {
                return v_stop;
            }
            if truth(u64::from(v_stop < v_end)) {
                v_tag = p_byte(v_stop, v_s);
                if truth(u64::from(truth(u64::from(v_tag == 44u64)) || truth(u64::from(v_tag == 58u64)) || truth(u64::from(v_tag == 40u64)) || truth(u64::from(v_tag == 32u64)))) {
                    return v_stop;
                }
            }
        }
    }
    return p_name_end(v_start, v_end, v_s);
}


fn main()->ExitCode {
    let mut bytes=Vec::with_capacity(CAP+1);
    if io::stdin().lock().take((CAP+1) as u64).read_to_end(&mut bytes).is_err() || bytes.len()>CAP {
        return ExitCode::from(2);
    }
    let mut output=vec![0u8;CAP];
    let mut scratch=vec![0u8;CAP];
    let written=p_parse(&bytes,&mut output,&mut scratch) as usize;
    if written>CAP {return ExitCode::from(if written==0xfffffffe {3}else{2});}
    if io::stdout().lock().write_all(&output[..written]).is_err(){return ExitCode::from(2);}
    ExitCode::SUCCESS
}
