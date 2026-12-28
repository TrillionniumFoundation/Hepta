"""Alternative HIA loops. No changes to the grammar or recognized attribute spellings."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"hia_token_transfer"))
import attribute
from attribute import replace

def rewrite(defer=False, split=False, reorder=False):
    s=attribute.source()
    if defer:
        s=replace(s,"v_first_stop,v_complete)","v_first_stop)")
        s=replace(s,"pbad:u64,last:bool)",'''pbad:u64)
  sentinel:u64 = const() {"value":0}
  last:bool = compare.eq(pbad,sentinel)''')
    if split:
        s=replace(s, s[s.index('  v_negative_stops:'):s.index('  v_shift7:')],'''  v_unit:u64 = const() {"value":1}
  v_before:u64 = int.sub.wrap(v_stops,v_unit)
  v_good:u64 = bit.not(v_stops)
  v_prefix:u64 = bit.and(v_before,v_good)
  v_starts:u64 = bit.and(v_prefix,v_candidates)
''')
        s=replace(s,'v_next_prior,v_first_stop','v_next_prior,v_stops')
        s=replace(s,'pbc:u64,low_stop:u64)','''pbc:u64,all_stops:u64)
  hzero:u64 = const() {"value":0}
  hneg:u64 = int.sub.wrap(hzero,all_stops)
  low_stop:u64 = bit.and(hneg,all_stops)''')
    if reorder:
        for line, target in [('  braced:bool','  pbwide:bool'), ('  qclose:bool','  qmore:bool'),
                             ('  qplus:u64','  qclose:bool'), ('  qnew:u64','  qclose:bool'),
                             ('  knosign:bool','  kadd:u64'), ('  kdstop:bool','  branch kdstop'),
                             ('  pbase:u64','  pwide:bool'), ('  is_value:bool','  branch is_value')]:
            row=s[s.index(line):s.index('\n', s.index(line))+1]
            s=replace(s,row,'')
            s=replace(s,target,row+target)
    return s


def packed():
    """Make the ready-to-count, stop and carry bits explicit in the Core."""
    s = rewrite(True, True, True)
    s = replace(s, '  v_prev_word:u64 = bit.or(v_advance_mask,prior)', '''  v_bit7:u64 = const() {"value":128}
  v_previous:u64 = bit.and(prior,v_bit7)
  v_prev_word:u64 = bit.or(v_advance_mask,v_previous)''')
    s = replace(s, '  v_next_prior:u64 = int.shr.checked(v_word_chars,v_shift56)',
                '''  v_final:u64 = int.shr.checked(v_word_chars,v_shift56)
  v_next_prior:u64 = bit.and(v_final,v_bit7)''')
    high = '  v_highmask:u64 = const() {"value":9259542123273814144}\n'
    s = replace(s, high, "")
    return replace(s, "  v_candidates:u64 = bit.and(v_no_space,v_separate)",
                   high + """  v_start_flags:u64 = bit.and(v_no_space,v_separate)
  v_candidates:u64 = bit.and(v_start_flags,v_highmask)""")


def wide():
    """Two guarded words, packed lane masks and a count of the valid prefix."""
    import re
    s = packed()
    for name, old, new in (("pwidth", 8, 16), ("prwidth", 8, 16), ("qmin", 8, 16), ("pbwidth", 24, 32)):
        s = replace(s, f'{name}:usize = const() {{"value":{old}}}',
                    f'{name}:usize = const() {{"value":{new}}}')
    first = s[s.index("  v_word:u64"):s.index("  v_nil:u64")]
    second = "".join(l for l in first.splitlines(True) if "const()" not in l)
    vals = {l.strip().split(":")[0] for l in second.splitlines()}
    second = re.sub(r"\b(v_\w+)", lambda m: "z"+m[0] if m[0] in vals else m[0], second)
    second = second.replace("psrc,pidx", "psrc,zwidx").replace("bit.and(prior,v_bit7)", "bit.and(v_next_prior,v_bit7)")
    middle = """  v_width:usize = const() {"value":8}
  zwidx:usize = int.add.wrap(pidx,v_width)
"""
    compress = """  gather:u64 = const() {"value":72624976668147840}
  lower_shift:u64 = const() {"value":7}
  high_shift:u64 = const() {"value":8}
"""
    for dest, word in (("as", "v_stops"), ("bs", "zv_stops"),
                       ("acand", "v_candidates"), ("bcand", "zv_candidates")):
        compress += f"""  {dest}_lo:u64 = int.shr.checked({word},lower_shift)
  {dest}_tmp:u64 = int.mul.wrap({dest}_lo,gather)
  {dest}_mask:u64 = int.shr.checked({dest}_tmp,v_shift56)
"""
    compress += """  stop_hi:u64 = int.shl.checked(bs_mask,high_shift)
  stop_flags:u64 = bit.or(as_mask,stop_hi)
  candidate_hi:u64 = int.shl.checked(bcand_mask,high_shift)
  candidate_flags:u64 = bit.or(acand_mask,candidate_hi)
"""
    body = """  v_nil:u64 = const() {"value":0}
  v_unit:u64 = const() {"value":1}
  negative_flags:u64 = int.sub.wrap(v_nil,stop_flags)
  first_marker:u64 = bit.and(negative_flags,stop_flags)
  kept_mask:u64 = int.sub.wrap(first_marker,v_unit)
  valid_flags:u64 = bit.and(kept_mask,candidate_flags)
  half:u64 = const() {"value":21845}
  pairs:u64 = const() {"value":13107}
  nibbles:u64 = const() {"value":3855}
  pair_bits:u64 = const() {"value":2}
  four_bits:u64 = const() {"value":4}
  byte_bits:u64 = const() {"value":8}
  keep_low:u64 = const() {"value":31}
  odd:u64 = int.shr.checked(valid_flags,v_unit)
  even_pairs:u64 = bit.and(odd,half)
  group2:u64 = int.sub.wrap(valid_flags,even_pairs)
  lower_pair:u64 = bit.and(group2,pairs)
  upper_group:u64 = int.shr.checked(group2,pair_bits)
  upper_pair:u64 = bit.and(upper_group,pairs)
  group4:u64 = int.add.wrap(lower_pair,upper_pair)
  upper_nibble:u64 = int.shr.checked(group4,four_bits)
  group8_dirty:u64 = int.add.wrap(group4,upper_nibble)
  group8:u64 = bit.and(group8_dirty,nibbles)
  high_count:u64 = int.shr.checked(group8,byte_bits)
  both_count:u64 = int.add.wrap(group8,high_count)
  v_increment:u64 = bit.and(both_count,keep_low)
  v_next_count:u64 = int.add.wrap(ptotal,v_increment)
  total_width:usize = const() {"value":16}
  v_next_offset:usize = int.add.wrap(pidx,total_width)
  v_input_length:usize = buffer.len(psrc)
  v_bytes_left:usize = int.sub.wrap(v_input_length,v_next_offset)
  v_can_reload:bool = compare.ge(v_bytes_left,total_width)
  v_complete:bool = compare.eq(stop_flags,v_nil)
  v_again:bool = bool.and(v_can_reload,v_complete)
  branch v_again bulk(psrc,v_next_offset,v_next_count,zv_next_prior) partial(psrc,pidx,v_next_count,zv_next_prior,first_marker)
"""
    s = replace(s, s[s.index("  v_word:u64"):s.index("block partial(")], first+middle+second+compress+body)
    index = """  index_zero:u64 = const() {"value":0}
"""
    for i, mask in enumerate((0xaaaa, 0xcccc, 0xf0f0, 0xff00)):
        index += f"""  key{i}:u64 = const() {{"value":{mask}}}
  weight{i}:u64 = const() {{"value":{1 << i}}}
  portion{i}:u64 = bit.and(all_stops,key{i})
  found{i}:bool = compare.ne(portion{i},index_zero)
  term{i}:u64 = select(found{i},weight{i},index_zero)
"""
    index += """  lower_bits:u64 = bit.or(term0,term1)
  upper_bits:u64 = bit.or(term2,term3)
  first_index:u64 = bit.or(lower_bits,upper_bits)
"""
    return replace(s,s[s.index("  hzero:u64"):s.index("  skip_length:usize")], index)


def bounded():
    """Portable least-set-bit index with 16 for a word without a marker."""
    s = wide()
    s = replace(s, '  index_zero:u64 = const() {"value":0}', '''  index_zero:u64 = const() {"value":0}
  index_mask:u64 = const() {"value":65535}
  index_high:u64 = const() {"value":65536}
  masked:u64 = bit.and(all_stops,index_mask)
  marked:u64 = bit.or(masked,index_high)
  inv_marked:u64 = int.sub.wrap(index_zero,marked)
  lowest_mark:u64 = bit.and(marked,inv_marked)''')
    s = s.replace('bit.and(all_stops,key', 'bit.and(lowest_mark,key')
    return replace(s, '  first_index:u64 = bit.or(lower_bits,upper_bits)', '''  short_index:u64 = bit.or(lower_bits,upper_bits)
  no_set_bit:bool = compare.eq(lowest_mark,index_high)
  sixteen:u64 = const() {"value":16}
  first_index:u64 = select(no_set_bit,sixteen,short_index)''')


def advanced():
    """Carry the advanced cursor on both edges and reconstruct the start only on exit."""
    s = bounded()
    s = replace(s, "partial(psrc,pidx,v_next_count", "partial(psrc,v_next_offset,v_next_count")
    s = replace(s, "pinput:readbuf,poff:usize", "pinput:readbuf,after_word:usize")
    return replace(s, '  sentinel:u64 = const() {"value":0}', '''  batch_width:usize = const() {"value":16}
  poff:usize = int.sub.wrap(after_word,batch_width)
  sentinel:u64 = const() {"value":0}''')
