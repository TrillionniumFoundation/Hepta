"""Regression controls for same-path and same-text library substitutions."""
from contextlib import ExitStack
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from benchmark import build, build_objects, mapped, require, sealed
from summarize import summarize


def replay():
    with TemporaryDirectory(prefix="hia-binding-") as tmp:
        work = Path(tmp)
        build(work, build_objects())
        with ExitStack() as stack:
            previous = sealed(work / "leaf3.so", stack)
            mapped(previous[0].calculate, "calculate", previous)
        # Recreate the old lifetime order. No call is made through this second symbol.
        with ExitStack() as stack:
            current = sealed(work / "source.so", stack)
            require(current[1] == previous[1], "path reuse not exercised")
            try:
                mapped(current[0].calculate, "calculate", current)
            except ValueError as exc:
                require(str(exc) == "wrong mapped file", "unexpected refusal")
                observed = "reused mapping refused"
            else:
                observed = "loader returned the new matching file"

        rows = [json.loads(line) for line in (HERE / "timing.jsonl").read_bytes().splitlines()]
        path = work / "changed.jsonl"
        cases = [
            lambda r: r[0].update(schema="hia.live-objects.timing.v1"),
            lambda r: r.__setitem__(1, r[0]),
            lambda r: r[0]["trials"][0].update(cross_label_refusals=55),
            lambda r: r[2]["trials"][0]["bindings"]["same"].update(entry=1),
            lambda r: r[2]["trials"][1].update(before_and_after=False),
            lambda r: r[3]["trials"][2]["loaded"].reverse(),
            lambda r: r[3]["trials"][1]["order"].reverse(),
            lambda r: r[4]["trials"][1]["ns"]["source"].pop(),
        ]
        for change in cases:
            altered = deepcopy(rows)
            change(altered)
            path.write_text("".join(json.dumps(r) + "\n" for r in altered))
            try:
                summarize(path)
            except ValueError:
                continue
            raise ValueError("modified report accepted")
        return {"same_path": observed, "mutations_refused": len(cases)}


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True))
