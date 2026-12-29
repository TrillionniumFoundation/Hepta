# Author the HIA assembly renderer in HIA

The existing `tools/generate_hia_assembly_renderer.py` replaces the root
function of the Core JSON frontend and re-lowers its Python author AST.
This independent path works at the HIA assembly level. It removes that
Python author and its lowering machinery from this particular rebuild.
It keeps the existing source and machine image unchanged.

## Standalone rebuild

Use the reviewed Linux x86-64 HIA executable compiler identified by
`763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`.
This is the executable-profile compiler. Flat B3 has a different calling
convention. The script uses a shell and standard system utilities for file
transport, timeouts, SHA-256 and comparisons. All source composition and
compilation run in native HIA processes with an empty PATH.

```sh
sh examples/hia_renderer_author/rebuild.sh "$COMPILER" \
  examples/hia_bootstrap/core_json_frontend.hepta "$NEW_DIRECTORY"
```

Choose a fresh external directory. A failed run can leave partial files.
Use outputs only after the script succeeds. The script needs just the two
inputs above, `compose.hepta`, `renderer_entry.hia.inc` and the shell script.
It has no input path to `assembly_renderer.hepta`. With those five files
alone, the two rounds build the author, renderer source and flat image
independently. Inputs and outputs have fixed reviewed digests. No artifact
is installed or selected.

| Input | Role |
| --- | --- |
| `renderer_entry.hia.inc` | The complete 8,978-byte header and first HIA function taken once from the checked renderer. This independently editable fragment owns the renderer-specific behavior. |
| `core_json_frontend.hepta` | Existing complete 168,602-byte frontend. The author consumes its 39 shared functions from `f1` onward. |
| `compose.hepta` | Direct HIA v9 source. Scans the two modules, locates the root boundaries and emits the complete renderer. |

The input frame is the unmodified entry fragment immediately followed by
the complete frontend. The composer checks the v8 headers, module names,
82-byte root signature equality, helper boundary, final terminator and
output capacity. The packed u64 words in `header`, `renderer` and `frontend`
are little-endian bytes of the two assembly headers. `after_end` compares
five bytes with a newline, the word `end` and a newline. The two append
calls emit the entry and the shared tail. The format checks only cover
these pinned source shapes. The native compiler still checks the result.

## Reproduce the cold-bound observation

From the unchanged checkout that produced a completed cold report, use an
independently selected outer digest, its retained nested report and B3, and
an unused output directory outside the repository.

```sh
python -I -S -B examples/hia_renderer_author/observe.py \
  --cold "$COLD" --cold-pin "$COLD_PIN" --output "$NEW_DIRECTORY"
```

The optional Python observer admits the existing source contract, calls
B3 to produce the executable-profile compiler and runs the standalone
shell rebuild. It compares fresh source and machine bytes against the
checked target and an independent direct B3 compilation. It also invokes
the real HIA assembly frontend and the rebuilt renderer on four complete
sources, with Python supplying buffer transport. Two changes to actual
entry or helper constants must independently change the regenerated source
and compiled bytes. These changed images are never run. Four malformed
frames must be rejected with exit 2 and empty output.

The captured `evidence.json` records Hepta
`c53a47f1727609d48b5a8464fc41dfc03d2b9bc7`. Both rounds produced the
same 166,326-byte renderer and 221,255-byte flat image. The observer pins
the example inputs separately from the 2,198 cold-admitted files. The
example has no automatic release, installation or default-generator role.
The shared frontend's own author and the original compiler seed still
depend on hosted construction. Equality of these concrete products gives
no general program-equivalence proof.
