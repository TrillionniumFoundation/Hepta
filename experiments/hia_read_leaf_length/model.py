"""Construct a masked final word in HIA after a complete, clean SSE2 pair."""
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
HOLD=HERE.parent/"hia_read_leaf_holdout"
sys.path.insert(0,str(HOLD))
import holdout as old
from corpus import trial,match,T,run,require
from common import source,agent_plan,schedule,measure
import ports


def masked(angle=False):
    src=source.advanced()
    if angle:
        for prefix in ("v_","zv_"):
            old=f"  {prefix}delta58:u64 = bit.xor({prefix}ascii7,v_mask58)"
            new=(f"  {prefix}bars:u64 = bit.or(v_mask58,v_mask81)\n"
                 f"  {prefix}slim:u64 = bit.and({prefix}ascii7,{prefix}bars)\n"
                 f"  {prefix}delta58:u64 = bit.xor({prefix}slim,v_mask58)")
            src=T.replace(src,old,new)
    bulk=src[src.index("  v_word:u64"):src.index("  total_width:usize")]
    names=set(re.findall(r"^  (\w+):",bulk,re.M))|{"psrc","pidx","ptotal","prior"}
    bulk=re.sub(r"\b\w+\b",lambda m:"last_"+m[0] if m[0] in names else m[0],bulk)
    bulk=bulk.replace("  last_stop_flags:u64 =","  last_raw_stop:u64 =")
    bulk=bulk.replace("  last_candidate_flags:u64 =","  last_raw_candidate:u64 =")
    bulk=T.replace(bulk,"  last_negative_flags:u64 =",'''  last_stop_flags:u64 = bit.and(last_raw_stop,suffix_mask)
  last_candidate_flags:u64 = bit.and(last_raw_candidate,suffix_mask)
  last_negative_flags:u64 =''')
    # An intra-word predecessor exists for the first active lane. The carry
    # supplied into the masked lane zero is immaterial.
    block='''block nonempty_tail(last_psrc:readbuf,last_cursor:usize,last_ptotal:u64,last_prior:u64)
  last_size:usize = buffer.len(last_psrc)
  last_width:usize = const() {"value":16}
  last_pidx:usize = int.sub.wrap(last_size,last_width)
  last_skipped:usize = int.sub.wrap(last_cursor,last_pidx)
  last_shift:u64 = int.cast(last_skipped) {"mode":"wrap"}
  last_full:u64 = const() {"value":18446744073709551615}
  suffix_mask:u64 = int.shl.checked(last_full,last_shift)
'''+bulk+'''  last_ok:bool = compare.eq(last_first_marker,last_v_nil)
  branch last_ok done(last_v_next_count) first_bad(last_psrc,last_pidx,last_v_next_count,last_first_marker)
'''
    return T.replace(src,src[src.index("block nonempty_tail"):src.index("block first_bad")],block)


def plan(angle=False):
    from hepta.hia_agent_assembly import assemble_program
    from hepta import hia_read_leaf_machine as leaf
    src=masked(angle)
    p=assemble_program(src)
    first=agent_plan.plan_for(p,T.old.placement.tuned(p,measure.plan),leaf)
    conf=schedule.schedule(p,first,leaf)
    fn,=p.as_dict()["functions"]
    block,=(b for b in fn["blocks"] if b["id"]=="nonempty_tail")
    regs=conf["base"]["value_registers"][fn["name"]]
    extras=conf["transient_registers"]
    names={p["name"] for p in block["params"]+[op["out"][0] for op in block["ops"]]}
    for q in names:
        regs.pop(q,None)
        extras.pop(q,None)
    conf["in_place"]=[v for v in conf["in_place"] if v not in names]
    regs.update(last_first_marker="r12")
    extras.update(last_cursor="r8", last_pidx="rdi", last_ptotal="r9",last_prior="rsi")
    # The late result shares a disjoint block-local lifetime with the cursor.
    extras.update(last_v_next_count="r8")
    return p,conf
