# Independent VM candidate v2: semantic controls only

Base: F19 4f50c998f1f8495327e412fc7722f8fb7cdc7943. This data-only evidence tree does not publish or integrate the product candidate and contains no workflow files.

The eight complete before/after source files and exact diffs are retained. The only cached values are immutable program decoding and per-function basic-block mappings. Every execution creates fresh machine state and continues to call the original VM operation and tick functions. The derived invocation's AST reverses exactly to the original invocation except for its static block lookup; live method/default guards preserve fallback behavior. No execution result or native opcode result is reused.

The factory rejects implicit default-native package consultation. Added semantic controls poison native constructors and cover original operation identity, changed operation/invoke code, omitted versus explicit depth, foreign-function error precedence, every original step boundary, interrupts, and cached-bound-method lifetime. The bootstrap VM entry additionally preserves the real request/output/state buffer ABI. Historical source reconstruction stores complete predecessor bytes and validates both inverse and forward replay; historical bytes are not executed as the current observer.

Actual durable ROG result: 24 tests PASS in 2.481 seconds, process wall 2.6335454369545914 seconds; Python 3.14.4. The exact command, stdout, stderr, source before/after hashes, start request and full terminal receipt are retained. All eight source hashes remained stable.

Source48 and Source71 remain OPEN. Their complete original gates, 7574 and 15830 derived cases, independent VM authority, and 1800-second budgets are unchanged and have not yet been passed by this candidate. Source72 was an original missing-report dependency after Source71 timed out. The prior local Source3 execution was lost during host reset and remains UNKNOWN_INFRASTRUCTURE_RESET. No previous candidate's performance numbers or success are inherited.

This is a development test/observer optimization. It is not a production-native or NDU performance result.
