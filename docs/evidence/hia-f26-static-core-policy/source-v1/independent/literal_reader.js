/* Pure data review. Inputs are full, already fetched immutable Git source strings.
 * This decodes literal write-table operands; it invokes no HIA function or artifact.
 * sha256 must return the lowercase SHA-256 of a Uint8Array. */
function literalRows(source, first, last, writeFn) {
  const functions = source.split(/(?=^fn )/m);
  const rows = [];
  for (let n = first; n <= last; n++) {
    const selected = functions.filter(x => x.startsWith("fn f" + n + "("));
    if (selected.length !== 1) throw Error("function cardinality");
    const fn = selected[0];
    const constants = new Map([...fn.matchAll(/\b(v\d+):u64 = const\(\) \{"value":(\d+)\}/g)]
      .map(m => [m[1], BigInt(m[2])]));
    const calls = [...fn.matchAll(/call\((v\d+),(v\d+),(v\d+),(v\d+)\) \{"function":"(f\d+)"\}/g)];
    const allCalls = [...fn.matchAll(/\bcall\(/g)];
    if (!calls.length || allCalls.length !== calls.length) throw Error("nonliteral call");
    const data = [];
    for (const m of calls) {
      const offset = Number(constants.get(m[2]));
      const value = constants.get(m[3]);
      const width = Number(constants.get(m[4]));
      if (m[5] !== writeFn || offset !== data.length || typeof value !== "bigint"
          || !Number.isInteger(width) || width < 1 || width > 8) {
        throw Error("nonliteral write, gap, overlap, or helper mismatch");
      }
      for (let i = 0; i < width; i++) data.push(Number((value >> BigInt(i * 8)) & 255n));
    }
    const hex = a => a.map(x => x.toString(16).padStart(2, "0")).join("");
    const u64 = offset => data.slice(offset, offset + 8)
      .reduce((v, b, i) => v | (BigInt(b) << BigInt(8 * i)), 0n);
    if (data.length < 112) throw Error("record header");
    const stub = Number(u64(96)), holes = Number(u64(104));
    if (stub < 5 || stub > 8016 || holes < 1 || holes > 32
        || data.length !== 112 + 8 * holes + stub) throw Error("record extent");
    const stubData = data.slice(112 + 8 * holes);
    if (sha256(Uint8Array.from(stubData)) !== hex(data.slice(32, 64))) throw Error("stub SHA");
    rows.push({fn: "f" + n, bytes: data.length, sha256: sha256(Uint8Array.from(data)),
      source_sha256: hex(data.slice(0, 32)), stub_sha256: hex(data.slice(32, 64)),
      object_sha256: hex(data.slice(64, 96)), stub_bytes: stub, holes, data});
  }
  return rows;
}
const expected = {
  current_a: [267070, "8ea31483f549b5656e87bd6945529915961398d9673a9b4e0ca3658099f70900"],
  current_b: [211615, "3e34e066662d5fbd3738068b2256706dcc380f1f05b723f345419cf32252efa1"],
  previous_b: [211616, "8e69b482a2c6479b92978eaefbdbfc94f7406a44f06a5757667f2e58f397d367"],
  policy: [283201, "7d728eb4d3668347a4ff5a4bba7e3b396d8bf560e441d8c2d2a02a5e48dda84b"]
};
for (const [name, [size, digest]] of Object.entries(expected)) {
  const raw = Uint8Array.from(unescape(encodeURIComponent(sources[name])), c => c.charCodeAt(0));
  if (raw.length !== size || sha256(raw) !== digest) throw Error("source pin: " + name);
}
const a = literalRows(sources.current_a, 1, 7, "f10");
const b = literalRows(sources.current_b, 1, 6, "f9");
const previous = literalRows(sources.previous_b, 1, 6, "f9");
a.forEach((r, i) => r.template_role = i * 2);
b.forEach((r, i) => r.template_role = i * 2 + 1);
const functions = sources.policy.split(/(?=^fn )/m);
const f27 = functions.filter(x => x.startsWith("fn f27("));
if (f27.length !== 1) throw Error("policy function");
const words = [...f27[0].matchAll(/const\(\) \{"value":(\d+)\}/g)]
  .map(m => BigInt(m[1])).filter(n => n >= 4294967296n);
if (words.length !== 52) throw Error("complete digest table");
const kinds = ["catalog","capabilities","normalize_core","verify_core_json","inspect_core_json",
  "render_assembly","publish_program","publish_assembly","import_assembly","dispatch",
  "selfhost_component","emit_object","packed_exec"];
const rows = [...a, ...b];
const policies = [];
for (let ordinal = 1; ordinal <= 13; ordinal++) {
  const bytes = [];
  for (const w of words.slice((ordinal - 1) * 4, ordinal * 4))
    for (let i = 0; i < 8; i++) bytes.push(Number((w >> BigInt(i * 8)) & 255n));
  const digest = bytes.map(n => n.toString(16).padStart(2, "0")).join("");
  policies.push({ordinal, kind: kinds[ordinal - 1], expected_row_sha256: digest,
    matching_current_rows: rows.filter(r => r.sha256 === digest).map(r => r.template_role)});
}
if (policies.filter(p => p.matching_current_rows.length !== 1).length !== 1
    || policies[6].matching_current_rows.length !== 0) throw Error("unexpected mismatch set");
const old = previous[5], current = b[5];
if (old.sha256 !== policies[6].expected_row_sha256 || old.bytes !== current.bytes)
  throw Error("old complete record does not explain stale pin");
const differences = [];
old.data.forEach((v, i) => {if (v !== current.data[i]) differences.push({offset:i,before:v,after:current.data[i]});});
if (differences.length !== 32 || !differences.every((r, i) => r.offset === i))
  throw Error("changes outside source digest");
return {source_pins: expected, policies,
  literal_rows: rows.map(({data, ...r}) => r),
  previous_publish_program: (({data, ...r}) => r)(old),
  current_publish_program: (({data, ...r}) => r)(current),
  all_byte_differences: differences,
  all_12_other_row_pins_match: true,
  stale_ordinal: 7, stale_template_role: 11,
  native_or_product_execution: false};
