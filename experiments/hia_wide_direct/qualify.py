"""Rebuild isolated x86-64 commands and link direct objects from complete sources."""
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SEED = "763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60"
ORIGINAL = "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
REFERENCE = "2d2b989a5b9065d30d013bb261a15ca616ed40d7d0f5a78adda0870f4c3cab6e"
BOUNDED = {"mcp_input_diagnostic", "mcp_sdk_request", "mcp_service_setup"}
ADDED = BOUNDED | {"agent_response_schema"}
IMAGES = {
    "shim": "25a653359c875911ae311ac1d58ea08ba1acf3ffda9e1b0663b0d0aef17e44d6",
    "wide": "9febe86a9f15b947bffd0a7a0a758b2e9c748c0fe2a20f20a48b48cca33f5b18",
    "bounded": "f7fe3276bd5e34ab784c4acd3584c0d747e3b327160e07d5e126057f5d557501",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def cli(command, data, rc=0):
    p = subprocess.run([command], input=data, capture_output=True, timeout=20, env={"PATH": "", "LANG": "C"})
    require(p.returncode == rc and not p.stderr and bool(p.stdout) == (rc == 0),
            (command.name, digest(data), p.returncode, len(p.stdout), p.stderr[:160]))
    return p.stdout


def bootstrap(root, seed, work):
    require(digest(seed.read_bytes()) == SEED, "wrong compiler")
    g = runpy.run_path(str(HERE / "generate.py"))
    path = seed
    chain = {}
    commands = {}
    original = (root / "examples/hia_bootstrap/selfhost.hepta").read_bytes()
    for mode, source in g["generate"](root):
        (work/(mode+".hepta")).write_bytes(source)
        sha = []
        for i in range(1 if mode == "shim" else 3):
            body = cli(path, source)
            sha.append(digest(body))
            require(sha[-1] == IMAGES[mode], "compiler generation "+mode)
            path = work/(mode+str(i+1))
            path.write_bytes(body)
            path.chmod(0o500)
        commands[mode] = path
        flat = cli(path, original)
        require(digest(flat) == ORIGINAL, "original compiler reproduction")
        chain[mode] = dict(source=digest(source), generations=sha, flat=digest(flat))
    return commands, chain


def product(q, work, name, flat, obj):
    inventory = q.inspect_selfhost_object(obj)
    require(inventory["text_sha256"] == digest(flat), "ELF text "+name)
    (work/(name+".raw")).write_bytes(flat)
    target = work/(name+".o")
    target.write_bytes(obj)
    linked = work/(name+".so")
    subprocess.run(["ld", "-m", "elf_x86_64", "-shared", "-z", "defs", "-z", "noexecstack",
                    "-z", "relro", "-z", "now", "--build-id=none", target, "-o", linked],
                   check=True, timeout=20)
    return dict(admitted=True, flat_bytes=len(flat), flat_sha256=digest(flat),
                object_bytes=len(obj), object_sha256=digest(obj), linked_sha256=digest(linked.read_bytes()))


def qualify(root, seed, work):
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use -IB")
    root, seed = root.resolve(strict=True), seed.resolve(strict=True)
    require(work.is_absolute() and root not in work.resolve().parents, "private output outside checkout")
    os.umask(0o077)
    work.mkdir(mode=0o700)
    data = (root / "experiments/hia_partition_qualify/owners.json").read_bytes()
    require(digest(data) == REFERENCE, "original 62-owner inventory")
    commands, chain = bootstrap(root, seed, work)
    from tools import qualify_hia_selfhost as q
    from hepta.hia_agent_assembly import assemble_program
    wide, bounded = commands["wide"], commands["bounded"]
    rows = {}
    for ref in json.loads(data)["products"]:
        name = ref["name"]
        raw = (root / "examples/hia_bootstrap"/(name+".hepta")).read_bytes()
        require(digest(raw) == ref["source_sha256"] and name not in rows, "source "+name)
        core = assemble_program(raw).as_dict()
        require(ref["stock"]["admitted"] == (name not in ADDED), "changed direct inventory")
        images = []
        for source in (raw, q.profile_source(raw, "selfhost_elf")):
            baseline = cli(seed, source, 2 if name in ADDED else 0)
            first = cli(wide, source, 2 if name in BOUNDED else 0)
            second = cli(bounded, source, 2 if name in BOUNDED else 0)
            require(first == second and (not baseline or baseline == second), "unframed parity "+name)
            if name in BOUNDED:
                cli(seed, b"HBR1"+source, 2)
                cli(wide, b"HBR1"+source, 2)
                second = cli(bounded, b"HBR1"+source)
            images.append(second)
        record = product(q, work, name, *images)
        if name not in ADDED:
            require(record == ref["stock"], "stock artifact mismatch "+name)
        rows[name] = dict(source=digest(raw), functions=len(core["functions"]), roles=ref["roles"],
                          profile="HBR1" if name in BOUNDED else "ordinary", **record)
        print("checked", len(rows), name, flush=True)
    require(len(rows) == 62 and sum(x["roles"] for x in rows.values()) == 64
            and sum(x["functions"] for x in rows.values()) == 2112, "incomplete roster")
    require(digest(seed.read_bytes()) == SEED, "seed changed")
    result = dict(seed=SEED, reference=REFERENCE, chain=chain, products=rows,
                  scripts={x:digest((HERE/x).read_bytes()) for x in ("generate.py","qualify.py")},
                  execute_service=False, production_activated=False)
    body = (json.dumps(result, sort_keys=True, indent=2)+"\n").encode()
    (work/"direct.json").write_bytes(body)
    print("DIRECT_PRODUCT_CHECKS_PASS", digest(body))


if __name__ == "__main__":
    qualify(*map(Path, sys.argv[1:]))
