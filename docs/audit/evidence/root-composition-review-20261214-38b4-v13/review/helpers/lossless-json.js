function parseWide(raw) {
  const prefix = "__HIA_EXACT_JSON_INTEGER_";
  if (raw.includes(prefix)) throw Error("marker collision");
  let out = "", i = 0, quoted = false, escaped = false;
  const wide = [];
  while (i < raw.length) {
    const c = raw[i];
    if (quoted) {
      out += c;
      i++;
      if (escaped) escaped = false;
      else if (c === "\\") escaped = true;
      else if (c === '"') quoted = false;
      continue;
    }
    if (c === '"') {
      quoted = true;
      out += c;
      i++;
      continue;
    }
    if (c === "-" || (c >= "0" && c <= "9")) {
      let j = i + 1;
      while (j < raw.length && /[0-9eE+.-]/.test(raw[j])) j++;
      const n = raw.slice(i, j);
      if (/^-?\d+$/.test(n) && (BigInt(n) > 9007199254740991n || BigInt(n) < -9007199254740991n)) {
        out += JSON.stringify(prefix + wide.length + "__");
        wide.push(n);
      } else {
        out += n;
      }
      i = j;
    } else {
      out += c;
      i++;
    }
  }
  return {
    value: JSON.parse(out),
    wide,
    serialize(v) {
      return JSON.stringify(v, null, 2).replace(/"__HIA_EXACT_JSON_INTEGER_(\d+)__"/g, (_, n) => {
        if (wide[n] === undefined) throw Error("unknown marker");
        return wide[n];
      }) + "\n";
    }
  };
}
