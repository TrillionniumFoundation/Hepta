# Preserve the complete MCP operation deadline

The source parent is `f4777644ece3bda58a7d19cfe106170708470f18`.
Its stdio transport restarted the response timeout for each accepted-operation
poll and each discovery page. A peer could therefore return a completed result
after the original operation deadline. The same client performed a blocking
single pipe write and did not check its returned byte count. A non-reading peer
could hold the client past its deadline, and a partial write could leave an
incomplete request on the stream.

The repair keeps the default 180-second operation allowance and the existing
close windows. One monotonic deadline now includes request serialization,
every partial write, response reading, accepted-operation polling, and all
discovery pages. Nonblocking pipe writes retain every byte. A failed transmission
prevents a new frame on the damaged stream; the caller must reconnect and
recover its original request. A completed response already buffered after the
deadline is not promoted to an in-budget result. Blank lines and their following
buffered response are consumed without waiting for another write from the peer.

Both outer JSON-RPC messages and typed HIA envelopes carried in text content
reject duplicate fields, nonfinite constants, and numeric exponent overflow.
Ordinary descriptive text can still precede a well-formed typed text envelope.

## Executed regression evidence

`tests/test_hia_agent_native_transport.py` starts actual newline-delimited stdio
peers. It covers unchanged-body replay, a shared poll deadline, a shared
discovery deadline, a blocked input pipe, a complete multimegabyte Unicode
request, buffered replies, a blank-line prefix, and ambiguous/nonfinite
responses. The peers implement transport only and execute no HIA code.

The original source and the repaired source are run against the identical
test file. Their complete outputs and file digests are retained in
`regressions.json`. The separate fresh-model observer's original controls are
run with the repaired transport; `fresh-observer-compatibility.json` records
their exact source digests and output. These checks establish the client
boundary and compatibility. The common native installation, actual model task,
loaded-machine-byte validation, and restart/rollback retain their own gates.
