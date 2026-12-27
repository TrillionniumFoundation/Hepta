// Optional independent concrete check. No external packages, no native code.
import {readFileSync} from "node:fs";
import {deepStrictEqual} from "node:assert";

function crosscheck(source29, source27, submitted, edge) {
  const N = 1n << 64n, Z = 1n << 63n, H = 0x3fe0000000000000n, O = 0x3ff0000000000000n;
  const need = (b, why) => { if (!b) throw Error(why); };
  // A deliberately narrow second reader for these two files. Decimal words
  // enter BigInt directly, without a JSON Number conversion.
  function parse(source, n) {
    const lines = source.split("\n");
    need(lines.length === n + 7 && lines.slice(-3).join("\n") === "  ret(result)\nend\n",
         "shape");
    return lines.slice(4, -3).map(line => {
      const parts = /^  (\w+):(u64|bool) = ([a-z.]+)\(([\w,]*)\)(?: \{"value":(\d+)\})?$/.exec(line);
      need(parts, "unsupported line");
      const [, name, type, op, args, literal] = parts;
      return {args: args ? args.split(",") : [], attrs: literal ? {value: literal} : {},
              op, out: [{name, type}]};
    });
  }
  const base = parse(source29, 29), candidate = parse(source27, 27);
  const upstream = JSON.parse(submitted.replace(/"value":(\d+)/g, '"value":"$1"'));
  need(JSON.stringify(base) === JSON.stringify(upstream.functions[0].blocks[0].ops), "original ops");
  const ops = {
    "compare.le": (x, y) => x <= y, "compare.ge": (x, y) => x >= y,
    "compare.gt": (x, y) => x > y, "compare.eq": (x, y) => x === y,
    "bool.and": (x, y) => x && y, "bool.or": (x, y) => x || y,
    "select": (c, x, y) => c ? x : y
  };
  function run(rows, a, l, u) {
    const env = {parent_action: a, lower_bits: l, upper_bits: u};
    for (const step of rows) {
      const inputs = step.args.map(key => {
        need(Object.hasOwn(env, key), "undefined");
        return env[key];
      });
      const out = step.out[0];
      const v = step.op === "const" ? BigInt(step.attrs.value) : ops[step.op](...inputs);
      need(!Object.hasOwn(env, out.name) && typeof v === (out.type === "u64" ? "bigint" : "boolean"),
           "type or SSA");
      env[out.name] = v;
    }
    return env.result;
  }
  const data = new DataView(new ArrayBuffer(8));
  function fp(x) {
    data.setBigUint64(0, x);
    return data.getFloat64(0);
  }
  function reference(a, lower, upper) {
    const l = fp(lower), u = fp(upper);
    if (a > 5n) return 7n;
    if (!(0 <= l && l <= 1 && 0 <= u && u <= 1)) return 6n;
    if (l > u) return 8n;
    if (a < 4n) return a;
    return l > 0.5 ? 5n : u < 0.5 ? 4n : a;
  }
  function test(a, l, u) {
    const r = reference(a, l, u);
    need(run(base, a, l, u) === r && run(candidate, a, l, u) === r, "different outputs");
    return Number(r);
  }

  const edgeCounts = Array(9).fill(0), weights = Array(9).fill(0n);
  for (const a of edge.actions_hex)
    for (const l of edge.endpoint_words_hex)
      for (const u of edge.endpoint_words_hex)
        edgeCounts[test(...[a, l, u].map(x => BigInt("0x" + x)))]++;

  // This is only a cross-check with concrete representatives. replay.py
  // separately establishes constant outcomes using whole-cell comparisons.
  const cuts = [0n, 1n, H, H + 1n, O, O + 1n, Z, Z + 1n, N];
  let count = 0;
  for (let a = 0n; a <= 6n; a++) {
    for (let i = 0; i < 8; i++) for (let j = 0; j < 8; j++) {
      const l = cuts[i], u = cuts[j], m = cuts[i+1] - l, n = cuts[j+1] - u;
      const t = m * (m - 1n) / 2n;
      const groups = i === j ? [[l, u, m], [l, u+1n, t], [l+1n, u, t]] : [[l, u, m*n]];
      for (const [x, y, w] of groups) if (w > 0n) {
        weights[test(a, x, y)] += w * (a < 6n ? 1n : N - 6n);
        count++;
      }
    }
  }
  need(count === 504 && weights.reduce((x, y) => x+y) === N**3n, "coverage");
  need(edgeCounts.reduce((x, y) => x+y) === 4410, "edge count");
  return {cell_count: count, counts_by_result_0_to_8: weights.map(String),
          edges_by_result_0_to_8: edgeCounts, native_calls: 0};
}

const read = file => readFileSync(new URL(file, import.meta.url), "utf8");
const observed = crosscheck(read("interval29.hepta"), read("interval27.hepta"),
                            read("INTERVAL_SELECTOR.core.json"), JSON.parse(read("EDGE_DOMAIN.json")));
deepStrictEqual(observed, JSON.parse(read("counts.json")));
console.log(JSON.stringify(observed, null, 2));
