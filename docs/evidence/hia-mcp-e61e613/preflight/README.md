# Private native MCP preflight and checked discovery

| Worker selection | Named references | Distinct resources | Resource pages | Resource bytes | Gate |
| --- | ---: | ---: | ---: | ---: | --- |
| Ordinary | 42 | 42 | 55 | 1,254,641 | Upstream prepare, probe and verify |
| Scalar call | 42 | 41 | 54 | 1,250,713 | Checked profile companion |
| Single borrowed range | 42 | 41 | 54 | 1,249,287 | Checked profile companion |
| Two borrowed ranges | 42 | 41 | 54 | 1,249,713 | Checked profile companion |

The Linux x86-64 Rust stdio controller communicated with a private Linux SSH fixture. The original Worker source is Hepta `e61e6136b1751c7b596dfb9021fe8b3c0c75f43e`. The selected Runtime is [38390c14](https://github.com/TrillionniumFoundation/hepta-runtime/commit/38390c14a411840473924fc1e4f115adc921e4ca), tree `bbc319055b711f569106284406e083f36961cca1`, parent `ea03612e3814a02c0121e68dab66cd26e2eca0d1`. The Linux controller digest is `d261922517ce9639795906e47fa20fcd8ed71ab8e30f25a89a08c449cb9147f7`. Its published source binding is also checked by the companion checked-encoder execution evidence.

## Independent native reference

Two fresh processes of the original pre-change Runtime binary returned identical complete tool catalogs under the original selected Worker. `reference.py` checks the 12 HIA tools against the reviewed native contract in that base checkout. It freezes all 126 native stdio tool definitions and records their individual canonical digests. The 110-tool merged Desktop contract describes another entry point. This development comparison supplies no Desktop, installation, production or binary build approval.

The pretty-printed reference exceeded the loader's 2 MiB bound. `compact.py` verifies the raw input, bounded canonical bytes and exact decoded JSON equality. This retains every schema. The original preflight also rejected a hard-linked Cargo build path. The successful ordinary run used a separate single-link copy with the same pinned digest. A concurrent index-lock collision during one initial fixture check was followed by a fresh scalar run in a separate clean worktree. These setup failures contribute no successful trials.

## What passed

`official.py` invokes the original unmodified Hepta candidate-preflight CLI on the ordinary profile. It runs live discovery and verifies the original captures independently. Both checks have the same complete tool and HIA catalog digests. `ordinary.json` retains the live v1 result fields, capture digests and comparison outcome.

The original unified preflight schema has no checked-encoder selector. A private attempt to extend it failed existing implementation and validation guards and was discarded. `probe.py` uses the original reviewed discovery reader and contract verifier plus a separate checked profile inventory. Each of the three checked selections binds its distinct backend, release profile, manifest and native image to the installed controller configuration. Every original discovery response is rejoined through its canonical Worker request, controller job, complete MCP terminal output and original Linux stdout. Each case has 54 resource pages, one description and one manifest read. The three cases account for 168 original checked jobs. Each fresh Rust controller replays two requests without adding or changing jobs.

Resource page counts exclude initial manifest reads. The 217 total resource pages include ordinary and checked discovery. This evidence establishes discovery compatibility under the selected Linux profiles. It grants no execution or adoption authority. Actual checked-release execution and lease behavior have separate evidence. Raw application state, job identifiers, private connection details and worker transcripts stay on their original machines.

## Reproduction

Run `python3 -IB check.py` for the reviewed redacted reports. The optional `--runtime-checkout "$R"` verifies the published Git parent and tree. The checker also rejects 128 altered records. Re-measuring the underlying transport and source requires the original private inputs or a fresh run.

Use clean independent checkouts for the Hepta source (`H`), Runtime base (`BASE`) and published Runtime (`R`). Use a Linux interpreter with the selected Hepta dependencies and Z3 4.15.4. The original Runtime fixture requires a supported non-root SSH environment. Work outside all source checkouts in a private directory with private temporary storage. Copy the four scripts here alongside `prepare.py` from the same-source f0 execution evidence and `checked_prepare.py`, `checked_controller.py`, `checked_sources.py` and `replay_private.py` from the checked-encoder execution evidence. Set `M` to the checked machine-encoder manifest and supply the two verified binaries and their SHA-256 values. Use an existing development SSH target for preparing the base configuration. That reference capture only invokes local tools/list.

```sh
umask 077
"$P" -IB prepare.py "$PWD/base" "$H" "$BASE" "$PWD/base" "$TARGET"
"$P" -IB reference.py "$H" "$BASE" "$OLD_BINARY" "$OLD_PIN" "$PWD/base"
"$P" -IB compact.py "$PWD/base/base-contract.json" "$PWD/base/base-compact.json"
mkdir -m700 reports
cp base/reference.json reports/reference.json
"$P" -IB official.py "$PWD/ordinary" "$H" "$R" "$BASE" "$BINARY" "$PIN" "$PWD/base/base-compact.json"
cp ordinary/summary.json reports/ordinary.json
for name in depth4 word ranges
do
  "$P" -IB probe.py "$PWD/$name" "$H" "$R" "$BASE" "$BINARY" "$PIN" "$M" "$name" "$PWD/base/base-compact.json"
  cp "$name/summary.json" "reports/$name.json"
done
"$P" -IB check.py --runtime-checkout "$R" --rerun "$PWD/reports"
```

The rerun mode still requires the reviewed binary and resource identities. It admits fresh job, profile, cleanup and capture digests. Distinct native build digests require a separate review.
