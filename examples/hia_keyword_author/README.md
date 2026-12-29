# Native HIA keyword initializer author

This example removes one more input to the native compiler replay. A v9 HIA
program turns a 103-line word list into the entire keyword initializer. The
standalone rebuild never reads the reference `selfhost_keyword_table.hepta`
and never imports the Python compiler generators. It uses the adjacent
`hia_function_author` example to build the keyword compiler and then uses
that compiler to rebuild the author, initializer source and machine image.

## Rebuild on Linux x86-64

Start with the reviewed classic executable compiler with SHA-256
`763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`.
Choose a fresh output directory outside the checkout.

```sh
sh examples/hia_keyword_author/rebuild.sh "$COMPILER" \
  examples/hia_bootstrap "$NEW_DIRECTORY"
```

The script copies five bootstrap sources, each with a `.hepta` suffix.
They are `selfhost`, `scalar_leaf_native`, `selfhost_keyword_bundle_packer`,
`source_build_bootstrap` and `keyword_frame`. The native author supplies
the sixth input, `selfhost_keyword_table`. The existing 17-product replay
still checks its original input hashes, including the newly built table.
The shell provides transport, limits, file digests and comparisons. Native
HIA executables handle source generation, compilation, framing and packing.
Only consume results on success. A failed run may leave partial files.

## What the author computes

The input concatenates `format.hia.inc` and `keywords.txt`. The format
contains the unchanged initializer entry point and word writer extracted
once from the reference source, plus ten small assembly text fragments.
The twelve fragments end in `@`, with one LF before the word list. The
word list was initially transcribed from the classic compiler vocabulary.
Each word occupies one LF-terminated line, with 1 to 32 bytes drawn from
`a-z`, `0-9`, dot, hyphen and underscore. Line order assigns IDs 300
through 402. The format and words are pinned for the compiler replay.

The author rejects duplicate spellings. It groups words by byte length
while preserving their original indices, computes 33 absolute bucket
offsets and counts, then lays out 103 padded 48-byte records. The generated
initializer clears the magic word, emits the remaining 691 words in six
functions and writes the magic word last. Each function reuses existing
SSA constants by value. The input fragments contain none of those six
generated functions.

| Author workspace range | Use |
| --- | --- |
| [0, 5536) | Packed table |
| [8000, 8104) | Fragment offsets |
| [9000, 13112) | Up to 257 value and SSA ID pairs |
| [15504, 15520) | Output position and current ID |
| [16000, 20944) | Input records in original order |

The generated initializer targets [1016592, 1022128) in the compiler's
unchanged 1 MiB workspace. The author and initializer run separately.

## Independent observation

From the checkout matching a completed cold report, run the observer with
that report's SHA-256, its original nested report and B3 still present.

```sh
python -I -B examples/hia_keyword_author/observe.py \
  --cold "$COLD" --cold-pin "$COLD_PIN" --output "$NEW_DIRECTORY"
```

The observer uses the admitted B3 to derive the seed and independently
compile the author and reference initializer. It compares the 74,163-byte
generated assembly and 68,165-byte machine image with those references.
Ten malformed inputs must return status 2 and empty output.

The observer also prepends the HIA test entry in `probe.hia.inc` to the
initializer functions. B3 and the rebuilt keyword compiler must produce
the same executable probe. It runs the initializer in a 1 MiB buffer
prefilled with byte 165. The observer checks every byte against a separate
layout calculation, including both surrounding regions. It repeats this
check for an equal-length spelling change, a 32-byte word and two exchanged
IDs. These controls test the generated table only. They do not change the
compiler vocabulary used to build the replay.

`evidence.json` records the run against Hepta
`c53a47f1727609d48b5a8464fc41dfc03d2b9bc7`. This is an opt-in example.
The local author, template and vocabulary are pinned separately from the
cold source contract. The compiler seed, remaining sources, deployment
tools, qualification and default source-generation path remain dependencies.
