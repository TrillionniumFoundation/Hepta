# From HIA examples to byte-checked products in a local MCP session

This optional service connects [source planning](CONTEXT.md) to [direct emission](CONTEXT_PRODUCTS.md).
The smaller [planning service](CONTEXT_MCP.md) remains available on its own.
There is no registration in the default service.

Use a trusted Linux x86-64 development checkout with the pinned dependencies
and either local compiler from the direct build trial. Pass an absolute
compiler path once to the operator process. A client cannot choose paths,
commands, import code, or pass a machine-code packet to the builder.
The client supplies typed HIA inside a request. The backend regenerates
the packet from the selected plan. It runs the recognized local compiler,
fixed HIA emitters and linker in a temporary directory. The products are
returned as data. Neither object nor linked product is loaded.

```sh
D=experiments/hia_portable_agent
"$P" -IB "$D/context_product_stdio.py" --compiler "$FRAMES"
```

1. Call `hia_context_guide` with an empty object. It supplies the
   [record](context-records.json) and [image](context-images.json)
   requests, obligations and tool sequence.
2. Call `hia_context_plan` with `request`. Review the caller assumptions,
   features and objective. There is no implicit deployment decision.
3. Copy `proof_key` and `timing_key` from one candidate. Send these
   together with `request` to `hia_context_build`. Timing samples are not
   needed to build. A key identifies a context, not a proof or a benchmark.
4. Decode `product.object_b64` and `product.image_b64`, check lengths against
   the receipt and SHA-256 against the original plan's reference. The receipt
   binds canonical Python JSON of the request with sorted keys, ASCII escapes,
   compact separators and no trailing newline. Extra whitespace in an input
   JSON file is outside that identity. HIA source strings are preserved.
5. Add the entire `product` to the same build arguments and call
   `hia_context_check`. The service re-emits and compares all fields and
   bytes. The same logic and tools are used twice, so correlated errors
   require an independent verifier. Retain the original on any mismatch.

## SDK replay

```sh
"$P" -IB "$D/context_product_trial.py" "$X" "$FRAMES" | cmp - "$D/context-product-mcp.json"
```

[Recorded run](context-product-mcp.json) used SDK 1.29.0 and protocol
2025-11-25. Each compiler completed two fresh stdio sessions. Each session
sent 36 requests, with 19 successes and 17 expected refusals. These included
a changed workload, inconsistent keys, a client-supplied compiler field,
modified bytes, changed receipts and an unavailable execution method.
The SDK may log an unknown tool warning to stderr for the last control.
The seven distinct products matched across both compilers after excluding
only the compiler identity in each receipt. This trial compares the actual
returned bytes. It does not measure a target machine, establish caller
assumptions, execute generated products or change deployed code.
