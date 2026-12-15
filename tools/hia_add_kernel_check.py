"""Independent closed-template decoder and SMT step checks for add_bytes.

The accepted language is finite. Manual byte/symbolic-step correspondence,
the admitted Core semantics, loader, caller's memory contract and Z3 remain
assumptions. This is not a general machine instruction theorem prover.
"""
import ctypes as c
import ctypes.util
from hashlib import sha256

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_safe_core_leaf_elf import _bind_zero_import_scalar_artifact

EXPECTED = "0a3461c219621aa11e411c11e27674efaa5250bbdcbc3224778e7db97c589fdd"
LAYOUT = "hia.experimental.closed-add.u8.sysv.v1"


def decode(text, choice):
    """Check every instruction, destination and end offset; no extra bytes."""
    offset = 0
    edges = []

    def step(pattern):
        nonlocal offset
        code = bytes.fromhex(pattern)
        if text[offset:offset + len(code)] != code:
            raise ValueError(f"unexpected instruction at {offset}")
        offset += len(code)

    def branch(opcode, target, width=1):
        nonlocal offset
        start = offset
        step(opcode)
        disp = text[offset:offset + width]
        offset += width
        if len(disp) != width or offset + int.from_bytes(disp, "little", signed=True) != target:
            raise ValueError(f"unexpected transfer at {start}")
        edges.append([start, target])

    if choice not in ("call", "inline", "sse2", "avx2", "avx2x4", "overlap"):
        raise ValueError("unknown kernel")
    step("31c0")  # index zero
    if choice == "overlap":
        step("4883f920")
        branch("72", 63)
        step("4c8d49e0 4c39c8")
        branch("73", 38)
        step("c5fe6f0407 c5fdfc0406 c5fe7f0402 4883c020")
        branch("eb", 12)
        step("4c89c8 c5fe6f0407 c5fdfc0406 c5fe7f0402 4889c8 c5f877 c3")
        step("4883f910")
        branch("72", 115)
        step("f30f6f0407 f30f6f0c06 660ffcc1 f30f7f0402 488d41f0")
        step("f30f6f0407 f30f6f0c06 660ffcc1 f30f7f0402 4889c8 c3")
        step("4883f908")
        branch("72", 167)
        step("f30f7e0407 f30f7e0c06 660ffcc1 660fd60402 488d41f8")
        step("f30f7e0407 f30f7e0c06 660ffcc1 660fd60402 4889c8 c3")
    if choice == "avx2x4":
        step("4989c9 4929c1 4981f980000000")
        branch("72", 94)
        step("c5fe6f0407 c5fe6f4c0720 c5fe6f540740 c5fe6f5c0760")
        step("c5fdfc0406 c5f5fc4c0620 c5edfc540640 c5e5fc5c0660")
        step("c5fe7f0402 c5fe7f4c0220 c5fe7f540240 c5fe7f5c0260")
        step("480580000000")
        branch("eb", 2)
    wide = offset
    if choice in ("avx2", "avx2x4"):
        step("4989c9 4929c1 4983f920")
        branch("72", wide + 33)
        step("c5fe6f0407 c5fdfc0406 c5fe7f0402")
        step("4883c020")
        branch("eb", wide)
        step("c5f877")
    vector = offset
    if choice in ("sse2", "avx2", "avx2x4"):
        step("4989c9 4929c1 4983f910")  # n-index < 16
        branch("72", vector + 37)
        step("f30f6f0407 f30f6f0c06 660ffcc1 f30f7f0402")
        step("4883c010")
        branch("eb", vector)
    tail = offset
    step("4839c8")
    branch("73", {"call": 33, "inline": 24, "sse2": 61, "avx2": 97, "avx2x4": 189, "overlap": 189}[choice])
    step("448a0407")
    if choice == "call":
        step("4883ec08")
        branch("e8", 34, 4)
        step("4883c408")
    else:
        step("44020406")
    step("44880402 48ffc0")
    branch("eb", tail)
    step("c3")
    if choice == "call":
        step("44020406 c3")
    if offset != len(text):
        raise ValueError("extra body bytes")
    return edges


def obligations(choice):
    # Mathematical integers model addresses and progress under the checked
    # non-wrap precondition. k is an arbitrary active lane; p is any of
    # the three base addresses. Input spans may coincide. Separation of
    # output, caller stack and read-only spans is a caller precondition.
    env = """
(declare-const n Int) (declare-const i Int) (declare-const k Int)
(declare-const p Int) (declare-const q Int)
(assert (and (<= 0 i) (<= i n) (< n 18446744073709551616)
             (<= 0 p) (<= (+ p n) 18446744073709551616)
             (<= 0 q) (<= (+ q n) 18446744073709551616)))
"""
    yield "exit", env, "(and (>= i n) (not (= i n)))"
    widths = {"overlap": [1, 8, 16, 32], "avx2x4": [1, 16, 32, 128],
              "avx2": [1, 16, 32], "sse2": [1, 16]}.get(choice, [1])
    for w in widths:
        active = f"(and (<= {w} (- n i)) (<= 0 k) (< k {w}))"
        prop = f"""(and (<= (+ i {w}) n) (< (- n (+ i {w})) (- n i))
            (<= i (+ i k)) (< (+ i k) n)
            (< (+ p i k) 18446744073709551616) (< (+ p i k) (+ p n)))"""
        yield f"bounds-progress-{w}", env, f"(and {active} (not {prop}))"
        yield f"noninterference-{w}", env, f"""(and {active}
          (or (<= (+ p n) q) (<= (+ q n) p))
          (<= q (+ p i k)) (< (+ p i k) (+ q n)))"""
        # Prefix invariant for an arbitrary destination index j. A step
        # writes exactly [i,i+w); all earlier results are preserved.
        yield f"prefix-step-{w}", env + "(declare-const j Int)", f"""(and {active}
          (<= 0 j) (< j (+ i {w}))
          (not (or (< j i) (and (<= i j) (< (- j i) {w})))))"""
        # Track an arbitrary byte j of the destination. Previous prefix bytes
        # have their mathematical value and the suffix still has its initial
        # value. A step writes the lane sum exactly on the current subrange.
        # Input stability is supplied by noninterference and the caller.
        memory = env + """
(declare-const j Int)
(declare-const left (Array Int (_ BitVec 8)))
(declare-const right (Array Int (_ BitVec 8)))
(declare-const before (Array Int (_ BitVec 8)))
(declare-const current (Array Int (_ BitVec 8)))
(define-fun sum8 ((at Int)) (_ BitVec 8)
  ((_ extract 7 0) (bvadd ((_ zero_extend 8) (select left at))
                           ((_ zero_extend 8) (select right at)))))
(assert (and (<= 0 j) (< j n)))
(assert (= (select current j) (ite (< j i) (sum8 j) (select before j))))
"""
        yield f"memory-step-{w}", memory, f"""(and (<= {w} (- n i))
          (not (= (ite (and (<= i j) (< j (+ i {w})))
                       (bvadd (select left j) (select right j)) (select current j))
                  (ite (< j (+ i {w})) (sum8 j) (select before j)))))"""
        if choice == "overlap" and w > 1:
            # For any legal tail index the final store supplies its sum, or
            # its earlier sum survives. Repeated stores read stable inputs.
            yield f"overlap-result-{w}", memory, f"""(and (<= {w} n)
              (<= (- n {w}) i)
              (not (= (ite (<= (- n {w}) j)
                           (bvadd (select left j) (select right j)) (select current j))
                      (sum8 j))))"""
            yield f"overlap-address-{w}", env, f"""(and (<= {w} n) (<= 0 k) (< k {w})
              (not (and (<= 0 (- n {w})) (< (+ (- n {w}) k) n)
                        (< (+ p (- n {w}) k) 18446744073709551616))))"""
            if w < 32:
                yield f"overlap-head-{w}", env, f"""(and (<= {w} n) (< n {2*w})
                    (> (- n {w}) {w}))"""
            else:
                yield "overlap-loop", env, """(and (<= 32 n) (< i (- n 32))
                    (not (and (<= (+ i 32) n) (> (+ i 32) i))))"""
        yield f"frame-{w}", env + "(declare-const j Int)", f"""(and
            (<= {w} (- n i)) (or (< j 0) (>= j n))
            (<= i j) (< j (+ i {w})))"""
    if choice == "avx2x4":
        yield "exact-four-vectors", env, """(and (<= 0 k) (< k 128)
          (not (and (<= 0 (div k 32)) (< (div k 32) 4)
                    (<= 0 (mod k 32)) (< (mod k 32) 32)
                    (= (+ (* 32 (div k 32)) (mod k 32)) k))))"""
    # Unsigned register subtraction and comparison match the mathematical
    # guard under i <= n. Each accepted step fits the 64-bit index register.
    for w in widths:
        yield f"register-step-{w}", """
(declare-const count (_ BitVec 64)) (declare-const index (_ BitVec 64))
(assert (bvule index count))
""", f"""(and (bvuge (bvsub count index) (_ bv{w} 64))
          (not (and (bvugt (bvadd index (_ bv{w} 64)) index)
                    (bvule (bvadd index (_ bv{w} 64)) count))))"""
    yield "wrap-byte", "(declare-const a (_ BitVec 8)) (declare-const b (_ BitVec 8))", """
       (not (= (bvadd a b) ((_ extract 7 0)
          (bvadd ((_ zero_extend 8) a) ((_ zero_extend 8) b)))))"""
    if choice == "call":
        yield "stack-alignment-and-return", "(declare-const sp Int)", """(and
          (<= 16 sp) (= (mod sp 16) 8)
          (not (and (= (mod (- sp 8) 16) 0)
              (<= 0 (- sp 16)) (= (+ (- sp 16) 8 8) sp))))"""


def solve(choice):
    return discharge(obligations(choice))


def discharge(queries):
    path = ctypes.util.find_library("z3")
    if not path:
        raise RuntimeError("system libz3 required for the experimental checker")
    z = c.CDLL(path)
    ptr = c.c_void_p
    z.Z3_mk_config.restype = z.Z3_mk_context.restype = ptr
    z.Z3_mk_context.argtypes = z.Z3_del_config.argtypes = z.Z3_del_context.argtypes = [ptr]
    z.Z3_eval_smtlib2_string.argtypes = [ptr, c.c_char_p]
    z.Z3_eval_smtlib2_string.restype = z.Z3_get_full_version.restype = c.c_char_p
    results = {}
    for label, env, bad in queries:
        cfg = z.Z3_mk_config()
        ctx = z.Z3_mk_context(cfg)
        z.Z3_del_config(cfg)
        try:
            query = f"(set-option :timeout 5000)\n{env}\n(assert {bad})\n(check-sat)\n".encode()
            answer = z.Z3_eval_smtlib2_string(ctx, query).decode().strip()
            if answer != "unsat":
                raise ValueError((label, answer))
            results[label] = {"query_sha256": sha256(query).hexdigest(), "result": answer}
        finally:
            z.Z3_del_context(ctx)
    return z.Z3_get_full_version().decode(), results


def check(source, obj, image, choice):
    if assemble_program(source).sha256 != EXPECTED:
        raise ValueError("unrecognized Core")
    bound = _bind_zero_import_scalar_artifact(obj, image, "add_bytes", layout=LAYOUT)
    edges = decode(bound["text"], choice)
    version, proof = solve(choice)
    return {"core": EXPECTED, "choice": choice, "binding": bound["binding"],
            "size": len(bound["text"]), "edges": edges, "solver": version,
            "step_checks": proof, "production_authority": False,
            "assumptions": ["manual instruction model and Core correspondence",
                            "SysV caller and loader, three equal length valid spans",
                            "disjoint writable span and stack, two stable inputs",
                            "SSE2 and (when selected) AVX2 processor, OS and lane semantics, no concurrent mutation, Z3"]}
