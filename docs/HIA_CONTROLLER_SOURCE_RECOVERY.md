# HIA controller source recovery

This change restores the ten filter sources used by the original 19-member HIA controller and adds a reproducible native component check for seven of them. Every restored filter is rendered from the current authoring code and the current 12-tool catalog. The existing eight stateful controller members are a separate integration task.

## Source baseline

The base is Hepta commit `d8c8bffb4f47933208fabf2b8a80e5adf826e4ea`, tree `c5ff68a2d18ccc6f1d3b1cc53dd7c913b3ab9fa3`. The historical controller reference is commit `a0d6c384250da3d19dccc235c46e303cb98a553d`. Its 11-tool catalog and installed images are not used to produce the current filters.

`HIA_CONTROLLER_SOURCE_RECOVERY.json` records the original Git blobs, complete current source hashes, native image hashes, compiler identity, component results, and pending qualification. The current catalog is 451,039 bytes with SHA-256 `6b6800f9033d8f1e54438b241be86f747f9cb2597258a14fbc478f0eec5b5e18`.

The changes are additive. The request, reply, negotiation, input-schema, verify-schema, URI and terminal HIA sources were missing from this base. The catalog, response-schema and terminal-receipt sources already match current authoring and are retained byte for byte. Two missing authors are restored: URI is unchanged from the original blob, while terminal uses the current JSON decode author and adds `hia_slot_status` binding to catalog SHA, request key and target slot. Existing terminal identity, exit-code, JSON-domain and schema responsibilities remain in place.

## Original controller transport

`tools/generate_hia_controller_stdio_packer.py` authors `controller_stdio_packer.hepta`. Its five transport templates are byte-identical to modes 0, 1, 2, 3 and 6 of the historical `generate_hia_mcp_stdio_packer.py`. The retained prefix fixture records the full original bytes and displacement locations. These five modes cover all ten filters in the 19-member controller. Other modes of the historical general stdio packer remain outside this component.

| Controller filter | Mode | Successful body after the 8-byte Core result |
| --- | ---: | --- |
| MCP request | 0 | Exactly 88 bytes |
| MCP reply, terminal, catalog; job terminal receipt | 1 | Bounded variable body |
| MCP negotiation | 2 | Exactly 112 bytes |
| MCP URI | 3 | Exactly 24 bytes |
| Input, response and proof schema | 6 | No body; first 72 input bytes initialize the schema workspace |

The transport still requires all four memfd seals, maps the input read-only, uses the original fixed workspace extents, zero-extends the Core `u32` result and handles interrupted and short writes. The original framing refusal is exit 2 with no output; output I/O failure is exit 4. The schema prefix passes all nine original control words to the HIA schema.

The test fixture uses the Linux UAPI values for `F_ADD_SEALS` and `F_GET_SEALS` when the Python build omits their symbolic names. It checks the actual kernel seal state before returning the descriptor.

## Reproduce the seven native components

From the repository root on Linux x86-64:

```sh
python3 -I -B tools/qualify_hia_controller_stdio.py --directory /absolute/new/output-directory
```

The output directory must not already exist. The driver captures authoring, test and Core source bytes before use; rerenders all ten full filters plus the packer; checks the current catalog and support description; builds B0 and the B1/B2 fixed point through the existing selfhost implementation; compiles the seven small filters and the packer; and executes the HIA packer to produce each ELF. It independently compares each resulting ELF against the original transport prefix plus the complete compiled image. The comparison does not supply the published bytes: the HIA output supplies them.

It then runs the original request, reply, negotiation, catalog, terminal, URI and receipt input domains, with two additional terminal cases for valid and mismatched slot-result bindings. Public executables receive sealed stdin under the original three-second consumer limit. The original private URI tests also execute unchanged against the freshly compiled flat image. This distinction is necessary because a semantic URI refusal preserves the private 24-byte sentinel buffer, while the public executable publishes only the result word. Empty and one-byte public input are rejected by framing before calling HIA.

At the end, the driver checks the captured source bytes and file identities again, as well as the compiled flat images and packed executables. Reports retain all per-call input/output hashes and the underlying compile and packing receipts. A failed attempt writes `FAILURE.txt`; it cannot produce a successful component result. Expected failures and unexpected successes are recorded explicitly and prevent completion.

Observed functional result:

| Check | Result |
| --- | --- |
| Native component cases | 26 passed; no skips, failures, expected failures or unexpected successes |
| Actual public ELF calls | 681 |
| Original private URI ABI calls | 525 |
| B1/B2 equality | 628,815 bytes, SHA-256 `b2cbc184621285bcff401cbe89236a5c5148866bdc762d1f6f4f82615ccce619` |
| Source and transport checks | 12 passed |
| Functional driver time | 57.861493 seconds |
| Functional report | 472,023 bytes, SHA-256 `8a7a575b165e0dbcee52e2f1913bdb1aa85e9d5bba1fcd502ec033b95cc0fb1d` |

This run used Python 3.12.16 and the current GNU ld seed link. It verifies these source-built components. The repository's separately required full cold-chain, Python 3.14, G3 and complete controller qualification are still required for activation.

The first driver attempt failed two URI harness assertions. Its report is retained in the evidence package. The corrected driver verifies both interfaces independently and keeps the full original URI case domain, including all byte substitutions and length/namespace refusals.

## Complete schemas and next integration

The three full schemas exceed the original fixed B3 producer's supported counts. They are preserved in full and select G3 before native execution:

| Source | Functions | Blocks | Instructions | Required producer |
| --- | ---: | ---: | ---: | --- |
| `agent_schema.hepta` | 126 | 1,588 | 6,352 | G3 |
| `agent_response_schema.hepta` | 186 | 2,401 | 9,446 | G3 |
| `agent_verify_response_schema.hepta` | 166 | 1,863 | 7,684 | G3 |

The functional driver rerenders and checks all three sources but does not compile them with the smaller producer. Source slicing, increased fixed-producer limits and fallback after a native failure are not used. G3 qualification must bind the actual compiler source/version separately from these controller input-source hashes.

The next integration steps are to build and qualify all three schemas with the admitted G3 producer, restore the eight stateful controller members with current interfaces, then run the original whole-controller installation, ordinary invocation, recovery and cross-repository gates. Existing installation paths and the old runtime stay active until those gates pass. This component result does not authorize legacy removal.
