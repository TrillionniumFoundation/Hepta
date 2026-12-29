"""Control programs use original capacity fragments and fixed one-byte entry helpers."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from linear_source import src
from qualify_arm import checked, need
from qualify_owner import controls

ENTRY = "85f92187bee7ea9e3213ed7cb501875fb7f6df6fe692935683c6bf9e617f8605"
EXPAND = "ebd42f8f61e1caf57552336ea729575843333ccab150ca98716ddaebc7a5ceec"

# Each helper copies exactly one byte and returns 1. The original frontend
# allocates an exact owner, copies stage into it, lends it to f0 and drops it.
LEAF = b"""fn NAME(s:readbuf,out:mutbuf,work:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(s:readbuf,out:mutbuf,work:mutbuf)
  zero:usize = const() {"value":0}
  value:u8 = buffer.load(s,zero)
  _ = buffer.store(out,zero,value)
  one:u32 = const() {"value":1}
  ret(one)
end
"""


def fixture():
    base = src.ROOT / "examples/hia_selfhost_capacity"
    return (checked(base/"entry.hia.inc", ENTRY) + checked(base/"expand.hia.inc", EXPAND)
            + LEAF.replace(b"NAME", b"expand0") + LEAF.replace(b"NAME", b"f0"))


def substitute(data, before, after):
    need(before in data, "control anchor")
    return data.replace(before, after, 1)


def negatives(raw):
    end = b"  _ = loan.end(workspace)\n"
    drop = b"  _ = owner.drop(owner)\n"
    extra = b"  original:readbuf = borrow.read(full)\n"
    borrow = b"  workspace:mutbuf = borrow.mut(owner)\n"
    bad = {
        **controls(),
        "double_drop": (drop, drop*2),
        "drop_before_end": (end+drop, drop+end),
        "double_end": (end, end*2),
        "used_after_drop": (drop, drop+b"  again:mutbuf = borrow.mut(owner)\n  _ = loan.end(again)\n"),
        "used_after_end": (end, end+b"  n:usize = buffer.len(workspace)\n"),
        "overlap_read": (borrow, borrow+b"  second:readbuf = borrow.read(owner)\n  _ = loan.end(second)\n"),
        "overlap_mut": (borrow, borrow+b"  second:mutbuf = borrow.mut(owner)\n  _ = loan.end(second)\n"),
        "suspended_parent": (extra, extra+b"  at:usize = const() {\"value\":0}\n  tmp:u8 = buffer.load(full,at)\n"),
        "external_end": (extra, b"  _ = loan.end(full)\n"+extra),
        "lost_in_failure": (b"  _ = owner.drop(empty)\n", b""),
        "missing_success_edge": (b"stage,storage) b2", b"stage) b2"),
        "duplicate_owner_edge": (b"stage,storage) b2", b"storage,storage) b2"),
        "drop_edge": (b"b2(storage)", b"b2()"),
        "retire_twice": (b"  _ = loan.end(original)\n", b"  _ = loan.end(original)\n"*2),
        "missing_source_end": (b"  _ = loan.end(source)\n", b""),
        "missing_original_end": (b"  _ = loan.end(original)\n", b""),
        "exclusive_call_alias": (b"source,target,temp,workspace", b"source,target,temp,temp"),
        "nonlocal_view": (b"call(source,target,temp,workspace)", b"call(s,target,temp,workspace)"),
        "missing_alloc_effect": (b"alloc,read,write,trap", b"read,write,trap"),
    }
    return {name:substitute(raw, *pair) for name,pair in bad.items()}


def positives(raw):
    return {
        "one_byte": raw,
        "zero_workspace": substitute(raw, b"1703936", b"0"),
        "largest_workspace": substitute(raw, b"1703936", b"3145728"),
        "over_workspace": substitute(raw, b"1703936", b"3145729"),
        "largest_exact": substitute(raw, b"  exact:buffer,ok:bool = buffer.try_new(size)",
            b'  larger:usize = const() {"value":1048576}\n  exact:buffer,ok:bool = buffer.try_new(larger)'),
        "over_exact": substitute(raw, b"  exact:buffer,ok:bool = buffer.try_new(size)",
            b'  larger:usize = const() {"value":1048577}\n  exact:buffer,ok:bool = buffer.try_new(larger)'),
        "over_copy": substitute(raw, b"  _ = buffer.copy(dest,original,length)",
            b'  too_many:usize = const() {"value":2}\n  _ = buffer.copy(dest,original,too_many)'),
        "over_source": substitute(raw, b"  source:readbuf = borrow.read(owner)",
            b'  source:readbuf = borrow.read(owner)\n  two:usize = const() {"value":2}\n  _ = buffer.copy(output,source,two)'),
    }
