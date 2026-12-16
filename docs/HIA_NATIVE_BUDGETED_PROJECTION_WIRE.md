# Native budgeted whole-Core projection transport

The HIA projector emits a versioned byte transport for the existing budgeted
Core JSON frontend. `hepta.hia_native_budgeted_projection_wire` reads its
framing and preserves every request byte. It does not parse or reconstruct
JSON, verify Core, produce objects, or load machine code.

## Version 1 layout

All integers are unsigned 64-bit little-endian values.

| Offset | Field | Required value |
| --- | --- | --- |
| 0 | Magic, 8 bytes | `HIANBP01` |
| 8 | Version | `1` |
| 16 | Module count | `1..64` |
| 24 | Public-module index | Less than the module count |
| 32 | First request length | Nonzero; all payload bytes must be present |
| 40 | First complete request | Exactly the preceding number of bytes |

Each subsequent module has another length followed by its complete request.
The consumer requires complete consumption of the supplied immutable byte
string. It rejects unknown versions, impossible module inventories, empty or
truncated requests, and trailing data. The complete transport, including all
headers and lengths, is at most 8 MiB. A producer scratch allocation of 16 MiB
does not extend this output bound.

`decode_native_budgeted_projection_wire(raw)` returns ordinary immutable data:
the public-module index and a tuple of exact request bytes in module order.
`module_count` is derived from that tuple. `output_profiles` selects `elf` for
the declared public module and `flat` for every other module; the public
module is not assumed to be the first module.

## Admission and source relation

The decoder establishes only the transport's structure. Constructing its
dataclass, decoding a byte string, or comparing hashes cannot establish that
the original source was admitted or that the requests cover it completely.
The surrounding pipeline retains the complete original-Core admission,
budgeted body/resource checks, and the existing object frontend and linker
checks. The selected HIA projector owns partition coverage, import/export
relations, and the source-to-request transformation.

This transport is distinct from the older scalar workspace `HIAMODC1`
format. It does not enlarge the producer's current per-module limits of 128
definitions plus imports, 1,536 blocks, or 8,192 operations. The new projector
also retains its explicit whole-input limits of 1,024 functions and 16,384
call sites.

## Verification scope

Finite data-only controls cover immutable input, version and module bounds,
every framing boundary, complete consumption, public-module ordering, and
the total 8 MiB boundary. A separate comparison frames the two existing
whole-compiler requests and checks that their 755,162 and 518,611 bytes are
preserved exactly. These controls do not execute an HIA projector, qualify
a cold bootstrap, or transfer prior native execution qualification to a
different source or producer.
