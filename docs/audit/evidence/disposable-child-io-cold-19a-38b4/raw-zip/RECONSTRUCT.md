# Reconstruct the unchanged original ZIP

Concatenate raw-zip/original-artifact.zip.part000 through part003 in lexical order. The resulting file must be exactly 61,946,206 bytes, SHA256 b653676ebd21aa70c5473f40b3b084438d8f2c4fa00735018b6aade9b0753c30 and Git blob identity 5c1d865ef51db7f3a1233f8ad93f755eb5cc6559. The ordered chunk offsets, sizes and full hashes are in raw-zip-transport/completed/RESULT.json.

The exact ZIP was downloaded and every chunk was published then completely read back by the fixed data-only observer. No product code or native image ran during this transport. The three absent hidden source files stay absent from this ZIP; supplement/source-supplement.tar.xz is a separately recovered, independently hash-bound source transport.
