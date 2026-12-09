# Bound Python adapter input reads to actual regular descriptors

The unchanged 5f3 source reproduces three blocking reads: a FIFO inserted after receipt fingerprinting, a FIFO inserted before the wheel ZIP parser reopens the path, and a FIFO used as prepared PEP 517 metadata. These are Python development/ABI adapter boundaries, separate from the native HIA syscall capture implementation.

The repair admits the opened descriptor before reading, uses nonblocking opens, and closes the descriptor even if stream construction fails. Generic fingerprints read at most the original stat extent plus one byte. Receipt declarations are checked against the caller limit before hashing, and both initial and terminal fingerprints enforce the receipt extent. Receipt bytes remain bound to the complete physical stamp, exact digest and repeated-capture identity.

The wheel ZIP parser receives the admitted descriptor. Prepared metadata has a fixed small expected extent, with descriptor and path readback. Stable hardlinks and the existing owner semantics remain accepted. Prepared metadata also retains its existing stable-symlink behavior; this is explicit and does not change the stricter receipt/fingerprint path policy. No production HIA source, native executable, previous source pin, original test body or qualification deadline changes.

## Validation

The same14new controls against the actual unchanged5f3 implementation produce6passes,5assertion failures and3external-deadline errors. Against the repair, the strict runner passes all63controls:14new input controls plus the original19trace,11default archive/frontend,10source snapshot and9wheel-publication controls. There are no skips. Four independent late-mutation/error-cleanup controls also pass against the exact frozen source hashes.

The original negative result and full logs are retained. Early sparse-checkout harness dependency errors are retained separately and are not attributed to the product. This change does not qualify the complete native distribution and does not close adjacent Python source-snapshot, source-contract or private trace-log read paths. The successful5f3 native cold replay continues to describe exactly5f3.
