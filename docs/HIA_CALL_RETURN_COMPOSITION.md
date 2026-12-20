# Compositional safety of returned loans

`formal/calls/HiaCallReturnSafety.lean` derives the safety of a caller's returned capabilities from the existing call contract and borrow transition model. It constructs a `HiaCapabilityBorrow.Trace` for an arbitrary finite return list before deriving closure, unique names, and alias compatibility. The return state is not assumed safe.

## Proof obligations

The construction uses `Ready` for the caller frame and parameter bindings, `ReturnsValid` for the accepted return relation, a safe caller frame, and a compatible callee state immediately before its return. These definitions are the unchanged definitions in `formal/HiaCapabilityCalls.lean` and its existing dependencies.

`BatchReady` describes fresh return names, retained source capabilities, valid read or mutable permissions, the original borrow guard, and the requirement that distinct returns sharing a root are both read loans. `batch_trace` realizes the list using the existing `borrowRead` and `borrowMut` transitions. It supports any finite list length.

`shared_returns_read` derives the pairwise requirement from the existing contract. For equal formal parameters, return-value name uniqueness, callee compatibility, and the childless return condition exclude a mutable conflict. For distinct formal parameters, the original argument alias permission supplies the same conclusion. `returned_batch_ready` transports these conditions to the caller's actual capabilities.

`returned_trace` constructs the returned-loan state. `caller_after_safe` and `expanded_after_safe` then use the existing return-state permutation relations to obtain safety of the recorded caller and expanded states. The existing `FramePreserved` field does not supply an assumed post-state safety theorem.

## General theorem inventory

- `map_nodup_injective`
- `access_borrow_guard`
- `batch_trace`
- `batch_safe`
- `shared_returns_read`
- `returned_batch_ready`
- `returned_trace`
- `caller_after_safe`
- `expanded_after_safe`

## Kernel validation

The exact 12,387-byte module has SHA-256 `02fd11e9c657667a661cd166a17ea5fd12bf0394de7f172be52c2d85fa8bcb3e`. It was appended to the complete unchanged dependency models from Hepta `7404591ae8cbc57ea5bbdc1e36bd3aca1ff4a631`, removing only the now-redundant import line. The resulting 65,220-byte proof has SHA-256 `78a7d23eb8d95e706e206d97bad8402920b1d408a289cde8a608f15b55877fb3`.

The pinned Lean 4.19.0 binary (`92c3d35b5bfaa5e0fea413a775d504cf46cd95e1345df61c2274f76779e7e023`) accepted all nine theorem dependency checks under the original 60-second proof limit. The complete development qualification took 14.681 seconds. One theorem uses no axioms; the others use only `propext` and `Quot.sound`. The executable, all observed support files, and the proof input were reread after execution. The original report SHA-256 is `c5fca623e1ce1f2165596ddafb64235e8e292919657ee461419d63b83607ef25`.

The failed first elaboration attempt and its input remain separate. Its two elaboration errors were fixed before this successful run; its placeholder-dependent outputs were rejected.

## Actual checker integration

`tools/hia_call_return_composition.py` invokes the unchanged call renderer, which recaptures the original Core through the production checker and compares the complete canonical trace. It retains that entire original proof, adds the generic model, and derives three additional theorems for the actual return records. Each context records its exact `C_valid.1`, `E_valid`, pre-call `W_safe`, and pre-return `L_safe.2.2` premise names. Caller and expanded post-state safety are conclusions.

`tools/qualify_hia_call_return_composition.py` binds the new model and both new tools to an exact clean source commit. It retains original, canonical, and expanded Core; the complete checker trace; premise provenance; original and combined proofs; all three theorem dependency inventories; and the original bounded Lean output. Source files, checkout, inputs, executable, and support identities are reread before success. The existing 60-second Lean and two-MiB proof-input limits apply.

The eight retained input files are hashed before the kernel starts. The process record and both output streams are bound after it returns. Every retained file and the complete Lean support manifest are reread before qualification succeeds.

The three unchanged original call fixtures passed a development replay in 42.566 seconds: `aliased_shared_mixed` has one call and two returns, `composed_shared` has two calls and four returns, and `mutable_swapped` has one call and two returns. Every case checked the original eight, generic nine, and actual three theorem inventories. The exact development report is 17,782 bytes with SHA-256 `e7dfa4ecc0782d1d86957606d01f36879ce9c18e7285b9330ba6c0b379e47e47`. This replay used the parent checker source with the retained new module and exporter; qualification of a subsequently published source head is recorded separately.

The formal workflow runs the new qualifier after the existing call-borrow gate and retains its full output directory. Run it directly with:

```sh
python -B tools/qualify_hia_call_return_composition.py \
  --expected-head "$(git rev-parse HEAD)" \
  --lean /absolute/path/to/pinned/lean \
  --output-directory /absolute/path/to/new-evidence-directory
```

## Product integration boundary

The generic model construction supports arbitrary finite return lists; the actual checker interface keeps the existing selected leaf-call profile. The source commit does not inherit native, ordinary MCP, installation, or device qualification from its parent. Parser and exporter refinement, concrete heap and machine behavior, recursion, and loop execution remain separate obligations.
