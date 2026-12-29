# Offline HIA authoring experiment

Run in a clean Linux x86-64 checkout of Hepta
`a3b05d17d91020620cb13b0b07c62a414d56752e` with the project's Python
dependencies. Use an existing private G3 directory from the compiler
generations experiment. Its regular executable `flat` must have SHA-256
`c0741c1214d58e4af2bcb2dbb51027585c329ae61f0689162f8a89982cca20f0`.
Keep `HEPTA_*` variables unset. `ROOT` is the checkout and `G3` is the
directory. The three experiment sources can also be staged together outside
the checkout.

```sh
cd "$ROOT/experiments/hia_author_agent"
python3 -IB qualify.py "$ROOT" "$G3"
python3 -IB bridge.py "$ROOT" "$G3" --describe
```

## First request

Without `--describe`, send one UTF-8 JSON object per line and read one
reply per line. End the stream with EOF. No background server is needed.

```sh
python3 -IB bridge.py "$ROOT" "$G3" <<'JSON'
{"schema":"hepta.experimental.hia.author.v1","tool":"describe","arguments":{}}
{"schema":"hepta.experimental.hia.author.v1","tool":"diagnose","arguments":{"source":"hia-asm.v2 hepta.hia.program.v9 learn\nfn increment(x:u8) -> (u8) effects() entry(start)\nblock start(*)\n  one:u8 = const +1\n  answer:u8 = int.add.wrap(x,one)\n  ret(answer)\nend\n"}}
JSON
```

The second request deliberately uses an invalid decimal literal.
`ok` reports whether the tool handled the request. Only
`result.accepted` reports success of assembly diagnosis. Read
`result.diagnostic` for the original language refusal. Inspect
`result.proposal` and its exact source range before requesting a repair.
Keep the original bytes and their SHA-256. A client must compare the
returned source digest with the exact UTF-8 string it uses, without newline
translation. There is no source store.

## Tool surface

Every envelope requires exactly `schema`, `tool` and `arguments`.
`describe` returns required argument names, runnable example requests,
the checked grammar profile and existing CLI actions. All tools after
`diagnose` below require both `source` and its lowercase `source_sha256`.

| Tool | Additional inputs | Result or constraint |
| --- | --- | --- |
| `describe` | None | Use `result.examples` directly as new requests. |
| `diagnose` | Only `source` | Accepted Core identity or the original refusal, native range readback and advice where available. |
| `read` | `start_byte`, `end_byte` | Half-open UTF-8 byte interval. Lines, code-point columns and byte columns are one-based. LF advances the line. |
| `convert` | `to` set to `hia-asm.v1` or `hia-asm.v2` | Re-admit output and require byte-identical canonical Core. Preserve the inverse record. |
| `restore` | `original_sha256`, `inverse` | Input is the converted source. Replay conversion and require the canonical inverse and original bytes. |
| `repair` | Exact `proposal` from a failed diagnosis | Re-diagnose and re-assemble before returning a new string. No mutation of the original. |
| `edit_query` | Ordered `selections` | Get a compact display and a source- and query-bound `ticket`. |
| `edit_apply` | Exact `ticket` and a JSON `response` object | Rebuild the query, apply the selected fields, reverify the module and render in its original assembly version. |

For example, use `describe.result.examples[2]` for a single site, then
submit its original source and source digest with the returned ticket and
`describe.result.edit_response`. For two sites, use the same example with
`selections` replaced by `describe.result.batch_selections`, then use
`describe.result.batch_response`. Selection order supplies zero-based site
indices. Single responses replace only the requested fields. A batch must
cover every site once and passes or fails together. Even a comment-only
source change requires a fresh query.

## Ownership and limits

- `author.hepta` is the only submitted-to-G3 program during ordinary bridge
  use. Its 26,218-byte flat image is pinned to
  `ac610159f85fa1574c1fc8265719504e75ae3f147f442f0a7749d8620f29d178`.
  The existing private image loader maps it with the Linux x86-64 ABI.
  Mode V consumes canonical, admitted v1. It emits a v2 header, copies
  matching entry parameters with `(*)`, and shortens eligible typed scalar
  literals and direct calls. Mode L reads exact spans and endpoint coordinates.
  Mode P splices bytes for inverse replay and proposed repairs. Each packet
  is an operation byte, three little-endian u64 values (source length,
  start, end), source bytes and any replacement bytes. These are internal
  trusted calls. User input cannot select raw packets or executable paths.
- The Python bridge uses `hepta.hia_agent_assembly` for admission, original
  diagnostics, canonical v1 and normalization provenance. The returned
  provenance digest describes the input-to-canonical-v1 mapping. It is
  separate from the reversible output record. The v2 spelling and the
  original formatting can differ. The inverse includes original text and may
  contain comments. Treat it like private source code.
- `tools.hia_source_locations` supplies an existing unique v1 location where
  available. Otherwise the bridge preserves a parser or checker span, which
  may cover a line. Missing spans remain unknown. The original diagnostic
  retains all related locations. The extra native projection of parser
  related spans is capped at 16. Repair proposals cover a v2 declaration,
  a leading decimal plus and an empty non-entry block argument list, only
  if the entire candidate passes. Confirm intent before using one.
- `hepta.hia_edit_query` and `hepta.hia_edit_batch` retain their original
  verification and size budgets. Edits normalize formatting and can change
  behavior. Hashes and tickets check consistency, without authenticating a
  caller. Keep the independently trusted original source digest for restoration.
- Inputs are bounded to 1 MiB of UTF-8 source, 16 MiB per request including
  LF, and 1 to 16 selected instructions. An oversized line closes the stream.
  The bridge requires a trusted local checkout, interpreter and G3 build.
  Pins cover the listed direct dependencies, not every transitive dependency.
  There is no execution of user programs, deployment, MCP registration,
  networking, proof of equivalence for edits, or change to Worker selection.

## What qualification checks

`qualify.py` compares public CLI diagnostics on a good and a bad program,
checks all 36 existing source-location refusals, requires exact primary
ranges for the 24 uniquely labeled cases and records any missing primary
ranges separately. It converts and exactly restores the corrected fixtures
in both directions, including CRLF and non-ASCII examples. It checks three
reviewable fixes and exercises the real single and batch edit implementations.
The reference interpreter runs only fixed trusted fixtures to check their
changed behavior. A fixed buffer-ABI specimen is assembled through G3 in
both spellings and must yield the same pinned 328-byte image. The script
also checks malformed requests, wrong digests, altered inverse records,
overlapping or incomplete edits and actual stdio replay. A failure aborts.
A successful report applies only to these tests.
