"""Narrow, separately selected M3 compiler-object tool. No target execution."""
from hashlib import sha256
import os
from pathlib import Path
import platform
import subprocess
import sys

BASE = Path(__file__).resolve().parent
HEAD = "83d22844fffdc0e9b6ce58c4301088f15716b1e1"
TREE = "8268cb4c4f23f3834313540a697c81d1396b78ce"
SOURCE = "30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35"
ELF_SOURCE = "20aee8ba64e8e0895204b0c206f05693101de5a61177f90fcd857877a39c7e64"
CORE = "41ebd61dff2d86c168e1bf4c62ac5ff7ce10afa442d24840219fda36e7d9e767"
CLI = "2e2cc96f7f28563e1bc8bc3bae5fe38509d118a6706de85e1f47c6dbb5596673"
FLAT = "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
OBJECT = "223fbfbb92e1c1f3eabdef1fb3ba9bef935cd046fe269c6787c90ce60fee3daa"
TOOL = "hia_emit_public_f0"
PROFILE = "hia.development.public-compiler-object.linux-x86_64.v1"
ARGS = {"source_sha256": SOURCE, "canonical_core_sha256": CORE, "entry": "f0",
        "target": "x86_64-unknown-linux-gnu", "output_kind": "object", "module": "selfhost_elf"}
CATALOG = {"name": TOOL, "description": "Emit the reviewed M3 compiler ET_REL with its public f0 ABI.",
           "inputSchema": {"type": "object", "additionalProperties": False, "required": sorted(ARGS),
                           "properties": {k: {"type": "string", "const": v} for k, v in ARGS.items()}}}


def digest(data):
    return sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checkout(root):
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,
            "use isolated Python -I -B without -O")
    require(sys.platform == "linux" and platform.machine() == "x86_64"
            and root.resolve(strict=True) == root, "canonical Linux x86-64 checkout required")
    require(not any(key.startswith(("HIA_", "HEPTA_", "GIT_")) for key in os.environ),
            "external selection refused")
    def git(*args):
        return subprocess.check_output(["/usr/bin/git", "-C", str(root), *args],
            env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"}, timeout=20).decode().strip()
    require(git("rev-parse", "HEAD", "HEAD^{tree}") == HEAD + "\n" + TREE
            and not git("status", "--porcelain"), "wrong source revision or dirty checkout")


def identity(pin):
    from hepta.hia_agent_store import canonical_digest, wire
    require(canonical_digest(pin), "bad manifest digest")
    driver = {name: digest((BASE / name).read_bytes())
              for name in ("worker.py", "emit_child.py", "f0_contract.py")}
    profile = {"name": PROFILE, "head": HEAD, "tree": TREE, "manifest_sha256": pin, "driver": driver,
               "execution_authority": False, "release_qualified": False}
    return {"profile_sha256": digest(wire(profile)), "catalog_sha256": digest(wire(CATALOG))}


def describe(pin):
    from hepta.hia_agent_store import wire
    message = {"schema": "hia-public-f0-worker-request-v1", "tool": TOOL,
               "arguments": ARGS.copy(), **identity(pin)}
    message["request_sha256"] = digest(wire(message))
    return {"catalog": CATALOG, "request": message, "execution_authority": False}


def admit(raw, pin):
    from hepta.hia_agent_store import decode_data, wire
    from hepta.hia_agent_contract import validate
    require(type(raw) is bytes and 0 < len(raw) <= 4096, "request size")
    request = decode_data(raw)
    require(type(request) is dict and "arguments" in request, "request envelope")
    validate(request["arguments"], CATALOG["inputSchema"])
    require(wire(request) == wire(describe(pin)["request"]), "capability or request digest mismatch")
    return request


def fixture():
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_selfhost import _read
    from tools import qualify_hia_selfhost as q
    raw = _read(q.SOURCE, 1 << 20).raw
    require(digest(raw) == SOURCE, "compiler source")
    selected = q.profile_source(raw, "selfhost_elf")
    require(digest(selected) == ELF_SOURCE and selected.split(b"\n", 1)[1] == raw.split(b"\n", 1)[1],
            "only the explicit ELF label may change")
    checked = assemble_program(selected)
    require(checked.sha256 == CORE and len(checked.canonical_bytes) == 1170918
            and "exports" not in checked.as_dict(), "pinned compiler Core")
    return checked


def object_evidence(data, flat):
    from hepta.object_symbols import inspect_object_symbols
    from tools.qualify_hia_selfhost import inspect_selfhost_object
    require(digest(flat) == FLAT and len(data) == 628688, "wrong HIA compiler payload")
    inventory = inspect_selfhost_object(data)
    symbols = inspect_object_symbols(data, "ELF64", 62)
    require(symbols["defined"] == frozenset({"f0"}) and not symbols["undefined"]
            and inventory["exports"] == ["f0"] and inventory["entry_wrapper_bytes"] == 78
            and inventory["text_bytes"] == len(flat) and data[64:64+len(flat)] == flat
            and digest(data) == OBJECT, "expected exact f0-only ELF with the installed full compiler text")
    return inventory
