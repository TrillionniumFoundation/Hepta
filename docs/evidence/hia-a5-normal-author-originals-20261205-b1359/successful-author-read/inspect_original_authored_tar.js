"use strict";
return function inspect(tar, hash, expected) {
    function text(bytes) { let value = ""; for (const byte of bytes) { if (byte === 0) break; if (byte >= 128) throw Error("non-ASCII header"); value += String.fromCharCode(byte); } return value; }
    function octal(bytes) { const value = text(bytes).trim(); if (!/^[0-7]+$/.test(value)) throw Error("octal header"); return parseInt(value, 8); }
    const files = [], metadata = [];
    let offset = 0, pending = null, ended = false;
    if (tar.length % 512 !== 0) throw Error("complete tar record extent");
    while (offset + 512 <= tar.length) {
        const header = tar.subarray(offset, offset + 512);
        if (header.every(byte => byte === 0)) {
            if (pending || tar.length - offset < 1024 || tar.subarray(offset).some(byte => byte !== 0)) throw Error("complete zero trailer");
            ended = true; break;
        }
        const name = text(header.subarray(0, 100)), prefix = text(header.subarray(345, 500));
        const size = octal(header.subarray(124, 136)), mode = octal(header.subarray(100, 108));
        let checksum = 0;
        for (let i = 0; i < 512; i++) checksum += i >= 148 && i < 156 ? 32 : header[i];
        if (checksum !== octal(header.subarray(148, 156)) || prefix !== "" || text(header.subarray(257, 263)) !== "ustar") throw Error("complete header checksum/magic/prefix");
        if (offset + 512 + size > tar.length) throw Error("complete member extent");
        const bytes = tar.subarray(offset + 512, offset + 512 + size);
        const next = offset + 512 + Math.ceil(size / 512) * 512;
        if (tar.subarray(offset + 512 + size, next).some(byte => byte !== 0)) throw Error("zero member padding");
        if (header[156] === 120) {
            if (pending || name !== "././@PaxHeader" || mode !== 0 || size > 128 || bytes.some(byte => byte === 0 || byte >= 128)) throw Error("one original local PAX header");
            const raw = text(bytes), match = /^([1-9][0-9]*) mtime=([0-9]+(?:\.[0-9]+)?)\n$/.exec(raw);
            if (!match || Number(match[1]) !== size) throw Error("complete original PAX mtime record");
            pending = {offset, bytes: size, mtime_decimal_string: match[2], sha256: hash.sha256(bytes)};
            metadata.push(pending);
        } else {
            if (![0, 48].includes(header[156]) || mode !== 420 || !Object.hasOwn(expected, name) || files.some(file => file.name === name)) throw Error("two exact regular source members");
            const wanted = hash.utf8(expected[name]);
            if (wanted.length !== bytes.length || wanted.some((byte, index) => byte !== bytes[index])) throw Error("whole original source member equality");
            files.push({name, bytes: size, sha256: hash.sha256(bytes), git_blob: hash.gitBlob(bytes), mode: "100644", preceding_pax: pending});
            pending = null;
        }
        offset = next;
    }
    if (!ended || pending || files.length !== Object.keys(expected).length) throw Error("complete two-member tar");
    return {files, metadata, complete_zero_trailer: true, whole_tar: {bytes: tar.length, sha256: hash.sha256(tar), git_blob: hash.gitBlob(tar)}};
};
