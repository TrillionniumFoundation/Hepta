# Actual Core / production target binding — prepared, not executed

The preserved compiler-refinement proof is e356207b04fbbb24bb97e2a4ff20fc146b92482e. This candidate adds a distinct, finite input-binding observation; it does not modify the proved compiler, old models, old qualifier, Python verifier or HIA native sources.

## Inputs and implementation

SOURCE_PINS.json records 33 complete tracked source files / 411595 bytes from 866adb290d6ccabdec3313cb3f3430ad92e734a2. This is an explicitly scoped Python-source subset, not an assertion about a full checkout or a newer source generation. INPUTS.json additionally fixes the three mathematical inputs and four new helper scripts, 41 files total.

selected_binding.py independently parses the actual Core JSON to a named AST. It never obtains source names or operations from the production register mapping. It enforces the selected v6/u32/single-block shape and preserves the actual operand order and return. JSON parsing and rendering remain unproved. It retains the complete production-generated Lean module and checks its exact model prefix, fixed theorem suffix and closed target-declaration grammar. The actual selectedProgram definition is copied verbatim into the new certificate.

produce_projection.py imports and calls the original, unchanged export_program. It calls no HIA interpreter, LLVM/native builder or installed fixture. The default path is checked more narrowly than environment alone: the actual tracked 97-byte portable RELEASE_PIN=None file is present, no package _data directory exists, capture_default_bundle returns None, and the fresh helper scope/current intake are inactive. No callback, owner, descriptor, selector or source object is replaced. Actual executing checker source identities are obtained through its normal loaded-source API.

observe_binding.py launches source/data controls, one producer child, and three Lean checks. Every child retains the same 60-second limit; there is no product/native workflow. Its finally block observes all 41 fixed inputs and all 781 original pinned Lean toolchain files, recording errors without skipping subsequent inputs.

## Meaningful acceptance and rejection

The producer retains two actual inputs and outputs: the original 1017-byte selected_u32_bias.core.hepta, and one well-formed variant changing its first wrapping add to wrapping sub. Their own source/target binding certificates must both pass. The variant prevents a hard-coded x+y specification from serving as the binding test; the production exporter's original fixed x+y theorem is retained as data and is never used for this new claim.

Each positive certificate kernel-checks all 26 original/new refinement theorems plus a concrete acceptance equality and its all-input refinement corollary, 28 axiom inventories. Only the existing allowed standard dependencies are accepted.

One explicitly labelled derived target changes only its result register to zero while keeping the original source witness. Its Lean acceptance theorem must fail; it is not represented as a producer output. The original production declaration remains intact.

Four source/data controls check the real AST projection, duplicate JSON fields, a boolean constant that must not become integer one, and an unsupported arithmetic attribute that must not be dropped.

## Remaining boundaries

A successful run would bind these two actual raw inputs, their observed AST projections, their actual production outputs and the kernel-checked conversion equality. It would not prove a JSON parser, the projection/rendering implementation, the Python exporter for all inputs, the production verifier, machine instructions, an ELF decoder, loaded bytes or installed self-rebuild. The generic Lean conversion theorem remains the only all-accepted-program refinement theorem.

The first local preparation check caught a four-space materialization discrepancy before any code was executed; the intended content was restored and the exact 41-file source/syntax check then passed. That preparation failure is retained. No production export or kernel binding attempt has been started at this prepared checkpoint.
