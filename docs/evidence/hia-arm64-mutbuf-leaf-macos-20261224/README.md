# Actual Mac ARM64 guarded exclusive mutable-byte leaf observation

Evidence-only snapshot from exact [Hepta source `21377b0cd9c492ff8f5e8883f648f541c67fa220`](https://github.com/TrillionniumFoundation/Hepta/tree/21377b0cd9c492ff8f5e8883f648f541c67fa220), [draft #1408](https://github.com/TrillionniumFoundation/Hepta/pull/1408), tree `cbf92fa63c2aa9ee44dc6cb237bcbe5b931893e3). Both complete separately emitted objects passed a supplied-object all-numeric/full-symbolic-memory proof (five UNSAT obligations per object), under an explicit external actual live exclusive writable allocation premise. That proof is separate from the physical observation below. No source, installed route, native selfhost or production behavior is changed here.

The admitted original primitive v8 Core only stores a single byte on its explicit unsigned index < length branch, returns zero on success, and otherwise returns the original sentinel without a store. Numeric extent, nonempty null and address-wrap status precedences match the explicit original Linux borrowed-byte wrapper. The complete emitted Mac text is 80 bytes, SHA-256 `a913de06e389e5ab4f37ae05ec7911b3099be829240455463b36b87ae4fb0182`. Original Mac object SHA-256 `77974a6148dcb982829172b7986f80dddc16adc01bc0c6e34707de7efc8fe2a0`.

An actual Mac ARM64 observer linked this exact original object against a small independent caller, using the existing direct ABI and mapping observer. The caller made one new private guard-backed allocation with no-access left/right regions and a nonexecuting writable middle region. Before each of the same 93 safe inputs it reset the whole buffer to an independently determined byte pattern plus surrounding canaries. It passed only the actual live allocated pointer or the five explicitly allowed null/empty/extent rejection cases. It deliberately supplied nonzero unused upper bits in X3 to exercise the actual low8 argument behavior. No fabricated numeric-overflow pointer was passed.

| Actual Mac observations | Count |
|---|---:|
| Safe allocated / explicit null/empty/extent cases | 88 / 5 |
| Correct actual packed ABI/Core results | 93 |
| Exact selected-byte updates / unchanged cases | 27 / 66 |
| Whole expected buffer-delta and surrounding canary checks | 93 |
| Integer ABI rows (X0, aligned restored SP, X18, X19–X29) | 93 |
| Complete original→linked→loaded code span | 1 |
| Pre/post code RX mapping rows (nonwritable maximum protection) | 2 |
| Pre/post actual no-access guard and private RW nonexecute data mapping rows | 6 |

The actual independent caller compared every owned byte with the expected full delta after each call and checked both surrounding canaries. It unmapped only its own allocation at terminal exit. The actual object→linked→loaded whole code bytes matched before and after. X30 was not independently recorded; the separate supplied-object proof models ordinary callee/LR and no SP access. One actual native invocation, exit zero, complete durable terminal output. Independent persisted-file readback rehashed 18 artifacts and three terminal command records, recomputed all 93 actual input/result/ABI rows and exact 27/66 denominator, and rebound original/linked bytes and all actual loaded/guard/data map observations.

The source suite additionally executed 20 internally owned HIA interpreter call/drop cases and 93 safe actual original Linux x64 borrowed-ABI calls, separately. They are reference execution, not the new ARM object. The new Android ELF object has its supplied-object proof but the physical Android fixture is **not claimed in this Mac-only snapshot**.

See [sanitized observations](OBSERVATIONS.json). Digests identify privately retained raw evidence; they are not hashes of public raw artifacts or public custody. No host/disk paths, absolute addresses, IPs, device/account identities or private raw files are published. This does not prove arbitrary pointer validity/lifetime/exclusivity, general mutable loan/alias/ownership, every Core CFG, full FFI, full ISA/ABI/safety, Android app/JNI/Bionic, native ARM selfhost, installed tooling or production release.
