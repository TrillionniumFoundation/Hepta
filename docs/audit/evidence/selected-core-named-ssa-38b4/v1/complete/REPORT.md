# SelectedCore named SSA conversion: kernel-checked refinement

## Result

The new 17,300-byte module is intended for `formal/selected/HiaNamedSelectedCore.lean`. It has been independently verified; the original SelectedCore, RegisterSafety and production qualifier files are unchanged. The final source is Git `8d459e297e0c54d769ad01fbe51a46190513daca`, SHA-256 `7282295010f5d62a22a474c5c055998b3a80ceec091f1441309c51ca2a2039fc`.

The principal theorem quantifies over every accepted named AST, not just an addition example:

```lean
theorem compile_correct (source : NamedProgram) (target : Program)
    (accepted : compileNamed source = some target) (x y : Word) :
    executeNamed source x y = execute target [x, y]
```

The companion `accepted_program_total_and_refines` proves a common successful result for every pair of inputs. The source interpreter reads a named environment; the compiler independently allocates positional registers; the target interpreter is the existing SelectedCore semantics. The proof follows operand resolution, register bounds, fresh output allocation, instruction sequencing and the final named return.

The profile is two distinct u32 parameter names, one implicit straight-line block with 1–128 typed constant/wrapping-add/wrapping-sub instructions, and one returned name. Abstract String names and typed BitVec32 values do not constitute a proof of Core JSON syntax or integer parsing.

## Actual verification

Attempt 003: Lean 4.19.0, rc 0, 1,733,345,024 ns, original 60-second limit. The complete combined kernel input is 25,638 bytes / Git `cef724f677108dc7c872a9c2053172b7b17bd248`. The actual command and minimal environment are in its original RESULT.

All 26 axiom inventories are present: eight original theorems and 18 new ones. Their union is exactly propext and Quot.sound. No sorryAx, admitted proof or native_decide is present. Stdout contains one unnecessarySimpa style warning; stderr is empty. No extra test was run merely to remove that warning.

The positive example has four instructions (constant, add, sub, add), two parameters and four distinct output names. Its acceptance equality is kernel checked, excluding an all-rejecting converter. Six kernel-checked rejection examples cover undefined operand, reused parameter, duplicate output, undefined return, duplicate parameters and forward reference.

| Raw artifact | Bytes | Git blob |
|---|---:|---|
| Successful RESULT | 5195 | e0a7e43e6c4c8118ac6c78834110fde72bbb4f10 |
| Successful stdout | 2230 | a6a529de1d859576d3d2182d06fb680393567a2c |
| Successful stderr | 0 | e69de29bb2d1d6434b8b29ae775ad8c2e48c5391 |
| Unchanged observer | 4496 | 064fbfcdd5747cfa9537080af789d0631964cae0 |

## Toolchain and unchanged inputs

The official archive has 343842845 bytes and SHA-256 6fe3ce97a58f44e2b3567d455b994eacec5bfe9ae7774f2a573444480ba813fe, matching the original repository lock. Its release metadata has no publisher digest; no independent signature claim is made.

Exactly 780 historical support files plus bin/lean were extracted and fully checked: 781 files / 789199536 bytes. The binary SHA-256 is 92c3d35b5bfaa5e0fea413a775d504cf46cd95e1345df61c2274f76779e7e023; the actual version is 4.19.0 / commit 6caaee842e94. The complete archive provenance, extraction scripts, support inventory, version output and before/after file identities are retained. All three source inputs and all toolchain files are unchanged across the successful run.

The fixed source baseline is 866adb290d6ccabdec3313cb3f3430ad92e734a2. The original SelectedCore blob is 2f8db797ea34f0341c764c94545aee8c35d7413b; RegisterSafety is b76f2d94d9975dde2449a59d0829628ad1900435. This is not qualification of the whole current source tree or all seven historical models.

## Preserved failure history

Attempt 001 / exec session 86246 lost its terminal during an environment disconnect. The recovered environment had no task directory and the exact session returned Unknown process id. Its historical result remains UNKNOWN.

Attempt 002 was a real new mathematical compile and returned 1. Its input and errors are retained. Corrections address an ambiguous read reference, names eliminated by equality case analysis, and multiline record syntax in rejection examples. The complete diff is preserved. All 25 non-theorem declarations out of 43 total declarations are byte-identical between failed and successful source, including the converter and source semantics.

Attempt 003 is the successful explicit successor, using the same observer and 60-second budget. No new workflow, HIA/native fixture, candidate machine-code execution, product build or installed gate was run.

## Remaining boundary and next work

The closed edge is named AST → positional Program semantics inside Lean. JSON/IO, the actual Python exporter, the production checker, encoder, ELF decoder, ABI, loader, loaded bytes, OS and hardware remain unproved by this module.

RAW_INPUT_INTERFACE.md specifies an independent raw-Core entry: decode the actual document to a named AST, retain exact source bytes and projection, run the proved compiler, and kernel-check acceptance of the actual target. It must not use a Python-exported positional stream as its source AST or claim lean --run output is itself a kernel proof. Parser and rendering fidelity remain explicit obligations. No such raw-input binding is claimed complete in this checkpoint.
