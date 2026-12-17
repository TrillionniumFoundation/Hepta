# Module-built compiler worker integration

This directory keeps new worker integration work separate from the frozen R3
installation experiment at commit 37c97fc486f7219d66655d95ad18ef7136c68892.
The installed-worker / Rust MCP selection path is pending; these files alone
do not enable that path or grant a cold-build qualification.

## R4 correction and actual-return control

In R3, the control named `actual_returned_build_identity_detached` mutated
`report['compiler_calls'][0]`, which `tracked_build` had populated with
`deepcopy(result)`. It therefore tested a detached log copy. R3's original
source and results are preserved. Its separate description mutation control
was real, but the named returned-receipt control did not establish that claim.

`check_returned_receipt.py` keeps the direct result of `producer.build`,
mutates four nested fields of that actual returned object, requires each
receipt check to reject, and checks the selector's description and fixed
internal canonical preimage after each mutation. It then restores and
revalidates the original receipt. One ordinary native compiler process ran;
no generated object was executed and the earlier 258-input run was not
repeated.

The original R4 report, candidate object, executed source, and correction
record are retained in
[Hepta_Module_Actual_Returned_Receipt_Control_R4_20261217.zip](https://chatgpt.com/library?file_id=libfile_fde3_f-f167ffde280c8191a38b7db33f0a513e_8da960a3c0b48191a74898256d846263&account_id=personal).
The archive has four members, 7,764 bytes, and SHA-256
`e8d694413aeded61632e821482cb5fa89f045715d14d82a8169335d16dfa0eda`.
The independent review read the original archive and checked 17 integrity
conditions without executing native code. The evidence JSON records exact
source/report identities and the narrow scope.

This is a correction to test coverage, not a new general correctness proof,
release qualification, or assertion that the complete worker is self-hosted.
