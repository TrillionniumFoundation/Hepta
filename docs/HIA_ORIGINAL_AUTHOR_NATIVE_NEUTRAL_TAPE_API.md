# Explicit native neutral tape routes for the original author

These fixed compiler-development routes are distinct from the ordinary author
and general HIA compiler. They operate only on the original substituted
`source_program(byte_word_io=False)` and require separately supplied immutable
manifest and SHA pairs (existing historical image pins). Native source
resources are packaged; external images and manifests are not.

* Stage A: `document_native_original_flat_author_final_v2_graph_root_tape`.
  27 explicit pairs; native root token tapes for 2,782 original expressions.
* Stage B: `document_native_original_flat_author_final_v2_graph_span_tape`.
  27 explicit pairs; root and interior node ranges, attached to 4,068 actual
  Builder expression visits before and after unchanged native serialization.
* Stage C: `document_native_original_flat_author_final_v2_graph_span_module_tape`.
  28 explicit pairs; native module/function skeletons, original typed root
  slices and canonical module token stream. Uses the span owner, not an
  additional root owner. Full original witness and verifier stay independent.

The original host AST semantic objects and ordinary Builder remain. These
routes do not replace general parsing, default authoring, Agent/runtime,
or grant current cold admission. No generic input or dispatch is added.
Prior standalone #2282/#2284/#2286 and live-overlay evidence must not be
substituted for the actual same-sdist source and installed proof.

Detached qualifier names: `qualify_hia_original_author_root_tape_live.py`,
`qualify_hia_original_author_span_tape_live.py` and
`qualify_hia_original_author_module_tape_live.py`.
Use their exact original argument contract, CPython 3.12.16 with assertions,
an independently pinned support SHA, actual extracted source root R,
and actual package root P. Explicit scope is candidate-source (P=R)
or candidate-installed (P is the isolated installed wheel). No checkout
fallback, and native receipts are compared without normalization. Only
independently bound support/scope provenance differs between candidates.
