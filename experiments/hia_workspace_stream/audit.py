"""Read both workspace stream projections and their independent frame reference."""
from hashlib import sha256
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
REFERENCE = HERE.parent / "hia_workspace_writer/results.json"
FRONT = HERE.parent / "hia_workspace_frontend/results.json"
PINS = {"first": "593f0a744a8322def79c6656605c2a3409804c7549634ab15700b2e9bd1f9ebb",
        "second": "7d856103860151db65ea229ade6e59a1060b476e350b4c70ac5be7740eeb53db",
        "controls": "bdabb5f2d28fd9f8456e62103c23776090a92c595e7379e61db7235660765add"}


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def need(test, label):
    if not test:
        raise ValueError(label)


def read(name):
    path = HERE / (name+".json")
    need(pin(path) == PINS[name], "changed projection")
    return json.loads(path.read_bytes())


def verify():
    first, second, cases = map(read, PINS)
    need(pin(HERE/"controls.py") == cases["driver"] and (cases["accepted"], cases["refused"]) == (7, 39),
         "framing controls")
    need(first["trace"].pop("trace_sha256") != second["trace"].pop("trace_sha256") and
         first == second, "two physical observations")
    observed = runpy.run_path(str(HERE / "observe.py"))
    trace = first["trace"]
    need(trace["native"] == observed["RUNS"] and first["commands"] == observed["TOOLS"]
         and sum(trace["native"].values()) == 856 and trace["other_launches"] == trace["connects"] == 0
         and set(trace["host"]) == set(observed["SYSTEM"]) | {"bash"}, "command inventory")
    need(all(pin(HERE/k) == v for k, v in first["scripts"].items()), "producer drift")
    need(pin(REFERENCE) == first["reference"] == observed["FRAMES"] and
         pin(FRONT) == "886545e581e276974b43d3d5130baf9a75bc9bfc7072e6ae250de14c408b9695", "reference")
    old = json.loads(REFERENCE.read_bytes())["rows"]
    records = json.loads(FRONT.read_bytes())["rows"]
    rows = first["rows"]
    need(old.keys() == records.keys() == rows.keys() and len(rows) == 62, "input set")
    names = []
    for name, row in rows.items():
        values = old[name]
        names.append(" ".join((name, values["source"], values["plan"], values["workspace"],
                               str(values["segments"]))))
        need(row[:4] == [records[name]["functions"], records[name]["bytes"], values["size"],
                         values["segments"]] and len(bytes.fromhex(row[4])) == 32, "sizes")
    need((HERE/"domain.txt").read_text().splitlines() == names and
         [sum(x[i] for x in rows.values()) for i in range(4)] == [2112, 20427125, 20580952, 256], "workspaces")
    print("Both traces match all 62 workspaces and 256 segments. Each used 856 HIA commands.")


if __name__ == "__main__":
    verify()
