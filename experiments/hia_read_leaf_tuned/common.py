"""Re-use the fixed source, compiler, controls and populations from the two-word trial."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/"hia_read_leaf_next"
sys.path[:0] = [str(HERE),str(OLD)]
import measure_next as trial
from measure_next import T, V, run, require, source, agent_plan, measure, schedule


def tree(scratch, core_only=False):
    snapshot, paths = V.snapshot(scratch, core_only=core_only)
    (snapshot/"hepta"/trial.prev.BACKEND.name).write_bytes(trial.prev.BACKEND.read_bytes())
    sys.path.insert(0,str(snapshot))
    return snapshot, paths


def checked():
    from hepta import hia_read_leaf_machine as leaf
    from hepta.hia_agent_assembly import assemble_program
    p = assemble_program(source.advanced())
    first = agent_plan.plan_for(p,T.old.placement.tuned(p,measure.plan),leaf)
    plan = schedule.schedule(p,first,leaf)
    require(run.json_bytes(plan)==(OLD/"results/plan.json").read_bytes(),"baseline plan mismatch")
    return p,plan
