"""Offline supplemental proof for the two public Linux weighted entry points."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import struct
import sys
from zipfile import ZipFile

import cvc5
import elftools
from elftools.elf.elffile import ELFFile
import z3 as z

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "six-qual"
QUALIFY = "a88e72cee1c6e0a32947544a75ea8ff1913f5e101e0dc9415c0101e3c1a2db86"
RECEIPT = "e58c21f868e8eb0c5d6955b649ce45f51bb80fb67cd0cdbc95ff918f96b6c0c8"
X86, ARM = "x86_64-unknown-linux-gnu", "aarch64-unknown-linux-gnu"


def digest(data):
    return sha256(data).hexdigest()


def check(ok, name):
    if not ok:
        raise ValueError(name)


def query(term, expected, name, folder):
    q = z.SolverFor("QF_BV", ctx=term.ctx)
    q.add(term)
    smt = "(set-logic QF_BV)\n" + q.sexpr() + "\n(check-sat)\n"
    q.set(timeout=60000)
    check(str(q.check()) == expected, "Z3 " + name)
    c = cvc5.Solver()
    c.setOption("tlimit-per", "60000")
    p = cvc5.InputParser(c)
    p.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6, smt, "weighted")
    names = []
    while True:
        cmd = p.nextCommand()
        if cmd.isNull():
            break
        op = cmd.getCommandName()
        check(op in ("set-logic", "declare-fun", "assert", "check-sat")
              and "check-sat" not in names, "SMT command")
        names.append(op)
        if op != "check-sat":
            check(not cmd.invoke(c, p.getSymbolManager()), "SMT parser")
    check(names[0] == "set-logic" and names[-2:] == ["assert", "check-sat"]
          and names.count("assert") == 1 and str(c.checkSat()) == expected, "cvc5 " + name)
    if folder:
        (folder / (name + ".smt2")).write_bytes(smt.encode())
    return dict(z3=expected, cvc5=expected, smt2_sha256=digest(smt.encode()))


def bind(raw, x86):
    """Recompute text relocation and symbol boundaries without loading ELF."""
    from machine import ABORT, BASE
    from tools.hia_portable_scalar_emulation import _linux_image
    e = ELFFile(BytesIO(raw))
    arch = "EM_X86_64" if x86 else "EM_AARCH64"
    check(e.elfclass == 64 and e.little_endian and e["e_type"] == "ET_REL"
          and e["e_machine"] == arch and not e.num_segments(), "ELF target")
    check([s.name for s in e.iter_sections()] == ["", ".text", ".rela.text", ".symtab",
          ".strtab", ".shstrtab", ".note.GNU-stack"], "section inventory")
    section, rels, table = [e.get_section(i) for i in (1, 2, 3)]
    check(section["sh_flags"] == 6 and section["sh_type"] == "SHT_PROGBITS"
          and [s.name for s in e.iter_sections() if s["sh_flags"] & 2] == [".text"]
          and e.get_section(6)["sh_flags"] == 0, "section flags")
    text = section.data()
    body = "__hia_native_fn_0" if x86 else "__hia_aarch64_fn_0"
    symbols = list(table.iter_symbols())
    check([s.name for s in symbols if s.name] == ([] if x86 else ["$x"])
          + [body, "weighted", "abort"], "symbols")
    entry = symbols[-2]["st_value"]
    check([(s["st_shndx"],s["st_value"],s["st_size"],s["st_info"]["bind"],
            s["st_info"]["type"],s["st_other"]["visibility"]) for s in symbols[-3:]] == [
            (1,0,entry,"STB_LOCAL","STT_FUNC","STV_HIDDEN"),
            (1,entry,len(text)-entry,"STB_GLOBAL","STT_FUNC","STV_DEFAULT"),
            ("SHN_UNDEF",0,0,"STB_GLOBAL","STT_NOTYPE","STV_DEFAULT")], "partition")
    check(rels.is_RELA() and rels["sh_link"] == 3 and rels["sh_info"] == 1
          and rels.num_relocations() == 2, "RELA inventory")
    image = bytearray(text)
    calls = {}
    for rel, expected in zip(rels.iter_relocations(), ("abort", body)):
        name = symbols[rel["r_info_sym"]].name
        at = rel["r_offset"]
        pc = at - 1 if x86 else at
        check(name == expected and (0 <= pc < entry if name == "abort" else entry <= pc < len(text)),
              "relocation destination")
        target = ABORT if name == "abort" else BASE
        delta = target - (BASE + at) + rel["r_addend"]
        check((rel["r_info_type"], rel["r_addend"]) == ((4, -4) if x86 else (283, 0)),
              "relocation kind or addend")
        if x86:
            check(image[pc:pc+5] == b"\xe8" + bytes(4), "PLT32 placeholder")
            struct.pack_into("<i", image, at, delta)
        else:
            check(image[at:at+4] == b"\0\0\0\x94" and at % 4 == delta % 4 == 0
                  and -(1 << 27) <= delta < 1 << 27, "CALL26 placeholder")
            struct.pack_into("<I", image, at, 0x94000000 | ((delta // 4) & 0x3ffffff))
        calls[pc] = "abort" if name == "abort" else 0
    check(_linux_image(raw, "weighted", x86) == (bytes(image), entry), "project resolver")
    return bytes(image), entry, calls, text, rels["sh_offset"]


def static_check(code, entry, calls, x86):
    from machine import ABORT, BASE
    check(entry in code and 0 in code, "entry boundaries")
    check({pc: a[0] for pc,(op,a,_) in code.items() if op == "call"}
          == {pc: ABORT - BASE if target == "abort" else 0 for pc,target in calls.items()},
          "decoded targets")
    check([a[0] for op,a,_ in code.values() if op == "jmp"] == ([87] if x86 else [88]),
          "body branch")
    trap, = [pc for pc,t in calls.items() if t == "abort"]
    dead = {pc for pc in code if trap <= pc < entry}
    check([code[p][0] for p in sorted(dead)] == (["call","ud2"] if x86 else ["call","mov","brk"]),
          "unreachable sequence")
    return sorted(dead)


def qualify(t, fn, x86, image, entry, calls, folder):
    from machine import analyze, decode
    from hepta.hia_safe_core_x64 import Executor
    code = decode(image, x86)
    dead = static_check(code, entry, calls, x86)
    reference = t.reference(fn, {"entry":fn["blocks"][0]}, None)
    check(len(reference) == 1 and reference[0]["kind"] == "return"
          and z.is_true(reference[0]["path"]), "Core termination")
    ref = reference[0]["value"]
    x, gain, bias, charge = t.words
    eqn = x * gain + bias - charge
    domain, bad, inventory = analyze(t, x86, code, entry, ref)
    home = -56 if x86 else -64
    depth = 216 if x86 else 224
    check(inventory["unreachable"] == dead and inventory["active_stack_bytes"] == depth,
          "trace coverage")
    check(inventory["initial_stack_probes"] == ([(201,-56),(11,-216)] if x86
          else [(240,-64),(12,-224)]), "unexpected uninitialized read")
    check(inventory["caller_frame_transfers"] == [("R",n) for n in range(home,home+32,8)]
          + [("W",home+40)], "private-frame contract")
    results, controls = {}, {}
    arch = "x86" if x86 else "arm"
    def expect(key, term, outcome="unsat", *, control=False):
        target = controls if control else results
        target[key] = query(term, outcome, arch + "_" + key, folder)

    expect("contract_nonempty", domain, "sat")
    expect("core_formula_mismatch", ref != eqn)
    for key in ("stack", "alignment", "params", "control", "preserved", "result"):
        expect("violation_" + key, z.And(domain, bad[key]))

    if x86:
        # A second machine model from Hepta, using its own initial GPRs,
        # memory semantics, call-frame tracking and stack fault computation.
        m = Executor(t, dict(text=image,entry=entry,calls=calls), t.words, None,
                     acyclic_scalar_calls=True)
        observed = m.run()
        check(len(observed) == 1 and observed[0]["kind"] == "return"
              and z.eq(observed[0]["memory"], t.memory)
              and -m.minimum_stack_offset == depth and m.steps == inventory["visited"],
              "project machine outcomes")
        guard = z.And(z.UGE(m.sp, depth), z.UGE(m.sp + 8, m.sp), m.sp & 15 == 8)
        expect("project_contract_nonempty", guard, "sat")
        problem = z.Or(z.Not(observed[0]["path"]),observed[0]["value"] != ref,*m.abi_faults,*m.faults)
        expect("project_machine_violation", z.And(guard, problem))

    # Mutations are local changes to data passed to the static analysis only.
    # They bypass the positive pin explicitly to exercise the semantic checks.
    witness = z.And(x == 0, gain == 0, bias == 0, charge == 1)
    def mutate(at, old, new):
        original, altered = bytes.fromhex(old), bytes.fromhex(new)
        check(len(original) == len(altered) and image[at:at+len(original)] == original, "control site")
        return decode(image[:at] + altered + image[at+len(original):], x86)

    def sat_control(key, predicate, concrete=False):
        expr = z.And(domain, predicate, witness) if concrete else z.And(domain, predicate)
        expect(key, expr, "sat", control=True)

    sat_control("less_stack_by_16", bad["short_stack"])
    mutations = {
        "below_sp_store": ("stack", (33,"488985f0ffffff","48898568ffffff") if x86 else (28,"b04300d1","b0a302d1")),
        "wrong_arg4": ("params", (239,"4889c8","4889d0") if x86 else (280,"e90303aa","e90302aa")),
        "sub_to_add": ("result", (150,"4829c8","4801c8") if x86 else (172,"29010aeb","29010aab")),
        "clobber_saved_gpr": ("preserved", (239,"4889c8","4889cb") if x86 else (280,"e90303aa","f30303aa")),
        "bad_outer_ret": ("control", (275,"c9","c3") if x86 else (332,"c0035fd6","a0035fd6")),
    }
    for key, (reason, edit) in mutations.items():
        changed = mutate(*edit)
        mutated_domain, failed, _ = analyze(t, x86, changed, entry, ref)
        check(z.eq(domain, mutated_domain), "control preconditions")
        sat_control(key, failed[reason], concrete=True)
    branch = (82,"e900000000","e960000000") if x86 else (84,"01000014","21000014")
    try:
        analyze(t, x86, mutate(*branch), entry, ref)
    except ValueError as exc:
        check(str(exc) == "reachable abort", "unexpected branch control")
        controls["retarget_body_branch"] = "reachable abort"
    else:
        raise ValueError("accepted abort path")
    condition = ((268,"488b85f8ffffff","0f850100000090") if x86
                 else (84,"01000014","20000054"))
    try:
        analyze(t, x86, mutate(*condition), entry, ref)
    except ValueError as exc:
        expected = ("unsupported reachable operation: jcc" if x86
                    else "E_HIA_ARM64_OBJECT_PROFILE: unmodeled A64 instruction at byte offset 0")
        check(str(exc) == expected, "unexpected conditional control")
        controls["introduce_conditional_branch"] = "outside closed profile"
    else:
        raise ValueError("accepted conditional branch")
    return dict(trace=inventory, obligations=results, controls=controls)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkout", required=True, type=Path)
    ap.add_argument("--smt-dir", type=Path, help="optional fresh directory for SMT-LIB queries")
    args = ap.parse_args()
    check(__debug__ and sys.flags.isolated and sys.dont_write_bytecode, "use -I -B, no -O")
    check(digest((PRIOR / "qualify.py").read_bytes()) == QUALIFY
          and digest((PRIOR / "observed.json").read_bytes()) == RECEIPT, "six-qual inputs")
    q = runpy.run_path(str(PRIOR / "qualify.py"))
    root = args.checkout.resolve()
    files, verify = q["guard"](root)
    sys.path.insert(0, str(HERE))
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_safe_core import _Theory
    if args.smt_dir:
        args.smt_dir.mkdir(exist_ok=False)
    prior = json.loads((PRIOR / "observed.json").read_bytes())
    material = {}
    for count, label in ((6, "six"), (7, "seven")):
        raw = (PRIOR / ("weighted-" + label + ".zip")).read_bytes()
        check(digest(raw) == q["ARCHIVES"][count], "archive identity")
        with ZipFile(BytesIO(raw)) as bundle:
            check(len(set(bundle.namelist())) == len(bundle.namelist()) == count + 3, "archive inventory")
            for key in ("source.hepta", "program.core.hepta", X86+".o", ARM+".o"):
                data = bundle.read(key)
                check(data == material.setdefault(key, data), "different objects across bundles")
    source, core = material["source.hepta"], material["program.core.hepta"]
    check(digest(source) == q["SOURCE"] and digest(core) == q["CORE"]
          and source == (root / "examples/hia_program/portable_weighted.hepta").read_bytes()
          and assemble_program(source).canonical_bytes == core, "source and Core")
    fn, = json.loads(core)["functions"]
    check(fn["name"] == "weighted" and [p["name"] for p in fn["params"]] == ["x","gain","bias","charge"]
          and all(p["type"] == "u64" for p in fn["params"]) and not fn["effects"]
          and fn["returns"] == ["u64"] and len(fn["blocks"]) == 1, "Core profile")
    report = dict(schema="weighted-linux-entry.v1", hepta=q["HEAD"], tree=q["TREE"],
                  checked_files=len(files), source_sha256=digest(source), core_sha256=digest(core),
                  six_qual_sha256=RECEIPT, archives=q["ARCHIVES"], object_execution=False,
                  final_linked_image=False, solvers=dict(z3=z.get_version_string(), cvc5=cvc5.__version__),
                  pyelftools=elftools.__version__, checker_sha256={p:digest((HERE/p).read_bytes())
                    for p in ("machine.py","prove.py")}, targets={})
    for target in (X86, ARM):
        raw, row = material[target+".o"], prior["matrix"][target]
        x86 = target == X86
        image, entry, calls, text, rela = bind(raw, x86)
        check((entry, digest(raw), digest(text), digest(image)) ==
              (row["entry"],row["sha256"],row["text_sha256"],row["resolved_sha256"]),
              "resolved identity")
        t = _Theory(z, 180000)
        t.arguments(fn)
        result = qualify(t, fn, x86, image, entry, calls, args.smt_dir)
        wrong = bytearray(raw)
        wrong[rela+16] ^= 1
        try:
            bind(bytes(wrong), x86)
        except ValueError as exc:
            check(str(exc) == "relocation kind or addend", "wrong addend control")
            result["controls"]["changed_rela_addend"] = "rejected"
        else:
            raise ValueError("accepted different relocation")
        result.update(abi="SysV AMD64" if x86 else "AAPCS64", entry=entry, text_bytes=len(text),
                      text_sha256=digest(text), resolved_sha256=digest(image), object_sha256=digest(raw),
                      calls=[dict(offset=offset,target=target_pc) for offset,target_pc in calls.items()])
        report["targets"][target] = result
    check(verify() == files, "checkout changed")
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
