"""Print a one-row review request. Pipe into a new query.py process for replay."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from experiments.hia_target_query import query as q
from tools import hia_plan_text as m


def ask(message):
    answer = q.handle(q.wire(message))
    if not answer["ok"]:
        raise SystemExit(answer["diagnostic"]["code"])
    return answer["result"]


def example():
    source = (ROOT/"experiments/hia_context_evidence/agent-contract/weighted.hepta").read_bytes()
    plan = m.template(source).decode().replace("place product stack", "place product rax")
    routes = ask(dict(action="catalog"))["catalog"]["targets"]
    selector = routes[m.TARGET]["v5_review"]["selector"]
    inputs = dict(source=source.decode(), sidecar=plan)
    status = ask(dict(action="screen", **inputs))
    error = status["sidecar_syntax"]["diagnostic"]
    if error["code"] != "choice" or plan.splitlines()[error["line"]-1] != "place product rax":
        raise ValueError("expected a rejected final operand")
    return dict(action="review", line=error["line"], selector=selector, expect=status["expect"], **inputs)


if __name__ == "__main__":
    sys.stdout.buffer.write(q.wire(example())+b"\n")
