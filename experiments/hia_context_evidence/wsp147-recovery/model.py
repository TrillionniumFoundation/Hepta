"""Explicit finite quotient by journal phase, active bytes, completed snapshots."""
from itertools import product

START=("none","P",0)
END=("rolled_back","P",2)


def recovery_actions(state,provided=False):
    phase,active,_=state
    if phase=="none":
        return []
    prefix=[]
    if active=="C":
        prefix=["J.recovering","A.P"]
        origin="provided_exact_parent" if provided else "host_snapshot"
    else:
        origin="already_parent"
    return prefix+["J.rolled_back."+origin,"E.parent_restored."+origin]


NORMAL=["S.P","S.C","J.prepared","E.prepared","A.C","J.published","E.published",
        *recovery_actions(("published","C",2),True),*recovery_actions(END)]


def safe(state):
    phase,active,snaps=state
    if phase=="none":
        return active=="P"
    return (snaps==2 and (phase!="published" or active=="C")
            and (phase!="rolled_back" or active=="P"))


def model_step(state,action):
    phase,active,snaps=state
    if action=="S.P":
        assert state==START
        snaps=1
    elif action=="S.C":
        assert state==("none","P",1)
        snaps=2
    elif action=="J.prepared":
        assert phase in ("none","rolled_back") and active=="P" and snaps==2
        phase="prepared"
    elif action=="A.C":
        assert state==("prepared","P",2)
        active="C"
    elif action=="J.published":
        assert state==("prepared","C",2)
        phase="published"
    elif action=="J.recovering":
        assert phase in ("prepared","published","recovering") and active=="C"
        phase="recovering"
    elif action=="A.P":
        assert state==("recovering","C",2)
        active="P"
    elif action.startswith("J.rolled_back."):
        assert phase in ("prepared","recovering","rolled_back") and active=="P"
        phase="rolled_back"
    else:
        assert action.startswith("E.")
    return phase,active,snaps


def rank(state):
    phase,active,_=state
    if phase in ("none","rolled_back"):
        return 0
    if active=="P":
        return 1
    return 2 if phase=="recovering" else 3


def closure():
    # No journal, two transient phases, explicit recovery and completed rollback.
    universe=set(product(("none","prepared","published","recovering","rolled_back"),("P","C"),range(3)))
    good={s for s in universe if safe(s)}
    reached={START}
    state=START
    for action in NORMAL:
        state=model_step(state,action)
        reached.add(state)
    assert state==END and reached==good and len(good)==9
    restart={}
    for s in sorted(good):
        # Every possible interrupted retry prefix remains within this same set.
        state=s
        path=[state]
        for action in recovery_actions(s):
            t=model_step(state,action)
            assert t in good and (rank(t)<rank(state) or t==state)
            path.append(t)
            state=t
        assert state==(s if s[0]=="none" else END)
        assert state[1]=="P" and rank(state)==0
        restart[s]=path
    return good,restart
