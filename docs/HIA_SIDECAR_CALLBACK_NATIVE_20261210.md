# HIA sidecar callback policy successor

This component moves framing and result decisions for the three sidecar callbacks into the existing HIA capability owner. It does not add a native source path and does not qualify the complete cold, installed Worker, or final release.

## Changed behavior ownership

The original carrier group is `hia_sidecar_generation_sidecar_canonical_future_packer` in `tools/hia_generation_canonical_sidecar_native_bridges.S`. The three original callback intervals are 0x845..0x8cc (notify), 0x8cc..0x948 (cleanup), and 0x948..0x9c6 (bridge notification).

The HIA owner now constructs both 192-byte `HIAPFC01` requests and the 64-byte `HIABFN02` request. It owns the notification flag bit, workspace pointer mask, low-32-bit native status interpretation, notification return truncation, cleanup identity comparison, bridge result predicate, and scalar return selection.

A private 128-byte `HIASCB01` frame returns a 256-byte result. When a native call fails, HIA returns the final scalar without asking the transport to read the response. A successful call first requests an 80-byte bounded response capture and then evaluates that captured data. The transport implements only those fixed capture/call/cleanup effects. The original output capacities remain 32768 and 8192 bytes, with 256 bytes of original workspace. A 416-byte private local stack frame carries the added policy exchange.

All 40 original owner functions remain complete; the original entry is retained as `f0_before_sidecar_callbacks`. Other input formats reach that original entry. All nine other carrier groups remain byte-identical. Existing owner and bridge displacement slots retain their original offsets. Original packer semantic helpers f0, f2, and f18..f24 remain byte-identical; the fixed prefix writer now carries the new callback transport.

## Five native source endpoints

The complete before/after identities are recorded in `HIA_SIDECAR_CALLBACK_NATIVE_20261210.json`.

- Existing HIA capability owner.
- Existing HIA canonical sidecar packer.
- Existing assembly carrier source.
- Existing canonical sidecar release metadata.
- Existing stage21 release graph.

The graph retains all 1250 nodes, operations, edges, and its single publication. Exactly 20 equal-width digest or extent literals change. Eighteen bind the nine changed source/image/packet subjects, and two bind the complete metadata. All 392 original comparisons execute in the final replay.

The previous metadata described an older compiler even though the retained graph already used the current compiler image. This successor explicitly records the actual current selfhost source and compiled image, as well as the new sidecar endpoints. It preserves the complete old metadata and graph in a fixed predecessor fixture. No older qualification is attached to the new product.

## Actual observations

The component uses the existing native source builder as a fixed tool input:

- 819827 bytes, SHA256 `a269d454dbad5ec5ed9b7ab2e2fa6c43b34ff58f0324ae2e234d84a6bc4071fb`.
- Fixed compiler image: 646696 bytes, SHA256 `cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03`.

Eight actual native compilation calls build the old/new owner and packer twice. Both original compiled images reproduce their complete historical identities.

The complete stage21 observer performs 117 sealed native process calls: original full graph, bounded successor discovery, and strict successor replay. Each run executes all 1250 nodes and 392 comparisons. The old product is reproduced exactly. Discovery only substitutes registered expected digest/extent values; it is not a qualification of the old graph. The strict replay accepts the complete candidate graph without a comparison allowance.

After writing the complete new metadata and graph, a separate 39-call execution reads current physical sources without historical substitutions. It again executes every node and comparison and produces the identical new DSO:

`hia-generation-sidecar-component.so`, 6247184 bytes, SHA256 `c87dc2b7f0654e269ed430db248919e611a0291f4011ee23a11a13faa79927a1`.

The six exported C symbols and three imported C symbols are preserved. Complete object relocation records are read from the actual object. Stage24 remains unchanged for independent final integration.

The final combined test run contains 30 methods:

- 13 complete-source and HIA policy methods; 1024 native observations.
- Five actual callback ABI methods; 660 original/new observations.
- 12 full predecessor, graph, source, evidence, ABI, scope, and refusal methods.

The ABI controls link the original/new callback machine code to a private native HIA receiver and a fixed cleanup effect counter. Those instrumented images are test fixtures, not release products. Tests cover both flag values, every status bit, full-word scalar boundaries, identity match/mismatch, and unreadable response pages on error paths.

All 30 methods pass with no skips. The complete captured set of 9960 source/evidence/image files retains its bytes and nine descriptor identity fields across the test run. The final graph has its own 120-file complete capture and terminal readback.

## Strict full-file predecessor API

`tools.hia_sidecar_callback_release_binding` exports:

- `NATIVE_PATHS`: exactly the five existing native paths.
- `predecessor(path, raw, root)`: checks a complete registered endpoint and returns its complete original bytes.
- `predecessors(read, root)`: captures and checks all five current files together and returns their full predecessors once.
- `checked_relations(root, read=...)`: requires the complete current endpoint and reports all before/after identities.
- `generated(root)`: authors only the metadata and stage21 graph after reproducing and checking the complete source successor.

The batch API is intended for the next source-history layer. Historical bytes belong only to the explicit retained-reader view. Actual producer capture must continue to read current physical source descriptors.

The fixtures bind the complete old source/metadata/graph bytes. Evidence blobs, source authors, and executed binder bytes are captured and checked. Unregistered source or metadata changes, changed graph consumers, unknown products, mixed five-file endpoints, and terminal readback drift are rejected.

## Reproduction and scope

Exact construction observers are stored in `hia_sidecar_callback_evidence/`; they retain the original 1830-second graph budget and 120-second per-native-call boundary. Their fixed output directories intentionally refuse reuse. Use a new isolated working directory when repeating an observation and preserve the resulting new identities and report instead of relabeling these records.

The three test modules are:

```text
tests.test_hia_sidecar_callback_policy
tests.test_hia_sidecar_callback_transport
tests.test_hia_sidecar_callback_release_binding
```

They require the actual native double-build directory, instrumented native receiver directory, fresh observation directories, and the final strict graph report. The exact environment and commands are recorded in the machine-readable component record.

The authoring and observation code is host support. Installed behavior is carried by the HIA owner and fixed native transport. This component does not assert that all remaining assembly policy, final source generation, complete cold qualification, or installed 11-tool behavior has closed.

Failed author/observer setup attempts remain in their original isolated directories. These include the initial literal-prefix interpreter's seven-byte tail assumption, the test receiver's initial non-entry ABI, and the discovery observer's original duplicate extent-consumer assumption. They do not grant qualification and were not overwritten.
