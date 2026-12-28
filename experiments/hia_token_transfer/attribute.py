"""Specialize HIA lexical attributes without changing the language or backend."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "hia_token_vector"))
import vector
from vector import replace

ATTRIBUTES = '''block attribute(attrs:readbuf,at:usize,abase:u64)
  aone:u64 = const() {"value":1}
  anum:u64 = int.add.wrap(abase,aone)
  aword:u64 = buffer.load.u64.le(attrs,at)
  literal:u64 = const() {"value":VALUE_KEY}
  is_value:bool = compare.eq(aword,literal)
  askip:usize = const() {"value":8}
  apos:usize = int.add.wrap(at,askip)
  ainc:u64 = const() {"value":2}
  anext:u64 = int.add.wrap(anum,ainc)
  branch is_value decimal(attrs,apos,anext) morekeys(attrs,at,anum,aword)
block morekeys(fattrs:readbuf,fat:usize,fanum:u64,faword:u64)
  f8:usize = const() {"value":8}
  fat2:usize = int.add.wrap(fat,f8)
  fsecond:u64 = buffer.load.u64.le(fattrs,fat2)
  fkey:u64 = const() {"value":FUNCTION_START}
  ftrail:u64 = const() {"value":FUNCTION_END}
  flow:u64 = const() {"value":4294967295}
  fmask:u64 = bit.and(fsecond,flow)
  fmatches:bool = compare.eq(faword,fkey)
  fends:bool = compare.eq(fmask,ftrail)
  ffkey:bool = bool.and(fmatches,fends)
  fskip:usize = const() {"value":12}
  fat3:usize = int.add.wrap(fat,fskip)
  finc:u64 = const() {"value":2}
  fnew:u64 = int.add.wrap(fanum,finc)
  fzero:u64 = const() {"value":0}
  fmode:u64 = const() {"value":MODE_KEY}
  fmkey:bool = compare.eq(fmode,faword)
  fmpos:usize = select(fmkey,fat2,fat3)
  fmclose:bool = bool.or(fmkey,ffkey)
  branch fmclose string_span(fattrs,fmpos,fnew) bulk(fattrs,fat,fanum,fzero)
block decimal(kdbuf:readbuf,kdidx:usize,kdtotal:u64)
  kdword:u64 = buffer.load.u64.le(kdbuf,kdidx)
  kdmask:u64 = const() {"value":9187201950435737471}
  kdascii:u64 = bit.and(kdword,kdmask)
  kdlower:u64 = const() {"value":5787213827046133840}
  kdstart:u64 = int.add.wrap(kdascii,kdlower)
  kdupper:u64 = const() {"value":5063812098665367110}
  kdend:u64 = int.add.wrap(kdascii,kdupper)
  kdnumbers:u64 = bit.xor(kdstart,kdend)
  kdboundary:u64 = bit.not(kdnumbers)
  kdnonname:u64 = bit.or(kdboundary,kdword)
  kdec_seven:u64 = const() {"value":7}
  kdec_classes:u64 = int.shr.checked(kdnonname,kdec_seven)
  kdec_one:u64 = const() {"value":72340172838076673}
  kdec_stops:u64 = bit.and(kdec_classes,kdec_one)
  kdec_last:u64 = const() {"value":72057594037927936}
  kdec_forced:u64 = bit.or(kdec_stops,kdec_last)
  kdec_nil:u64 = const() {"value":0}
  kdec_minus:u64 = int.sub.wrap(kdec_nil,kdec_forced)
  kdec_chosen:u64 = bit.and(kdec_minus,kdec_forced)
  kdec_coeff:u64 = const() {"value":283686952306183}
  kdec_lookup:u64 = int.mul.wrap(kdec_chosen,kdec_coeff)
  kdec_shift:u64 = const() {"value":56}
  kdec_amount:u64 = int.shr.checked(kdec_lookup,kdec_shift)
  kdec_length:usize = int.cast(kdec_amount) {"mode":"wrap"}
  kdadvance:usize = int.add.wrap(kdidx,kdec_length)
  kdstop:bool = compare.lt(kdec_amount,kdec_seven)
  kzero:u64 = const() {"value":0}
  knosign:bool = compare.eq(kdec_amount,kzero)
  kadd:u64 = const() {"value":1}
  kplus:u64 = int.add.wrap(kdtotal,kadd)
  kcount:u64 = select(knosign,kdtotal,kplus)
  branch kdstop bulk(kdbuf,kdadvance,kcount,kzero) number_next(kdbuf,kdadvance,kcount)
'''


def source(special=True):
    text = vector.source(direct=True)
    # Both old classification masks must include the corrected entry marker.
    text = replace(text, '  both:u64 = const() {"value":7205815483180787200}',
                   '  both:u64 = const() {"value":7205819881227298304}')
    text = replace(text, '  fast_set:u64 = const() {"value":7205815483180787200}',
                   '  fast_set:u64 = const() {"value":7205819881227298304}')
    if not special:
        return text
    text = replace(text, "fn direct_tokens(", "fn context_tokens(")
    # Move the brace and left square bracket out of the mixed-word hot path.
    text = replace(text, text[text.index("  v_mask91:"):text.index("  v_mask32:")], "")
    text = replace(text, "v_no_punctuation,v_candidates", "v_punct_rest,v_candidates")
    text = replace(text, 'quote_byte:u8 = const() {"value":34}', 'brace_byte:u8 = const() {"value":123}')
    text = replace(text, 'quoting:bool = compare.eq(pbyte,quote_byte)',
                   'braced:bool = compare.eq(pbyte,brace_byte)')
    text = replace(text, 'pbwidth:usize = const() {"value":8}', 'pbwidth:usize = const() {"value":24}')
    text = replace(text, "bool.and(quoting,pbwide)", "bool.and(braced,pbwide)")
    text = replace(text, "pbfull string_span(pbs,slow_pos,pbc)", "pbfull attribute(pbs,slow_pos,pbc)")
    attrs = ATTRIBUTES
    for key, value in (("VALUE_KEY", b'"value":'), ("FUNCTION_START", b'"functio'),
                       ("FUNCTION_END", b'n":"'), ("MODE_KEY", b'"mode":"')):
        attrs = replace(attrs, key, str(int.from_bytes(value, "little")))
    return replace(text, "block tail(", attrs + "block tail(")


if __name__ == "__main__":
    print(source(), end="")
