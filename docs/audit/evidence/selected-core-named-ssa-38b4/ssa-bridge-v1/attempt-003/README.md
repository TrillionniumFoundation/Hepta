# General SSA model bridge: actual Lean kernel PASS

Attempt003 completed with Lean return code 0 in 4.721640747 seconds under the unchanged 60-second limit. The exact 81,342-byte input printed all 89 requested dependency reports: 58 retained theorem declarations and 31 new declarations. No error or sorryAx is present. The full dependency union is the existing standard set propext, Quot.sound and Classical.choice; each of the eight main bridge obligations uses only propext and Quot.sound.

All 12 prepared source/observer/input files and 781 locked toolchain files were identical before and in finally. The 15 original files total 225,744 bytes and were each fully read back from public Git. The raw stdout includes two informational unnecessarySimpa warnings; they do not change the successful kernel return or dependency checks. Stderr is empty.

## What is now proved

The bridge is generic, rather than a new proof of a fixed x+y example.

- The two-parameter AST representations round-trip with exact parameter order, source names, operation order, literal values and result name.
- Appending a fresh name/value pair to the list environment agrees with assignment in the functional environment. The freshness hypothesis is retained.
- Every finite NamedProgram has the same Option-valued source semantics in the two models for every pair of u32 inputs. This includes matching rejection behavior for duplicate parameters, undefined operands and failed writes.
- The positional scope matches the external name-list lookup, including fresh extension and initial distinct parameters.
- An operation and row list accepted by the unchanged external checker compile to the exact positional operations and final scope.
- Every accepted external certificate yields a decoded NamedProgram whose existing Lean compiler returns precisely registerProgram of that certificate.
- That accepted-program correspondence composes with both independent source interpretations and the existing named compiler refinement to give three-way semantic agreement and totality.

The accepted compiler/checker domain remains exactly two distinct parameters and 1..128 straight-line const/add/sub operations with the original source-name, ordered-operand, row index, output slot and return position checks. The compiler theorem is a one-way accepted-certificate-to-exact-compiler theorem; it does not assert that every compiler output has a generated certificate.

The eight concrete controls include a separate multistep const/add/sub program with different names, the retained external selected example, wrong arities, duplicate-parameter rejection, ordered subtraction, and an unchanged checker rejecting wrong output metadata even when its projected register Program is identical. Those controls do not replace the generic theorems.

## Retained failures and minimal fixes

Attempt001 remains FAIL: rc1 after 5.238294519 seconds, with a decoder record-layout parser error and four proof-step elaboration errors. Its complete raw evidence is retained. Attempt002 remains FAIL: rc1 after 4.311439638 seconds, with one final definitional equality unclosed. Neither failure was a timeout.

The successful successor changes only the decoder's record spelling to the explicit NamedProgram constructor and the stated proof steps. The final change from attempt002 is one rfl. All five prior models, all 31 theorem statements, and the eight frozen proposition meanings remain unchanged. The exact source, observer and input for each attempt were frozen publicly before its execution. Attempts use separate owned directories; earlier originals were not overwritten.

## Exact sources and remaining boundary

The final spec is Git c3be92045f98d3a8cf1fc5530365720e826aaf89; the final 17,323-byte proof is Git 5add86237a89ee2a1cb70f54d5a1d7809f3de269. The prepared third input is Git c2b21d36a24398abb13447577e6da096a83cb01b, frozen in commit ff8e56975d744ab2ef1b56db75735be590fef2e5 before execution. SUMMARY.json links all eight obligations to their actual printed dependencies.

The source representations and checker remain mathematical definitions. This result does not establish general correctness of either JSON parser or Python exporter, does not yet qualify a production certificate adapter, and does not prove emitted instructions, ABI behavior, final or loaded bytes, whole-language safety or absolute safety. No HIA program, VM, installer or product workflow was executed.

A later source-data profile can bind a captured real Core AST and actual export map to both now-related models, preserving its own parser/exporter boundary. The old fixed x+y specification gate and the already completed independent named-translation profile remain unchanged.
