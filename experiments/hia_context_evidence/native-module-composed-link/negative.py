"""Change comparison expectations only. Do not assemble or run any mutated program."""
from copy import copy,deepcopy
import abi
import elfcheck
import plan
from inputs import need


def run(elf,data,pieces,closed,entry,shared,sizes,disasm,layout,resolved,frames,fns,roots):
    rejected={}
    def refuse(label,why,attempt):
        try:
            attempt()
        except ValueError as e:
            need(str(e)==why,label+" unexpected "+str(e))
            rejected[label]=why
        else:
            raise ValueError("missed control "+label)
    def image(want):
        return elfcheck.check(data,elf,want,entry,shared)
    def match(want):
        return plan.object_check(elf,closed,want,set(list(pieces)[sum(sizes):]))
    k=plan.symbol(0)
    removed=dict(pieces)
    del removed[k]
    refuse("missing_owner","one symbol per definition",lambda:image(removed))
    duplicate={**pieces,"duplicate_owner":pieces[k]}
    refuse("extra_copy","one symbol per definition",lambda:image(duplicate))
    swap=dict(pieces)
    swap[k],swap[plan.symbol(1)]=swap[plan.symbol(1)],swap[k]
    refuse("different_function","ordered owner ranges",lambda:image(swap))
    # Same number of edges. One crossing call is expected to resolve to a
    # different, existing owner. The actual GNU-linked file is retained.
    boundary={plan.symbol(i) for i in range(sizes[0],sum(sizes))}
    for j in range(sizes[0]):
        label=plan.symbol(j)
        b,edges=pieces[label]
        if any(t in boundary for _,t in edges):
            break
    else:
        raise ValueError("missing crossing")
    wrong=dict(pieces)
    wrong[label]=(b,tuple((off,k if t in boundary else t) for off,t in edges))
    refuse("object_wrong_destination","exact relocation closure",lambda:match(wrong))
    refuse("linked_wrong_destination","direct destination",lambda:image(wrong))
    first,edges=pieces[k]
    replacement=dict(pieces)
    replacement[k]=(first[::-1],edges)
    refuse("object_different_body","exact body extent",lambda:match(replacement))
    refuse("linked_different_body","non-relocation byte",lambda:image(replacement))
    (h,text)=elf.sections(data,3)[".text"]
    def replay(expected_frames=frames,expected_functions=fns,caps=roots):
        return abi.verify(disasm,text,h[3],layout,resolved,pieces,expected_frames,expected_functions,sizes,caps)
    refuse("wrong_frame","frame size",lambda:replay({**frames,k:frames[k]+16}))
    fake=copy(roots)
    fake.calls=dict(roots.calls)
    key,i=next((site,i) for site,values in roots.calls.items() for i,(_,typ,v) in enumerate(values) if typ in abi.VIEWS)
    fake.calls[key]=list(fake.calls[key])
    arg,typ,_=fake.calls[key][i]
    fake.calls[key][i]=(arg,typ,None)
    refuse("missing_live_view","live capability",lambda:replay(caps=fake))
    # Swap same-typed, distinct arguments in the expected source. A plain
    # type/arity check cannot see this error; exact slot matching can.
    site,i,j=next((site,i,j) for site,values in roots.calls.items()
       for i,(a,t,_) in enumerate(values) for j,(b,u,_) in enumerate(values[:i])
       if a!=b and t==u and t in abi.VIEWS)
    pos=next(i for i,f in enumerate(fns) if f["name"]==site[0])
    changed=list(fns)
    changed[pos]=deepcopy(fns[pos])
    block=next(b for b in changed[pos]["blocks"] if b["id"]==site[1])
    args=block["ops"][site[2]]["args"]
    args[i],args[j]=args[j],args[i]
    refuse("same_type_views_reversed","caller staging",lambda:replay(expected_functions=changed))
    return rejected
