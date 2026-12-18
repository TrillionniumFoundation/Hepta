# Explicit complete argument-record journal profile

`current-full-argument-journal-v1` is a separate source experiment. It leaves
the default driver, existing 32-byte profile, all 60 cold phases, original
budgets and installed selection unchanged.

The original driver admits at most 128 u64 arguments per node. This profile
changes only the existing argument-only journal coalescing threshold from 32
to 1024 bytes. Payload records retain their old archive transitions. Every
record byte, execution, encoder, independent decoder, full-byte comparison,
physical back-reference read and digest check remains present.

The exact complete 70,608-byte parent author has SHA-256
`a055d27ad4652c8a8941be31b8b8e7a9204b0e07576c7a5ba6b80fc1a1b561fc`.
The transformation requires that source and recovers it byte for byte. All
74 functions remain; only one constant in `journal` changes. Generated HIA
retains the original module label and every unrelated Core field, under the
new source path `cold_qualification_driver_argument_records.hepta`.

The temporary argument scratch is `[62064, 63088)`, below the archive SHA
buffer at 65537 and inside the original required 4 MiB workspace. The whole
record is copied to the existing archive buffer at 700000 before encoding.
The later result header reuses `[62064, 62128)` only after this archive has
completed. The original 16 KiB chunk limit and every buffer guard remain.

```sh
python -B -m tools.generate_hia_cold_argument_record_driver
python -B -m tools.generate_hia_cold_argument_record_driver --check
python -B -m unittest discover -s tests -p test_hia_cold_argument_records.py
```

Nine source controls cover all 129 admitted argument counts, full logical
journal bytes, continuations, payloads, failures and result-header reuse.
They verify complete Core and source inverses and reject unrelated changes.
These controls make zero native entries and establish no performance pass.

The motivating private Core source `7a1a1605121ff47e` passed its original
seven-stage construction and native-only source export. Its full60 gate
still timed out at 180 seconds under the recorded one-CPU quota. The original
failure and raw trace are retained. New native evidence must bind the new
source, all actual producer outputs and complete journal bytes independently.
