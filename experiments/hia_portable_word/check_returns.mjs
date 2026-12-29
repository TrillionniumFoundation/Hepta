// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// Independent BigInt prediction. No Python, HIA loader, tool execution or devices.
import {createHash} from "node:crypto";
import {readFileSync} from "node:fs";

const digest = bytes => createHash("sha256").update(bytes).digest("hex");
function need(pass, why) {
  if (!pass) throw Error(why);
}

function formulas() {
  const rows = [];
  const add = (name, values) => rows.push({name, values: values.map(BigInt)});
  const cuts = [0, 16646400, 16646401, 2**32 - 1];
  for (let i = 0; i < 255; i++)
    for (const d of [-1, 0, 1]) cuts.push(65280*i + 32640 + d);
  const gray = cuts.sort((a,b) => a-b).map(n => (BigInt(Math.min(n, 16646400)) + 32640n) / 65280n);
  need(gray[cuts.indexOf(32640)] === 1n, "rounding witness");
  add("gray8", gray);
  const bytes = Array.from({length: 256}, (_, i) => BigInt(i));
  add("channel", bytes.map(i => ((0xab00ffffn | (i << 16n)) >> 16n) & 255n));
  const inverted = [];
  for (const a of [0n, 1n, 2n**32n-1n, 2n**57n, 2n**64n-1n])
    for (const b of [0n, 1n, 0x55aa55aan, 2n**64n-1n])
      for (const c of [0n, 0x0123456789abcdefn, 2n**64n-1n])
        inverted.push(~(((a << 7n) ^ b) | c) & 0xffffffffn);
  add("invert", inverted);
  add("weighted", bytes.map(v => (v*17n + (255n-v)*201n + (v*7n & 255n) - 251n) & 255n));
  for (const w of [8n, 32n, 64n]) {
    const top = 2n**w - 1n;
    const endpoints = [0n, 1n, top/2n, top];
    const lane = (name, op) => add("u"+w+"."+name,
      endpoints.flatMap(x => endpoints.map(y => op(x, y, top/3n))));
    const tests = {eq:(x,y)=>x===y, ne:(x,y)=>x!==y, lt:(x,y)=>x<y,
                   le:(x,y)=>x<=y, gt:(x,y)=>x>y, ge:(x,y)=>x>=y};
    for (const [name, test] of Object.entries(tests))
      lane(name, (x,y,z) => test(x,y) ? x : z);
    for (const amount of [0n,w-1n]) lane("shl."+amount, x => (x << amount) & top);
    for (const amount of [0n,w-1n]) lane("shr."+amount, x => x >> amount);
    lane("division", (x,y,z) => (x/3n + z) & top);
    lane("constant", x => top ^ x);
  }
  for (const w of [32n,64n]) {
    const top = 2n**w - 1n;
    add("divided_stack_u"+w, [0n,1n,2n,3n,top/2n,top-1n,top].map(v =>
      ((top-v)/3n + v + top*3n + top/2n - v/2n) & top));
  }
  add("wrong_rounding", [(32640n + 32639n)/65280n]);
  return rows;
}

function encode(values) {
  const bytes = new Uint8Array(values.length*8);
  const words = new DataView(bytes.buffer);
  for (const [i,n] of values.entries()) {
    need(0n <= n && n < (1n << 64n), "result width");
    words.setBigUint64(i*8, n, true);
  }
  return bytes;
}

function capture(values) {
  const bytes = [];
  for (const value of values) {
    const word = [];
    for (let i = 0n; i < 64n; i += 4n) word.push(Number((value >> i) & 15n)+65);
    bytes.push(...word, ...word);
  }
  return Uint8Array.from(bytes);
}

function prediction(rows) {
  const values = rows.flatMap(row => row.values);
  need(rows.length === 43 && values.length === 1932 && values.at(-1) === 0n, "case inventory");
  const expected = digest(encode(values.slice(0,1917)));
  const output = digest(capture(values.slice(0,1917)));
  need(expected === "5429c28713fbe96afd3e67998175272250f6eaa4f1b1d4d5eddd3a3376f28d80" &&
       output === "472237cad3771686791781a79cb43add2089f0c5e9a0cf6dec93ab0a050afddd", "original 40");
  return {fixture_count:42, inputs:1931, control_inputs:1,
          reference_sha256:digest(encode(values.slice(0,-1))),
          with_control_sha256:digest(encode(values)), capture_sha256:digest(capture(values))};
}

function compare(rows, predicted, products, linux, previous) {
  const leaf = products.emulated_leaf_batch;
  need(products.schema === "hepta.experiment.cold-word-execution.v1" &&
       linux.schema === "hepta.experiment.linux-word-execution.v1" &&
       products.native_x64_processes === 996 && leaf.calls === 3862 && leaf.control_calls === 2 &&
       leaf.output_bytes === 61824 && linux.historical_objects_matched === 84 &&
       linux.rows.length === 43 && leaf.cases.length === 43 && previous.rows.length === 42, "reports");
  need(leaf.reference_sha256 === predicted.reference_sha256 &&
       leaf.output_sha256 === predicted.capture_sha256 &&
       linux.return_trace_sha256 === predicted.reference_sha256 &&
       linux.with_control_trace_sha256 === predicted.with_control_sha256, "aggregate returns");
  for (const [i, {name,values}] of rows.entries()) {
    const actual = linux.rows[i], shared = leaf.cases[i];
    need(shared.name === name && actual.name === name && shared.core_sha256 === actual.core_sha256 &&
         shared.inputs === values.length && actual.calls === values.length &&
         actual.values_sha256 === digest(encode(values)) && actual.native_x64.child_termination_confirmed &&
         actual.native_x64.completed_calls === values.length && actual.qemu_a64.completed_calls === values.length,
         name + " returns");
    if (i === 42) {
      need(shared.text_sha256 === "43997b99f587df677f2aa246250ff144e57eef4afd6e59253cd816879269963d" &&
           actual.historical_objects_checked === 0, "distinguishing control");
      continue;
    }
    const prior = previous.rows[i];
    need(prior.name === name && prior.core_sha256 === actual.core_sha256 &&
         prior.cases === values.length && actual.historical_objects_checked === 2, name + " old corpus");
    for (const [target, row] of [["x86_64-unknown-linux-gnu", actual.native_x64],
                                ["aarch64-unknown-linux-gnu", actual.qemu_a64]]) {
      need(prior.targets[target].object_sha256 === row.object_sha256 &&
           prior.targets[target].text_sha256 === row.text_sha256, name + " " + target);
    }
    for (const target of ["aarch64-linux-android", "arm64-apple-macos13", "arm64-apple-ios16.0",
                          "arm64-apple-ios16.0-simulator", "aarch64-pc-windows-msvc"])
      need(prior.targets[target].text_sha256 === shared.text_sha256, name + " shared text");
  }
}

const rows = formulas(), answer = prediction(rows);
const args = process.argv.slice(2);
need(args.length === 0 || args.length === 2, "check_returns.mjs [run-products.json run-linux.json]");
if (args.length) {
  const retained = readFileSync(new URL("windows.json", import.meta.url));
  need(digest(retained) === "72f03a19598912dbd4e9fb94ebef993638a8a9f01889d1f1b1d066a45742817e",
       "published object inventory");
  const [products, linux] = args.map(p => JSON.parse(readFileSync(p, "utf8")));
  compare(rows, answer, products, linux, JSON.parse(retained.toString("utf8")));
}
console.log(JSON.stringify({...answer, compared_reports:args.length, native_code_executed:false}));
