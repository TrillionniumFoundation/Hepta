# Selected compiler execution in native HIA

`worker_compiler_product.hepta` executes the actual operator-selected canonical
HIA compiler. It retains the filesystem observations admitted by the capture
owner, executes the captured sealed compiler through the native HIA subprocess
supervisor, checks the emitted ELF's exact symbol closure, then reopens and
compares all six selected paths before publishing a product. No Python
compiler or Python process owner participates in that execution chain.

This is the private object-production stage. Installed Worker argument
admission, discovery/profile binding and terminal business integration remain
separate work. A shared-delivery selection is retained in the producer/backend
identity while this stage emits its object precursor; the subsequent shared
link, proof and evaluation lifecycle still has to execute.

## Retained authority and lifetime

The owner receives the installation-owned source root, exact operator
selection, Worker source identity, immutable canonical Core input, expected
export vector, cwd descriptor and pinned native subprocess supervisor. Tool
arguments do not choose these capabilities. Before execution it performs the
full owned-file capture and fresh readback documented in
`HIA_NATIVE_WORKER_COMPILER_CAPTURE.md`.

The selected compiler copy becomes an executable sealed memfd. Its actual
bytes, manifest and all four source digests pass the complete selection owner.
Supervisor and Core descriptors must be sealed ordinary files with distinct
identity, and the supervisor's actual SHA256 must match its provided pin. Core
input retains the original 8 MiB bound and the object retains the original
1 MiB bound.

HIA prepares the existing `HIASUB01` request with an empty executable search
path and the original absolute deadline. The supervisor owns child and process
group cleanup, complete bounded stdout/stderr capture, durable output and
leader reaping. The product owner requires zero exit status, no stop/capture
errors, zero stderr, complete and durable output, and a reaped leader. It
hashes immutable Core input and actual object bytes.

`worker_compiler_product_bind.hepta` dispatches the original complete selection
contract and the existing generic ELF64 inventory contract. The latter checks
the emitted object against the expected sorted export set and permitted import
set. No generated program is executed by this owner. After the compiler exits,
the owner repeats the entire filesystem readback. Changing a selected file's
identity during this lifetime refuses publication even when its replacement
contains identical bytes.

## Private transport

The syscall ELF accepts no arguments. Its sealed stdin request has a 160-byte
header followed by source-root bytes, selection JSON and a length-prefixed
expected-export vector. The header contains `HIAWCP01`, expected parent PID,
absolute monotonic deadline, root/selection sizes, raw Worker digest,
supervisor/Core/cwd descriptors, raw supervisor digest, export count/vector
size and two zero reserved words. The installed `HIAWEC01` configuration and
protocol-03 capsule are unchanged by this private stage.

The terminal `HIAWCPB1` bundle contains a 160-byte header, complete admitted
producer record, actual object, expected exports, native inventory result and
the complete 128-byte `HIASBR01` subprocess receipt. Its header binds byte counts
and Core/object/supervisor SHA256 digests. Inventory name offsets refer to the
corresponding `HIAOEL01` frame, reconstructible from the emitted object and
exports. Consumers must require successful process exit and exact complete
framing before adopting any result.

## Original compiler limits and native release

Selection and manifest parsing share one strict JSON decoder. An explicit
scalar carries each already bounded readonly slice's offset and extent. The
grammar, duplicate-key policy and full selection domain are unchanged. This
sharing lets selection plus object admission fit the original bootstrap block
limit; that limit is not enlarged. All original full selection cases and both
intake modes execute again against the new image.

`generate_hia_worker_compiler_release.py` independently authors
`release_stage_worker_compiler.hiastd`. It publishes
`hia-worker-compiler-capture` and `hia-worker-compiler-product`, compiles every
component twice, compares complete packed ELF bytes against the captured
syscall adapter and component images, and rechecks source captures before
publication. It does not register itself in the shared release catalog or
source authority; aggregate integration owns those tables.

## Executed component gate

```sh
python -B tools/qualify_hia_worker_compiler_product.py \
  --output /absolute/new/evidence \
  --executables /absolute/new/executable-directory
```

The optional executable directory permits nonexecutable evidence storage. The
gate constructs fresh B0 through B3, the real Core-JSON compiler, native
supervisor, capture/product owners and admission images. The same 180-second
gate executes all selection, capture and product tests. It retains a positive
product with its actual object and Core bytes. An independent C caller checks
all 256 u8 inputs of the emitted wrapping-add function; the caller belongs to
the test observer and is not an execution claim by the native product owner.

Controls cover changed Core/object bindings, wrong exports, malformed Core,
wrong runner pins, missing seals, parent/deadline/framing mismatches, compiler/
source/profile mismatches and replacement after initial filesystem readback.
The native processes use actual compiler and supervisor bytes. Complete ELF
comparison independently checks both packaged owners as well.

The report may qualify selected-compiler execution, object inventory and
retained file lifetime. Installed selection binding, shared delivery, whole
native Worker and whole native delivery remain false. Recipe authoring and
bytes are checked, while actual aggregate DAG execution remains a separate
release gate.
