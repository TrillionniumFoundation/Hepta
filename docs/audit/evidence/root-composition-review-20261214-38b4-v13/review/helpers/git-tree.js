function gitTree(files, h) {
  const root = {d: {}, f: {}};
  for (const e of files) {
    const a = e.path.split("/");
    let n = root;
    for (let i = 0; i < a.length - 1; i++) {
      n = n.d[a[i]] || (n.d[a[i]] = {d: {}, f: {}});
    }
    if (n.f[a.at(-1)]) throw Error("duplicate path");
    n.f[a.at(-1)] = e;
  }
  const unhex = s => Uint8Array.from(s.match(/../g).map(x => parseInt(x, 16)));
  function node(n) {
    const es = [];
    for (const [name, v] of Object.entries(n.d)) es.push({name, key: name + "/", mode: "40000", sha: node(v)});
    for (const [name, v] of Object.entries(n.f)) es.push({name, key: name, mode: v.mode.replace(/^0+/, ""), sha: v.sha});
    es.sort((a, b) => {
      const x = h.utf8(a.key), y = h.utf8(b.key);
      for (let i = 0; i < Math.min(x.length, y.length); i++) if (x[i] !== y[i]) return x[i] - y[i];
      return x.length - y.length;
    });
    const b = es.map(e => h.concat(h.utf8(e.mode + " " + e.name + "\0"), unhex(e.sha))).reduce((a, b) => h.concat(a, b), new Uint8Array(0));
    return h.sha1(h.concat(h.utf8("tree " + b.length + "\0"), b));
  }
  return node(root);
}
