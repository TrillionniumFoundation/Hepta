# Native assembly presentation

The separately pinned `assembly_renderer.hepta` image translates explicit
primitive Core v6/v7/v8/v9 bytes into canonical `hia-asm.v1` text. It does not
select an object format, grant an ABI, invoke a compiler, or execute the
represented program. The existing Core JSON compiler frontend retains its
original flat, ELF and exec profiles and all original refusals.

An operator selects this image using `HEPTA_HIA_ASSEMBLY_RENDERER_MANIFEST` in
the ordinary SHA-bound native helper bundle. An ambient path or empty selector
is refused. The public `render_assembly` API first performs independent complete
Core admission, passes its canonical bytes to HIA, then independently admits
the returned text and requires exact canonical Core equality. Both source and
image custody are rechecked after that round trip. A native refusal does not
fall back to the hosted renderer.

The absence of a selector is checked against the active helper bundle before
either public representation routing or direct helper selection returns an
unselected result. Removing a previously bound parser or renderer selector
therefore refuses the call, including in a legal single-helper bundle. A normal
unselected call outside such a binding retains its hosted behavior.

Selecting the parser and renderer together lets ordinary Agent discovery and
candidate import use both HIA images. Source positions continue to come from
the parser's native records. Registry discovery reports parser, renderer and
position ownership separately. Python still owns object marshalling, position
presentation, independent Core verification, service state and transport.

The renderer uses the existing JSON arena byte ABI, a distinct source/image
manifest, an 8 MiB input limit and a 1 MiB output limit. Its single output
profile is text. Unselected behavior and compiler-facing image bytes are
unchanged. The matching cold compiler builder is
`tools/build_hia_assembly_renderer.py`; ordinary development tests do not grant
fresh cold qualification or whole-worker self-hosting.
