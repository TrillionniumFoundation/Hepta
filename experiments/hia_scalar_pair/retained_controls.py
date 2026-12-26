"""Exercise rejection paths with in-memory copies of two genuine successful runs."""
from copy import deepcopy
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiments.hia_scalar_pair import check


def main():
    args = check.arguments()
    report = check.validate(args)
    if report["matched_logical_cases"] != 868 or report["whole_release_qualified"] is not False:
        raise RuntimeError("wrong pair scope")
    source, manifest = check.platform.source_snapshot(args.source_root.resolve(), args.expected_commit)
    linux = check.read_run(args.linux, args.linux_inputs, args.linux_sha256)
    mac = check.read_run(args.mac, args.mac_inputs, args.mac_sha256)
    checked = []

    def reject(name, run, is_mac, change):
        outer, inner, fixtures = deepcopy(run)
        terminal = check.decoded(outer["TERMINAL.json"])
        summary = check.decoded(inner["summary.json"])
        change(terminal, summary, inner, fixtures)
        # Refresh enclosing hashes so each control reaches the content check.
        for row in summary["commands"]:
            raw = inner[row["label"] + ".stdout"]
            row.update(stdout_sha256=check.digest(raw), stdout_retained_bytes=len(raw))
        inner["summary.json"] = check.scalar.canonical(summary)
        terminal.update(artifact_sha256={"qualification/" + name: check.digest(data)
                                         for name, data in inner.items()},
                        qualification_sha256=check.digest(inner["summary.json"]))
        outer["TERMINAL.json"] = check.scalar.canonical(terminal)
        try:
            check.check_run((outer, inner, fixtures), source, manifest, is_mac)
        except ValueError:
            checked.append(name)
        else:
            raise RuntimeError("accepted altered evidence: " + name)

    reject("mode swap", mac, False, lambda *args: None)
    reject("emulated", linux, False, lambda t, *_: t.update(emulator_fallback=True))
    reject("source drift", mac, True,
           lambda t, *_: t["source_after"].update(commit="0" * 40))
    reject("changed input", linux, False, lambda t, s, i, f: f.update({next(iter(f)): b"{}\n"}))
    reject("failed command", mac, True, lambda t, *_: t["commands"][2].update(returncode=1))
    reject("overstated release", linux, False, lambda t, s, *_: s.update(whole_release_qualified=True))
    reject("wrong object", mac, True, lambda t, s, i, f: i.update({"hia_portable_u8_added.o": b"x"}))
    reject("stale build", linux, False,
           lambda t, s, *_: s["builds"][0].update(artifact_sha256="0" * 64))
    reject("missing native result", linux, False,
           lambda t, s, i, f: i.update({"native-observer.stdout": i["native-observer.stdout"].split(b"\n", 1)[1]}))

    def alter_register(t, s, inner, f):
        data = inner["native-observer.stdout"].splitlines(keepends=True)
        index = next(i for i, line in enumerate(data) if line.startswith(b"case 0 "))
        fields = data[index].split()
        fields[6] = b"0000000000000000"  # x19
        data[index] = b" ".join(fields) + b"\n"
        inner["native-observer.stdout"] = b"".join(data)

    def alter_mapping(t, s, inner, f):
        data = inner["native-observer.stdout"].splitlines(keepends=True)
        for i, line in enumerate(data):
            if line.startswith(b"mapping 0 "):
                fields = line.split()
                fields[3] = str(int(fields[3]) + 4).encode()
                data[i] = b" ".join(fields) + b"\n"
        inner["native-observer.stdout"] = b"".join(data)

    reject("changed x19", mac, True, alter_register)
    reject("changed function address", mac, True, alter_mapping)
    print("PASS: genuine pair and", len(checked), "independently rehashed rejection controls")


if __name__ == "__main__":
    main()
