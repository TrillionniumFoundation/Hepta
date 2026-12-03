# Native VerifiedProgram payload properties

`VerifiedProgram.sha256` and `VerifiedProgram.input_sha256` now have HIA-owned
object control flow in the native record component. The native owner resolves
the actual payload callable before reading an argument, selects canonical or
structured bytes with the original `is not None` test, performs the original
second structured-field read, invokes `hex`, and retires temporary references.
It preserves arbitrary objects and observable exceptions at those boundaries.

The installer binds the module dictionary and the captured builtins object with
the private extension's `bind_payload_globals(globals, builtins)`. The binding
is retained for each invocation, including reentrant calls. Lookup follows the
original exact-dictionary and mapping protocols. A missing callable preserves
`NameError.name`; a false-valued structured field remains the selected field.
The original Python property bodies are never executed by this owner.

## Native protocol and dependencies

The independent request, state, effect and literal magics are `HIAVHQ01`,
`HIAVHW01`, `HIAVHE01` and `HIAVHL01`. Request modes 0 and 1 select the two
properties; mode 2 queries the two owner-selected literals. The request and
work extents are 48 bytes, and the reply extent is at least 64 bytes. The
existing `HIAVPQ01` record protocol retains its original accepted and rejected
domain, including refusal of its old mode 8.

`tools/generate_hia_verified_record_payload.py` authors the property HIA source.
`verified_record.hepta` dispatches to it, and the CPython carrier provides
global lookup, object calls, field access and reference transport. A supplied
callable remains an explicit dependency. The qualification separately binds
the actual native HIA SHA-256 image for ordinary bytes and compares the full
hexadecimal digest with an independent SHA-256 implementation.

This component adds the two properties to the staged native record type.
Default Python imports, complete program verification and public wheel
activation still require their integrated qualification.

## Actual results

The fixed native B3 with SHA-256
`acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9`
compiled the combined record image identically on the development host and
ROG. Its size is 96,342 bytes and SHA-256 is
`286604298856b1083b98c8d1b0941446809ec2a920ca9207dbeac69f1f16aa38`.

| Gate | Actual result |
| --- | --- |
| Property objects, CPython 3.12.14 and ROG 3.14.4 | 86 original/native pairs on each interpreter; no original property-body calls. |
| New native protocol, both hosts | 204 calls per host; success and both conditional paths, error at every effect, malformed requests, state and output canaries, terminal reuse refusal. |
| Actual HIA SHA-256 dependency, both hosts | 14 byte inputs from empty through 1 MiB, including block and padding boundaries; both properties and the structured-byte branch checked. |
| Original record object gate on ROG | All 1,268 original/native pairs passed without changing the oracle. |
| Original ABI gate on ROG | All 512 calls, 39 refusals and 14 literal queries passed unchanged. |
| Private construction on ROG | All 10 isolated subprocess controls passed and were reaped. |

The object cases include mutable globals, builtin fallback, repeated and
changing structured-field descriptors, false values, arbitrary callable and
`hex` results, reentry, ephemeral values, uninitialized objects, exception
identity and failure order. The target controller returned exit zero with
complete durable output and unchanged captured inputs. The machine-readable
qualification and compressed complete development/target reports are adjacent
to this document.

Reproduce with the existing record build controller and a fresh output path,
then run `tools/qualify_hia_verified_record_payload.py` with `--source`,
`--extension`, `--image`, `--output`, and optionally `--sha-image` pointing to
the actual HIA SHA-256 image. The original record object, policy and private
construction controllers remain part of the regression gate.
