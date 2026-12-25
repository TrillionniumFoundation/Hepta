# Source-only proposal: fixed historical linked author-byte producer pair

Status: design only. No compile, mapping, execution, current package change,
default change, or claim of current matching cold admission.

## Exact provenance

Existing W33 source tree 345e290a6a026112e7b79db9d127027f9e2756d8;
5532 support pins, support digest
9c1baefe9a781a8dad8880bbd5140e38670d4c35a2f9576b2a4bd5ead90b6fd0.

- W33 existing author composition module SHA256
  596851b8012f89c269cad4cde323c056428011faf7825dd20c0d8f2edf7d9d87.
- W33 envelope owner module SHA256
  24b664a4f37be757e96a92056901b5dcf0331cd46076850244594926d72f1355.
- W33 operation JSON owner module SHA256
  2b2003722e675916080197a744f3473890632fc6f920796b717ca9a8e0dd3afa.
- W33 original verifier module SHA256
  67c71705496427272407f63549798963b74ac8d32ec2251e04f146859aa34ddd.
- #2242 actual direct-byte composition donor module SHA256
  0d42cfa443e2fb79e695b39bc28ef22d3c1bed11e0a73b0e5a9bd4f79bc43111;
  actual complete report SHA256
  58acc11109d214b82ab4565898cd206d1a2c891dd7666e01bcbcd1a1edd961f3.
- #2243 head a53379fe3a80cb9f6035f8de905c1cff814bddb7, exact independent
  fixed three-module native link actual evidence, MANIFEST, PLAN, REPORT
  Git blob IDs cc89842f9b3977f9b5f4af898e05e860d96bd038,
  df394b3ae84345bbb7a561638e0a1a055c680cb0,
  9df2025057443a2ed0786ca7e8d693231bfa6c49 respectively.
- Same two exact HIA sources present in W33:
  envelope fa971350e18a14ca02ddac91454d40479f88b79071957456ec925de1cf5129c2;
  operation JSON 7c7071501e71f854b8af51b91da5b0b8c061ba246f3d5cea4d41c28c234c799b.
  Fixed entry source c11e0c931dcae8a7249c46dcb15f70dc215bc6177c2e55d0218cb413f87e1f88.
  Independently closed Core 552715b9e224408d4003b18eca9c0ca3720f7b18235f4c20d0af8c2554c44230.
- #2243 actual linked payload SHA256
  93b59a7a3280d91669f1a5a471d2cad3826defe2434efd36664212ff1e00f66e,
  exact ELF SHA256 988266bbf3f846610d9bd57e67a594e19b44c16d618382ef29865d78bdcef207.
  Descriptor has image_bytes212992, entry212285, rx_start256, rx_end212298,
  parameters [6,7,7], result3, effects14. Historical build compiler SHA
  b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96;
  historical original cold SHA17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f,
  #2243 actual original verified historical source count5418. Original
  separate flat images are reference evidence, NOT the loaded linked image.

## Bounded integration seam

New explicit private original-source entrypoint
document_native_original_author_source_envelope_operation_json_verify_bytes_fixed_link,
distinct from the existing 18/19 and direct-byte 19 APIs. Fixed original source
pin and all 18 existing manifest pairs remain checked. Add one exact fixed
link provenance tuple, containing the actual qualified #2243 immutable linked
payload, exact ELF and descriptor, three source hashes, historical build and
link receipts. This is not a generic module/file selector, arbitrary entry
offset, callable execution service, new compiler owner or new runtime route.
Only original internal live envelope and operation JSON packets may reach
the fixed compiler-tool leaf. Keep original caps and no fallback.

The existing envelope and op-JSON classes currently embed a direct private
flat-image call inside emit/observe. A minimal later implementation can
factor each into a private per-leaf packet-call method (legacy delegates to
the *identical* existing _invoke call), then provide distinct linked-only
subclasses requiring the same shared fixed link context. Existing frame
construction, extent checks, output/tail checks, packet/reference inventories,
source layout, native op materialization, native comma and ordering logic
remain unchanged. The linked-only subclasses admit all existing source
manifest tuples before executing anything; they must not construct or load the
reference flat individual images, or silently fall back to one. Recheck
fixed pins at end before returning outputs; consistently close the shared
context once.

Provenance is not interchangeable: new receipt records actual shared linked
payload/ELF/descriptor/manifest and two leaf source identities; the previous
standalone image hashes, if retained, must be named reference images only.
Do not copy them into live linked image identity or claim identical old raw
receipt provenance. Compare the actual leaf records/order/packet/output/status
independently against old observations, and all other 17 owner receipts
exactly. These are the same 19 semantic owners, not 21.

#2243 proved fixed actual native linked slot calls through an experiment
helper. The existing self_emit.py is not installed package API and imports
other experimental/test helpers. First qualification must remain source-only
and use the already qualified fixed target proof context. Later packaging
requires review of an exactly pinned fixed-only helper resource, not importing
the experiment into production or adding a general loader/symbol/dispatch API.
No changes to ordinary verifier, native mapping authority or general resource
admission. No stack/cap relaxation or OS entry path.

#2242 direct immutable verification step stays selected before mechanical
rawdoc decode; independent original host ordered bytes and complete public
verifier remain compared, and subsequent verified liveness/forward/fold
owners retain prior behavior. No manual VerifiedProgram creation or supplied
program execution.

## Actual qualification required before publication

1. Independently read back the exact linked artifact and original historical
   material, match own fixed source tuple to #2243 actual proof and W33
   exact source. Verify all prior manifest pins as before. Do not rebuild or
   substitute arbitrary user input.
2. On original P312 closed source (source overlay only) run the linked
   pair using actual live upstream native packets. Same 5584 envelope and
   9052 op JSON calls = 14636, 8227 emit + 825 no-row. Compare actual raw
   packet digests/lengths, output/status/length/canaries and exact native
   comma/order, preserve complete actual linked receipt with truthful
   provenance. Compare all other original receipts exactly.
3. Original 1,434,188 raw bytes SHA12f2f4ef105f3ca1454a5a4d8664c1b97bd6a0020df1e6c3191cc68d7fa66b95;
   original canonical Core d6cd67d02c481798f941c586a643486b2bb28f38ee574dd1f1b173ed0ed1f463;
   final Core9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e;
   assembly30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35.
   Selected first immutable verifier observes 0 mutable caller snapshots,
   1 structure, 1 primitive and 126 function verification calls.
4. Existing 18 broken leaf/member manifest pairs remain transactional and
   fail before any entry. Add fixed linked pin/source/payload/descriptor
   mismatch controls before opening the fixed linked context; never execute
   tampered bytes. Require no default/parser/host row encoder/flat
   individual byte producer fallback. Recheck original separate API receipts
   unchanged independently. Preserve first actual refusal or mismatch.
5. Existing #2243 103 controls and six link refusals remain historical proof,
   not transferred to this current selected author path. New actual controls
   must be independently observed. No package, current cold, physical or
   performance claim until its own applicable exact gate.
