"""Verify returned bytes and stack exhaustion with the original isolated native child."""
import json
import os
from pathlib import Path
import runpy
import signal
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
Q = runpy.run_path(str(HERE/"qualify.py"))
require, digest, cli = (Q[k] for k in ("require", "digest", "cli"))


def exercise(q, original, kind, command, work):
    raw, core, _ = original.document(kind)
    cli(command, raw, 2)
    flat = cli(command, b"HBR1"+raw)
    obj = cli(command, b"HBR1"+q.profile_source(raw, "selfhost_elf"))
    images = Q["product"](q, work, kind, flat, obj)
    initial, workspace = original.initial_regions(kind)
    require(initial == b"\xa5"*32 and workspace == b"\x5a"*32, "fixed initial regions")
    normals, deep = original.normal_inputs(kind), original.trap_inputs(kind)
    require(len(set(normals)) == 25 and len(deep) == 1, "input inventory")
    rows = []
    for i, src in enumerate((*normals, *deep)):
        observed = []
        for form, ext in (("flat-x86-64", ".raw"), ("linked-selfhost", ".so")):
            with TemporaryDirectory(dir=work) as tmp:
                image = work/(kind+ext)
                r, out = q.invoke(tmp, kind+"-"+str(i), image, src, image_format=form,
                                  capacity=32, output_initial=initial, workspace_size=32,
                                  workspace_fill=0x5a, observe_trap_writes=True)
                require(r["input_sha256"] == digest(src) and r["artifact_sha256"] == digest(image.read_bytes()),
                        "input binding")
                if i == len(normals):
                    # SIGSEGV is not accepted even though the older unmetered
                    # modular profile used that signal as a separate observation.
                    require(r["status"] == "child_failed" and r["returncode"] == -signal.SIGILL
                            and out == initial, ("deep trap", kind, r))
                    observed.append({"signal":"SIGILL", "output":out.hex()})
                else:
                    code, expected, scratch = original.oracle(kind, src)
                    require(r["status"] == "returned" and r["abi_status"] == 0
                            and r["source_unchanged"] and r["forbidden_compiler_modules_loaded"] == []
                            and r["core_u32"] == code and out == expected, ("result", kind, i, r))
                    w = b"".join(r["workspace_header"][str(j)].to_bytes(8,"little") for j in range(0,32,8))
                    require(w == scratch and r["limits"]["stack_bytes"] == 8 << 20, ("workspace", kind, i))
                    observed.append(dict(code=code, output=out.hex(), workspace=w.hex()))
                (work/(kind+"-"+str(i)+ext+".json")).write_text(json.dumps(r, sort_keys=True)+"\n")
        require(observed[0] == observed[1], "flat and linked results")
        rows.append(dict(input=src.hex(), **observed[0]))
    return dict(source=digest(raw), products=images, results=rows)


def main(root, command, work):
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use -IB")
    require(root.is_absolute() and work.is_absolute() and root not in work.resolve().parents,
            "separate private output")
    require(digest(command.read_bytes()) == Q["IMAGES"]["bounded"], "bounded compiler")
    os.umask(0o077)
    work.mkdir(mode=0o700)
    sys.path.insert(0, str(root))
    from tools import qualify_hia_selfhost as q
    from experiments.hia_compiler_owners_modular import recursive_bool_cases as original
    expected = ["8e6bc60c74e663c6193c26e8815a455fecbdcb0a3f9e3488e86563349b13cb3e",
                "fc26a1a7c1759d71305a8a71a9217c4089a4d969e72ed0ef1ec436b494701ed5"]
    require([digest(Path(m.__file__).read_bytes()) for m in (original, original.prior)] == expected,
            "original fixtures and oracles")
    rows = {}
    for kind in original.PROBES:
        rows[kind] = exercise(q, original, kind, command, work)
        print(kind, "25 finite and one metered trap per form", flush=True)
    require(len(rows) == 6 and digest(command.read_bytes()) == Q["IMAGES"]["bounded"], "incomplete probe roster")
    result = dict(compiler=digest(command.read_bytes()), script=digest(Path(__file__).read_bytes()),
                  child=digest(q.CHILD.read_bytes()), oracles=expected, forms=["flat-x86-64","linked-selfhost"],
                  returned=300, trapped=12, cases=rows)
    body = (json.dumps(result, sort_keys=True, separators=(",", ":"))+"\n").encode()
    (work/"behavior.json").write_bytes(body)
    print("BOUNDED_RECURSION_BEHAVIOR_PASS", len(body), digest(body))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
