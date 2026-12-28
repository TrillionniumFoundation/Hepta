# Discover a v9 static review before authoring a candidate

An Agent can read the issued language and make a separate decision about its proof route. This client is a read-only example for canonical Linux x86-64 shared artifacts with one unsigned, acyclic, explicitly exported v9 function. The verifier determines actual eligibility. Nothing here loads an ELF, establishes a proof or grants a release right.

## Use

Supply a trusted transport, the exact HIA names exposed by its current tool list and your expected installation identities. Resolve an accepted MCP job to the completed response for the same operation through that transport. Preserve the server-issued artifact reference and cursor. Never synthesize a URI. The callback must authenticate the endpoint and bind the final response to the request. A digest printed by the same endpoint alone does not authenticate it.

```python
from discover import discover

report, instructions, fields = discover(
    call, visible_hia_names,
    expected_worker=installed_worker_sha256,
    expected_catalog=installed_catalog_sha256,
)
if fields is None:
    raise RuntimeError(report["outcome"])
```

Read `instructions["instructions"]` and the function, signature and resource rules before constructing Core. The first describe result selects a default catalog. The client checks the complete backend manifest, requests v9 explicitly, reads its opcode bytes and intersects the tool catalog with the actual transport. It requires the same backend, artifact profiles and manifest across both descriptions. Each read has a byte and page limit. The client verifies the original complete bytes before parsing. A missing profile or missing build operation yields no fields. An inconsistent advertisement, page, pin or incomplete result raises `Refused`.

Use the returned fields only on the same installation, in a fresh `hia_verify` request containing the context, candidate and native subject bound to its actual build receipt. Never substitute the scalar-call profile, the default v1 profile or a locally reconstructed reference. If the installation changes, repeat discovery. The test uses those fields on a real emitted ELF, disables re-emission during proof and checks the image in the returned evidence. It makes no evaluation or adoption request.

## Observed cases

* [Installed response](installed.json) summarizes 12 retained completed responses. Two descriptions, two manifest pages (17,930 bytes), seven tool catalog pages (451,950 bytes) and one v9 opcode page (14,998 bytes) were replayed through this client. The manifest and catalog digests matched. Default v8 and explicit v9 coexist. The transport exposed 11 of 12 catalog tools, omitting `hia_slot_status`. It advertised no separate single-export v9 verification profile. The original handles and responses stay private.
* [Research revision](https://github.com/TrillionniumFoundation/Hepta/tree/ad61c55263e033cf19234b91b07d6ec60f0ba11a) used Worker `4994274e95a5e070eeb89d994b037ca4371532ddfaf58e2fe4d63c294f39e1d2` in the ordinary local service. It published the same tool catalog and 54-instruction v9 catalog. Its explicit profile was available and the direct-emitter test returned `proved` for this exact subject. No deployed Worker was changed.

Run from the repository root with the project test dependencies, GNU ld and pinned Z3. Check for skips on other hosts.

```sh
python -IB experiments/hia_agent_v9_discovery/test_discover.py -v
```

The transport client is standard-library Python. The tests use local server fixtures to construct a known candidate. They measure the discovery and proof path. They cannot establish generalization to an untrained model.
