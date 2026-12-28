# Formal native Store product acceptance on 5adee01

The original product gate ran on clean source
`5adee01b4d338cbe79b116b78bb8c8b8799c087f`, tree
`cd72686bcbbfa7f44994febb403632ed54a42a23`, on Linux x86-64.
It returned **`NATIVE_STORE_PRODUCT_PASS`** in 187.15844254288822 seconds.
All 13 product tests and all three unchanged native consumer methods ran;
there were no failures, errors, skips, expected failures or unexpected successes.

The complete [original qualification](qualification.json) retains the source
digest map, the selected installation and both suite counts. The complete
[original test log](tests.log) names every test. The
[selected manifest](native-store-manifest.json) binds the engine, initializer
and four HIA modules. These files are exact copies, not edited projections.

| Original item | SHA256 |
| --- | --- |
| Product qualification | `960e770abbf02cf26cf3fd8fdc7ae8da702731ce482b8d8c62c2097b4d2f5556` |
| Complete test log | `e343f7166dda068437cd621784d172f435bd177accb5c301deade786f260e1c7` |
| Selected installation manifest | `90758692bdfe4bc5e166ffdfa9db2cf62f242bae3f794921cb407f42d6d2151d` |
| Original 7877bdf engine qualification | `d317148d580b567bdcaf9a04275b79b0dc75dd5c71a3c5773ac64126869e0a1d` |
| Original 50,883-byte source bundle | `9a8b753d9f13f89ccd7a9e0d45c1964f109d45174863644ca25b03a092478b3e` |
| Original 266,400-byte evidence archive | `109cdb8408f062359302b7ee69f509e8c0251730691063991c27c0f4fdbc7f42` |

The source guard checked all 6,288 tracked files against their raw Git blobs
and owner execute modes, with inventory SHA256
`cc05385e904a9e4152277bebc4494e72ed1cb0841b2634be17ed131c5aa35e87`.
It rejected hidden index flags, ignored/untracked files and Git source override
variables. Source, original engine report and selected image custody were
rechecked after the tests and remained stable.

The retained durable job `1a2becb9ae5-49c7-d94b` ended with exit 0,
confirmed terminal publication, complete and durable stdout/stderr, and no
timeout or cancellation. The evidence archive contains both full original
qualification reports, this test log, the selected manifest and the original
source bundle. It contains no executable engine or generated compiler image.

## Accepted product behavior

The actual current `AgentStore` constructor and ordinary Worker CLI now accept
an operator-pinned native Store selection. No test replaced that constructor.
Every selected test forbade SQLite connections through an audit hook.
The native engine owns persistent transactions and WAL publication. Python
still owns transport framing and the bounded 256 KiB managed-lease projection.

The product tests covered initialization death before and after native namespace
publication, generation-zero recovery, nonzero-state refusal, read-only
snapshots, custody drift, old SQLite/partial-state refusal, actual Worker
process restart/replay and interruption after an artifact effect. Managed
leases used an actually compiled and adopted native program, deaths before
and after commit, six processes acquiring the same lease, and a real native
invocation interrupted after its effect. The unknown invocation stayed fenced
and retained its lease.

The unchanged consumer methods covered the complete u8 workload through all
Agent tools, lease survival after rollback, and actual compile/adopt/invoke/
replay/release/restart. The two suite times were 86.485 and 99.129 seconds.

## Exact boundary

Default callers still select SQLite. Existing SQLite and unbound historical
native directories are refused; no database migration was attempted. Native
selection failures do not fall back. Other producer/helper combinations remain
outside the admitted first profile. These tests qualify the Python API and
one-request Worker CLI on this source. They do not attest to a whole native
Worker, complete HIA toolchain ownership, Rust MCP selector integration,
cross-host use of this Store profile, or production activation.

The [product guide](../../HIA_NATIVE_STORE_PRODUCT.md) gives the exact publisher,
operator fields and rerun command. The separate
[7877bdf ownership inventory](../../HIA_TOOLCHAIN_OWNERSHIP_7877BDF.md) remains
the historical snapshot for its original M3 chain; its pre-product Store
boundary is superseded only in the explicit profile qualified here.

Earlier development controls and their fixture corrections are not relabeled
as this pass. The final 13+3 gate reran on the exact clean commit above. Adding
this evidence to Git does not change that original tested commit identity.
