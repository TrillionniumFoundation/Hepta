"""Build a verified native successor and use only that image for every product."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
ANCESTOR = ROOT.parent / "hia_tools_plan/evidence/inventory.json"
PREVIOUS = "02d8eaeafdecfd3666eb8dfcec96492dbc4aef3cc18f5b8eb2cae90df49dd9b0"
COMMIT = "66739f22f1170270d65b23eae313ce28fc827606"
REBUILT = {f"examples/hia_bootstrap/{key}.hepta": key
           for key in ("agent_tools", "agent_tools_link", "agent_tools_rebuild", "agent_tools_mcp", "agent_u8_table", "agent_affine_leaf")}


def digest(raw):
    return sha256(raw).hexdigest()


def require(ok, label):
    if not ok:
        raise ValueError(label)


def git(root, *args):
    return subprocess.check_output(["git", "-C", root, *args]).decode().splitlines()


def run(root, image, folder, objects, expected):
    def capture():
        require(git(root, "rev-parse", "HEAD") == [COMMIT] and not git(root, "status", "--porcelain"),
                "working tree")
        return (image.read_bytes(), (folder / "manifest.json").read_bytes(),
                (folder / "rebuild.json").read_bytes(), ANCESTOR.read_bytes())

    seed, manifest, report, previous = capture()
    build, audit, baseline = map(json.loads, [manifest, report, previous])
    require(digest(previous) == PREVIOUS and digest(manifest) == expected == audit["manifest_sha256"],
            "manifest identity")
    require(digest(seed) == build["executable"]["sha256"] == audit["executable"]
            and len(seed) == audit["image_bytes"], "seed")
    require(all(r["image"] == digest(seed) for r in audit["native_stages"])
            and len(audit["native_stages"]) == 3 and len(audit["negative_controls"]) == 8
            and audit["mutation"]["rollback_matches"], "stage comparison")
    rows = {x["path"]: x for x in baseline["rows"]}
    files = sorted(git(root, "ls-files", "*.hepta"))
    require(len(rows) == 404 and len(files) == 405 and set(files) == set(rows) | set(REBUILT), "inventory")
    wide = ANCESTOR.with_name("widecheck.json").read_bytes()
    require(digest(wide) == "5405cc8ec6db6a8376c915e2e8fcefe4e8a09c145d11b39b79d14db4c41a0dc2", "oracle")
    linked = {x["path"]: x["object"] for x in json.loads(wide)["rows"]}
    objects.mkdir(mode=0o700)
    with TemporaryDirectory() as d:
        work = Path(d)
        exe = work / "hia-tools"
        exe.write_bytes(seed)
        require(exe.read_bytes() == seed, "copy")
        exe.chmod(0o500)

        def call(args, raw):
            p = subprocess.run([exe, *args], input=raw, cwd=work, env={"LANG": "C", "PATH": ""},
                               timeout=120, capture_output=True)
            require(p.returncode == 0 and p.stdout and not p.stderr, str(args))
            return p.stdout

        catalog = call(["tools"], b"")
        require(json.loads(catalog) == build["catalog"] and digest(catalog) == build["catalog_sha256"], "roles")
        names = [x for x in build["catalog"]["tools"] if x["role"] == "rebuild"][0]["sources"]
        require(names == [k + ".hepta" for k in audit["source_order"]] and len(set(names)) == 19,
                "source order")
        chunks = []
        for item in names:
            require(Path(item).name == item, "name")
            chunk = (root / "examples/hia_bootstrap" / item).read_bytes()
            require(digest(chunk) == build["sources"][Path(item).stem], item)
            chunks.append(chunk)
        stream = b"".join(chunks)
        require(digest(stream) == audit["input_sha256"] and len(stream) == audit["input_bytes"], "source bytes")
        product = call(["rebuild"], stream)
        require(product == seed, "successor")
        exe.unlink()
        exe = work / "successor"
        exe.write_bytes(product)
        require(exe.read_bytes() == seed, "readback")
        exe.chmod(0o500)
        require(call(["tools"], b"") == catalog, "successor tools")

        def one(path):
            raw = (root / path).read_bytes()
            if path in REBUILT:
                k = REBUILT[path]
                args, source, artifact = ["flat", "assemble"], build["sources"][k], build["images"][k]
            else:
                old = rows[path]
                args, source, artifact = old["command"], old["source"], old["artifact"]
            require(digest(raw) == source, "input " + path)
            out = call(args, raw)
            require(digest(out) == artifact, "output " + path)
            if path in linked:
                require(digest(out) == linked[path], "object identity")
                name = "raw" if args == ["wide"] else Path(path).stem
                with (objects / (name + ".o")).open("xb") as f:
                    f.write(out)
            if args == ["asm-elf"]:
                syntax = call(["syntax"], raw)
                require(call(["scalar"], syntax) == out,
                        "composed syntax")
            return dict(path=path, source=source, artifact=artifact, bytes=len(out), command=args)

        with ThreadPoolExecutor(max_workers=4) as pool:
            result = list(pool.map(one, files))
        require(exe.read_bytes() == product and list(work.iterdir()) == [exe], "isolation")
    require(capture() == (seed, manifest, report, previous) and len(list(objects.iterdir())) == 6, "closure")
    return dict(schema="hepta.audit.native-successor.v2", commit=COMMIT, parent_inventory=PREVIOUS,
                image=digest(product), manifest=digest(manifest), rebuild=digest(report), rows=result,
                counts=dict(Counter(" ".join(x["command"]) for x in result)), explicit_profiles=True,
                driver=digest(Path(__file__).read_bytes()), host_semantic_lowering=False,
                arbitrary_language_coverage=False, all_products_executed=False)


if __name__ == "__main__":
    os.umask(0o077)
    root, image, folder, objects, pin = sys.argv[1:]
    run_data = run(*(Path(x).resolve() for x in (root, image, folder, objects)), pin)
    output = Path(folder) / "inventory.json"
    with output.open("x") as f:
        json.dump(run_data, f, sort_keys=True, indent=2)
        f.write("\n")
    print(run_data["counts"], digest(output.read_bytes()))
