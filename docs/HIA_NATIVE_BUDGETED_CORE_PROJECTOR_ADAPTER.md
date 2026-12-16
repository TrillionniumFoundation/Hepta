# Explicit native budgeted-Core projector adapter

`NativeBudgetedCoreProjector(image, expected_sha256)` uses the existing
`NativeHiaJsonImage` mapping and Linux x86-64 six-argument buffer ABI.
The constructor receives the selected image explicitly. This adapter adds no
manifest, installed image selector, default profile, or image lifecycle method.

## Call and returned data

`capture(raw)` accepts exact immutable bytes, from 1 byte through 8 MiB.
It allocates a private copy of that source, a 16 MiB output initialized to A5,
and a 75,874,440-byte zero-initialized workspace, then calls the image once.
Every ordinary return produces a frozen `NativeBudgetedCoreProjectionCapture`:

| Field | Meaning |
| --- | --- |
| `status` | The actual native return value, including refusal values |
| `source_before` | The exact supplied immutable bytes |
| `source_after` | The complete returned source buffer |
| `output_after` | All 16 MiB of the returned output allocation |
| `workspace_after` | All 75,874,440 returned workspace bytes |

`packet_bytes()` checks buffer completeness, unchanged source, and a returned
extent from 32 bytes through 8 MiB. `decode()` then uses the versioned
`HIANBP01` byte-frame decoder. Module request JSON remains opaque to Python.
Neither method establishes whole-Core admission or image/source equivalence.
An external process owner supplies execution lifetime and timeout handling.

The output allocation also serves the HIA JSON decoder's duplicate-key
workspace. Its tail may change even when the packet is shorter. The adapter
retains that entire tail and makes no unchanged-A5 assertion about it. The
larger scratch allocation does not increase the 8 MiB output transport bound
or any existing per-module compiler capacity.

## Composition requirements

The caller retains complete original-Core admission, budgeted function-body
and resource checks, and the existing object frontend's checks. The selected
HIA projector owns partition, call/interface and request serialization policy.
This adapter performs only allocation, one native invocation, full capture and
byte-frame validation. It does not provide the full self-hosting pipeline.

## Validation scope

The adapter controls use a synthetic Python entry with real ctypes buffers.
They exercise one-call behavior, complete initialization and captures, changed
scratch tails, retained refusal statuses, source mutation detection, incomplete
buffers and input refusal before entry. They map and execute no native code.
Actual native projector qualification is a separate observation using the
complete HIA-built image and complete ordinary input documents.
