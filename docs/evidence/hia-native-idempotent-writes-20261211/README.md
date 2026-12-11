# Final native preparation: idempotent source writers

This evidence accompanies the five-source-file repair following the ordinary
prepare failure at public source `e1d7cf547857d5b4e6e5c8b9f4a555ffb9cc3c41`
(tree `8a69ebe20e84c69165dc2a878288b5b94677be0d`).

The locally reviewed implementation commit is `83a5c35e88bee06298d4a44135cb32f85f7bdb68`,
with source tree `d385bb7709ecd2f7997ec90e094ac8874d740091` and the public e1d7cf54 parent.
This is a local source identity, not a claim that a different future publication
commit has already been built or qualified. Public source freezing and explicit
consumer-source refreezing must precede another native prepare.

## Actual verification scope

The five new checks pass with no skips and no child-dispatch attempts. They are
ordinary source/AST, neutral temporary-file descriptor tests and a stubbed Worker
dispatch inventory. The catalog and cold writer still write genuinely changed
bytes and preserve complete stat identity when the bytes are already equal.
The entire original Worker and catalog main bodies retain complete AST inverses.

The broader three construction/factory checks were **not rerun** for this patch.
Their existing host assembly oracle dependency remains separately documented.
No native workload, negative native test, historical diagnostic, new prepare,
cold/install/delivery qualification, or installed Python authorization was run
or granted by these five checks.

## Retained second failure

`second-prepare-failure.tar.gz` preserves the original source-input, preseed,
preparation reports, stdout/stderr, complete owner requests/receipts and native
producer stdin/stdout, plus explicitly named read-only audit measurements.
It contains no generated executable images; the complete original output remains
at its original recorded location. All 61 preseed invocations and all 15 inner
preparation calls returned zero, but the outer ordinary prepare exited 1 after
394.694387565 seconds: unchanged full descriptor checks detected mtime/ctime
changes in two byte-identical source files. The fourth stage never ran.

The genuine `996012f5...` native stdout from that failed run is **not admitted
production**. No successful after-manifest or preparation-products record was
invented. The earlier 055720 failure and all original outputs remain unchanged.

Failure archive SHA256:

`22e04751bf50112b1d736287cced6f6f01b3d06f03849989aeea95274af2556c`

Its complete member manifest SHA256:

`772c67f152b0a3f6ac7a03896a1c8ff60e43a591749a668a86edcfdf56642165`

## Contents

`source-fix/` contains the eight unmodified source-repair evidence files,
including exact five-file patch, complete existing-source byte inverses/forward
replays, twelve protected-file comparisons, original positive-test log, and its
manifest. Its manifest SHA256 is
`101729cda2295951a2efa1963bf735ad985508a4253403ed516b3be1430aab64`.
`SHA256SUMS` covers every regular file here except itself. Original nested
manifests and original logs have not been rewritten to describe later outcomes.
