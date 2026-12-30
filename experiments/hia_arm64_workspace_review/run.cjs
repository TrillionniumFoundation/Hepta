// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// Offline runner. Paths are fixed relative to this file.
"use strict";

const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const verifier = require("./review.cjs");

const args = process.argv.slice(2);
if (args.length > 1 || (args.length && args[0] !== "--paths")) {
  throw new Error("usage: node run.cjs [--paths]");
}
const sources = Object.create(null);
for (const [,name,blob,sha256] of verifier.files) {
  const data = fs.readFileSync(path.join(__dirname,"..",name));
  const oid = crypto.createHash("sha1").update("blob "+data.length+"\0").update(data).digest("hex");
  if (oid !== blob || (sha256 && crypto.createHash("sha256").update(data).digest("hex") !== sha256)) {
    throw new Error("receipt mismatch "+name);
  }
  sources[name] = data.toString("utf8");
}
const result = verifier.review(sources);
if (args[0] === "--paths") {
  for (const row of result.paths) process.stdout.write(JSON.stringify(row)+"\n");
} else {
  process.stdout.write(JSON.stringify(result.summary,null,2)+"\n");
}
