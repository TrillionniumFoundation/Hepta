# Original UUID-corrected native observation and negative-observer fix

The complete source candidate `7a6cb89c4693261be7b1583f16c5b370b7bff7f3`
was prepared by run [47347225475](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47347225475),
artifact 15849020369, and admitted byte for byte on the Mac.
Its source, all 36 Core programs/callers and all 72 objects were fully read;
2,540,162 original case bytes were unchanged from the preceding candidate.

Original native job `1a24156cb42-e37d-9d70` is FAILED, exit 1, without
timeout. It actually completed the two ABI scenarios and all 54 expected
positive calls. Its third target, the deliberately wrong-sum program, correctly
returned 11 and wrote the complete 30-byte output:

```text
HIA_DIRECT_AARCH64 case 0 113
```

The unchanged Linux observer requires exactly that 113 result. The Apple
observer had copied the expectation as 112, producing a false rejection.
The one-byte fix restores 113 and rejects correct-sum 112, duplicate frames,
extra resource frames and empty output as invalid negative observations.

## Preserved originals and executable regression

The ZIP contains all 55 original files / 2,814,672 bytes, including the complete
2,489,219-byte report, 12 command intents/streams/results and three actual linked
Mach-O files. Every command was complete and observed ECHILD. All original
archive members, CRCs, modes and full hashes were independently read; all three
images have the correct platform and one nonzero UUID. The original is never
relabeled as a whole native pass.

ZIP: 424,801 bytes, SHA-256
`52aab01eadede5df1e050ce63121fc2c0ec4bf027d365562a6759c62afc19c87`.
Inventory: 21,867 bytes, SHA-256
`4c924fbb1593819dfbf593d7f2481cbb718edc6e8f20ebb004b64a615c08bfa0`.
Physical nanosecond timestamps remain in their exact original JSON bytes.

Five new pure-file regressions use these actual originals and the preceding
missing-UUID archive. Against the original observer they produced one failure
and one error (1.469 seconds). With the 113 correction all five passed with no
skips (1.426 seconds). Both complete captured test streams and source pins are
included. The regressions execute no target image:

```sh
python -B -m unittest -v tests.hia_apple_native_observer_controls
```

The current prepared/native candidate must receive its own original execution
result. The command bounds remain 30/35/45/25 seconds and the outer native
bound remains 1200 seconds. The direct emitters, business Core, finite caller,
runtime policies and existing Linux profile were not changed by this fix.
