# Installed native inputs v1

`installed-native-inputs-v1` is an explicit development transport for rebuilding an already qualified HIA native release from inputs physically owned by an installation. The ordinary collection remains unchanged: up to 384 members, its original four-volume domain and the existing Worker 512 MiB limit. Complete build inputs live beside the unchanged native installation.

## Complete owned inputs

| Location | Content |
| --- | --- |
| project/source/ | Every native source in its original relative layout, including the complete authority and contract |
| inputs/source.manifest.hiasxm | Exact complete ordered source sizes and SHA-256 pins |
| inputs/B3.flat | Independently addressable compiler bytes from the completed native cold chain |
| inputs/final-cold.json | Exact cold receipt binding compiler and complete source map |
| inputs/post-receipt.json and construction-receipt.json | Original provenance receipts with independent caller-supplied SHA-256 commitments |
| bin/hia-cold-source-export | Exact native verifier from completed construction |
| depot/package-sha256/ | Original native members and modes, installed by HIA release-set |
| installation.json | Role bindings, complete native member map, directory inventory and source-map commitment |

The existing HIA source exporter owns copying and full-manifest verification. The existing HIA release-set owns package installation. The existing HIA release-build owns reconstruction. The Python module is an explicit development transport and observer outside the product isolation; no host compiler or Python runs inside the product namespace. This does not replace the default entry or Worker CLI.

Installation requires independent complete SHA-256 pins for the post-bootstrap chain and construction receipts. Both must identify the same generation and complete source map. Every source must match that map, whose path set must equal the complete authority, including the authority itself. B3 must equal all three cold generation pins. The cold receipt must bind the same complete source map and contract profile, retain all fourteen checks and preserve the original 180 + 3 second limits. This transports an existing qualification; it grants no new cold result.

The actual exporter, installer, complete package, volume/member contents and modes are verified. Original source/control identities are rechecked before the installation manifest is published. The new source tree has independent inodes. Subsequent verification rejects missing, extra, redirected, shared or mode-changed files and requires an external installation manifest SHA-256.

## Isolated reconstruction

Bubblewrap creates fresh mount, PID and network namespaces. The product root contains only /installed, a new /output, and fresh /proc, /dev and /tmp. The installation is mounted read-only.

A block-FD barrier holds execution after namespace construction. The observer verifies the actual new root inventory, distinct namespace identities and ENOENT for every original source/supplier path before releasing the native executable. The earlier info-FD announcement alone is insufficient because it can precede root setup.

The installed HIA exporter verifies the complete source tree using only its owned source descriptors and installed manifest. The installed HIA release-build then receives its own B3, cold receipt and source. Its original internal timeout remains 1800 seconds. The complete profile child uses the unchanged explicit 1830 + 3 second process-owner profile.

Success requires the complete successful owner and cleanup receipts, native finalization, equality of the complete rebuilt package and member map, and preserved installed input identities. Partial checks and absent receipts do not become a successful rebuild.

## Usage

Install:

    python3 -m tools.hia_installed_native_inputs install \
      --post-receipt /retained/chain/qualification.json \
      --post-sha256 INDEPENDENT_POST_SHA256 \
      --construction-receipt /retained/construction/qualification.json \
      --construction-sha256 INDEPENDENT_CONSTRUCTION_SHA256 \
      --output /new/installed-inputs \
      --evidence /new/install-evidence

Retain the returned installation manifest SHA-256 independently, then run:

    python3 -m tools.hia_installed_native_inputs verify \
      --installed /new/installed-inputs \
      --manifest-sha256 INDEPENDENT_INSTALLATION_SHA256

    python3 -m tools.hia_installed_native_inputs rebuild \
      --installed /new/installed-inputs \
      --manifest-sha256 INDEPENDENT_INSTALLATION_SHA256 \
      --output /new/isolated-rebuild

All installation, evidence and rebuild directories must be new. Actual writable capacity is checked. A host transport can mount an exact verified payload at the original receipt paths in an outer namespace; it must retain the original receipts and producer identity. The product's inner namespace still exposes only its own installed inputs and new output.

## Candidate qualification

The candidate parent is 81124ed4a8fd45ffe5a7b20c38617cb8d802e707. Eight small integration controls use the actual exporter from historical source 81635e24f56c18120f7430bece161452324a6718: independent source copying, full native verification, changed-byte and extra-file refusal, malformed source manifest refusal, external installation commitment and native execution with original paths actually unavailable.

These controls do not invoke the entire release installer/rebuild. Separate actual input admission reads every one of the historical 1889 sources (346332082 bytes), authority, contract, B3 and cold receipt with preserved original identities. Neither result is full installed-rebuild qualification.

The historical 1889-source generation, current 1913-source work and unified successors are distinct. Their qualifications are not interchangeable. The v15 ordinary 1830-second timeout remains an independent failure.
