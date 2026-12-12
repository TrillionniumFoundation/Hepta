"use strict";
// Read-only record checks. No device, native-code or solver execution.
const fs = require("node:fs"), path = require("node:path"), crypto = require("node:crypto"), vm = require("node:vm");
const digest = bytes => crypto.createHash("sha256").update(Buffer.from(bytes)).digest("hex");
const read = name => fs.readFileSync(path.join(__dirname, name));
const json = name => JSON.parse(read(name).toString("utf8"));
const index = json("index.json");
for (const entry of index.files) {
  if (path.basename(entry.name) !== entry.name) throw Error("Unexpected evidence name");
  const bytes = read(entry.name);
  if (bytes.length !== entry.bytes || digest(bytes) !== entry.sha256) throw Error("Evidence mismatch: " + entry.name);
}
const oldBytes = read("../0aaaec2-retained-arm64-proof/summary.json");
if (oldBytes.length !== 56778 || digest(oldBytes) !== "700ddaaed1062b470409deddfc87842b141f4722cfc581aff724ef3997a4790a") throw Error("Historical proof identity");
const review = vm.runInNewContext("(" + read("review-original-stdout.js").toString("utf8") + ")");
const join = vm.runInNewContext("(" + read("join-proof-device-subjects.js").toString("utf8") + ")");
const summaries = ["mac", "android"].map(mode => json(mode + "-summary.json"));
const computed = {};
for (const s of summaries) computed[s.mode] = review(s.mode, read(s.mode + "-native.stdout").toString("utf8"), s.subjects, digest);
if (JSON.stringify(computed) !== JSON.stringify(json("root-original-stdout-review.json"))) throw Error("Original stdout result mismatch");
const result = join(JSON.parse(oldBytes.toString("utf8")), summaries, json("source-export-binding.json"), computed);
if (JSON.stringify(result) !== JSON.stringify(json("proof-device-subject-join.json"))) throw Error("Exact subject join mismatch");
process.stdout.write(JSON.stringify({status:"PASS_READONLY_RETAINED_RECORDS",programs:11,cases_per_device:868,devices:2,exact_subject_pairs:22,new_target_executions:0,new_solver_queries:0,whole_backend_proof:false},null,2)+"\n");
