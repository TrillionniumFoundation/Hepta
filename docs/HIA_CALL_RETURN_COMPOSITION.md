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

## Product integration boundary

This module proves the generic capability-model construction. Connecting the actual checker exporter's accepted `Ready`, `ReturnsValid`, pre-call frame, and pre-return callee witnesses to these lemmas is a separate integration step. The source commit does not inherit native, ordinary MCP, installation, or device qualification from its parent. Parser and exporter refinement, concrete heap and machine behavior, recursion, and loop execution remain separate obligations.
