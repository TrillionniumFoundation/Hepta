# F23 original cold failures and diagnostic evidence

This packet retains observations for Hepta commit `9bc700ad066756e89f02071f6796804fd7fb21d9`, tree `3bec677c931562458f2351f4bb98c9ef02bd0c32`. Original failures remain failures. It grants no native, installed-image, or successor qualification.

## Recorded outcomes

- Original ROG five-step invocation: step 7 failed; the next four original steps were skipped by dependency. The outer bootstrap returned 74. Its inner native owner completed successfully in 32.723097265 seconds under the original 180-second request and 3-second cleanup limits. The original outer stage was not a timeout.
- Original Formal CI artifact 15822729389: original toolchain owner passed in 63.961000296 seconds; original cold timed out at 180.009010475 seconds under the unchanged 180-second limit. Cleanup completed in 0.033285752 seconds under the unchanged 3-second limit.
- Original Core native CI artifact 15822969226: original toolchain owner passed in 109.331023086 seconds; original cold timed out at 180.006354543 seconds under the unchanged 180-second limit. Cleanup completed in 0.039268334 seconds under the unchanged 3-second limit.
- A separate direct bootstrap diagnostic returned zero. Its launch context differs from the original coordinator context. It does not close or relabel the original return-74 failure. The executed original diagnostic result retains its initial inner-receipt extraction limitation; separate version-2 data analysis identifies the complete inner receipt in the original syscall text.

The exact original Actions ZIPs were restored after an execution-host restart cleared `/tmp`. Their byte counts and complete SHA-256 values match the original downloads. All 2,158 Formal members and 2,072 Core native members were read completely with CRC and SHA checks. Each original source capture has all 1,897 files matching F23. No original native command was rerun for this restoration.

`INDEX.json` identifies every full member retained here, every reversible base64 carrier, and the complete compressed bundle. Run `python restore.py NEW_DIRECTORY` to verify all carriers and restore the selected original files. The reader checks the full bundle and every member before creating the output. It never executes an image or source file from the bundle.

## Explicit scope

This bundle contains selected complete original receipts, streams, traces, manifests, Git-source inventories, data readers, and root analysis. It does not contain every member of the two large Actions ZIPs. Their complete original member indexes and archive identities are retained. The complete 80,228,643-byte successful-diagnostic syscall trace remains on ROG; this packet retains complete selected guard/tail records and its full hash. The later 47-tool observation is a postfailure observation, not a reconstruction of metadata at failure time.

The source inventory named `source-before.reconstructed.json` is explicitly a local byte-identical reconstruction matched to fresh complete remote file metadata. Its incomplete raw remote download is not relabelled as complete.

The interrupted version-1 upload had completed only 24 of 48 objects before temporary-disk loss. Those carriers are retained separately with `interrupted-upload-v1.json`; that incomplete packet must not be used as a complete archive. The current version-2 packet has its own complete index and bundle identity.

The independent launch-context review is retained separately at Hepta data commit `09f91a9c423cfbd6f9f7dddc139a9c8ef6a6f4c4`, report blob `3f4826b5634432f7cfc852c9c43b0181dc01702e`. It narrows the missing evidence and preserves the original call context for the next investigation.
