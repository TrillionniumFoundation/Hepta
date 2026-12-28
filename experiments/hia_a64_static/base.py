"""Frozen HIA sources and external seed inputs."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent/"hia_a64_self"
sys.path[:0] = [str(HERE), str(PRIOR), str(HERE.parents[1])]
import static
import reference
import run as cycle
from packet import admit, need, pin
from oracle import reference as machine_code

PREVIOUS = "05d736d9e73bfdad3d42c043cac87c2c98700b4091897228ab60e5b10004ab75"
ROLES = ("reader", "compiler", "writer", "linker")
INPUTS = ("start.o", "runtime.o", "scalar.o", "reader.o", "compiler.o", "writer.o", "linker.o", "first.elf")
FILES = ("base.py", "prepare.py", "scalar_entry.c", "static.py", "linker.hepta")


def canonical(doc):
    return (json.dumps(doc, sort_keys=True, separators=(",", ":"))+"\n").encode()


def evidence(root):
    old = (PRIOR/"results.json").read_bytes()
    need(pin(old) == PREVIOUS and json.loads(old)["sources"] == cycle.sources(root), "frozen predecessor")
    need(static.assembly() == (HERE/"linker.hepta").read_bytes(), "linker assembly")
    return {k:pin((HERE/k).read_bytes()) for k in FILES}


def programs(root):
    data = cycle.programs(root)
    data["linker"] = admit((HERE/"linker.hepta").read_bytes())
    return data


def seed_bytes(path, inputs):
    values = {k:(path/k).read_bytes() for k in INPUTS}
    need({k:pin(v) for k, v in values.items()} == inputs["files"], "private seed bytes")
    return values
