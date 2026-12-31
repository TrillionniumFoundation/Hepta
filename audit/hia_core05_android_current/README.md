# Core 05 Android scalar execution originals

This evidence belongs only to Hepta commit `05aea4bc5e81484af7bfc4d7fd2d063151e310ac`, tree `97bf553b333c4fa4175acfc095266e59714ce2ae`: 7265 files and 295184017 source bytes.

The unmodified Android ARM64 scalar qualifier executed 11 programs and 868 cases on the connected device. Its original summary reports PASS in 2.5018574849818833 seconds, with the original 240-second whole budget, 3-second command cleanup and 45-second cleanup reservation. All 22 commands completed with return code zero. The 24 mapping-parser controls, integer ABI observations, loaded-byte and mapping-permission checks, source/tool/device before-and-after checks, and device cleanup passed.

`ANDROID_CORE05AEA4_ORIGINALS.zip` contains all 146 public originals (4311096 uncompressed bytes), including the actual summary, fixtures, command stdout/stderr, preparation source, process control records and the retained initial bootstrap failure. `CUSTODY.json` is the exact original collector output. The collector is read-only with respect to project and device execution and completed in 0.12175718700746074 seconds. Private device-list/build/boot preparation outputs remain on the originating host and are listed in the custody record.

Archive SHA-256: `5cfc7c9b1df2a99e11f89064f87862054aae0e72e98f1f8210b38b3675e462c4`.
Custody SHA-256: `2514d2c2cc25798586388c56a724923a9dfabe84452765d322638c35b4d6a02b`.
Complete source rows: Git blob `e26ac90794afa3797a1fa8e3eadabb61d4cafbf0`, SHA-256 `ca02e66444a97ef451d756f4f09a21c402337806e1a124cb68cad99400ef0dd1`.

This is actual scalar execution and ABI evidence. The original report explicitly leaves full Runtime release, self-hosted MCP production, Bionic/JNI/app delivery, refinement proof and performance qualification false. It does not transfer the qualification to a later Core or Runtime commit.
