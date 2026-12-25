"""Bounded neutral ordered local identities; no hosted join decision."""
from __future__ import annotations
import struct
MAGIC=int.from_bytes(b'HIA_JN01','little')
OUT_MAGIC=int.from_bytes(b'HIA_JO01','little')
MAX_KEYS=256
LIMIT=1<<20
INVALID=(1<<32)-1
NO_SPACE=INVALID-1


def build(yes_ids,no_ids,*,yes_live,no_live):
    if type(yes_live) is not bool or type(no_live) is not bool:
        raise ValueError('exact two fallthrough bits required')
    for ids in (yes_ids,no_ids):
        if type(ids) not in (tuple,list) or len(ids)>MAX_KEYS or any(type(x) is not int or not 0<=x<1<<64 for x in ids):
            raise ValueError('invalid bounded author identity list')
    return struct.pack('<6Q',MAGIC,1,int(yes_live),int(no_live),len(yes_ids),len(no_ids))+b''.join(struct.pack('<Q',v) for v in (*yes_ids,*no_ids))


def neutral_environments(yes,no,*,yes_live,no_live):
    """Serialize each complete key list in its own insertion order."""
    if type(yes) is not dict or type(no) is not dict:
        raise ValueError('exact author environments required')
    names=[];ids={};ordered=[]
    for env in (yes,no):
        row=[]
        for name in env:
            if type(name) is not str:raise ValueError('exact author local identity spelling required')
            # A local binding gives equal spellings equal opaque IDs. It does
            # not select or discard any key, inspect any value, or infer a join.
            if name not in ids:ids[name]=len(names);names.append(name)
            row.append(ids[name])
        ordered.append(row)
    return build(ordered[0],ordered[1],yes_live=yes_live,no_live=no_live),tuple(names)


def decode(raw):
    """Structural output check only; no hosted action/intersection oracle."""
    if type(raw) is not bytes or len(raw)<32 or len(raw)>32+MAX_KEYS*8 or len(raw)%8:
        raise ValueError('invalid native author join output extent')
    magic,version,action,n=struct.unpack_from('<4Q',raw)
    if magic!=OUT_MAGIC or version!=1 or action not in (0,1,2,3) or n>MAX_KEYS or len(raw)!=32+8*n or (action==0 and n!=0):
        raise ValueError('invalid native author join output header')
    ids=struct.unpack_from('<'+'Q'*n,raw,32) if n else ()
    if len(set(ids))!=len(ids):raise ValueError('duplicate native author output identity')
    return action,ids


def materialize(raw,binding):
    action,ids=decode(raw)
    if type(binding) is not tuple or any(type(n) is not str for n in binding) or any(i>=len(binding) for i in ids):
        raise ValueError('native author join output outside exact local binding')
    return action,tuple(binding[i] for i in ids)


def apply_plan(builder,yb,yend,nb,nend,action,keys):
    """Consume the native result using original Builder operations only."""
    if action in (0,1):
        builder.block,builder.env=yb,yend;return
    if action==2:
        builder.block,builder.env=nb,nend;return
    if action!=3:raise ValueError('native ordered author join action differs')
    merged={k:yend[k] for k in keys}
    done,de=builder.fresh(merged)
    # Keep original deterministic predecessor order and each edge's own SSA
    # argument identities; never copy one edge's values to the other.
    for block,env in ((yb,yend),(nb,nend)):
        builder.block,builder.env=block,env;builder.jump(done,env,keys)
    builder.block,builder.env=done,de


def _w83_apply_plan(builder,yb,yend,nb,nend,action,keys,obs):
    """Consume the native result using original Builder operations only."""
    if action in (0,1):
        with obs.switch_event(13,builder,yb,yend,join=True):
            builder.block,builder.env=yb,yend
        return
    if action==2:
        with obs.switch_event(14,builder,nb,nend,join=True):
            builder.block,builder.env=nb,nend
        return
    if action!=3:raise ValueError('native ordered author join action differs')
    with obs.merge_event(builder,yb,yend,nb,nend,lambda:merged):
        merged={k:yend[k] for k in keys}
    done,de=builder.fresh(merged)
    # Keep original deterministic predecessor order and each edge's own SSA
    # argument identities; never copy one edge's values to the other.
    for side,(block,env) in enumerate(((yb,yend),(nb,nend)),1):
        with obs.switch_event(16,builder,block,env,join=True,side=side):
            builder.block,builder.env=block,env
        builder.jump(done,env,keys);obs.join_edge(builder,side)
    with obs.switch_event(17,builder,done,de,join=True):
        builder.block,builder.env=done,de
