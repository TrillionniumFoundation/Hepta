# Native HIA Apple ARM64 Mach-O development checkpoint

This separate branch adds a HIA-authored Mach-O ARM64 object writer and Apple fixed-argument scalar ABI wrappers. The built native HIA compiler produces instructions, Mach-O headers, symbols and ARM64_RELOC_BRANCH26 records. Python authors the HIA program; it is not a runtime machine-code emitter. The original Linux and Android artifacts are unchanged.

Base: f1defcc186dbc44e87307be0b6e5a3b75ca95f68, tree 4a79f9d6f0c80756d219b975eab9ee8634cedd8c. This is an independent development successor, not the current common installed candidate.

The new author changes five functions and removes three unreachable ELF writers. All remaining Core admission and A64 instruction functions are retained exactly. It uses 124 functions, at most 8084 operations and 1526 blocks, within the original 128/8192/1536 and 1 MiB bounds. The iOS profile declares platform 2, minimum iOS 17.0 and SDK 27.2; the separate macOS profile declares platform 1 and minimum macOS 13.0. Stack arguments after x0–x7 use Apple's compact naturally aligned 1/2/4/8-byte slots. Variadic exports remain unsupported; x18 is not used.

The original B3 compiler actually constructed both native producer images, and actual native JSON frontend/compiler calls produced all 34 frozen business objects for each platform. A subsequent control run observed 34 platform-only object relations, 18 structural refusals, two mixed-width ABI objects and three native semantic/profile refusals. However, an executor reset erased the unsealed temporary output files before they were archived. The observed terminal summaries and hashes are retained in INTERRUPTED-OBSERVATIONS.json. They are not presented as a complete reviewable qualification. Rebuilding in a new explicit namespace is required.

No Mac target execution, physical iOS execution, signing, installation, installed package, MCP or LAN qualification is claimed by this checkpoint. Existing Mac interpreter/tool/SDK read-only observations are retained separately. The two exact source files were restored byte-for-byte and checked against the independently reviewed prior SHA256 values:
- tools/hia_selfhost_aarch64_macho_codegen.py: 6605 bytes, e7be5455b57c165b414da0265c3cef4fb29bd9807cd5ccf3b65c452be2dfe2ef.
- tools/generate_hia_selfhost_aarch64_macho.py: 7190 bytes, 606222c7dafa1059b4902abad87b96994b3792d4ce5ae847ff3c9ee3e0fcf7c1.
