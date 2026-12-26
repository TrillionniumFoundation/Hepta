"""Replay every tracked HIA input in a fresh process through one native image."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


PIN = "5cde21a844770f7c26c5aa08475c384e297c8c23"
PARENT = "daef34ef39864f0f8d0f9573a4e4e4101878f20f969ce1a865592ed9540fb09f"
HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "hia_task_entries/evidence/inventory.json"
SIMPLE = {
    "primitive-assembly": "asm-elf", "primitive-json": "scalar", "large-raw": "large",
    "raw-task": "task", "raw-enum": "enum", "raw-record": "record", "borrowed": "borrow",
    "wide-raw": "wide",
}
ASSEMBLE = {"new-direct", "new-bootstrap", "new-frontend", "task-bootstrap", "tool-bootstrap"}
ADDED = {"examples/hia_bootstrap/" + n + ".hepta": n for n in ("agent_tools", "agent_tools_link")}


def digest(raw):
    return sha256(raw).hexdigest()


def require(ok, label):
    if not ok:
        raise ValueError(label)


def command(row):
    route = row["route"]
    if route == "ordinary":
        result = [row["profile"], row["action"]]
        require(result in (["flat", "assemble"], ["elf", "assemble"], ["elf", "compile"]), "profile")
        return result
    if route in ASSEMBLE:
        return ["flat", "assemble"]
    return [SIMPLE[route]]


def run(root, binary, manifest, objects):
    def snapshot():
        require(subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"]).decode().strip() == PIN
                and not subprocess.check_output(["git", "-C", root, "status", "--porcelain"]), "tree")
        data = PREVIOUS.read_bytes()
        require(digest(data) == PARENT, "predecessor")
        return data, binary.read_bytes(), manifest.read_bytes()

    data, image, metadata = snapshot()
    build, previous = json.loads(metadata), json.loads(data)
    require(build["executable"]["sha256"] == digest(image) and build["compiler"] == previous["compiler"]
            and build["executable"]["bytes"] == len(image) and not build["production_activated"], "producer")
    for name, expected in build["sources"].items():
        require(digest((root / "examples/hia_bootstrap" / (name + ".hepta")).read_bytes()) == expected, name)
    for name, component in build["components"].items():
        pos = component["offset"]
        require(digest(image[pos:pos+component["bytes"]]) == component["sha256"], name)
    rows = {x["path"]: x for x in previous["rows"]}
    files = sorted(subprocess.check_output(["git", "-C", root, "ls-files", "*.hepta"]).decode().splitlines())
    require(len(rows) == 399 and len(files) == 401 and set(files) == set(rows) | set(ADDED), "inventory")
    objects.mkdir(mode=0o700)
    reference_bytes = PREVIOUS.with_name("widecheck.json").read_bytes()
    references = json.loads(reference_bytes)
    require(digest(reference_bytes) == previous["references"]["widecheck.json"],
            "comparison input")
    use = {x["path"]: x["object"] for x in references["rows"]}
    with TemporaryDirectory() as d:
        work = Path(d)
        exe = work / "hia-tools"
        exe.write_bytes(image)
        exe.chmod(0o500)

        def invoke(args, raw, success=True):
            p = subprocess.run([exe, *args], input=raw, env={"LANG": "C", "PATH": ""}, cwd=work,
                               capture_output=True, timeout=80)
            if success:
                require(p.returncode == 0 and not p.stderr and p.stdout, "command " + str(args))
            else:
                require(p.returncode in (2, 3, 64) and p.stdout == b"", "refusal " + str(args))
            return p

        tools = invoke(["tools"], b"").stdout
        require(json.loads(tools) == build["catalog"] and digest(tools) == build["catalog_sha256"], "catalog")
        refusals = []
        for args, raw in (([], b""), (["unknown"], b""), (["tools", "extra"], b""),
                          (["asm-elf"], b"hia-asm.v1\n"), (["task"], b"{}"), (["enum"], b"{}"),
                          (["record"], b"{}"), (["borrow"], b"{}"), (["wide"], b"{}"),
                          (["scalar"], b"{}"), (["large"], b"_"), (["syntax"], b"?")):
            p = invoke(args, raw, False)
            refusals.append(dict(command=args, input_sha256=digest(raw), returncode=p.returncode))

        def one(path):
            raw = (root / path).read_bytes()
            if path in ADDED:
                key = ADDED[path]
                entry = dict(source=build["sources"][key], artifact=build["images"][key],
                             route="tool-bootstrap")
            else:
                entry = rows[path]
            require(digest(raw) == entry["source"], path)
            args = command(entry)
            result = invoke(args, raw).stdout
            require(digest(result) == entry["artifact"] and len(result) == entry.get("bytes", len(result)),
                    "product " + path)
            row = dict(path=path, source=entry["source"], command=args, bytes=len(result), artifact=digest(result))
            if args == ["asm-elf"]:
                parsed = invoke(["syntax"], raw).stdout
                require(digest(parsed) == entry["parsed"] and invoke(["scalar"], parsed).stdout == result,
                        "pipeline " + path)
                row["syntax"] = digest(parsed)
            if path in use:
                require(use[path] == row["artifact"], "executable reference")
                name = "raw" if entry["route"] == "wide-raw" else Path(path).stem
                with (objects / (name + ".o")).open("xb") as stream:
                    stream.write(result)
            return row

        with ThreadPoolExecutor(max_workers=4) as pool:
            result = list(pool.map(one, files))
        require(exe.read_bytes() == image and list(work.iterdir()) == [exe], "isolated image")
    require(snapshot() == (data, image, metadata) and len(list(objects.iterdir())) == 6, "readback")
    return dict(schema="hepta.audit.unified-tools.v1", commit=PIN, parent_inventory=PARENT,
                manifest=digest(metadata), command_image=digest(image), catalog=digest(tools),
                driver=digest(Path(__file__).read_bytes()), refusals=refusals, rows=result,
                counts=dict(Counter(" ".join(x["command"]) for x in result)), one_executable=True,
                explicit_profile=True, host_semantic_lowering=False, full_language_coverage=False)


if __name__ == "__main__":
    os.umask(0o077)
    root, binary, manifest, objects = [Path(x).resolve() for x in sys.argv[1:]]
    result = run(root, binary, manifest, objects)
    path = manifest.parent / "inventory.json"
    with path.open("x") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(result["counts"], digest(path.read_bytes()))
