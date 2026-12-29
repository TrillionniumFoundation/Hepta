# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Link the HIA qualifier with only the retained p0 and a0 dependency closures."""
from pathlib import Path
from hashlib import sha256
import re
import sys

BASE = "cd4157658e06ba0677c3b375f84d7558a3d265b7f38f37c6e51145e8b71613e6"
DUAL = "b4631a2ac2be4cdc120090b93235ba2375536d3a90dd36cd1109d976f9cf65db"


def need(check, why):
    if not check:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def source(path, *, retained=False):
    raw = path.read_bytes()
    need(digest(raw) in (BASE, DUAL), "expected the retained compiler.hepta or both.hepta")
    body = raw.decode("ascii")
    matches = re.finditer(r"^fn (\w+)\(.*?^end$", body, re.S | re.M)
    funcs = {}
    for match in matches:
        need(match[1] not in funcs, match[1])
        funcs[match[1]] = match[0]
    todo = ["p0", "a0"]
    selected = set()
    while todo:
        name = todo.pop()
        if name in selected:
            continue
        selected.add(name)
        todo.extend(re.findall(r'"function":"(\w+)"', funcs[name]))
    need(len(selected) == 114, len(selected))
    if not retained:
        # Align the isolated qualifier's LF count with the study profile.
        # The original reader source and executable remain untouched.
        before = 'v36:u64 = const() {"value":90000}'
        after = 'v36:u64 = const() {"value":98304}'
        preflight = funcs["modulep0_f22"]
        need(preflight.count(before) == 1 and funcs["p0"].count('"modulep0_f22"') == 1,
             "review the reader line limit")
        funcs["modulep0_f22"] = preflight.replace(before, after).replace("fn modulep0_f22(", "fn gate_preflight(")
        funcs["p0"] = funcs["p0"].replace('"modulep0_f22"', '"gate_preflight"')
    helpers = "\n".join(v for k,v in funcs.items() if k in selected)+"\n"
    return Path(__file__).with_name("qualify.hia.inc").read_bytes()+helpers.encode("ascii")


if __name__ == "__main__":
    sys.stdout.buffer.write(source(Path(sys.argv[1])))
