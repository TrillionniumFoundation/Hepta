"""Compose two fixed HIA profiles from pinned, pre-existing HIA source text."""
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SEED = "763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60"
PRIOR = Path("experiments/hia_worker_public_f0/closed_compiler")


def digest(raw):
    return sha256(raw).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def once(raw, old, new):
    require(raw.count(old) == 1, "expected a single HIA source anchor")
    return raw.replace(old, new)


def prior(root):
    path = root / PRIOR
    require(digest((path / "policy.py").read_bytes()) == "cb1c6e622635a32b07c0cdee3fdc2ceb3e7e3b6c06df0392fb7a1a3dfb6c4a4a"
            and digest((path / "verify.py").read_bytes()) == "b85d1702551a3f13fd62f3a2c250e97bc27d9fc0a67bed468f4a236c63130dc2",
            "different fixed compiler experiment")
    sys.path[:0] = [str(path), str(root)]
    import verify
    require(Path(verify.__file__).resolve() == path / "verify.py", "other bootstrap policy")
    return verify


def assembly(root, closed, extended):
    # Preserve f1..f44, with only the explicit module name and its output length changed.
    text = closed.decode("ascii")
    start, stop = text.index("  assembly_core_frontend0:"), text.index("block parse(")
    roster = ((HERE / "extend.hepta.inc").read_text("ascii") if extended
              else "  branch found0 parse(text,words,arena) refuse()\n")
    text = text[:start] + roster + text[stop:]
    text = once(text, (root / PRIOR / "object-tag.hepta.inc").read_text("ascii"),
                (HERE / "exec-tag.hepta.inc").read_text("ascii"))
    text = once(text, '  v287:u64 = const() {"value":45}', '  v287:u64 = const() {"value":46}')
    return text.encode("ascii")


def executable_packer(raw):
    # Source-level specialization of the existing workspace packer. Frame selector 2,
    # frontend profile 2, and ET_EXEC type 2 are independently required.
    changes = [(66, 1, 2), (345, 325733663179776, 607208639890432), (417, 371599540496, 371599540752)]
    text = raw.decode("ascii")
    for key, before, after in changes:
        def statement(value):
            return f'  v{key}:u64 = const() {{"value":{value}}}'
        text = once(text, statement(before), statement(after))
    return text.encode("ascii")


def inventory(root, v):
    files = v.subjects(root)
    extra = v.auxiliaries(files)
    return {**files, **extra, "basic": assembly(root, extra["closed"], False),
            "extended": assembly(root, extra["closed"], True),
            "exec_packer": executable_packer(files[v.PACKER])}


def handoff(root, programs):
    import re
    helpers = programs["sha256"].decode("ascii").split("\n", 1)[1]
    matching = (root / PRIOR / "match.hepta.inc").read_text("ascii")
    body = re.sub(r"\bf([0-9]+)\b", lambda m: "f" + str(int(m[1]) + 1), helpers)
    return ((HERE / "handoff.hepta.inc").read_text("ascii") + body
            + once(matching, "fn f44(", "fn f6(")).encode("ascii")
