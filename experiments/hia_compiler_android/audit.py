"""Offline audit of retained compiler, Android readback and successor records."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pins import AGENT, MUTATION, PINS

PIN = "23e4b1893ed6591ec8092ce323c302327b78c8d49916e2359ccd6c11935c485c"
BASELINE = "2ba4b4d6367cf09e9c3a6cf77413849089ffed7ff81553e031221339c51cf6cb"
COMMIT = "c462f377d6c8da77b61e2f1ede73a70ddd1b59a4"
SRC = "examples/hia_bootstrap/"
INVENTORY = {
    "assembly": (21, 421, 1229, 174460, 133),
    "compiler": (126, 1520, 8057, 822612, 1948),
    "dispatch": (7, 111, 674, 57364, 117),
    "frame": (3, 96, 416, 48500, 30),
    "json": (40, 600, 2714, 306692, 464),
    "packer": (4, 30, 739, 50456, 223),
}
PARTS = ("agent_stdio_dispatch", "core_json_frontend", "assembly_v2_frontend", "selfhost")


def pin(data):
    return sha256(data).hexdigest()


def need(ok, why):
    if not ok:
        raise ValueError("cross-compiler evidence mismatch: "+why)


def inputs(d, root):
    need(d["schema"] == "hepta.hia.cross-compiler.android-arm64-to-linux-x86-64.v1" and
         d["commit"] == COMMIT and d["tree"] == "ac3e528a5cfebde9734bcad321f4b5207418461d" and
         d["replay_verified"] is True, "source or replay")
    earlier = (HERE.parent/"hia_v9_arm64/results.json").read_bytes()
    need(pin(earlier) == BASELINE == d["reference"], "prior result")
    prior = json.loads(earlier)
    need(d["tools"] == prior["tools"], "pinned tools")
    for k in ("partition.hepta", "records.json"):
        need(pin((HERE.parent/"hia_native_partition"/k).read_bytes()) == prior["sources"][k], k)
    for k in ("observer.c", "mobile.py", "pins.py", "produce.py", "routes.py", "run.py"):
        need(pin((HERE/k).read_bytes()) == d["sources"][k], k)
    if root:
        for key, digest in {**prior["sources"], **d["sources"]}.items():
            if "/" in key:
                path = (root / key).resolve(strict=True)
                need(path.is_relative_to(root) and pin(path.read_bytes()) == digest, "historical "+key)
    return prior


def build(d):
    b = d["build"]
    need(len(b["commands"]) == 13 and [cmd[0] for cmd in b["commands"]] == ["clang"]+["clang", "linker"]*6,
         "observer assembly, C and linker commands")
    order = ("compiler", "frame", "packer", "dispatch", "json", "assembly")
    names = ("selfhost", "agent_rebuild", "agent_stdio_packer", *PARTS[:3])
    for i, (k, name) in enumerate(zip(order, names)):
        row = b["programs"][k]
        src = ("experiments/hia_agent_rebuild/" if k == "frame" else SRC)+name+".hepta"
        v9 = k in ("compiler", "assembly")
        profile = ("hepta.hia.program.direct-aarch64-borrowed-v9.v1" if v9 else
                   "hepta.hia.program.direct-linux-aarch64-borrowed-bytes-main-reference.v1")
        need(row["profile"] == profile and
             row["target"] == ("aarch64-linux-android" if v9 else "aarch64-unknown-linux-gnu"), "profile "+k)
        need(row["source_sha256"] == d["sources"][src] and row["elf_sha256"] == b["files"][k+".elf"]
             and row["object_sha256"] == b["files"][k+".o"] and
             row["exports"] == (["f0", "f20", "f26"] if k == "json" else ["f0"]) and
             set(row["imports"]) <= {"memset", "abort"}, "HIA source and public ABI "+k)
        need((row["functions"], row["blocks"], row["operations"], row["text_bytes"], row["calls"]) ==
             INVENTORY[k], "HIA compiler inventory "+k)
        need(b["commands"][1+2*i][-4:] == ["-c", "observer.c", "-o", k+"-caller.o"] and
             b["commands"][2+2*i][-5:] == [k+"-caller.o", "start.o", k+".o", "-o", k+".elf"],
             "observer-only compilation "+k)
    need(b["programs"]["compiler"]["core_sha256"] ==
         "9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e", "compiler Core")


def batches(d):
    obs = d["android"]
    need(obs["abi"] == "arm64-v8a" and type(obs["api"]) is int and obs["api"] >= 26 and
         obs["cleanup_confirmed"] is True and obs["pin_rechecked"] is True, "hardware and cleanup")
    sequence = [("frame", 3), ("compiler", 7), ("compiler", 4), ("compiler", 40), ("frame", 4),
                ("frame", 4), ("packer", 4), ("dispatch", 9), ("json", 7), ("assembly", 4),
                ("compiler", 4), ("dispatch", 4), ("dispatch", 2)]
    need([(b["tool"], len(b["rows"])) for b in obs["runs"]] == sequence, "all fresh processes")
    results = {}
    errors = {"short-workspace": 0xfffffffe, "short-output": 0xfffffffe,
              "json-schema": 0xfffffffb, "json-profile": 0xfffffffb, "json-capacity": 0xfffffffd,
              "asm-capacity": 0xfffffffd}
    rejected = {"bad-frame", "bad-record", "bad-packet", "unknown-command", "json-bad", "invalid-utf8",
                "refuse-profile"}
    modes = {"mode-"+k: i for i, k in enumerate(("verify", "compile", "render-assembly",
                                                  "assemble", "check-assembly"), 1)}
    modes.update({"accept-"+k: 1 for k in ("sample", "framer", "partition")})
    compared = []
    for b in obs["runs"]:
        tool = b["tool"]
        program = d["build"]["programs"][tool]
        need(b["loaded_before_sha256"] == b["loaded_after_sha256"] == program["linked_sha256"],
             "mapped text "+tool)
        rows = b["rows"]
        need(b["wire_bytes"] == 4+sum(24+r["input_bytes"] for r in rows) and
             b["stdout_bytes"] == 2*program["text_bytes"]+sum(24+r["output_bytes"] for r in rows),
             "wire extent")
        for r in rows:
            k, n = r["key"], r["output_bytes"]
            need(k not in results and 0 <= r["input_bytes"] <= (1 << 20) and
                 0 <= n <= r["cap"] <= (1 << 20) and 0 <= r["workspace"] <= (1 << 20) and
                 type(r["elapsed_ns"]) is int and 0 < r["elapsed_ns"] <= 20000000000 and
                 type(r["return_u64"]) is int and type(r["output_unchanged"]) is bool, "observation "+k)
            results[k] = r
            if tool in ("compiler", "frame", "packer"):
                compared.append(k)
            status = 0xffffffff if k in rejected or k.startswith("reject-") else errors.get(k, modes.get(k, 0))
            expected_phase = (1 if k in ("verified-v2", "verified-json") else
                              2 if k.startswith("accept-") or k == "refuse-profile" else 0)
            expected_profile = (1 if k == "capabilities-elf" else 2 if k in
                                ("capabilities-exec", "json-framer", "json-partition", "json-capacity",
                                 "accept-framer", "accept-partition", "verified-v2") else 0)
            need(r["phase"] == expected_phase and r["profile"] == expected_profile, "mode "+k)
            need(r["route"] == modes.get(k, 0) and
                 ((status and r["return_u64"] == status and n == 0 and r["output_sha256"] == pin(b""))
                  or (not status and n > 0 and r["return_u64"] == n and not r["output_unchanged"])),
                 "status or bytes "+k)
    need(len(results) == 96 and sum(k.startswith("reject-") for k in results) == 37 and
         (set(errors) | rejected | set(modes)) <= set(results) and compared == d["verification"]["compared"],
         "positive, refusal and route coverage")
    need(results["short-workspace"]["workspace"] == (1 << 20)-1 and
         results["short-output"]["cap"] == 16 and results["asm-capacity"]["workspace"] == 127 and
         results["json-capacity"]["workspace"] == 128 and results["selfhost-restart"]["fill"] == 165 and
         results["bad-record"]["output_unchanged"] is False, "boundaries and partial writes")
    partial = {k for k, r in results.items() if r["return_u64"] > (1 << 20) and not r["output_unchanged"]}
    need(partial == {"bad-record", "json-bad", "json-schema", "json-profile", "json-capacity"},
         "observed output buffers on refusal")
    return results


def chain(d, rows, prior):
    v = d["verification"]
    need(v["target"] == "Linux x86-64" and v["producer"] == "Android arm64-v8a", "cross target")
    for k, digest in PINS.items():
        need(rows[k]["output_sha256"] == digest, "known image "+k)
    need(rows["partition"]["input_sha256"] == prior["sources"]["partition.hepta"], "planner source")
    need(rows["selfhost-restart"]["input_sha256"] == rows["selfhost"]["input_sha256"] and
         rows["edited"]["input_sha256"] != rows["selfhost"]["input_sha256"] and
         rows["json-partition"]["input_sha256"] == rows["json-capacity"]["input_sha256"] and
         rows["json-framer"]["input_sha256"] == rows["json-profile"]["input_sha256"] and
         rows["expand-v2"]["input_sha256"] == rows["asm-capacity"]["input_sha256"],
         "equivalent inputs on repeated calls")
    for k in PARTS:
        need(rows[k]["input_sha256"] == d["sources"][SRC+k+".hepta"] and
             rows[k+".record"]["output_bytes"] == rows[k]["output_bytes"]+8, "Agent component "+k)
    for a, b in (("selfhost-restart", "selfhost"), ("compile-json-sample", "bytesum"),
                 ("compile-json-framer", "frame"), ("compile-json-partition", "partition"),
                 ("compile-expand-v2", "partition"), ("verified-json", "verified-v2")):
        need(rows[a]["output_sha256"] == rows[b]["output_sha256"] and
             rows[a]["output_bytes"] == rows[b]["output_bytes"], "native equivalence "+a)
    for a, b in (("compiler-source", "compiler"), ("packer-source", "packer"), ("flat.request", "flat"),
                 ("elf.request", "elf"), ("exec.request", "exec"),
                 *((k, "compile-"+k) for k in ("json-sample", "json-framer", "json-partition", "expand-v2")),
                 ("compile-json-sample", "accept-sample"), ("compile-json-framer", "accept-framer"),
                 ("compile-expand-v2", "accept-partition"), ("compile-expand-v2", "refuse-profile")):
        need(rows[a]["output_sha256"] == rows[b]["input_sha256"] and
             rows[a]["output_bytes"] == rows[b]["input_bytes"], "producer to consumer "+a)
    image = v["compiler_object"]
    need(image["machine"] == "EM_X86_64" and image["format"] == "ELF64-ET_REL" and
         image["text_bytes"] == 628108 and image["entry_wrapper_bytes"] == 78 and
         image["text_sha256"] == PINS["selfhost"] and image["object_sha256"] == PINS["object"] and
         image["nonexecuting_stack_note"] is True and image["exports"] == ["f0"] and
         image["undefined_symbols"] == image["external_relocations"] == [], "compiler object")
    for key in (*AGENT, "partition"):
        e = v["executables"][key]
        need(e["machine"] == "EM_X86_64" and e["elf_type"] == "ET_EXEC" and
             e["program_headers"] == ["PT_LOAD_RX", "PT_GNU_STACK_RW"] and
             e["sha256"] == PINS[key] and e["bytes"] == rows[key]["output_bytes"] and
             e["interpreter"] is None and e["dynamic_loader"] is False and e["libc"] is False, key)
    need(v["selfhost_chain"] == [PINS["selfhost"]]*3 and v["edited_chain"] == MUTATION and
         v["partition"]["successes"] == 70 and v["partition"]["refused"] == 8 and
         v["partition"]["roster_sha256"] == "db91018733f7bd2dd6b07a5a1c23d7e7e35433e15e1d2afd76fa7f99d977d9b1",
         "three compilers and planner trials")
    expected = dict(AGENT)
    expected.update({k+".record": rows[k+".record"]["output_sha256"] for k in PARTS})
    expected["capabilities.json"] = rows["capabilities-exec"]["output_sha256"]
    need(v["rebuild"] == [expected]*3, "three Agent generations")
    need(len(v["cli"]) == len({tuple(x[:4]) for x in v["cli"]}) == 20 and
         {x[1] for x in v["cli"]} ==
         {"capabilities", "compile", "render-assembly", "assemble", "verify", "check-assembly"} and
         sum(x[4] == 2 for x in v["cli"]) == 5, "x86 CLI coverage")
    diagnostic = (b'{"schema":"hepta.hia.agent-stdio.v1","status":"rejected",'
                  b'"category":"input_or_semantic"}\n')
    for profile, command, src, dst, code, stderr in v["cli"]:
        need(profile in ("flat", "exec", "elf") and (not src or src in rows) and
             code == (0 if dst else 2) and (not dst or dst in rows) and
             stderr == pin(b"" if dst else diagnostic), "native CLI "+command)


def verify(doc, root=None):
    prior = inputs(doc, root)
    build(doc)
    rows = batches(doc)
    chain(doc, rows, prior)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    opts = parser.parse_args()
    raw = (HERE/"results.json").read_bytes()
    need(pin(raw) == PIN, "archived result digest")
    rows = verify(json.loads(raw), opts.root.resolve(strict=True) if opts.root else None)
    print("PASS", len(rows), "Android invocations, Android arm64 producer, Linux x86-64 successors")
