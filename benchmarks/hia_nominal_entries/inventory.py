"""Repeat all 395 prior products and assemble both additional sources from Git."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


PIN = "d8a85d26b0231fa1acf13e3e53798c2fcdf53d1f"
PARENT = "95b7ca803665a1208080020f2ac631686a0c568c7d468ef5767fb0dcbf46b625"
PROFILES = ("record", "enum")
HERE = Path(__file__).resolve().parent


def digest(x):
    return sha256(x).hexdigest()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def audit(root, evidence, paths):
    def clean():
        require(subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"]).decode().strip() == PIN
                and not subprocess.check_output(["git", "-C", root, "status", "--porcelain"]), "source drift")

    clean()
    sys.path.insert(0, str(root))
    from hepta.hia_program import verify_program
    from hepta.hia_safe_core_elf import _ELF
    prior = HERE.parent / "hia_large_buffer/evidence/inventory.json"
    raw = prior.read_bytes()
    require(digest(raw) == PARENT, "parent inventory")
    previous = json.loads(raw)
    rows = {r["path"]: r for r in previous["rows"]}
    added = {f"examples/hia_bootstrap/{n}_import.hepta": n for n in PROFILES}
    files = sorted(subprocess.check_output(["git", "-C", root, "ls-files", "*.hepta"]).decode().splitlines())
    require(len(files) == 397 and set(rows) | set(added) == set(files), "source inventory")
    captures = {}

    def read(name):
        p = evidence / (name + ".json")
        data = p.read_bytes()
        captures[p] = digest(data)
        return json.loads(data)

    expected = dict(previous["entries"])
    entry, large, wide = read("entries"), read("large"), read("wide")
    prim, borrowed, cases = read("primitive"), read("borrowed"), read("widecheck")
    cold = wide["cold"]
    seed = previous["compiler"]
    require((cases["normal"], cases["trap"]) == (455, 51) and
            captures[evidence / "widecheck.json"] == previous["references"]["widecheck.json"], "oracle")
    executed = {x["path"]: x for x in cases["rows"]}
    require(expected["borrow"] == borrowed["executables"]["hia-import-borrowed-elf"]["sha256"]
            and expected["syntax"] == prim["executables"]["hia-assembly-to-json"]["sha256"]
            and expected["import"] == prim["executables"]["hia-import-primitive-elf"]["sha256"]
            and expected["wide"] == wide["executable"]["sha256"]
            and expected["large"] == large["executable"]["sha256"]
            and all(entry[k]["executable"]["sha256"] == expected[k] for k in ("flat", "elf")), "entries")
    manifests = {k: read(k) for k in PROFILES}
    for k, m in manifests.items():
        require(m["profile"] == k and not m["runtime_python_required"] and not m["production_activated"]
                and m["backend"] == m["images"]["W4"] == wide["images"]["W4"]
                and m["images"]["W2"] == m["images"]["W3"] == m["images"]["W4"], "W4")
        expected[k] = m["executable"]["sha256"]
    for item in (entry["flat"], entry["elf"], large, wide, prim, borrowed, *manifests.values()):
        require(item["cold"] == cold and item.get("compiler", item.get("base_compiler")) == seed, "cold")
    producers = dict(zip(("flat", "elf", "syntax", "import", "borrow", "wide", "large", *PROFILES),
                         paths, strict=True))

    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        for key, path in producers.items():
            image = path.read_bytes()
            require(digest(image) == expected[key], key)
            (work / key).write_bytes(image)
            (work / key).chmod(0o500)

        def call(name, data, *arguments):
            proc = subprocess.run([work / name, *arguments], input=data, cwd=work,
                                  capture_output=True, env={"PATH": "", "LANG": "C"}, timeout=40)
            require(proc.returncode == 0 and not proc.stderr and 0 < len(proc.stdout) <= 1 << 20, name)
            return proc.stdout

        def one(path):
            data = (root / path).read_bytes()
            if path in added:
                k = added[path]
                require(digest(data) == manifests[k]["sources"][k + "_import"], "frontend source")
                out = call("flat", data, "assemble")
                return dict(path=path, source=digest(data), route="new-frontend", artifact=digest(out),
                            bytes=len(out), w4_frontend=manifests[k]["images"][k + "_import"])
            row = rows[path].copy()
            require(row["source"] == digest(data), path)
            method = row["route"]
            if method == "ordinary":
                out = call(row["profile"], data, row["action"])
            elif method in ("new-direct", "new-bootstrap"):
                out = call("flat", data, "assemble")
                if method == "new-bootstrap":
                    require(digest(call("large", data)) == row["fixed_point"], "G4")
            elif method == "large-raw":
                out = call("large", data)
            elif method == "primitive-json":
                out = call("import", data)
            elif method == "primitive-assembly":
                wire = call("syntax", data)
                require(digest(wire) == row["parsed"], "syntax")
                out = call("import", wire)
            elif method == "borrowed":
                out = call("borrow", data)
            elif method == "wide-raw":
                out = call("wide", data)
            elif method == "host-nominal":
                # Route by declared type shape, never by fixture filename.
                types = json.loads(data)["types"]
                if len(types) == 1 and types[0]["kind"] in PROFILES:
                    kind = types[0]["kind"]
                    out = call(kind, data)
                    row["route"] = "raw-" + kind
                    row["previous_reference_core"] = row.pop("core")
                else:
                    program = verify_program(data)
                    require(program.sha256 == row["core"], "host Core")
                    out = call("wide", program.canonical_bytes)
            else:
                raise ValueError(method)
            require((digest(out), len(out)) == (row["artifact"], row["bytes"]), path)
            if method in ("host-nominal", "wide-raw"):
                require(executed[path]["object"] == digest(out) and executed[path]["source"] == digest(data),
                        "execution identity")
            if "public" in row:
                symbols = _ELF(out, 1).symbols(".symtab")
                require(row["public"] == sorted(s["name"] for s in symbols if s["info"] == 18 and s["shndx"]),
                        "exports")
            if "direct_package" in row:
                body = out if method == "large-raw" else call("large", data)
                require(digest(body) == row["direct_package"], "package body")
            return row

        with ThreadPoolExecutor(max_workers=4) as pool:
            result = list(pool.map(one, files))
        for k, path in producers.items():
            require(digest(path.read_bytes()) == digest((work / k).read_bytes()) == expected[k], k)
    clean()
    require(digest(prior.read_bytes()) == PARENT and all(digest(p.read_bytes()) == h for p, h in captures.items()),
            "report drift")
    counts = dict(Counter(r["route"] for r in result))
    require(counts["raw-record"] == counts["new-frontend"] == counts["host-nominal"] == 2
            and counts["raw-enum"] == 1, "counts")
    return dict(schema="hepta.audit.nominal-entry-replay.v1", commit=PIN, cold=cold, compiler=seed,
                parent_inventory=PARENT, entries=expected, counts=counts, rows=result,
                without_host_semantic_lowering=395, single_universal_entry=False, all_products_executed=False,
                driver=digest(Path(__file__).read_bytes()), references={p.name: h for p, h in captures.items()})


if __name__ == "__main__":
    os.umask(0o077)
    root, *paths, output = [Path(x).resolve() for x in sys.argv[1:]]
    result = audit(root, output.parent, paths)
    with output.open("x") as stream:
        json.dump(result, stream, sort_keys=True, indent=2)
        stream.write("\n")
    print(result["counts"], digest(output.read_bytes()))
