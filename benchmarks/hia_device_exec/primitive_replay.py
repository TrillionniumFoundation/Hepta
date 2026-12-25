"""Replay every .hepta file, preserving original entry choices and denials."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

PRIOR = Path(__file__).resolve().parents[1] / "hia_context_comparison/evidence"
PIN = "3e18f5b2f34db97c6b832a1e0f9f8cade4a3549c"
ADDED = "examples/hia_bootstrap/primitive_import.hepta"
SOURCES = {
    "shared-raw": "04f7fc156869b8da3cf0bf694ffbcc3bdf75245133735ea61b39f930a9ca1eaf",
    "shared-census": "10e491aefa43dbac6c55dc47efe83b42cd9083c6f788a1492a1ac98a5695fd7f",
    "native-compat": "138a38f8cac97363c9b2c6beab5207255c1258be8c9d0483ba85834340d9589b",
}
FILTERS = {
    "syntax":"ccffbb8013a829b0bfe30b1e4f93c63460248fcc89f6ab228a05b5504b49ae9c",
    "import":"cbc5d8ed3527f2d1d688248ffdb3b4d4c6a69ee8612c5510923cae5928171385",
}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(b):
    return sha256(b).hexdigest()


def replay(repo, flat, elf, syntax, importer):
    def load(name):
        b = (PRIOR/(name+".json")).read_bytes()
        require(digest(b) == SOURCES[name], "reference identity")
        return json.loads(b)

    def git(*args):
        return subprocess.check_output(["git", "-C", repo, *args])

    def clean():
        require(git("rev-parse","HEAD").decode().strip()==PIN and not git("status","--porcelain"), "checkout")

    clean()
    sys.path.insert(0, str(repo))
    from hepta.hia_safe_core_elf import _ELF

    before = load("shared-raw")
    census = load("shared-census")["rows"]
    compat = {r["path"]:r for r in load("native-compat")["rows"]}
    old = {r["path"]:r for r in before["rows"]}
    files = sorted(git("ls-files","*.hepta").decode().splitlines())
    require(len(files)==392 and set(files) == set(old)|{ADDED} and len(old)==391 and
            set(compat) == {p for p,r in old.items() if r["status"]=="rejected"} |
            {p for p,r in census.items() if r["group"]=="new-shared-call"}, "inventory")
    old[ADDED] = {"action":"assemble", "profile":"flat", "status":"emitted"}
    expected = {**FILTERS, **{k:before["entries"][k]["sha256"] for k in ("elf","flat")}}
    paths = {"elf":elf, "flat":flat, "syntax":syntax, "import":importer}
    with TemporaryDirectory() as wd:
        for name, path in paths.items():
            data = path.read_bytes()
            require(digest(data)==expected[name], "filter "+name)
            entry = Path(wd)/name
            entry.write_bytes(data)
            entry.chmod(0o500)

        def run(tool, wire, *args):
            p = subprocess.run([Path(wd)/tool,*args], cwd=wd, env={"PATH":"", "LANG":"C"},
                               input=wire, capture_output=True, timeout=60)
            require((p.returncode==0 and p.stdout and not p.stderr) or
                    (p.returncode in (2,3) and not p.stdout), "invalid process outcome "+tool)
            return p

        def process(path):
            wire = (repo/path).read_bytes()
            src = digest(wire)
            ref = old[path]
            if path != ADDED:
                require(src == ref["input_sha256"], path+" changed")
            direct = run(ref["profile"], wire, ref["action"])
            row = dict(path=path, input=src, original_profile=ref["profile"], direct_exit=direct.returncode)
            if ref["status"]=="emitted":
                require(direct.returncode==0, "regressed "+path)
                raw = digest(direct.stdout)
                if path != ADDED:
                    require(raw==ref["sha256"], "emission drift "+path)
                else:
                    require(importer.read_bytes().endswith(direct.stdout +
                            run("flat",(repo/"examples/hia_bootstrap/selfhost.hepta").read_bytes(),
                                "assemble").stdout), "new importer not in actual entry")
                row.update(group="new-source" if path==ADDED else "direct", artifact=raw, size=len(direct.stdout))
            else:
                require(direct.returncode==ref["exit"] and json.loads(direct.stderr)==ref["diagnostic"],
                        "changed refusal "+path)
                row.update(group="refused")
            if path not in compat:
                return row
            info = compat[path]
            if ref["action"]=="assemble":
                parsed = run("syntax",wire)
                row["syntax_exit"] = parsed.returncode
                if parsed.returncode:
                    require(info["status"]=="separate-modules", "parse "+path)
                    row["remaining"] = info["status"]
                    return row
                wire = parsed.stdout
                row["parsed"] = digest(wire)
            result = run("import",wire)
            row["import_exit"] = result.returncode
            if result.returncode:
                require(row["group"]=="refused" and (info.get("nominal") or
                        info["status"] in ("no-public-scalar","separate-modules")
                        or path.endswith("/legacy_core.core.hepta")), "unexplained refusal "+path)
                row["remaining"] = "nominal" if info.get("nominal") else (
                    "legacy-bound" if path.endswith("/legacy_core.core.hepta") else info["status"])
                return row
            raw = digest(result.stdout)
            require(census[path]["sha256"]==raw and not info.get("nominal"), "object identity "+path)
            symbols = _ELF(result.stdout,1).symbols(".symtab")
            exports = sorted(s["name"] for s in symbols if s["info"]==18 and s["shndx"])
            require(exports==info["api"], "public ABI "+path)
            deps = sorted(s["name"] for s in symbols if s["name"] and not s["shndx"])
            if direct.returncode:
                require(info["status"]=="native-reproduced" and raw==info["emitted"], "historical parity")
                row.update(group="native-import", artifact=raw, size=len(result.stdout))
            else:
                require(result.stdout == direct.stdout, "direct and import drift")
            row.update(exports=exports, undefined=deps, import_matches_old_object=True)
            return row

        with ThreadPoolExecutor(max_workers=4) as executor:
            rows = list(executor.map(process,files))
        for n, path in paths.items():
            require(digest(path.read_bytes())==expected[n]==digest((Path(wd)/n).read_bytes()), "artifact drift")
    clean()
    counts = dict(Counter(r["group"] for r in rows))
    require(counts=={"direct":353, "native-import":24, "refused":14, "new-source":1}, counts)
    return {"commit":PIN, "driver":digest(Path(__file__).read_bytes()), "references":SOURCES,
            "entries":expected, "counts":counts, "remaining":dict(Counter(
                r["remaining"] for r in rows if "remaining" in r)),
            "import_same_bytes":sum(r.get("import_matches_old_object",False) for r in rows),
            "executed_generated_programs":False, "rows":rows}


if __name__=="__main__":
    result = replay(*(Path(p).resolve() for p in sys.argv[1:-1]))
    Path(sys.argv[-1]).write_text(json.dumps(result, indent=2, sort_keys=True)+"\n")
    print(result["counts"],result["remaining"],result["import_same_bytes"])
