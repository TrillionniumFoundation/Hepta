"""Actual accepted-Core CFG resource states and finite edge correspondence.

This observes the production _BlockCheck and its transfer method. It proves
the observed static capability graph, not loop execution or termination.
"""
from __future__ import annotations
from collections import deque
import json

from tools.hia_capability_trace import (
    ROOT, MODEL, KINDS, OPERATIONS, TRANSITIONS, canonical, identity, require,
    selected_reference_checker, model_sources, cap, guard_proof,
)

PROFILE = "reference-core-cfg-borrow-trace-v1"
CFG_OPERATIONS = OPERATIONS | {"compare.lt"}
MAX_BLOCKS, MAX_OPS, MAX_NAMES, MAX_LIVE = 8, 128, 64, 16


def extending_swaps(remap):
    """Extend the observed finite injection to a total Nat permutation."""
    require(len(set(remap.values())) == len(remap), "edge name map must be injective")
    permutation = dict(remap)
    domain, image = set(remap), set(remap.values())
    for first in sorted(domain - image):
        last, visited = first, set()
        while last in remap:
            require(last not in visited, "finite edge extension path repeated")
            visited.add(last)
            last = remap[last]
        permutation[last] = first
    require(set(permutation) == set(permutation.values()), "edge extension must be a permutation")
    swaps, visited = [], set()
    for first in sorted(permutation):
        if first in visited:
            continue
        cycle, current = [], first
        while current not in visited:
            visited.add(current)
            cycle.append(current)
            current = permutation[current]
        require(current == first, "edge extension cycle differs")
        swaps.extend([[first, other] for other in cycle[1:]])
    def apply(value):
        for left, right in swaps:
            value = right if value == left else left if value == right else value
        return value
    require(all(apply(source) == target for source, target in remap.items()),
            "edge extension does not implement the actual finite map")
    return swaps


def capture(raw):
    core = selected_reference_checker()
    from hepta.hia_opcodes import opcode_spec
    require(type(raw) is bytes and 0 < len(raw) <= 1 << 20, "Core input bound differs")
    checked = core.verify_program(raw)
    require(checked.structured_bytes is None, "primitive Core required")
    document = json.loads(checked.canonical_bytes)
    require(document["schema"] == "hepta.hia.program.v6", "explicit primitive v6 required")
    require(len(document["functions"]) == 1, "one function required")
    fn = document["functions"][0]
    require(2 <= len(fn["blocks"]) <= MAX_BLOCKS, "two to eight explicit CFG blocks required")
    require(all(p["type"] not in KINDS for p in fn["params"])
            and all(t not in KINDS for t in fn["returns"]), "scalar function interface required")
    require(1 <= sum(len(block["ops"]) for block in fn["blocks"]) <= MAX_OPS,
            "instruction bound differs")
    blocks = {block["id"]: block for block in fn["blocks"]}
    require(blocks[fn["entry"]]["params"] == fn["params"], "entry parameter binding differs")
    names, next_name = {}, 0
    for block in fn["blocks"]:
        require(block["term"]["op"] in {"jump", "branch", "ret"}, "normal CFG terminator required")
        declarations = [p["name"] for p in block["params"] if p["type"] in KINDS]
        declarations += [out["name"] for ins in block["ops"] for out in ins["out"] if out["type"] in KINDS]
        require(len(declarations) == len(set(declarations)), "scoped resource declarations must be unique")
        names[block["id"]] = {name: next_name + n for n, name in enumerate(declarations)}
        next_name += len(declarations)
    require(1 <= next_name <= MAX_NAMES, "scoped resource inventory bound differs")

    def snapshot(capabilities, block_id):
        ids = names[block_id]
        result = []
        require(len(capabilities) <= MAX_LIVE, "live capability bound differs")
        for name, capability in reversed(tuple(capabilities.items())):
            require(name in ids and capability.root in ids
                    and (capability.parent is None or capability.parent in ids)
                    and capability.typ in KINDS and capability.external is False and capability.origin is None,
                    "observed capability is outside the local CFG domain")
            result.append({"name": ids[name], "root": ids[capability.root],
                           "parent": None if capability.parent is None else ids[capability.parent],
                           "kind": KINDS[capability.typ], "external": False, "origin": None})
        return result

    interfaces = core._function_interfaces({fn["name"]: fn})
    incoming, first_edges = {fn["entry"]: {}}, {fn["entry"]: None}
    pending, processed = deque([fn["entry"]]), set()
    observed_blocks, observed_edges = [], []
    while pending:
        block_id = pending.popleft()
        if block_id in processed:
            continue
        processed.add(block_id)
        block, ids = blocks[block_id], names[block_id]
        checker = core._BlockCheck(fn, block, incoming[block_id], interfaces, schema=document["schema"])
        states, rows = [snapshot(checker.caps, block_id)], []
        for index, ins in enumerate(block["ops"]):
            require(ins["op"] in CFG_OPERATIONS, "opcode is outside the selected CFG trace")
            spec = opcode_spec(ins["op"], document["schema"])
            require(spec.resource_transition in TRANSITIONS
                    and all(g.split(":")[0] in {"read", "write", "free", "end_local_loan"}
                            for g in spec.guards), "resource rule is outside the selected CFG trace")
            before = snapshot(checker.caps, block_id)
            accesses = [{"name": ids[ins["args"][int(g.split(":")[1])]], "write": g.startswith("write:")}
                        for g in spec.guards if g.startswith(("read:", "write:"))]
            checker.instruction(ins)
            after = snapshot(checker.caps, block_id)
            row = {"operation_index": index, "instruction": ins, "transition": spec.resource_transition,
                   "before": before, "after": after, "accesses": accesses}
            if spec.resource_transition in {"borrow", "end_loan", "drop_owner"}:
                row["source"] = ids[ins["args"][0]]
            if spec.resource_transition in {"allocate", "borrow"}:
                row["output"] = ids[ins["out"][0]["name"]]
            if spec.resource_transition == "borrow":
                row["mutable"] = ins["op"] == "borrow.mut"
            if spec.resource_transition == "none":
                require(before == after, "nonresource operation changed capabilities")
            rows.append(row)
            states.append(after)
        checker.finish()
        require(snapshot(checker.caps, block_id) == states[-1], "terminator changed the selected scalar-return state")
        if block["term"]["op"] == "ret":
            require(states[-1] == [], "normal scalar return must discharge local resources")
        local_edges = []
        for edge in core._edges(block["term"]):
            target = edge["target"]
            transferred = checker.transfer(edge, blocks[target])
            before, after = snapshot(checker.caps, block_id), snapshot(transferred, target)
            finite_map = {ids[arg]: names[target][parameter["name"]]
                          for arg, parameter in zip(edge["args"], blocks[target]["params"])
                          if parameter["type"] in KINDS}
            require(set(finite_map) == {c["name"] for c in before},
                    "this profile retains every local capability across each edge")
            expected = [{**c, "name": finite_map[c["name"]], "root": finite_map[c["root"]],
                         "parent": None if c["parent"] is None else finite_map[c["parent"]]} for c in before]
            require(expected == after, "actual edge reorders the selected capability list")
            if target in incoming:
                require(incoming[target] == transferred, "actual predecessor resource states disagree")
                require(snapshot(incoming[target], target) == after,
                        "actual edge reorders the recorded target capability list")
            else:
                incoming[target], first_edges[target] = transferred, len(observed_edges)
                pending.append(target)
            edge_index = len(observed_edges)
            observed_edges.append({
                "edge_index": edge_index, "source_block": block_id, "target_block": target, "edge": edge,
                "before": before, "after": after, "name_map": [[a, b] for a, b in finite_map.items()],
                "renaming_swaps": extending_swaps(finite_map),
                "revisits_processed_block": target in processed,
            })
            local_edges.append(edge_index)
        observed_blocks.append({
            "id": block_id, "entry_edge": first_edges[block_id], "term": block["term"],
            "states": states, "observations": rows, "edges": local_edges,
        })
    require(processed == set(blocks), "all accepted CFG blocks must be observed")
    selected_reference_checker()
    return {
        "schema": "hepta.hia.actual-checker-cfg-borrow-trace.v1", "profile": PROFILE,
        "raw_core": identity(raw), "canonical_core": identity(checked.canonical_bytes),
        "raw_core_text": raw.decode("utf-8"), "canonical_core_text": checked.canonical_bytes.decode(),
        "function": fn["name"], "entry": fn["entry"], "names": names,
        "blocks": observed_blocks, "edges": observed_edges,
        "production_core_admission_completed": True, "actual_block_and_transfer_checker_replayed": True,
        "kernel_checked": False, "python_checker_general_soundness_proved": False,
        "loop_execution_or_termination_proved": False, "receipt_authorizes_execution": False,
    }


AUXILIARY = """
def swapName (a b name : Nat) : Nat :=
  if name = a then b else if name = b then a else name

theorem swapName_involutive (a b name : Nat) :
    swapName a b (swapName a b name) = name := by
  by_cases first : name = a
  · subst name
    by_cases equal : a = b
    · subst b
      simp [swapName]
    · simp [swapName, equal, Ne.symm equal]
  · by_cases second : name = b
    · subst name
      simp [swapName, first, Ne.symm first]
    · simp [swapName, first, second]

theorem swapName_injective (a b : Nat) : Injective (swapName a b) := by
  intro x y equal
  have twice := congrArg (swapName a b) equal
  simpa only [swapName_involutive] using twice
"""


def instruction_lines(row, before, after, previous, following, prefix):
    lines, current = [], previous
    by_name = {c["name"]: c for c in row["before"]}
    # All states are retained literal lists. Reduce bounded quantifiers using
    # only the list rules, then let the kernel check the finite proposition.
    # General simp otherwise revisits every imported capability theorem for
    # each static instruction in a composed physical witness.
    finite = ", List.forall_mem_cons, List.forall_mem_nil]; decide"
    for n, access in enumerate(row["accesses"]):
        name = prefix + "_access_" + str(n)
        lines += ["theorem " + name + " : Access " + before + " " + cap(by_name[access["name"]]) +
                  " " + str(access["write"]).lower() + " := by",
                  "  simp only [Access, Childless, " + before + finite]
        current = "(" + MODEL + "Trace.instruction " + current + " (" + MODEL + "Step.access " + name + "))"
    transition = row["transition"]
    if transition == "none":
        return lines + ["theorem " + following + " : " + MODEL + "Trace [] " + after + " := by",
                        "  exact " + current]
    step = prefix + "_step"
    lines.append("theorem " + step + " : " + MODEL + "Step " + before + " " + after + " := by")
    if transition == "allocate":
        lines += ["  exact",
                  "    (" + MODEL + "Step.allocate (caps := " + before + ") (name := " + str(row["output"]) +
                  ") (kind := 0) (by simp only [Fresh, " + before + finite + ") (by decide))"]
    elif transition == "borrow":
        source = by_name[row["source"]]
        kind = 3 if row["mutable"] else 2
        lines += ["  have guard : BorrowGuard " + before + " " + cap(source) + " " + str(kind) +
                  " := " + guard_proof(row["before"], source, kind, before),
                  "  exact",
                  "    (" + MODEL + "Step." + ("borrowMut" if row["mutable"] else "borrowRead") +
                  " (caps := " + before + ") (source := " + cap(source) + ") (name := " +
                  str(row["output"]) + ") (by decide) (by simp only [Fresh, " +
                  before + finite + ") (by decide) guard)"]
    else:
        extra = " (by decide) (by decide)" if transition == "drop_owner" else ""
        lines += ["  exact",
                  "    (" + MODEL + "Step." + ("dropOwner" if transition == "drop_owner" else "endLoan") +
                  " (caps := " + before + ") (c := " + cap(by_name[row["source"]]) + ") (by decide)" +
                  " (by decide) (by decide)" + extra + " (by simp only [Unreferenced, " + before + finite + "))"]
    return lines + ["theorem " + following + " : " + MODEL + "Trace [] " + after + " :=",
                    "  " + MODEL + "Trace.instruction " + current + " " + step]


def render(trace):
    require(type(trace) is dict and type(trace.get("raw_core_text")) is str, "captured raw Core is required")
    require(canonical(trace) == canonical(capture(trace["raw_core_text"].encode("utf-8"))),
            "retained CFG trace differs from actual accepted Core states")
    lines = [model_sources(), "namespace HiaActualCfgBorrowTrace",
             "open HiaCapabilityRenaming HiaCapabilityLifecycle HiaCapabilityBorrow", AUXILIARY]
    ordinals = {block["id"]: n for n, block in enumerate(trace["blocks"])}
    state_name = lambda b, n: "B" + str(b) + "_S" + str(n)
    trace_name = lambda b, n: "B" + str(b) + "_T" + str(n)
    prefixes = []
    for b, block in enumerate(trace["blocks"]):
        for n, state in enumerate(block["states"]):
            name = state_name(b, n)
            prefixes.append((name, trace_name(b, n)))
            lines.append("def " + name + " : List Capability := [" + ", ".join(map(cap, state)) + "]")
    edge_pairs = []
    returns = []
    for b, block in enumerate(trace["blocks"]):
        initial, theorem = state_name(b, 0), trace_name(b, 0)
        proof = MODEL + "Trace.refl []" if block["entry_edge"] is None else "edge_" + str(block["entry_edge"]) + "_trace"
        lines += ["theorem " + theorem + " : " + MODEL + "Trace [] " + initial + " := " + proof]
        for n, row in enumerate(block["observations"]):
            lines += instruction_lines(row, state_name(b, n), state_name(b, n + 1),
                                       trace_name(b, n), trace_name(b, n + 1), "B" + str(b) + "_I" + str(n))
        final = state_name(b, len(block["observations"]))
        final_trace = trace_name(b, len(block["observations"]))
        if block["term"]["op"] == "ret":
            returns.append(final)
        for edge_index in block["edges"]:
            edge = trace["edges"][edge_index]
            target = state_name(ordinals[edge["target_block"]], 0)
            prefix = "edge_" + str(edge_index)
            expression = "name"
            for left, right in edge["renaming_swaps"]:
                expression = "swapName " + str(left) + " " + str(right) + " (" + expression + ")"
            injection = "same"
            for left, right in reversed(edge["renaming_swaps"]):
                injection = "(swapName_injective " + str(left) + " " + str(right) + " _ _ " + injection + ")"
            lines += ["def " + prefix + "_rename (name : Nat) : Nat := " + expression,
                      "theorem " + prefix + "_injective : Injective " + prefix + "_rename := by",
                      "  intro a b same", "  dsimp [" + prefix + "_rename] at same",
                      "  exact " + injection,
                      "theorem " + prefix + " : Transfer " + final + " " + target + " := by",
                      "  refine ⟨(fun _ => true), " + prefix + "_rename, ?_, " + prefix + "_injective, ?_⟩",
                      "  · constructor", "    · intro c member localCap", "      rfl",
                      "    · simpa [project] using (" + MODEL + "trace_closed " + final_trace + " (by simp [Closed]))",
                      "  · simp [project, rename, " + prefix + "_rename, swapName, " + final + ", " + target + "]",
                      "theorem " + prefix + "_trace : " + MODEL + "Trace [] " + target + " :=",
                      "  " + MODEL + "Trace.edge " + final_trace + " " + prefix]
            edge_pairs.append((final, target, prefix))
    lines += ["def observedStates : List (List Capability) := [" + ", ".join(name for name, _ in prefixes) + "]",
              "theorem actual_cfg_prefix_safe : ∀ caps ∈ observedStates,",
              "    Closed caps ∧ Unique caps ∧ Compatible caps := by",
              "  intro caps member",
              "  simp only [observedStates, List.mem_cons, List.mem_nil_iff, or_false] at member",
              "  rcases member with " + " | ".join("rfl" for _ in prefixes)]
    for _, theorem in prefixes:
        lines += ["  · exact ⟨" + MODEL + "trace_closed " + theorem + " (by simp [Closed]),",
                  "      " + MODEL + "trace_unique " + theorem + " (by simp [Unique]),",
                  "      " + MODEL + "trace_compatible " + theorem +
                  " (by simp [Closed]) (by simp [Unique]) (by simp [Compatible])⟩"]
    lines += ["def observedEdges : List (List Capability × List Capability) := [" +
              ", ".join("(" + before + ", " + after + ")" for before, after, _ in edge_pairs) + "]",
              "theorem actual_cfg_edges_refine : ∀ edge ∈ observedEdges, Transfer edge.1 edge.2 := by",
              "  intro edge member",
              "  simp only [observedEdges, List.mem_cons, List.mem_nil_iff, or_false] at member",
              "  rcases member with " + " | ".join("rfl" for _ in edge_pairs)]
    lines += ["  · exact " + theorem for _, _, theorem in edge_pairs]
    lines += ["theorem actual_cfg_access_exclusive (caps : List Capability) (member : caps ∈ observedStates)",
              "    (a b : Capability) (writeA writeB : Bool)",
              "    (accessA : Access caps a writeA) (accessB : Access caps b writeB)",
              "    (sameRoot : a.root = b.root) (different : a.name ≠ b.name) :",
              "    a.kind ≠ 3 ∧ b.kind ≠ 3 :=",
              "  accessible_exclusive (actual_cfg_prefix_safe caps member).2.2 accessA accessB sameRoot different",
              "def normalReturns : List (List Capability) := [" + ", ".join(returns) + "]",
              "theorem actual_cfg_normal_returns_discharged : ∀ caps ∈ normalReturns, caps = [] := by",
              "  simp [normalReturns" + (", " + ", ".join(returns) if returns else "") + "]",
              "end HiaActualCfgBorrowTrace",
              "#print axioms HiaActualCfgBorrowTrace.actual_cfg_prefix_safe",
              "#print axioms HiaActualCfgBorrowTrace.actual_cfg_edges_refine",
              "#print axioms HiaActualCfgBorrowTrace.actual_cfg_access_exclusive",
              "#print axioms HiaActualCfgBorrowTrace.actual_cfg_normal_returns_discharged", ""]
    text = "\n".join(lines)
    require(len(text.encode()) <= 2 << 20, "CFG proof input exceeds two MiB")
    return text
