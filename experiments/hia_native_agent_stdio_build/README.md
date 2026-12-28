# HIA construction of the Agent stdio executable

The optional source-builder selection applies to the existing `tools/build_hia_agent_stdio.py` CLI and Python entry point on Linux x86-64. Supply a matching compiler and cold report plus both `--source-builder-manifest` and `--source-builder-manifest-sha256`. The ordinary path and the choice of `flat`, `elf` or `exec` stay intact. The selected path requires a v3 source builder with the source envelope and runtime manifest commands. No approach here selects a live service.

The new HIA command converts the exact packer header to the standalone profile and forms the HIAAGNT2 frame from four length records. The existing HIA source builder compiles dispatch, assembly frontend, packer, standalone packer and helper commands. The Core JSON frontend runs through the previously qualified candidate builder. The HIA packer emits the final ELF. Host checks verify the original cold source, existing 1 MiB bound, profile and executable bytes, approval evidence, receipts and publication custody. Python still performs admission, process launch, verification, filesystem effects and build-record rendering.

## Reproduction

Run from the repository root with the earlier `experiments/hia_native_filters/audit.py` available. The test host needs an executable temporary filesystem, strace and a Linux x86-64 environment. Set `SEED` to the reviewed native compiler path. The script checks its SHA256. Set `CHECK_PYTHON` to an offline interpreter with the usual solver and test dependencies.

```sh
bash experiments/hia_native_agent_stdio_build/run.sh
```

The product-only Git index was `93a366d2ed269bd3c05c26562017db8ae197d772`, based on `3eb234275f018ed251dcd2a9fbc8719ae89a2f4e`. Check the seven product files at this revision using `sha256sum -c experiments/hia_native_agent_stdio_build/products.sha256`.

## Evidence

The cold replay passed 11/11 in 150.911 seconds within the original 180-second wall limit. For each profile, all six pre-change outputs match the ordinary and selected CLIs and the observed selected API, including the 1,030,627-byte executable. The three final ELF identities are distinct. The measured 1,029,075-byte frames retain the full four images. `audit.py` inspects all 96 sealed child invocations, checks their order and bytes, and blocks the hosted compiler, original frontend dispatch, pack invocation and Agent frame constructor during the selected builds.

The run retained 102 shared and generation tests, 19 original Agent stdio tests and the same 19 test IDs replayed with the selection. These cover actual compilation, copied executables on empty PATH, profile-specific outputs, original and modified self-host compiler chains, malformed requests, v9 ownership and resource refusals, real short transfers, signals and descriptor failures. The 207 build refusals include 75 pre-output checks and every altered child response. Publication checks include changed manifests, receipts and competing files. The standalone checks cover 153 profile, framing, capacity and packer cases. This evidence covers the stdio executable and its tested invocations. The Agent edit path, persistence and full native delivery remain independent.
