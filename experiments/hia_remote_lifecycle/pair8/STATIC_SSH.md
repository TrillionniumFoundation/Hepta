# Private SSH evidence for the Pair8 static gate

The [Runtime fixture](https://github.com/TrillionniumFoundation/hepta-runtime/blob/9eb94df6cf42af01215ca3b9334aa13728bf2f96/docs/HIA_PAIR8_WORKER_PUBLICATION.md) ran twice on Linux x86-64 using the Rust stdio MCP controller and temporary same-user OpenSSH loopbacks. Both fixtures were closed before local publication. Each run required all 14 checks, 14 original Worker operations, six artifact operations and two explicit Worker package reviews. Reopening the client had to recover the recorded operations. The changed proof carried a new valid digest and returned exit 2. The gate also refused a wrong Core digest and an altered review with its recomputed digest. The issued package was published and independently checked again.

| Input | Value |
| --- | --- |
| Hepta | `13b28c2ba8c200857fb09fb52980a4f213642c78` |
| Runtime | `9eb94df6cf42af01215ca3b9334aa13728bf2f96` |
| Runtime executable SHA-256 | `d3d4671813eb6bc9da45d1077089f1d80b931b1243984551d36781fc32eab325` |
| Package SHA-256, 37,555 bytes | `093d1c62da1dff5ded234006a5934164b2b759966bfd6177e6cf62c936a85e02` |
| Static checked-release record SHA-256 | `f61575a478b1510748ed0e3b57bb533fc4fcf5054f8fdaf72a4380b0a6454d43` |

| Run | Seconds | Verified files | Original private report SHA-256 |
| --- | ---: | ---: | --- |
| [1](ssh-pub-1.json) | 440.511 | 1190 | `6d508c0e2021ceda1dc1793051be07df173704c33ccfe22dcedf0ec36d3294ab` |
| [2](ssh-pub-2.json) | 202.412 | 1190 | `39e9c7c165914ec4d925a5e97a0ed27e2d906302646633b3da6e27b597c4837c` |

The private directories retain the originals. The public summaries are insufficient to rerun the offline checker by themselves. With the trusted capture path and the corresponding independent digest, use Python with Z3 4.15.4 in this directory.

```sh
set -eu
python -I -B check_operator.py "$OUT" --worker-checked-publication --report-sha256 "$REPORT_SHA" > "$PUBLIC"
python -I -B test_check_operator.py --retained "$OUT" --worker-checked-publication --report-sha256 "$REPORT_SHA"
```

Both retained runs passed all four tests, including 50 in-memory alterations per run. The [later identity matrix](STATIC_MATRIX.md) uses a separate source revision and local processes.

This gate issues a local static record only. It leaves adoption, baseline equivalence, future calls, loaded bytes and native refinement outstanding. No candidate was loaded, executed or deployed. The experiment gives no cross-machine SSH, untrusted-host or production assurance. The specialist emitter remains an explicit path.
